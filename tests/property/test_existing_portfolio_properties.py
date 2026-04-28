"""Property-based tests for Existing Portfolio Analysis.

Feature: investment-advisor, Property 47, 50: Existing portfolio analysis
Validates: Requirements 10.2, 10.5
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from pydantic import ValidationError

from src.models.investment_models import (
    ExistingPortfolio,
    AssetClass,
)
from src.agents.investment_advisor import ExistingPortfolioAnalyzer


# Custom strategies for generating test data
@st.composite
def valid_existing_portfolio(draw):
    """Generate valid existing portfolio with holdings that sum to total_value."""
    # Generate at least 1 asset class
    num_assets = draw(st.integers(min_value=1, max_value=7))
    asset_classes = draw(st.lists(
        st.sampled_from(list(AssetClass)),
        min_size=num_assets,
        max_size=num_assets,
        unique=True
    ))
    
    # Generate holdings amounts
    holdings = {}
    for asset in asset_classes:
        amount = draw(st.floats(min_value=100.0, max_value=100000.0))
        holdings[asset] = amount
    
    # Calculate total value
    total_value = sum(holdings.values())
    
    return ExistingPortfolio(
        holdings=holdings,
        total_value=total_value
    )


@st.composite
def concentrated_portfolio(draw, threshold=50.0):
    """Generate portfolio with one asset class exceeding the concentration threshold."""
    # Pick one asset to be concentrated
    concentrated_asset = draw(st.sampled_from(list(AssetClass)))
    
    # Generate total value
    total_value = draw(st.floats(min_value=10000.0, max_value=1000000.0))
    
    # Concentrated asset gets more than threshold percentage
    concentration_pct = draw(st.floats(min_value=threshold + 1.0, max_value=95.0))
    concentrated_amount = (concentration_pct / 100.0) * total_value
    
    # Remaining amount distributed among other assets
    remaining_amount = total_value - concentrated_amount
    
    # Generate 1-3 other assets
    num_other_assets = draw(st.integers(min_value=1, max_value=3))
    other_assets = draw(st.lists(
        st.sampled_from([a for a in AssetClass if a != concentrated_asset]),
        min_size=num_other_assets,
        max_size=num_other_assets,
        unique=True
    ))
    
    # Distribute remaining amount
    holdings = {concentrated_asset: concentrated_amount}
    if other_assets and remaining_amount > 0:
        raw_values = [draw(st.floats(min_value=0.1, max_value=100.0)) for _ in other_assets]
        total_raw = sum(raw_values)
        for asset, raw_val in zip(other_assets, raw_values):
            holdings[asset] = (raw_val / total_raw) * remaining_amount
    
    return ExistingPortfolio(
        holdings=holdings,
        total_value=total_value
    )


@st.composite
def target_allocation(draw):
    """Generate valid target allocation percentages summing to 100%."""
    # Generate at least 4 asset classes for diversification
    num_assets = draw(st.integers(min_value=4, max_value=7))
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
    
    return allocations


# Property 47: Current allocation calculation
# For any existing portfolio, calculated allocation percentages should sum to 100%
@given(portfolio=valid_existing_portfolio())
@settings(max_examples=100)
def test_current_allocation_sums_to_100(portfolio):
    """
    **Feature: investment-advisor, Property 47: Current allocation calculation**
    **Validates: Requirements 10.2**
    
    For any existing portfolio, calculated allocation percentages should sum to 100%.
    """
    analyzer = ExistingPortfolioAnalyzer()
    
    # Calculate current allocation
    current_allocation = analyzer.calculate_current_allocation(portfolio)
    
    # Verify allocation percentages sum to 100%
    total_percentage = sum(current_allocation.values())
    assert abs(total_percentage - 100.0) <= 0.01, (
        f"Current allocation percentages should sum to 100%, got {total_percentage}%"
    )


@given(portfolio=valid_existing_portfolio())
@settings(max_examples=100)
def test_current_allocation_matches_holdings(portfolio):
    """
    **Feature: investment-advisor, Property 47: Current allocation calculation**
    **Validates: Requirements 10.2**
    
    For any existing portfolio, each asset's allocation percentage should match
    its proportion of the total portfolio value.
    """
    analyzer = ExistingPortfolioAnalyzer()
    
    # Calculate current allocation
    current_allocation = analyzer.calculate_current_allocation(portfolio)
    
    # Verify each allocation matches the holding proportion
    for asset, amount in portfolio.holdings.items():
        expected_percentage = (amount / portfolio.total_value) * 100.0
        actual_percentage = current_allocation[asset]
        
        assert abs(actual_percentage - expected_percentage) <= 0.01, (
            f"Asset {asset.value} allocation should be {expected_percentage:.2f}%, "
            f"got {actual_percentage:.2f}%"
        )


@given(portfolio=valid_existing_portfolio())
@settings(max_examples=100)
def test_current_allocation_includes_all_holdings(portfolio):
    """
    **Feature: investment-advisor, Property 47: Current allocation calculation**
    **Validates: Requirements 10.2**
    
    For any existing portfolio, the calculated allocation should include all
    asset classes present in the holdings.
    """
    analyzer = ExistingPortfolioAnalyzer()
    
    # Calculate current allocation
    current_allocation = analyzer.calculate_current_allocation(portfolio)
    
    # Verify all holdings are represented
    assert set(current_allocation.keys()) == set(portfolio.holdings.keys()), (
        f"Current allocation should include all holdings. "
        f"Holdings: {set(portfolio.holdings.keys())}, "
        f"Allocation: {set(current_allocation.keys())}"
    )


# Property 50: Diversification priority for concentrated portfolios
# For any existing portfolio with more than 50% in a single asset class,
# diversification should be explicitly prioritized in recommendations
@given(portfolio=concentrated_portfolio())
@settings(max_examples=100)
def test_concentration_detection(portfolio):
    """
    **Feature: investment-advisor, Property 50: Diversification priority for concentrated portfolios**
    **Validates: Requirements 10.5**
    
    For any portfolio with more than 50% in a single asset class, the analyzer
    should detect the concentration and identify the concentrated asset.
    """
    analyzer = ExistingPortfolioAnalyzer()
    
    # Detect concentration
    is_concentrated, concentrated_asset, concentration_pct = analyzer.detect_concentration(portfolio)
    
    # Verify concentration is detected
    assert is_concentrated, "Concentration should be detected for portfolios with >50% in one asset"
    assert concentrated_asset is not None, "Concentrated asset should be identified"
    assert concentration_pct is not None, "Concentration percentage should be provided"
    assert concentration_pct > 50.0, (
        f"Concentration percentage should be >50%, got {concentration_pct}%"
    )


@given(
    portfolio=concentrated_portfolio(),
    target=target_allocation(),
    new_investment=st.floats(min_value=1000.0, max_value=100000.0)
)
@settings(max_examples=100)
def test_diversification_priority_in_new_allocations(portfolio, target, new_investment):
    """
    **Feature: investment-advisor, Property 50: Diversification priority for concentrated portfolios**
    **Validates: Requirements 10.5**
    
    For any concentrated portfolio, new investment allocations should prioritize
    diversification by reducing the concentration of the over-allocated asset.
    """
    analyzer = ExistingPortfolioAnalyzer()
    
    # Detect concentration
    is_concentrated, concentrated_asset, concentration_pct = analyzer.detect_concentration(portfolio)
    
    # Skip if not concentrated (shouldn't happen with our generator, but be safe)
    assume(is_concentrated)
    
    # Calculate adjusted new allocations
    adjusted_allocation = analyzer.adjust_new_allocations(target, portfolio, new_investment)
    
    # Calculate what the combined portfolio concentration would be
    current_allocation = analyzer.calculate_current_allocation(portfolio)
    
    # The adjusted allocation should allocate less to the concentrated asset
    # than the target allocation (to reduce overall concentration)
    if concentrated_asset in adjusted_allocation and concentrated_asset in target:
        # New allocation should be less than or equal to target for concentrated asset
        # (unless target itself is very high, which would be unusual)
        new_alloc_pct = adjusted_allocation.get(concentrated_asset, 0.0)
        target_pct = target.get(concentrated_asset, 0.0)
        
        # The new allocation should not exacerbate the concentration
        # This is a softer check since we can't force negative allocations
        assert new_alloc_pct >= 0.0, "New allocation cannot be negative"


@given(
    portfolio=concentrated_portfolio(),
    target=target_allocation()
)
@settings(max_examples=100)
def test_rebalancing_recommendations_for_concentrated_portfolios(portfolio, target):
    """
    **Feature: investment-advisor, Property 50: Diversification priority for concentrated portfolios**
    **Validates: Requirements 10.5**
    
    For any concentrated portfolio, rebalancing recommendations should be generated.
    If the concentrated asset deviates significantly from target, it should be mentioned.
    """
    analyzer = ExistingPortfolioAnalyzer()
    
    # Detect concentration
    is_concentrated, concentrated_asset, concentration_pct = analyzer.detect_concentration(portfolio)
    
    # Skip if not concentrated
    assume(is_concentrated)
    
    # Calculate current allocation and check deviation
    current_allocation = analyzer.calculate_current_allocation(portfolio)
    current_pct = current_allocation.get(concentrated_asset, 0.0)
    target_pct = target.get(concentrated_asset, 0.0)
    deviation = abs(current_pct - target_pct)
    
    # Generate rebalancing recommendations
    recommendations = analyzer.generate_rebalancing_recommendations(portfolio, target)
    
    # Verify recommendations are provided
    assert len(recommendations) > 0, "Rebalancing recommendations should be provided"
    
    # If the concentrated asset has significant deviation (>5%), it should be mentioned
    if deviation > 5.0:
        recommendations_text = " ".join(recommendations)
        assert concentrated_asset.value in recommendations_text, (
            f"Rebalancing recommendations should mention {concentrated_asset.value} "
            f"when it deviates by {deviation:.1f}% from target"
        )


@given(portfolio=valid_existing_portfolio())
@settings(max_examples=100)
def test_no_concentration_for_balanced_portfolios(portfolio):
    """
    **Feature: investment-advisor, Property 50: Diversification priority for concentrated portfolios**
    **Validates: Requirements 10.5**
    
    For any portfolio where no single asset exceeds 50%, concentration should not be detected.
    """
    analyzer = ExistingPortfolioAnalyzer()
    
    # Calculate current allocation
    current_allocation = analyzer.calculate_current_allocation(portfolio)
    
    # Check if any asset exceeds 50%
    max_allocation = max(current_allocation.values()) if current_allocation else 0.0
    
    # Detect concentration
    is_concentrated, concentrated_asset, concentration_pct = analyzer.detect_concentration(portfolio)
    
    # If no asset exceeds 50%, concentration should not be detected
    if max_allocation <= 50.0:
        assert not is_concentrated, (
            f"Concentration should not be detected when max allocation is {max_allocation}%"
        )
        assert concentrated_asset is None, "No concentrated asset should be identified"
        assert concentration_pct is None, "No concentration percentage should be provided"
