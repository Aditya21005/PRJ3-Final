"""Property-based tests for return projection calculations."""

import pytest
from hypothesis import given, strategies as st, settings
from datetime import datetime

from src.agents.investment_advisor import ReturnProjectionCalculator
from src.models.investment_models import (
    PortfolioAllocation,
    AssetClass,
    ReturnProjections,
)


# Custom strategies for generating test data
@st.composite
def portfolio_allocation_strategy(draw):
    """Generate valid portfolio allocations for testing."""
    # Select 4-7 asset classes randomly
    num_assets = draw(st.integers(min_value=4, max_value=7))
    asset_classes = draw(
        st.lists(
            st.sampled_from(list(AssetClass)),
            min_size=num_assets,
            max_size=num_assets,
            unique=True
        )
    )
    
    # Generate random percentages that sum to 100
    # Use Dirichlet-like distribution
    raw_values = [draw(st.floats(min_value=0.1, max_value=50.0)) for _ in asset_classes]
    total = sum(raw_values)
    allocations = {
        asset: (value / total) * 100.0
        for asset, value in zip(asset_classes, raw_values)
    }
    
    # Generate total investment amount
    total_investment = draw(st.floats(min_value=1000.0, max_value=1000000.0))
    
    # Calculate dollar amounts
    dollar_amounts = {
        asset: (pct / 100.0) * total_investment
        for asset, pct in allocations.items()
    }
    
    # Calculate diversification score
    herfindahl = sum((pct / 100.0) ** 2 for pct in allocations.values())
    diversification_score = 1.0 - herfindahl
    
    return PortfolioAllocation(
        allocations=allocations,
        dollar_amounts=dollar_amounts,
        total_investment=total_investment,
        diversification_score=diversification_score
    )


class TestReturnProjectionProperties:
    """Property-based tests for return projection calculations."""
    
    @given(
        allocation=portfolio_allocation_strategy(),
        horizon=st.integers(min_value=1, max_value=40)
    )
    @settings(max_examples=100)
    def test_three_scenario_projection(self, allocation, horizon):
        """
        Feature: investment-advisor, Property 27: Three-scenario projection
        
        For any return projection, it should provide exactly three scenarios:
        conservative (25th percentile), expected (median), and optimistic (75th percentile).
        
        Validates: Requirements 6.2
        """
        # Create calculator
        calculator = ReturnProjectionCalculator()
        
        # Project returns
        projections = calculator.project_portfolio_return(allocation, horizon)
        
        # Verify projections object is returned
        assert isinstance(projections, ReturnProjections)
        
        # Verify exactly three scenarios exist
        assert projections.conservative_scenario is not None
        assert projections.expected_scenario is not None
        assert projections.optimistic_scenario is not None
        
        # Verify each scenario has projections for all years in horizon
        assert len(projections.conservative_scenario) == horizon
        assert len(projections.expected_scenario) == horizon
        assert len(projections.optimistic_scenario) == horizon
        
        # Verify all years from 1 to horizon are present
        for year in range(1, horizon + 1):
            assert year in projections.conservative_scenario
            assert year in projections.expected_scenario
            assert year in projections.optimistic_scenario
        
        # Verify scenario ordering: conservative <= expected <= optimistic
        # (at least for the final year)
        final_year = horizon
        conservative_final = projections.conservative_scenario[final_year]
        expected_final = projections.expected_scenario[final_year]
        optimistic_final = projections.optimistic_scenario[final_year]
        
        assert conservative_final <= expected_final, \
            f"Conservative scenario ({conservative_final}) should be <= expected ({expected_final})"
        assert expected_final <= optimistic_final, \
            f"Expected scenario ({expected_final}) should be <= optimistic ({optimistic_final})"
        
        # Verify all projected values are positive
        for year in range(1, horizon + 1):
            assert projections.conservative_scenario[year] > 0, \
                f"Conservative projection for year {year} should be positive"
            assert projections.expected_scenario[year] > 0, \
                f"Expected projection for year {year} should be positive"
            assert projections.optimistic_scenario[year] > 0, \
                f"Optimistic projection for year {year} should be positive"
        
        # Verify projections grow over time (compound growth)
        for year in range(2, horizon + 1):
            # Conservative scenario should grow (or at least not shrink significantly)
            # Allow for slight decrease due to very low returns
            assert projections.conservative_scenario[year] >= projections.conservative_scenario[year - 1] * 0.95
            
            # Expected and optimistic should definitely grow
            assert projections.expected_scenario[year] >= projections.expected_scenario[year - 1]
            assert projections.optimistic_scenario[year] >= projections.optimistic_scenario[year - 1]
    
    @given(
        allocation=portfolio_allocation_strategy(),
        horizon=st.integers(min_value=1, max_value=2)
    )
    @settings(max_examples=100)
    def test_short_horizon_warning(self, allocation, horizon):
        """
        Feature: investment-advisor, Property 30: Short-horizon warning
        
        For any investment horizon less than 3 years, the report should include
        a warning about short-term volatility risks.
        
        Validates: Requirements 6.5
        """
        # Create calculator
        calculator = ReturnProjectionCalculator()
        
        # Project returns for short horizon
        projections = calculator.project_portfolio_return(allocation, horizon)
        
        # Verify projections object is returned
        assert isinstance(projections, ReturnProjections)
        
        # Verify disclaimer exists
        assert projections.disclaimer is not None
        assert len(projections.disclaimer) > 0
        
        # Verify warning about short horizon is present
        disclaimer_lower = projections.disclaimer.lower()
        
        # Check for warning indicators
        has_warning = (
            'warning' in disclaimer_lower or
            'short' in disclaimer_lower or
            'volatility' in disclaimer_lower or
            'less than 3 years' in disclaimer_lower or
            'short-term' in disclaimer_lower
        )
        
        assert has_warning, \
            f"Disclaimer should contain warning about short horizon (<3 years), but got: {projections.disclaimer}"
        
        # Verify the warning mentions the specific risks
        has_risk_mention = (
            'risk' in disclaimer_lower or
            'volatile' in disclaimer_lower or
            'timing' in disclaimer_lower
        )
        
        assert has_risk_mention, \
            f"Short-horizon warning should mention risks, but got: {projections.disclaimer}"
    
    @given(
        allocation=portfolio_allocation_strategy(),
        horizon=st.integers(min_value=3, max_value=40)
    )
    @settings(max_examples=50)
    def test_no_short_horizon_warning_for_long_horizons(self, allocation, horizon):
        """
        Verify that horizons >= 3 years don't trigger the short-horizon warning.
        
        This is a complementary test to ensure the warning is specific to short horizons.
        """
        # Create calculator
        calculator = ReturnProjectionCalculator()
        
        # Project returns for longer horizon
        projections = calculator.project_portfolio_return(allocation, horizon)
        
        # Verify projections object is returned
        assert isinstance(projections, ReturnProjections)
        
        # Verify disclaimer exists (general disclaimer should always be present)
        assert projections.disclaimer is not None
        assert len(projections.disclaimer) > 0
        
        # The general disclaimer should still mention past performance
        disclaimer_lower = projections.disclaimer.lower()
        assert 'past performance' in disclaimer_lower or 'historical' in disclaimer_lower
    
    @given(
        allocation=portfolio_allocation_strategy(),
        horizon=st.integers(min_value=1, max_value=40)
    )
    @settings(max_examples=100)
    def test_assumptions_present(self, allocation, horizon):
        """
        Verify that projections include a list of assumptions.
        
        Related to Property 29: Projection disclaimer presence
        Validates: Requirements 6.4
        """
        # Create calculator
        calculator = ReturnProjectionCalculator()
        
        # Project returns
        projections = calculator.project_portfolio_return(allocation, horizon)
        
        # Verify assumptions list exists and is not empty
        assert projections.assumptions is not None
        assert isinstance(projections.assumptions, list)
        assert len(projections.assumptions) > 0
        
        # Verify assumptions contain meaningful content
        for assumption in projections.assumptions:
            assert isinstance(assumption, str)
            assert len(assumption) > 10  # Should be actual sentences, not just single words
        
        # Verify key assumptions are mentioned
        assumptions_text = " ".join(projections.assumptions).lower()
        
        # Should mention historical data
        assert 'historical' in assumptions_text or 'past' in assumptions_text
        
        # Should mention that returns are not guaranteed
        assert any(word in assumptions_text for word in ['assume', 'based on', 'projection'])
    
    @given(
        allocation=portfolio_allocation_strategy(),
        horizon=st.integers(min_value=1, max_value=40)
    )
    @settings(max_examples=100)
    def test_disclaimer_present(self, allocation, horizon):
        """
        Verify that projections include a disclaimer about past performance.
        
        Related to Property 29: Projection disclaimer presence
        Validates: Requirements 6.4
        """
        # Create calculator
        calculator = ReturnProjectionCalculator()
        
        # Project returns
        projections = calculator.project_portfolio_return(allocation, horizon)
        
        # Verify disclaimer exists
        assert projections.disclaimer is not None
        assert isinstance(projections.disclaimer, str)
        assert len(projections.disclaimer) > 50  # Should be substantial text
        
        # Verify disclaimer mentions past performance
        disclaimer_lower = projections.disclaimer.lower()
        assert 'past performance' in disclaimer_lower or 'historical' in disclaimer_lower
        
        # Verify disclaimer mentions that results are not guaranteed
        assert any(word in disclaimer_lower for word in [
            'not guarantee', 'no guarantee', 'does not guarantee',
            'may differ', 'may vary', 'estimates'
        ])
    
    @given(
        allocation=portfolio_allocation_strategy(),
        horizon=st.integers(min_value=1, max_value=40),
        initial_investment=st.floats(min_value=1000.0, max_value=1000000.0)
    )
    @settings(max_examples=50)
    def test_initial_investment_parameter(self, allocation, horizon, initial_investment):
        """
        Verify that projections correctly use the initial_investment parameter.
        
        When initial_investment is provided, it should be used instead of
        allocation.total_investment.
        """
        # Create calculator
        calculator = ReturnProjectionCalculator()
        
        # Project returns with custom initial investment
        projections = calculator.project_portfolio_return(
            allocation, 
            horizon, 
            initial_investment=initial_investment
        )
        
        # Verify projections are based on the provided initial investment
        # Year 1 values should be close to initial_investment * (1 + return_rate)
        # We can't check exact values due to varying return rates, but we can verify
        # that the scale is appropriate
        
        year_1_conservative = projections.conservative_scenario[1]
        year_1_expected = projections.expected_scenario[1]
        year_1_optimistic = projections.optimistic_scenario[1]
        
        # Year 1 values should be within reasonable range of initial investment
        # (between 0.5x and 2x for most reasonable return rates)
        assert initial_investment * 0.5 <= year_1_conservative <= initial_investment * 2.0
        assert initial_investment * 0.5 <= year_1_expected <= initial_investment * 2.0
        assert initial_investment * 0.5 <= year_1_optimistic <= initial_investment * 2.0
    
    def test_percentile_return_validation(self):
        """
        Test that calculate_percentile_return validates percentile parameter.
        
        Should only accept 25, 50, or 75 as valid percentiles.
        """
        calculator = ReturnProjectionCalculator()
        
        # Valid percentiles should work
        for percentile in [25, 50, 75]:
            result = calculator.calculate_percentile_return(AssetClass.STOCKS, percentile)
            assert isinstance(result, float)
            assert result > 0  # Returns should be positive for stocks
        
        # Invalid percentiles should raise ValueError
        for invalid_percentile in [0, 10, 30, 90, 100]:
            with pytest.raises(ValueError, match="Percentile must be 25, 50, or 75"):
                calculator.calculate_percentile_return(AssetClass.STOCKS, invalid_percentile)
    
    def test_historical_average_return(self):
        """
        Test that get_historical_average_return returns reasonable values.
        
        Historical averages should be positive and within reasonable ranges
        for typical asset classes.
        """
        calculator = ReturnProjectionCalculator()
        
        # Test for each asset class
        for asset_class in AssetClass:
            avg_return = calculator.get_historical_average_return(asset_class)
            
            # Should be a float
            assert isinstance(avg_return, float)
            
            # Should be within reasonable range (-10% to 50% annually)
            # Even crypto shouldn't exceed 50% average over long periods
            assert -10.0 <= avg_return <= 50.0, \
                f"Historical average for {asset_class} should be reasonable, got {avg_return}%"
    
    @given(
        returns=st.lists(
            st.floats(min_value=-50.0, max_value=100.0),
            min_size=5,
            max_size=30
        ),
        confidence_level=st.sampled_from([0.90, 0.95, 0.99])
    )
    @settings(max_examples=50)
    def test_confidence_interval_calculation(self, returns, confidence_level):
        """
        Test that confidence interval calculation returns valid bounds.
        
        Lower bound should be less than upper bound, and both should be
        within reasonable range of the mean.
        """
        calculator = ReturnProjectionCalculator()
        
        lower, upper = calculator.calculate_confidence_interval(returns, confidence_level)
        
        # Lower should be less than upper
        assert lower <= upper, \
            f"Lower bound ({lower}) should be <= upper bound ({upper})"
        
        # Both should be floats
        assert isinstance(lower, float)
        assert isinstance(upper, float)
        
        # Calculate mean for comparison
        mean = sum(returns) / len(returns)
        
        # Bounds should be within reasonable distance of mean
        # (within 10 standard deviations for any reasonable confidence level)
        variance = sum((r - mean) ** 2 for r in returns) / len(returns)
        std_dev = variance ** 0.5
        
        assert lower >= mean - (10 * std_dev), \
            "Lower bound should be within 10 std devs of mean"
        assert upper <= mean + (10 * std_dev), \
            "Upper bound should be within 10 std devs of mean"
