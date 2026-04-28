"""Property-based tests for investment report formatting.

Feature: investment-advisor, Property 56: Markdown structure validity
Feature: investment-advisor, Property 60: Report file persistence
Validates: Requirements 12.1, 12.5
"""

import pytest
import os
import re
from hypothesis import given, strategies as st, settings
from datetime import datetime, timedelta
from typing import Dict, List

from src.agents.investment_advisor import ReportFormatter
from src.models.investment_models import (
    InvestmentReport,
    InvestmentProfile,
    SavingsCapacity,
    PortfolioAllocation,
    InvestmentSuggestion,
    MarketData,
    ReturnProjections,
    RiskAssessment,
    ActionPlan,
    ActionStep,
    RiskProfile,
    AssetClass,
    InvestmentGoal,
)


# Custom strategies for generating test data
@st.composite
def valid_investment_profile(draw):
    """Generate a valid InvestmentProfile object."""
    return InvestmentProfile(
        risk_tolerance=draw(st.sampled_from(list(RiskProfile))),
        investment_horizon_years=draw(st.integers(min_value=1, max_value=40)),
        investment_goals=draw(st.lists(
            st.sampled_from(list(InvestmentGoal)),
            min_size=1,
            max_size=3,
            unique=True
        )),
        monthly_income=draw(st.floats(min_value=1000.0, max_value=50000.0)),
        current_emergency_fund=draw(st.floats(min_value=0.0, max_value=100000.0)),
        tax_bracket=draw(st.one_of(st.none(), st.sampled_from(["low", "medium", "high"]))),
    )


@st.composite
def valid_savings_capacity(draw):
    """Generate a valid SavingsCapacity object."""
    monthly_income = draw(st.floats(min_value=1000.0, max_value=50000.0))
    monthly_expenses = draw(st.floats(min_value=500.0, max_value=monthly_income))
    disposable_income = monthly_income - monthly_expenses
    emergency_fund_target = monthly_expenses * 6.0
    current_emergency_fund = draw(st.floats(min_value=0.0, max_value=emergency_fund_target * 2))
    
    if current_emergency_fund < emergency_fund_target:
        emergency_fund_allocation = disposable_income * 0.20
    else:
        emergency_fund_allocation = 0.0
    
    investable_amount = disposable_income - emergency_fund_allocation
    
    return SavingsCapacity(
        monthly_income=monthly_income,
        monthly_expenses=monthly_expenses,
        disposable_income=disposable_income,
        emergency_fund_target=emergency_fund_target,
        current_emergency_fund=current_emergency_fund,
        emergency_fund_allocation=emergency_fund_allocation,
        investable_amount=investable_amount,
    )


@st.composite
def valid_portfolio_allocation(draw):
    """Generate a valid PortfolioAllocation object."""
    # Generate 4-7 asset classes
    num_assets = draw(st.integers(min_value=4, max_value=7))
    asset_classes = draw(st.lists(
        st.sampled_from(list(AssetClass)),
        min_size=num_assets,
        max_size=num_assets,
        unique=True
    ))
    
    # Generate percentages that sum to 100
    raw_percentages = [draw(st.floats(min_value=1.0, max_value=70.0)) for _ in asset_classes]
    total = sum(raw_percentages)
    allocations = {ac: (pct / total) * 100.0 for ac, pct in zip(asset_classes, raw_percentages)}
    
    total_investment = draw(st.floats(min_value=1000.0, max_value=1000000.0))
    dollar_amounts = {ac: (pct / 100.0) * total_investment for ac, pct in allocations.items()}
    
    # Calculate diversification score
    herfindahl = sum((pct / 100.0) ** 2 for pct in allocations.values())
    diversification_score = 1.0 - herfindahl
    
    return PortfolioAllocation(
        allocations=allocations,
        dollar_amounts=dollar_amounts,
        total_investment=total_investment,
        diversification_score=diversification_score,
    )


@st.composite
def valid_investment_suggestion(draw):
    """Generate a valid InvestmentSuggestion object."""
    asset_class = draw(st.sampled_from(list(AssetClass)))
    allocation_pct = draw(st.floats(min_value=1.0, max_value=70.0))
    amount = draw(st.floats(min_value=100.0, max_value=100000.0))
    
    return InvestmentSuggestion(
        asset_class=asset_class,
        specific_vehicle=draw(st.text(min_size=10, max_size=100)),
        allocation_percentage=allocation_pct,
        dollar_amount=amount,
        rationale=draw(st.text(min_size=20, max_size=200)),
        platform_recommendations=draw(st.lists(
            st.text(min_size=5, max_size=30),
            min_size=1,
            max_size=5
        )),
        educational_content=draw(st.one_of(st.none(), st.text(min_size=20, max_size=200))),
        tax_considerations=draw(st.one_of(st.none(), st.text(min_size=20, max_size=200))),
    )


@st.composite
def valid_market_data(draw):
    """Generate valid MarketData object."""
    return MarketData(
        asset_class=draw(st.sampled_from(list(AssetClass))),
        current_price=draw(st.one_of(st.none(), st.floats(min_value=1.0, max_value=10000.0))),
        week_52_low=draw(st.one_of(st.none(), st.floats(min_value=1.0, max_value=5000.0))),
        week_52_high=draw(st.one_of(st.none(), st.floats(min_value=5000.0, max_value=15000.0))),
        ytd_performance=draw(st.one_of(st.none(), st.floats(min_value=-50.0, max_value=100.0))),
        trend=draw(st.sampled_from(["upward", "downward", "sideways"])),
        volatility=draw(st.one_of(st.none(), st.floats(min_value=0.0, max_value=100.0))),
        last_updated=draw(st.datetimes(
            min_value=datetime(2024, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
    )


@st.composite
def valid_return_projections(draw):
    """Generate valid ReturnProjections object."""
    horizon = draw(st.integers(min_value=1, max_value=40))
    
    # Generate projections for key years
    years = [0, 1, 5, 10, horizon] if horizon >= 10 else [0, 1, horizon]
    years = sorted(set(years))
    
    initial_investment = draw(st.floats(min_value=1000.0, max_value=100000.0))
    
    conservative_scenario = {}
    expected_scenario = {}
    optimistic_scenario = {}
    
    for year in years:
        if year == 0:
            conservative_scenario[year] = initial_investment
            expected_scenario[year] = initial_investment
            optimistic_scenario[year] = initial_investment
        else:
            # Conservative: 3-5% annual return
            conservative_scenario[year] = initial_investment * ((1.04) ** year)
            # Expected: 6-8% annual return
            expected_scenario[year] = initial_investment * ((1.07) ** year)
            # Optimistic: 9-12% annual return
            optimistic_scenario[year] = initial_investment * ((1.10) ** year)
    
    return ReturnProjections(
        investment_horizon_years=horizon,
        conservative_scenario=conservative_scenario,
        expected_scenario=expected_scenario,
        optimistic_scenario=optimistic_scenario,
        assumptions=draw(st.lists(st.text(min_size=10, max_size=100), min_size=1, max_size=5)),
        disclaimer=draw(st.text(min_size=20, max_size=200)),
    )


@st.composite
def valid_risk_assessment(draw):
    """Generate valid RiskAssessment object."""
    return RiskAssessment(
        portfolio_volatility=draw(st.floats(min_value=0.0, max_value=50.0)),
        sharpe_ratio=draw(st.one_of(st.none(), st.floats(min_value=-2.0, max_value=5.0))),
        risk_level=draw(st.sampled_from(["Low", "Medium", "High"])),
        horizon_risk_warning=draw(st.one_of(st.none(), st.text(min_size=20, max_size=200))),
        correlation_adjusted_risk=draw(st.floats(min_value=0.0, max_value=50.0)),
    )


@st.composite
def valid_action_step(draw):
    """Generate valid ActionStep object."""
    return ActionStep(
        step_number=draw(st.integers(min_value=1, max_value=20)),
        description=draw(st.text(min_size=10, max_size=200)),
        priority=draw(st.sampled_from(["High", "Medium", "Low"])),
        timeline=draw(st.text(min_size=5, max_size=50)),
        resources_needed=draw(st.lists(st.text(min_size=5, max_size=50), min_size=0, max_size=5)),
        estimated_time=draw(st.text(min_size=5, max_size=30)),
    )


@st.composite
def valid_action_plan(draw):
    """Generate valid ActionPlan object."""
    steps = draw(st.lists(valid_action_step(), min_size=1, max_size=10))
    # Ensure step numbers are sequential
    for i, step in enumerate(steps, 1):
        step.step_number = i
    
    return ActionPlan(
        steps=steps,
        total_timeline=draw(st.text(min_size=5, max_size=50)),
        rebalancing_frequency=draw(st.text(min_size=5, max_size=50)),
        review_reminders=draw(st.lists(st.text(min_size=10, max_size=100), min_size=0, max_size=5)),
    )


@st.composite
def valid_investment_report(draw):
    """Generate a valid InvestmentReport object."""
    profile = draw(valid_investment_profile())
    savings_capacity = draw(valid_savings_capacity())
    portfolio_allocation = draw(valid_portfolio_allocation())
    
    # Generate suggestions for each asset class in allocation
    suggestions = []
    for asset_class in portfolio_allocation.allocations.keys():
        suggestion = draw(valid_investment_suggestion())
        suggestion.asset_class = asset_class
        suggestion.allocation_percentage = portfolio_allocation.allocations[asset_class]
        suggestion.dollar_amount = portfolio_allocation.dollar_amounts[asset_class]
        suggestions.append(suggestion)
    
    market_data = draw(st.lists(valid_market_data(), min_size=0, max_size=len(suggestions)))
    return_projections = draw(valid_return_projections())
    risk_assessment = draw(valid_risk_assessment())
    action_plan = draw(valid_action_plan())
    
    educational_content = draw(st.dictionaries(
        st.text(min_size=5, max_size=50),
        st.text(min_size=20, max_size=200),
        min_size=0,
        max_size=5
    ))
    
    glossary = draw(st.dictionaries(
        st.text(min_size=3, max_size=30),
        st.text(min_size=10, max_size=100),
        min_size=0,
        max_size=10
    ))
    
    return InvestmentReport(
        generated_at=draw(st.datetimes(
            min_value=datetime(2024, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
        user_profile=profile,
        savings_capacity=savings_capacity,
        portfolio_allocation=portfolio_allocation,
        investment_suggestions=suggestions,
        market_data=market_data,
        return_projections=return_projections,
        risk_assessment=risk_assessment,
        action_plan=action_plan,
        educational_content=educational_content,
        glossary=glossary,
    )


# Helper functions for Markdown validation
def is_valid_markdown_structure(markdown: str) -> bool:
    """Check if markdown has valid structure with headers, tables, and lists."""
    # Check for headers
    has_headers = bool(re.search(r'^#+\s+.+$', markdown, re.MULTILINE))
    
    # Check for tables (optional but common)
    has_tables = bool(re.search(r'\|.+\|', markdown))
    
    # Check for lists (optional but common)
    has_lists = bool(re.search(r'^[-*]\s+.+$', markdown, re.MULTILINE))
    
    # Must have headers at minimum
    return has_headers


def has_required_sections(markdown: str) -> bool:
    """Check if markdown has required report sections."""
    required_sections = [
        "Investment Recommendation Report",
        "Executive Summary",
        "Investment Profile",
        "Savings Capacity",
        "Portfolio Allocation",
        "Investment Suggestions",
        "Return Projections",
        "Risk Assessment",
        "Action Plan",
    ]
    
    for section in required_sections:
        if section not in markdown:
            return False
    
    return True


def has_valid_tables(markdown: str) -> bool:
    """Check if markdown tables are properly formatted."""
    # Find all table rows
    table_rows = re.findall(r'\|.+\|', markdown)
    
    if not table_rows:
        return True  # No tables is okay
    
    # Split markdown into sections to analyze tables separately
    lines = markdown.split('\n')
    
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # Check if this is a table header (contains |)
        if '|' in line and line.strip().startswith('|'):
            # Count columns in header
            header_cols = line.count('|') - 1
            
            # Check if next line is a separator
            if i + 1 < len(lines):
                next_line = lines[i + 1]
                if '|' in next_line and '-' in next_line:
                    separator_cols = next_line.count('|') - 1
                    
                    # Header and separator should have same column count
                    if header_cols != separator_cols:
                        return False
                    
                    # Check data rows have consistent columns
                    j = i + 2
                    while j < len(lines) and '|' in lines[j] and lines[j].strip().startswith('|'):
                        data_cols = lines[j].count('|') - 1
                        if data_cols != header_cols:
                            return False
                        j += 1
                    
                    # Skip past this table
                    i = j
                    continue
        
        i += 1
    
    return True


# Property tests
@given(valid_investment_report())
@settings(max_examples=100, deadline=None)
def test_markdown_structure_validity(report):
    """
    Property 56: Markdown structure validity
    
    For any final report, it should be valid Markdown with proper sections,
    tables, and bullet points.
    
    Feature: investment-advisor, Property 56: Markdown structure validity
    Validates: Requirements 12.1
    """
    formatter = ReportFormatter()
    
    # Format report as Markdown
    markdown = formatter.format_as_markdown(report)
    
    # Should return a non-empty string
    assert isinstance(markdown, str)
    assert len(markdown) > 0
    
    # Should have valid Markdown structure
    assert is_valid_markdown_structure(markdown), "Markdown should have valid structure with headers"
    
    # Should have required sections
    assert has_required_sections(markdown), "Markdown should have all required report sections"
    
    # Should have valid table formatting
    assert has_valid_tables(markdown), "Markdown tables should be properly formatted"
    
    # Should have metadata in header
    assert "Generated:" in markdown
    assert "Investment Horizon:" in markdown
    assert "Risk Profile:" in markdown


@given(valid_portfolio_allocation())
@settings(max_examples=100, deadline=None)
def test_portfolio_allocation_table_format(allocation):
    """
    Property 57: Portfolio allocation table format
    
    For any portfolio allocation in the report, it should be displayed in a table
    with columns for asset class, percentage, and dollar amount.
    
    Feature: investment-advisor, Property 57: Portfolio allocation table format
    Validates: Requirements 12.2
    """
    formatter = ReportFormatter()
    
    # Format allocation table
    table = formatter.format_portfolio_allocation_table(allocation)
    
    # Should return a non-empty string
    assert isinstance(table, str)
    assert len(table) > 0
    
    # Should be a table with proper structure
    assert "|" in table
    assert "Asset Class" in table
    assert "Allocation %" in table
    assert "Dollar Amount" in table
    
    # Should have a row for each asset class
    for asset_class in allocation.allocations.keys():
        assert asset_class.value in table
    
    # Should have a total row
    assert "Total" in table
    assert "100.0%" in table
    assert f"${allocation.total_investment:,.2f}" in table


@given(st.lists(valid_investment_suggestion(), min_size=1, max_size=10))
@settings(max_examples=100, deadline=None)
def test_investment_suggestions_organization(suggestions):
    """
    Property 58: Investment suggestions organization
    
    For any list of investment suggestions, they should be organized by asset
    class with clear headings.
    
    Feature: investment-advisor, Property 58: Investment suggestions organization
    Validates: Requirements 12.3
    """
    formatter = ReportFormatter()
    
    # Format suggestions
    formatted = formatter.format_investment_suggestions(suggestions)
    
    # Should return a non-empty string
    assert isinstance(formatted, str)
    assert len(formatted) > 0
    
    # Should have headings for each asset class
    asset_classes = set(s.asset_class for s in suggestions)
    for asset_class in asset_classes:
        assert f"### {asset_class.value}" in formatted
    
    # Should include key information for each suggestion
    for suggestion in suggestions:
        assert suggestion.specific_vehicle in formatted
        assert suggestion.rationale in formatted


@given(valid_return_projections())
@settings(max_examples=100, deadline=None)
def test_projections_table_format(projections):
    """
    Property 59: Projections table format
    
    For any return projections in the report, they should be in tabular format
    with columns for timeframe, conservative, expected, and optimistic returns.
    
    Feature: investment-advisor, Property 59: Projections table format
    Validates: Requirements 12.4
    """
    formatter = ReportFormatter()
    
    # Format projections table
    table = formatter.format_projections_table(projections)
    
    # Should return a non-empty string
    assert isinstance(table, str)
    assert len(table) > 0
    
    # Should be a table with proper structure
    assert "|" in table
    assert "Timeframe" in table
    assert "Conservative" in table
    assert "Expected" in table
    assert "Optimistic" in table
    
    # Should have rows for each year in projections
    for year in projections.conservative_scenario.keys():
        if year == 0:
            assert "Initial" in table
        else:
            assert f"Year {year}" in table


@given(valid_investment_report())
@settings(max_examples=50, deadline=None)
def test_report_file_persistence(report):
    """
    Property 60: Report file persistence
    
    For any completed report, it should be saved to a file and the file path
    returned to the user.
    
    Feature: investment-advisor, Property 60: Report file persistence
    Validates: Requirements 12.5
    """
    # Use a temporary output directory for testing
    import tempfile
    import shutil
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        formatter = ReportFormatter(output_dir=temp_dir)
        
        # Save report to file
        filepath = formatter.save_report_to_file(report)
        
        # Should return a file path
        assert isinstance(filepath, str)
        assert len(filepath) > 0
        
        # File should exist
        assert os.path.exists(filepath), f"Report file should exist at {filepath}"
        
        # File should be in the output directory
        assert temp_dir in filepath
        
        # File should have .md extension
        assert filepath.endswith('.md')
        
        # File should contain the formatted report
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        assert len(content) > 0
        assert "Investment Recommendation Report" in content
        assert is_valid_markdown_structure(content)
        
    finally:
        # Clean up temporary directory
        shutil.rmtree(temp_dir, ignore_errors=True)


@given(valid_investment_report())
@settings(max_examples=50, deadline=None)
def test_report_includes_metadata(report):
    """
    Property: For any report, it should include metadata (timestamp, data period, etc.)
    
    Feature: investment-advisor, Property 56: Markdown structure validity
    Validates: Requirements 12.1
    """
    formatter = ReportFormatter()
    
    # Format report
    markdown = formatter.format_as_markdown(report)
    
    # Should include timestamp
    assert "Generated:" in markdown
    
    # Should include investment horizon
    assert "Investment Horizon:" in markdown
    assert f"{report.user_profile.investment_horizon_years} years" in markdown
    
    # Should include risk profile
    assert "Risk Profile:" in markdown
    assert report.user_profile.risk_tolerance.value in markdown
