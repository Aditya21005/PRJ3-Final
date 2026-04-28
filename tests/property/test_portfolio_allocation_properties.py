"""Property-based tests for Portfolio Allocation validation.

Feature: investment-advisor, Property 11-15: Portfolio allocation constraints
Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from pydantic import ValidationError

from src.models.investment_models import (
    PortfolioAllocation,
    AssetClass,
    RiskProfile,
    ExistingPortfolio,
)
from src.agents.investment_advisor import PortfolioAllocationEngine


# Custom strategies for generating test data
@st.composite
def valid_portfolio_allocation_data(draw):
    """Generate valid portfolio allocation data with allocations summing to 100%."""
    # Generate at least 4 asset classes
    num_assets = draw(st.integers(min_value=4, max_value=7))
    asset_classes = draw(st.lists(
        st.sampled_from(list(AssetClass)),
        min_size=num_assets,
        max_size=num_assets,
        unique=True
    ))
    
    # Generate allocations that sum to 100%
    # Use Dirichlet-like distribution: generate random values and normalize
    raw_values = [draw(st.floats(min_value=0.1, max_value=100.0)) for _ in asset_classes]
    total = sum(raw_values)
    allocations = {asset: (val / total) * 100.0 for asset, val in zip(asset_classes, raw_values)}
    
    # Generate total investment amount
    total_investment = draw(st.floats(min_value=100.0, max_value=1000000.0))
    
    # Calculate dollar amounts
    dollar_amounts = {asset: (pct / 100.0) * total_investment for asset, pct in allocations.items()}
    
    # Generate diversification score
    diversification_score = draw(st.floats(min_value=0.0, max_value=1.0))
    
    return {
        "allocations": allocations,
        "dollar_amounts": dollar_amounts,
        "total_investment": total_investment,
        "diversification_score": diversification_score,
    }


@st.composite
def invalid_allocation_sum_data(draw):
    """Generate portfolio allocation data where allocations don't sum to 100%."""
    # Generate at least 4 asset classes
    num_assets = draw(st.integers(min_value=4, max_value=7))
    asset_classes = draw(st.lists(
        st.sampled_from(list(AssetClass)),
        min_size=num_assets,
        max_size=num_assets,
        unique=True
    ))
    
    # Generate allocations that DON'T sum to 100%
    # Ensure the sum is not within 0.01 of 100
    raw_values = [draw(st.floats(min_value=0.1, max_value=100.0)) for _ in asset_classes]
    total = sum(raw_values)
    
    # Scale to a value that's not 100
    target_sum = draw(st.one_of(
        st.floats(min_value=50.0, max_value=99.8),
        st.floats(min_value=100.2, max_value=150.0)
    ))
    
    allocations = {asset: (val / total) * target_sum for asset, val in zip(asset_classes, raw_values)}
    
    # Generate total investment amount
    total_investment = draw(st.floats(min_value=100.0, max_value=1000000.0))
    
    # Calculate dollar amounts
    dollar_amounts = {asset: (pct / 100.0) * total_investment for asset, pct in allocations.items()}
    
    # Generate diversification score
    diversification_score = draw(st.floats(min_value=0.0, max_value=1.0))
    
    return {
        "allocations": allocations,
        "dollar_amounts": dollar_amounts,
        "total_investment": total_investment,
        "diversification_score": diversification_score,
    }


@st.composite
def insufficient_diversification_data(draw):
    """Generate portfolio allocation data with fewer than 4 asset classes."""
    # Generate 1-3 asset classes (insufficient)
    num_assets = draw(st.integers(min_value=1, max_value=3))
    asset_classes = draw(st.lists(
        st.sampled_from(list(AssetClass)),
        min_size=num_assets,
        max_size=num_assets,
        unique=True
    ))
    
    # Generate allocations that sum to 100%
    raw_values = [draw(st.floats(min_value=0.1, max_value=100.0)) for _ in asset_classes]
    total = sum(raw_values)
    allocations = {asset: (val / total) * 100.0 for asset, val in zip(asset_classes, raw_values)}
    
    # Generate total investment amount
    total_investment = draw(st.floats(min_value=100.0, max_value=1000000.0))
    
    # Calculate dollar amounts
    dollar_amounts = {asset: (pct / 100.0) * total_investment for asset, pct in allocations.items()}
    
    # Generate diversification score
    diversification_score = draw(st.floats(min_value=0.0, max_value=1.0))
    
    return {
        "allocations": allocations,
        "dollar_amounts": dollar_amounts,
        "total_investment": total_investment,
        "diversification_score": diversification_score,
    }


@given(valid_portfolio_allocation_data())
@settings(max_examples=100)
def test_allocation_sum_invariant_valid(allocation_data):
    """
    Property 15: Allocation sum invariant
    For any portfolio allocation, the sum of all allocation percentages should equal 100%.
    
    Feature: investment-advisor, Property 15: Allocation sum invariant
    Validates: Requirements 3.5
    """
    # Valid data should always create a valid PortfolioAllocation object
    allocation = PortfolioAllocation(**allocation_data)
    
    # Verify the allocation was created successfully
    assert len(allocation.allocations) >= 4
    
    # Verify sum equals 100% (within floating point tolerance)
    total_allocation = sum(allocation.allocations.values())
    assert abs(total_allocation - 100.0) <= 0.01
    
    # Verify all allocations are positive
    assert all(pct > 0 for pct in allocation.allocations.values())


@given(invalid_allocation_sum_data())
@settings(max_examples=100)
def test_allocation_sum_invariant_invalid(allocation_data):
    """
    Property 15: Allocation sum invariant
    For any portfolio allocation where percentages don't sum to 100%, 
    validation should fail.
    
    Feature: investment-advisor, Property 15: Allocation sum invariant
    Validates: Requirements 3.5
    """
    # Verify the sum is indeed not 100%
    total = sum(allocation_data["allocations"].values())
    assume(abs(total - 100.0) > 0.01)
    
    # Invalid data should always raise ValidationError
    with pytest.raises(ValidationError) as exc_info:
        PortfolioAllocation(**allocation_data)
    
    # Verify error details are provided
    error = exc_info.value
    assert len(error.errors()) > 0
    
    # Check that error is about allocations field
    error_fields = [err["loc"][0] for err in error.errors()]
    assert "allocations" in error_fields


@given(insufficient_diversification_data())
@settings(max_examples=100)
def test_minimum_diversification_requirement(allocation_data):
    """
    Property 14: Minimum diversification
    For any generated portfolio allocation, it should include at least 4 different 
    asset classes.
    
    Feature: investment-advisor, Property 14: Minimum diversification
    Validates: Requirements 3.4
    """
    # Verify we have fewer than 4 asset classes
    assert len(allocation_data["allocations"]) < 4
    
    # Should fail validation
    with pytest.raises(ValidationError) as exc_info:
        PortfolioAllocation(**allocation_data)
    
    # Verify error details are provided
    error = exc_info.value
    assert len(error.errors()) > 0
    
    # Check that error is about allocations field
    error_fields = [err["loc"][0] for err in error.errors()]
    assert "allocations" in error_fields


@given(valid_portfolio_allocation_data())
@settings(max_examples=100)
def test_portfolio_allocation_serialization_round_trip(allocation_data):
    """
    Property: For any valid portfolio allocation, serialization to dict and back 
    should preserve data.
    
    Feature: investment-advisor, Property 15: Allocation sum invariant
    Validates: Requirements 3.5
    """
    # Create allocation
    original = PortfolioAllocation(**allocation_data)
    
    # Serialize to dict
    serialized = original.dict()
    
    # Deserialize back
    reconstructed = PortfolioAllocation(**serialized)
    
    # Should be equivalent
    assert original.allocations == reconstructed.allocations
    assert original.dollar_amounts == reconstructed.dollar_amounts
    assert original.total_investment == reconstructed.total_investment
    assert original.diversification_score == reconstructed.diversification_score
    
    # Verify sum still equals 100%
    total_allocation = sum(reconstructed.allocations.values())
    assert abs(total_allocation - 100.0) <= 0.01


@given(valid_portfolio_allocation_data())
@settings(max_examples=100)
def test_dollar_amounts_consistency(allocation_data):
    """
    Property: For any valid portfolio allocation, dollar amounts should be consistent 
    with percentages and total investment.
    
    Feature: investment-advisor, Property 15: Allocation sum invariant
    Validates: Requirements 3.5
    """
    # Create allocation
    allocation = PortfolioAllocation(**allocation_data)
    
    # Verify dollar amounts are consistent with percentages
    for asset_class, percentage in allocation.allocations.items():
        expected_amount = (percentage / 100.0) * allocation.total_investment
        actual_amount = allocation.dollar_amounts[asset_class]
        
        # Allow small floating point differences
        assert abs(actual_amount - expected_amount) <= 0.02
    
    # Verify dollar amounts sum to total investment
    total_dollars = sum(allocation.dollar_amounts.values())
    assert abs(total_dollars - allocation.total_investment) <= 0.02



# ============================================================================
# Property Tests for Portfolio Allocation Engine
# ============================================================================


@given(
    st.integers(min_value=1, max_value=40),  # investment_horizon
    st.floats(min_value=100.0, max_value=1000000.0),  # total_investment
)
@settings(max_examples=100)
def test_conservative_allocation_constraint(investment_horizon, total_investment):
    """
    Property 11: Conservative allocation constraint
    For any portfolio generated for Conservative risk profile, bond and fixed income 
    allocation should be at least 60%.
    
    Feature: investment-advisor, Property 11: Conservative allocation constraint
    Validates: Requirements 3.1
    """
    engine = PortfolioAllocationEngine()
    
    # Generate portfolio for Conservative risk profile
    allocation = engine.generate_portfolio_allocation(
        risk_profile=RiskProfile.CONSERVATIVE,
        investment_horizon=investment_horizon,
        total_investment=total_investment,
        existing_portfolio=None
    )
    
    # Calculate bond and fixed income allocation
    # Bonds and Cash are considered fixed income
    bond_allocation = allocation.allocations.get(AssetClass.BONDS, 0.0)
    cash_allocation = allocation.allocations.get(AssetClass.CASH, 0.0)
    fixed_income_total = bond_allocation + cash_allocation
    
    # Conservative portfolios should have at least 60% in bonds/fixed income
    assert fixed_income_total >= 60.0, (
        f"Conservative portfolio has only {fixed_income_total:.2f}% in fixed income "
        f"(bonds: {bond_allocation:.2f}%, cash: {cash_allocation:.2f}%), "
        f"expected at least 60%"
    )
    
    # Verify allocation is valid
    assert len(allocation.allocations) >= 4
    total = sum(allocation.allocations.values())
    assert abs(total - 100.0) <= 0.01


@given(
    st.integers(min_value=1, max_value=40),  # investment_horizon
    st.floats(min_value=100.0, max_value=1000000.0),  # total_investment
)
@settings(max_examples=100)
def test_moderate_allocation_constraints(investment_horizon, total_investment):
    """
    Property 12: Moderate allocation constraints
    For any portfolio generated for Moderate risk profile, equity allocation should 
    be between 40-60% and bond allocation should be between 40-60%.
    
    Feature: investment-advisor, Property 12: Moderate allocation constraints
    Validates: Requirements 3.2
    """
    engine = PortfolioAllocationEngine()
    
    # Generate portfolio for Moderate risk profile
    allocation = engine.generate_portfolio_allocation(
        risk_profile=RiskProfile.MODERATE,
        investment_horizon=investment_horizon,
        total_investment=total_investment,
        existing_portfolio=None
    )
    
    # Get equity allocation (stocks + real estate)
    stock_allocation = allocation.allocations.get(AssetClass.STOCKS, 0.0)
    real_estate_allocation = allocation.allocations.get(AssetClass.REAL_ESTATE, 0.0)
    equity_total = stock_allocation + real_estate_allocation
    
    # Get bond allocation
    bond_allocation = allocation.allocations.get(AssetClass.BONDS, 0.0)
    
    # Moderate portfolios should have 40-60% in equities
    assert 40.0 <= equity_total <= 60.0, (
        f"Moderate portfolio has {equity_total:.2f}% in equities "
        f"(stocks: {stock_allocation:.2f}%, real estate: {real_estate_allocation:.2f}%), "
        f"expected 40-60%"
    )
    
    # Moderate portfolios should have 40-60% in bonds
    assert 40.0 <= bond_allocation <= 60.0, (
        f"Moderate portfolio has {bond_allocation:.2f}% in bonds, expected 40-60%"
    )
    
    # Verify allocation is valid
    assert len(allocation.allocations) >= 4
    total = sum(allocation.allocations.values())
    assert abs(total - 100.0) <= 0.01


@given(
    st.integers(min_value=1, max_value=40),  # investment_horizon
    st.floats(min_value=100.0, max_value=1000000.0),  # total_investment
)
@settings(max_examples=100)
def test_aggressive_allocation_constraint(investment_horizon, total_investment):
    """
    Property 13: Aggressive allocation constraint
    For any portfolio generated for Aggressive risk profile, equity and growth asset 
    allocation should be at least 70%.
    
    Feature: investment-advisor, Property 13: Aggressive allocation constraint
    Validates: Requirements 3.3
    """
    engine = PortfolioAllocationEngine()
    
    # Generate portfolio for Aggressive risk profile
    allocation = engine.generate_portfolio_allocation(
        risk_profile=RiskProfile.AGGRESSIVE,
        investment_horizon=investment_horizon,
        total_investment=total_investment,
        existing_portfolio=None
    )
    
    # Calculate equity and growth asset allocation
    # Stocks and Real Estate are considered growth/equity assets
    stock_allocation = allocation.allocations.get(AssetClass.STOCKS, 0.0)
    real_estate_allocation = allocation.allocations.get(AssetClass.REAL_ESTATE, 0.0)
    equity_total = stock_allocation + real_estate_allocation
    
    # Aggressive portfolios should have at least 70% in equities/growth assets
    assert equity_total >= 70.0, (
        f"Aggressive portfolio has only {equity_total:.2f}% in equities "
        f"(stocks: {stock_allocation:.2f}%, real estate: {real_estate_allocation:.2f}%), "
        f"expected at least 70%"
    )
    
    # Verify allocation is valid
    assert len(allocation.allocations) >= 4
    total = sum(allocation.allocations.values())
    assert abs(total - 100.0) <= 0.01


@given(
    st.sampled_from([RiskProfile.CONSERVATIVE, RiskProfile.MODERATE, RiskProfile.AGGRESSIVE]),
    st.integers(min_value=1, max_value=40),
    st.floats(min_value=100.0, max_value=1000000.0),
)
@settings(max_examples=100)
def test_minimum_diversification_in_generated_portfolios(risk_profile, investment_horizon, total_investment):
    """
    Property 14: Minimum diversification
    For any generated portfolio allocation, it should include at least 4 different 
    asset classes.
    
    Feature: investment-advisor, Property 14: Minimum diversification
    Validates: Requirements 3.4
    """
    engine = PortfolioAllocationEngine()
    
    # Generate portfolio
    allocation = engine.generate_portfolio_allocation(
        risk_profile=risk_profile,
        investment_horizon=investment_horizon,
        total_investment=total_investment,
        existing_portfolio=None
    )
    
    # Should have at least 4 asset classes
    assert len(allocation.allocations) >= 4, (
        f"Portfolio for {risk_profile.value} has only {len(allocation.allocations)} "
        f"asset classes, expected at least 4"
    )
    
    # Verify all allocations are positive
    assert all(pct > 0 for pct in allocation.allocations.values()), (
        "All asset class allocations should be positive"
    )
    
    # Verify sum equals 100%
    total = sum(allocation.allocations.values())
    assert abs(total - 100.0) <= 0.01


@given(
    st.sampled_from([RiskProfile.CONSERVATIVE, RiskProfile.MODERATE, RiskProfile.AGGRESSIVE]),
    st.integers(min_value=1, max_value=40),
    st.floats(min_value=100.0, max_value=1000000.0),
)
@settings(max_examples=100)
def test_allocation_sum_invariant_in_generated_portfolios(risk_profile, investment_horizon, total_investment):
    """
    Property 15: Allocation sum invariant
    For any portfolio allocation generated by the engine, the sum of all allocation 
    percentages should equal 100%.
    
    Feature: investment-advisor, Property 15: Allocation sum invariant
    Validates: Requirements 3.5
    """
    engine = PortfolioAllocationEngine()
    
    # Generate portfolio
    allocation = engine.generate_portfolio_allocation(
        risk_profile=risk_profile,
        investment_horizon=investment_horizon,
        total_investment=total_investment,
        existing_portfolio=None
    )
    
    # Sum should equal 100%
    total = sum(allocation.allocations.values())
    assert abs(total - 100.0) <= 0.01, (
        f"Portfolio allocation sums to {total:.4f}%, expected 100%"
    )
    
    # Dollar amounts should sum to total investment
    total_dollars = sum(allocation.dollar_amounts.values())
    assert abs(total_dollars - total_investment) <= 0.02, (
        f"Dollar amounts sum to ${total_dollars:.2f}, expected ${total_investment:.2f}"
    )
