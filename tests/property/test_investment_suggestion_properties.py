"""Property-based tests for Investment Suggestion Generator.

Feature: investment-advisor, Property 16: Stock suggestion completeness
Feature: investment-advisor, Property 20: Rationale presence
Validates: Requirements 4.1, 4.5
"""

import pytest
from hypothesis import given, strategies as st, settings, assume

from src.agents.investment_advisor import InvestmentSuggestionGenerator
from src.models.investment_models import (
    InvestmentProfile,
    PortfolioAllocation,
    RiskProfile,
    InvestmentGoal,
    AssetClass,
)


# Custom strategies for generating test data
@st.composite
def valid_investment_profile(draw):
    """Generate valid investment profile for testing."""
    return InvestmentProfile(
        risk_tolerance=draw(st.sampled_from(list(RiskProfile))),
        investment_horizon_years=draw(st.integers(min_value=1, max_value=40)),
        investment_goals=draw(st.lists(
            st.sampled_from(list(InvestmentGoal)),
            min_size=1,
            max_size=3,
            unique=True
        )),
        monthly_income=draw(st.floats(min_value=1000.0, max_value=100000.0)),
        current_emergency_fund=draw(st.floats(min_value=0.0, max_value=50000.0)),
        tax_bracket=draw(st.one_of(
            st.none(),
            st.sampled_from(["low", "medium", "high"])
        )),
    )


@st.composite
def portfolio_allocation_with_stocks(draw):
    """Generate portfolio allocation that includes stocks."""
    stock_pct = draw(st.floats(min_value=10.0, max_value=80.0))
    bond_pct = draw(st.floats(min_value=10.0, max_value=70.0))
    gold_pct = draw(st.floats(min_value=5.0, max_value=20.0))
    
    # Normalize to 100%
    total = stock_pct + bond_pct + gold_pct
    stock_pct = (stock_pct / total) * 100.0
    bond_pct = (bond_pct / total) * 100.0
    gold_pct = (gold_pct / total) * 100.0
    cash_pct = 100.0 - stock_pct - bond_pct - gold_pct
    
    total_investment = draw(st.floats(min_value=1000.0, max_value=100000.0))
    
    allocations = {
        AssetClass.STOCKS: stock_pct,
        AssetClass.BONDS: bond_pct,
        AssetClass.GOLD: gold_pct,
        AssetClass.CASH: cash_pct,
    }
    
    dollar_amounts = {
        asset: (pct / 100.0) * total_investment
        for asset, pct in allocations.items()
    }
    
    return PortfolioAllocation(
        allocations=allocations,
        dollar_amounts=dollar_amounts,
        total_investment=total_investment,
        diversification_score=0.75
    )


@given(
    st.floats(min_value=10.0, max_value=80.0),
    st.floats(min_value=1000.0, max_value=100000.0),
    st.sampled_from(list(RiskProfile)),
    valid_investment_profile()
)
@settings(max_examples=100)
def test_stock_suggestion_completeness(allocation_pct, amount, risk, profile):
    """
    Property 16: Stock suggestion completeness
    For any stock recommendation, it should include at least one specific vehicle type 
    (index fund, ETF, or mutual fund).
    
    Feature: investment-advisor, Property 16: Stock suggestion completeness
    Validates: Requirements 4.1
    """
    generator = InvestmentSuggestionGenerator()
    
    # Generate stock suggestions
    suggestions = generator.generate_stock_suggestions(
        allocation_pct=allocation_pct,
        amount=amount,
        risk=risk,
        profile=profile
    )
    
    # Should return at least one suggestion
    assert len(suggestions) > 0, "Should generate at least one stock suggestion"
    
    # Each suggestion should have a specific vehicle
    for suggestion in suggestions:
        assert suggestion.asset_class == AssetClass.STOCKS
        assert suggestion.specific_vehicle is not None
        assert len(suggestion.specific_vehicle) > 0
        
        # Should mention at least one vehicle type
        vehicle_lower = suggestion.specific_vehicle.lower()
        has_vehicle_type = (
            "index fund" in vehicle_lower or
            "etf" in vehicle_lower or
            "mutual fund" in vehicle_lower or
            "fund" in vehicle_lower
        )
        assert has_vehicle_type, f"Stock suggestion should specify vehicle type: {suggestion.specific_vehicle}"


@given(
    st.floats(min_value=5.0, max_value=70.0),
    st.floats(min_value=500.0, max_value=50000.0),
    st.one_of(st.none(), st.sampled_from(["low", "medium", "high"])),
    valid_investment_profile()
)
@settings(max_examples=100)
def test_bond_suggestion_completeness(allocation_pct, amount, tax_bracket, profile):
    """
    Property 17: Bond suggestion completeness
    For any bond recommendation, it should specify at least one bond type 
    (government, corporate, or bond fund).
    
    Feature: investment-advisor, Property 17: Bond suggestion completeness
    Validates: Requirements 4.2
    """
    generator = InvestmentSuggestionGenerator()
    
    # Generate bond suggestions
    suggestions = generator.generate_bond_suggestions(
        allocation_pct=allocation_pct,
        amount=amount,
        tax_bracket=tax_bracket,
        profile=profile
    )
    
    # Should return at least one suggestion
    assert len(suggestions) > 0, "Should generate at least one bond suggestion"
    
    # Each suggestion should have a specific vehicle
    for suggestion in suggestions:
        assert suggestion.asset_class == AssetClass.BONDS
        assert suggestion.specific_vehicle is not None
        assert len(suggestion.specific_vehicle) > 0
        
        # Should mention at least one bond type
        vehicle_lower = suggestion.specific_vehicle.lower()
        has_bond_type = (
            "government" in vehicle_lower or
            "corporate" in vehicle_lower or
            "bond" in vehicle_lower or
            "municipal" in vehicle_lower or
            "treasury" in vehicle_lower
        )
        assert has_bond_type, f"Bond suggestion should specify bond type: {suggestion.specific_vehicle}"


@given(
    st.floats(min_value=5.0, max_value=20.0),
    st.floats(min_value=500.0, max_value=50000.0),
    valid_investment_profile()
)
@settings(max_examples=100)
def test_gold_suggestion_completeness(allocation_pct, amount, profile):
    """
    Property 18: Gold suggestion completeness
    For any gold recommendation, it should include at least one option 
    (physical gold, gold ETF, or sovereign gold bond).
    
    Feature: investment-advisor, Property 18: Gold suggestion completeness
    Validates: Requirements 4.3
    """
    generator = InvestmentSuggestionGenerator()
    
    # Generate gold suggestions
    suggestions = generator.generate_gold_suggestions(
        allocation_pct=allocation_pct,
        amount=amount,
        profile=profile
    )
    
    # Should return at least one suggestion
    assert len(suggestions) > 0, "Should generate at least one gold suggestion"
    
    # Each suggestion should have a specific vehicle
    for suggestion in suggestions:
        assert suggestion.asset_class == AssetClass.GOLD
        assert suggestion.specific_vehicle is not None
        assert len(suggestion.specific_vehicle) > 0
        
        # Should mention at least one gold investment type
        vehicle_lower = suggestion.specific_vehicle.lower()
        has_gold_type = (
            "gold" in vehicle_lower and (
                "etf" in vehicle_lower or
                "physical" in vehicle_lower or
                "sovereign" in vehicle_lower or
                "bond" in vehicle_lower or
                "shares" in vehicle_lower
            )
        )
        assert has_gold_type, f"Gold suggestion should specify gold investment type: {suggestion.specific_vehicle}"


@given(
    st.floats(min_value=5.0, max_value=30.0),
    st.floats(min_value=1000.0, max_value=200000.0),
    valid_investment_profile()
)
@settings(max_examples=100)
def test_real_estate_suggestion_completeness(allocation_pct, amount, profile):
    """
    Property 19: Real estate suggestion completeness
    For any real estate recommendation, it should include at least one option 
    (REIT, crowdfunding, or direct property).
    
    Feature: investment-advisor, Property 19: Real estate suggestion completeness
    Validates: Requirements 4.4
    """
    generator = InvestmentSuggestionGenerator()
    
    # Generate real estate suggestions
    suggestions = generator.generate_real_estate_suggestions(
        allocation_pct=allocation_pct,
        amount=amount,
        profile=profile
    )
    
    # Should return at least one suggestion
    assert len(suggestions) > 0, "Should generate at least one real estate suggestion"
    
    # Each suggestion should have a specific vehicle
    for suggestion in suggestions:
        assert suggestion.asset_class == AssetClass.REAL_ESTATE
        assert suggestion.specific_vehicle is not None
        assert len(suggestion.specific_vehicle) > 0
        
        # Should mention at least one real estate investment type
        vehicle_lower = suggestion.specific_vehicle.lower()
        has_re_type = (
            "reit" in vehicle_lower or
            "real estate" in vehicle_lower or
            "crowdfunding" in vehicle_lower or
            "property" in vehicle_lower
        )
        assert has_re_type, f"Real estate suggestion should specify investment type: {suggestion.specific_vehicle}"


@given(portfolio_allocation_with_stocks(), valid_investment_profile())
@settings(max_examples=100)
def test_rationale_presence(allocation, profile):
    """
    Property 20: Rationale presence
    For any investment suggestion, the rationale field should be non-empty and 
    explain why the investment suits the user's profile.
    
    Feature: investment-advisor, Property 20: Rationale presence
    Validates: Requirements 4.5
    """
    generator = InvestmentSuggestionGenerator()
    
    # Generate all suggestions for the allocation
    suggestions = generator.generate_suggestions(allocation, profile)
    
    # Should have suggestions for all asset classes in allocation
    assert len(suggestions) > 0, "Should generate suggestions"
    
    # Each suggestion should have a non-empty rationale
    for suggestion in suggestions:
        assert suggestion.rationale is not None, f"Rationale should not be None for {suggestion.asset_class}"
        assert len(suggestion.rationale) > 0, f"Rationale should not be empty for {suggestion.asset_class}"
        
        # Rationale should be meaningful (more than just a few words)
        assert len(suggestion.rationale) > 20, f"Rationale should be substantial for {suggestion.asset_class}: {suggestion.rationale}"
        
        # Rationale should reference the user's profile in some way
        # Check for common profile-related terms
        rationale_lower = suggestion.rationale.lower()
        has_profile_reference = (
            "risk" in rationale_lower or
            "profile" in rationale_lower or
            "horizon" in rationale_lower or
            "year" in rationale_lower or
            "goal" in rationale_lower or
            "conservative" in rationale_lower or
            "moderate" in rationale_lower or
            "aggressive" in rationale_lower or
            "retirement" in rationale_lower or
            "income" in rationale_lower
        )
        assert has_profile_reference, f"Rationale should reference user profile for {suggestion.asset_class}: {suggestion.rationale}"


@given(portfolio_allocation_with_stocks(), valid_investment_profile())
@settings(max_examples=100)
def test_platform_recommendations_present(allocation, profile):
    """
    Property: For any investment suggestion, platform recommendations should be present.
    
    Feature: investment-advisor
    Validates: Requirements 7.3
    """
    generator = InvestmentSuggestionGenerator()
    
    # Generate all suggestions
    suggestions = generator.generate_suggestions(allocation, profile)
    
    # Each suggestion should have platform recommendations
    for suggestion in suggestions:
        assert suggestion.platform_recommendations is not None
        assert len(suggestion.platform_recommendations) > 0, f"Should have platform recommendations for {suggestion.asset_class}"
        
        # Each platform should be a non-empty string
        for platform in suggestion.platform_recommendations:
            assert isinstance(platform, str)
            assert len(platform) > 0


@given(portfolio_allocation_with_stocks(), valid_investment_profile())
@settings(max_examples=100)
def test_educational_content_present(allocation, profile):
    """
    Property: For any investment suggestion, educational content should be present.
    
    Feature: investment-advisor
    Validates: Requirements 11.1, 11.2
    """
    generator = InvestmentSuggestionGenerator()
    
    # Generate all suggestions
    suggestions = generator.generate_suggestions(allocation, profile)
    
    # Each suggestion should have educational content
    for suggestion in suggestions:
        assert suggestion.educational_content is not None, f"Educational content should not be None for {suggestion.asset_class}"
        assert len(suggestion.educational_content) > 0, f"Educational content should not be empty for {suggestion.asset_class}"
        
        # Educational content should be substantial
        assert len(suggestion.educational_content) > 50, f"Educational content should be substantial for {suggestion.asset_class}"
