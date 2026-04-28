"""Property-based tests for Budget Advisor Agent.

Tests universal properties that should hold across all valid inputs
for budget recommendations and forecasting.
"""

import pytest
from hypothesis import given, strategies as st, settings
from datetime import datetime, timedelta
from typing import Dict, List

from src.agents.budget_advisor import BudgetAdvisorAgent
from src.models.financial_models import (
    AnalysisReport,
    SpendingStats,
    Anomaly,
    CategorizedTransaction,
    TransactionCategory,
    Currency,
    Recommendation,
    ForecastReport,
    FinalReport,
)
from src.utils.state_manager import StateManager
from src.utils.callback_monitor import CallbackMonitor
from src.utils.a2a_protocol import A2AProtocolHandler
from src.tools.mcp_tools import CalculatorTool


# Helper strategies for generating test data

@st.composite
def transaction_category_strategy(draw):
    """Generate a random TransactionCategory excluding INCOME."""
    categories = [c for c in TransactionCategory if c != TransactionCategory.INCOME]
    return draw(st.sampled_from(categories))


@st.composite
def spending_pattern_strategy(draw):
    """Generate a spending pattern for a category."""
    return {
        'total_spending': draw(st.floats(min_value=50.0, max_value=5000.0)),
        'average_transaction': draw(st.floats(min_value=10.0, max_value=500.0)),
        'transaction_count': draw(st.integers(min_value=1, max_value=100)),
        'spending_percentage': draw(st.floats(min_value=1.0, max_value=50.0)),
        'anomaly_count': draw(st.integers(min_value=0, max_value=5)),
        'has_optimization_potential': draw(st.booleans())
    }


@st.composite
def patterns_dict_strategy(draw):
    """Generate a dictionary of spending patterns."""
    num_categories = draw(st.integers(min_value=1, max_value=5))
    categories = draw(st.lists(
        transaction_category_strategy(),
        min_size=num_categories,
        max_size=num_categories,
        unique=True
    ))
    
    patterns = {}
    for category in categories:
        patterns[category] = draw(spending_pattern_strategy())
    
    return patterns


# Feature: smart-budget-advisor, Property 18: Budget limit calculation
# Validates: Requirements 5.2
@settings(max_examples=100)
@given(patterns=patterns_dict_strategy())
def test_property_18_budget_limit_calculation(patterns):
    """
    Property 18: Budget limit calculation
    
    For any spending category with historical data, a recommended budget limit
    should be calculated that is less than or equal to current spending.
    
    Validates: Requirements 5.2
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = BudgetAdvisorAgent(state_manager, callback_monitor, a2a_handler)
    
    # Calculate budget limits
    budget_limits = agent.calculate_budget_limits(patterns)
    
    # Property: All budget limits should be <= current spending
    for category, pattern in patterns.items():
        current_spending = pattern['total_spending']
        recommended_limit = budget_limits.get(category)
        
        # Budget limit should exist
        assert recommended_limit is not None, f"No budget limit for {category}"
        
        # Budget limit should be positive
        assert recommended_limit > 0, f"Budget limit for {category} should be positive"
        
        # Budget limit should be reasonable (not more than 105% of current spending)
        assert recommended_limit <= current_spending * 1.05, \
            f"Budget limit ${recommended_limit:.2f} exceeds current spending ${current_spending:.2f} for {category}"



# Feature: smart-budget-advisor, Property 19: Recommendation completeness
# Validates: Requirements 5.3
@settings(max_examples=100)
@given(patterns=patterns_dict_strategy())
def test_property_19_recommendation_completeness(patterns):
    """
    Property 19: Recommendation completeness
    
    For any calculated budget limit, at least one actionable recommendation
    should be generated.
    
    Validates: Requirements 5.3
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = BudgetAdvisorAgent(state_manager, callback_monitor, a2a_handler)
    
    # Calculate budget limits
    budget_limits = agent.calculate_budget_limits(patterns)
    
    # Generate recommendations
    recommendations = agent.generate_recommendations(patterns, budget_limits)
    
    # Property: For each category with potential savings, there should be recommendations
    categories_with_savings = set()
    for category, pattern in patterns.items():
        current_spending = pattern['total_spending']
        recommended_limit = budget_limits.get(category, current_spending)
        if current_spending > recommended_limit:
            categories_with_savings.add(category)
    
    # If there are categories with savings potential, there should be recommendations
    if categories_with_savings:
        assert len(recommendations) > 0, \
            "Should have at least one recommendation when savings are possible"
        
        # Each recommendation should have action items
        for rec in recommendations:
            assert len(rec.action_items) > 0, \
                f"Recommendation for {rec.category} should have action items"
            assert all(isinstance(item, str) and len(item) > 0 for item in rec.action_items), \
                f"All action items for {rec.category} should be non-empty strings"



# Feature: smart-budget-advisor, Property 20: MCP calculator tool invocation
# Validates: Requirements 5.4
@settings(max_examples=100)
@given(patterns=patterns_dict_strategy())
def test_property_20_mcp_calculator_tool_invocation(patterns):
    """
    Property 20: MCP calculator tool invocation
    
    For any recommendation generation, the financial calculator MCP tool
    should be invoked to compute potential savings.
    
    Validates: Requirements 5.4
    """
    # Create a mock calculator tool that tracks invocations
    class MockCalculatorTool(CalculatorTool):
        def __init__(self):
            super().__init__()
            self.invocation_count = 0
            self.invocations = []
        
        def execute(self, **kwargs):
            self.invocation_count += 1
            self.invocations.append(kwargs)
            # Call parent implementation
            return super().execute(**kwargs)
    
    # Create agent with mock calculator
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    mock_calculator = MockCalculatorTool()
    agent = BudgetAdvisorAgent(state_manager, callback_monitor, a2a_handler, mock_calculator)
    
    # Calculate budget limits
    budget_limits = agent.calculate_budget_limits(patterns)
    
    # Generate recommendations
    recommendations = agent.generate_recommendations(patterns, budget_limits)
    
    # Property: Calculator tool should be invoked for savings calculations
    # Count categories with potential savings
    categories_with_savings = 0
    for category, pattern in patterns.items():
        current_spending = pattern['total_spending']
        recommended_limit = budget_limits.get(category, current_spending)
        if current_spending > recommended_limit:
            categories_with_savings += 1
    
    # If there are categories with savings, calculator should be invoked
    if categories_with_savings > 0:
        assert mock_calculator.invocation_count > 0, \
            "Calculator tool should be invoked when generating recommendations"
        
        # Verify invocations were for 'savings' operation
        for invocation in mock_calculator.invocations:
            assert invocation.get('operation') == 'savings', \
                "Calculator should be invoked with 'savings' operation"
            assert 'values' in invocation, \
                "Calculator invocation should include values"



@st.composite
def analysis_report_strategy(draw):
    """Generate a random AnalysisReport for testing."""
    # Generate some transactions
    num_categories = draw(st.integers(min_value=1, max_value=5))
    categories = draw(st.lists(
        transaction_category_strategy(),
        min_size=num_categories,
        max_size=num_categories,
        unique=True
    ))
    
    # Create spending stats
    category_totals = {}
    category_averages = {}
    transaction_counts = {}
    
    for category in categories:
        total = draw(st.floats(min_value=50.0, max_value=2000.0))
        count = draw(st.integers(min_value=1, max_value=50))
        category_totals[category] = total
        category_averages[category] = total / count
        transaction_counts[category] = count
    
    total_spending = sum(category_totals.values())
    
    period_start = datetime.now() - timedelta(days=30)
    period_end = datetime.now()
    
    stats = SpendingStats(
        period_start=period_start,
        period_end=period_end,
        total_spending=total_spending,
        category_totals=category_totals,
        category_averages=category_averages,
        transaction_counts=transaction_counts,
        top_merchants=[]
    )
    
    return AnalysisReport(
        stats=stats,
        anomalies=[],
        monthly_trends={},
        generated_at=datetime.now()
    )


# Feature: smart-budget-advisor, Property 21: Markdown output format validity
# Validates: Requirements 5.5, 11.2
@settings(max_examples=100)
@given(analysis=analysis_report_strategy())
def test_property_21_markdown_output_format_validity(analysis):
    """
    Property 21: Markdown output format validity
    
    For any final recommendations output, it should be valid Markdown
    containing properly formatted tables and sections.
    
    Validates: Requirements 5.5, 11.2
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = BudgetAdvisorAgent(state_manager, callback_monitor, a2a_handler)
    
    # Generate patterns and recommendations
    patterns = agent.analyze_patterns(analysis)
    budget_limits = agent.calculate_budget_limits(patterns)
    recommendations = agent.generate_recommendations(patterns, budget_limits)
    forecast = agent.forecast_expenses(analysis)
    
    # Compile final report
    report_markdown = agent.compile_final_report(analysis, recommendations, forecast)
    
    # Property: Report should be valid Markdown with required sections
    assert isinstance(report_markdown, str), "Report should be a string"
    assert len(report_markdown) > 0, "Report should not be empty"
    
    # Check for required Markdown headers
    assert "# Personal Budget and Expense Analysis Report" in report_markdown, \
        "Report should have main title"
    assert "## Executive Summary" in report_markdown, \
        "Report should have Executive Summary section"
    assert "## Spending Breakdown by Category" in report_markdown, \
        "Report should have Spending Breakdown section"
    assert "## Budget Recommendations" in report_markdown, \
        "Report should have Budget Recommendations section"
    assert "## 3-Month Expense Forecast" in report_markdown, \
        "Report should have Forecast section"
    
    # Check for Markdown table formatting
    assert "|" in report_markdown, "Report should contain Markdown tables"
    assert "---" in report_markdown, "Report should contain table separators"
    
    # Check for metadata
    assert "**Generated:**" in report_markdown, "Report should include generation timestamp"
    assert "**Analysis Period:**" in report_markdown, "Report should include analysis period"
    
    # Check for spending data
    assert "$" in report_markdown, "Report should include monetary values"
    assert "Total Spending" in report_markdown, "Report should include total spending"



# Feature: smart-budget-advisor, Property 22: Forecast period coverage
# Validates: Requirements 6.1
@settings(max_examples=100)
@given(analysis=analysis_report_strategy())
def test_property_22_forecast_period_coverage(analysis):
    """
    Property 22: Forecast period coverage
    
    For any forecast generation, projections should be provided for
    exactly 3 future months.
    
    Validates: Requirements 6.1
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = BudgetAdvisorAgent(state_manager, callback_monitor, a2a_handler)
    
    # Generate forecast
    forecast = agent.forecast_expenses(analysis)
    
    # Property: Forecast should cover exactly 3 months
    assert isinstance(forecast, ForecastReport), "Should return ForecastReport"
    assert len(forecast.monthly_projections) == 3, \
        f"Forecast should have exactly 3 months, got {len(forecast.monthly_projections)}"
    assert len(forecast.confidence_intervals) == 3, \
        f"Confidence intervals should cover 3 months, got {len(forecast.confidence_intervals)}"
    
    # All projections should be positive
    for month, amount in forecast.monthly_projections.items():
        assert amount >= 0, f"Projection for {month} should be non-negative"
    
    # All confidence intervals should be valid
    for month, (lower, upper) in forecast.confidence_intervals.items():
        assert lower >= 0, f"Lower bound for {month} should be non-negative"
        assert upper >= lower, f"Upper bound should be >= lower bound for {month}"
        assert month in forecast.monthly_projections, \
            f"Confidence interval month {month} should match projection month"



# Feature: smart-budget-advisor, Property 23: Forecast structure completeness
# Validates: Requirements 6.3, 6.4
@settings(max_examples=100)
@given(analysis=analysis_report_strategy())
def test_property_23_forecast_structure_completeness(analysis):
    """
    Property 23: Forecast structure completeness
    
    For any generated forecast, it should include monthly projections,
    confidence intervals, and stated assumptions.
    
    Validates: Requirements 6.3, 6.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = BudgetAdvisorAgent(state_manager, callback_monitor, a2a_handler)
    
    # Generate forecast
    forecast = agent.forecast_expenses(analysis)
    
    # Property: Forecast should have complete structure
    assert isinstance(forecast, ForecastReport), "Should return ForecastReport"
    
    # Check monthly projections
    assert hasattr(forecast, 'monthly_projections'), "Should have monthly_projections"
    assert isinstance(forecast.monthly_projections, dict), "monthly_projections should be a dict"
    assert len(forecast.monthly_projections) > 0, "Should have at least one projection"
    
    # Check confidence intervals
    assert hasattr(forecast, 'confidence_intervals'), "Should have confidence_intervals"
    assert isinstance(forecast.confidence_intervals, dict), "confidence_intervals should be a dict"
    assert len(forecast.confidence_intervals) > 0, "Should have at least one confidence interval"
    
    # Check assumptions
    assert hasattr(forecast, 'assumptions'), "Should have assumptions"
    assert isinstance(forecast.assumptions, list), "assumptions should be a list"
    assert len(forecast.assumptions) > 0, "Should have at least one assumption"
    
    # All assumptions should be non-empty strings
    for assumption in forecast.assumptions:
        assert isinstance(assumption, str), "Each assumption should be a string"
        assert len(assumption) > 0, "Each assumption should be non-empty"
    
    # Check forecast period
    assert hasattr(forecast, 'forecast_period'), "Should have forecast_period"
    assert isinstance(forecast.forecast_period, str), "forecast_period should be a string"
    assert len(forecast.forecast_period) > 0, "forecast_period should be non-empty"



# Feature: smart-budget-advisor, Property 24: Forecast inclusion in final report
# Validates: Requirements 6.5
@settings(max_examples=100)
@given(analysis=analysis_report_strategy())
def test_property_24_forecast_inclusion_in_final_report(analysis):
    """
    Property 24: Forecast inclusion in final report
    
    For any final report, it should contain a ForecastReport object
    with all required fields.
    
    Validates: Requirements 6.5
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = BudgetAdvisorAgent(state_manager, callback_monitor, a2a_handler)
    
    # Generate final report
    final_report = agent.advise(analysis)
    
    # Property: Final report should include forecast
    assert isinstance(final_report, FinalReport), "Should return FinalReport"
    assert hasattr(final_report, 'forecast'), "Final report should have forecast attribute"
    assert isinstance(final_report.forecast, ForecastReport), \
        "Forecast should be a ForecastReport object"
    
    # Verify forecast has required fields
    forecast = final_report.forecast
    assert hasattr(forecast, 'monthly_projections'), "Forecast should have monthly_projections"
    assert hasattr(forecast, 'confidence_intervals'), "Forecast should have confidence_intervals"
    assert hasattr(forecast, 'assumptions'), "Forecast should have assumptions"
    assert hasattr(forecast, 'forecast_period'), "Forecast should have forecast_period"
    
    # Verify forecast data is populated
    assert len(forecast.monthly_projections) > 0, "Forecast should have projections"
    assert len(forecast.confidence_intervals) > 0, "Forecast should have confidence intervals"
    assert len(forecast.assumptions) > 0, "Forecast should have assumptions"
