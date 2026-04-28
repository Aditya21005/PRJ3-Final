"""Property-based tests for Investment Advisor error handling."""

from hypothesis import given, strategies as st, settings
from unittest.mock import Mock, MagicMock, patch, call
import pytest
from typing import Optional

from src.models.investment_models import (
    InvestmentProfile,
    RiskProfile,
    InvestmentGoal,
    PartialInvestmentReport,
    DataUnavailabilityNotice,
)


# Strategy for generating investment profiles
@st.composite
def investment_profile_strategy(draw):
    """Generate random investment profiles."""
    return InvestmentProfile(
        risk_tolerance=draw(st.sampled_from(list(RiskProfile))),
        investment_horizon_years=draw(st.integers(min_value=1, max_value=40)),
        investment_goals=[draw(st.sampled_from(list(InvestmentGoal)))],
        monthly_income=draw(st.floats(min_value=1000, max_value=50000)),
        current_emergency_fund=draw(st.floats(min_value=0, max_value=100000)),
        tax_bracket=draw(st.sampled_from(["low", "medium", "high", None])),
    )


class TestMCPToolRetryBehavior:
    """
    Test Property 69: MCP tool retry behavior
    
    Feature: investment-advisor, Property 69: MCP tool retry behavior
    Validates: Requirements 14.4
    
    For any MCP tool failure, exactly one retry should occur before falling back to default behavior.
    """
    
    @settings(max_examples=100)
    @given(
        profile=investment_profile_strategy(),
        asset_class=st.sampled_from(["stocks", "bonds", "gold", "real_estate"]),
    )
    def test_mcp_tool_retries_exactly_once_on_failure(self, profile, asset_class):
        """
        Property: For any MCP tool failure, exactly one retry should occur.
        
        This test verifies that when an MCP tool fails, the system attempts
        exactly one retry before falling back to default behavior.
        """
        from src.agents.investment_advisor import ErrorHandler
        
        # Create a mock MCP tool that always fails
        mock_tool = Mock(side_effect=Exception("MCP tool failure"))
        
        # Create error handler
        error_handler = ErrorHandler()
        
        # Call retry_mcp_tool
        result = error_handler.retry_mcp_tool(
            tool_func=mock_tool,
            tool_name="market_data_provider",
            fallback_value={"price": 100.0},
            asset_class=asset_class
        )
        
        # Verify exactly 2 calls were made (initial + 1 retry)
        assert mock_tool.call_count == 2, (
            f"Expected exactly 2 calls (initial + 1 retry), got {mock_tool.call_count}"
        )
        
        # Verify fallback value was returned
        assert result == {"price": 100.0}, "Should return fallback value after retry fails"
    
    @settings(max_examples=100)
    @given(
        profile=investment_profile_strategy(),
        asset_class=st.sampled_from(["stocks", "bonds", "gold", "real_estate"]),
    )
    def test_mcp_tool_succeeds_on_retry(self, profile, asset_class):
        """
        Property: If MCP tool succeeds on retry, no fallback should be used.
        
        This test verifies that if the retry succeeds, the actual result
        is returned instead of the fallback.
        """
        from src.agents.investment_advisor import ErrorHandler
        
        # Create a mock MCP tool that fails first, then succeeds
        mock_tool = Mock(side_effect=[
            Exception("First attempt fails"),
            {"price": 150.0, "trend": "upward"}  # Second attempt succeeds
        ])
        
        # Create error handler
        error_handler = ErrorHandler()
        
        # Call retry_mcp_tool
        result = error_handler.retry_mcp_tool(
            tool_func=mock_tool,
            tool_name="market_data_provider",
            fallback_value={"price": 100.0},
            asset_class=asset_class
        )
        
        # Verify exactly 2 calls were made
        assert mock_tool.call_count == 2
        
        # Verify actual result was returned (not fallback)
        assert result == {"price": 150.0, "trend": "upward"}, (
            "Should return actual result when retry succeeds"
        )
    
    @settings(max_examples=100)
    @given(
        profile=investment_profile_strategy(),
        asset_class=st.sampled_from(["stocks", "bonds", "gold", "real_estate"]),
    )
    def test_mcp_tool_no_retry_on_success(self, profile, asset_class):
        """
        Property: If MCP tool succeeds on first attempt, no retry occurs.
        
        This test verifies that successful calls don't trigger retries.
        """
        from src.agents.investment_advisor import ErrorHandler
        
        # Create a mock MCP tool that succeeds immediately
        mock_tool = Mock(return_value={"price": 150.0, "trend": "upward"})
        
        # Create error handler
        error_handler = ErrorHandler()
        
        # Call retry_mcp_tool
        result = error_handler.retry_mcp_tool(
            tool_func=mock_tool,
            tool_name="market_data_provider",
            fallback_value={"price": 100.0},
            asset_class=asset_class
        )
        
        # Verify exactly 1 call was made (no retry needed)
        assert mock_tool.call_count == 1, (
            f"Expected exactly 1 call (no retry), got {mock_tool.call_count}"
        )
        
        # Verify actual result was returned
        assert result == {"price": 150.0, "trend": "upward"}


class TestPartialReportGeneration:
    """
    Test Property 70: Partial report on critical error
    
    Feature: investment-advisor, Property 70: Partial report on critical error
    Validates: Requirements 14.5
    
    For any critical error preventing full recommendation generation, a partial report
    should be returned with available analysis and error details.
    """
    
    @settings(max_examples=100)
    @given(
        profile=investment_profile_strategy(),
        error_message=st.text(min_size=10, max_size=200),
    )
    def test_partial_report_contains_error_details(self, profile, error_message):
        """
        Property: Partial reports must contain error details.
        
        This test verifies that when a critical error occurs, the partial
        report includes the error information.
        """
        from src.agents.investment_advisor import ErrorHandler
        
        # Create error handler
        error_handler = ErrorHandler()
        
        # Generate partial report
        partial_report = error_handler.generate_partial_report(
            error=Exception(error_message),
            profile=profile,
            completed_sections=["savings_capacity", "profile_validation"]
        )
        
        # Verify it's a PartialInvestmentReport
        assert isinstance(partial_report, PartialInvestmentReport)
        
        # Verify error is included
        assert len(partial_report.errors) > 0, "Partial report must contain error details"
        assert any(error_message in error for error in partial_report.errors), (
            "Error message should be included in partial report"
        )
    
    @settings(max_examples=100)
    @given(
        profile=investment_profile_strategy(),
        completed_sections=st.lists(
            st.sampled_from([
                "savings_capacity",
                "profile_validation",
                "portfolio_allocation",
                "market_data",
                "suggestions"
            ]),
            min_size=1,
            max_size=4,
            unique=True
        ),
    )
    def test_partial_report_lists_available_sections(self, profile, completed_sections):
        """
        Property: Partial reports must list which sections were completed.
        
        This test verifies that partial reports clearly indicate what
        analysis was successfully completed.
        """
        from src.agents.investment_advisor import ErrorHandler
        
        # Create error handler
        error_handler = ErrorHandler()
        
        # Generate partial report
        partial_report = error_handler.generate_partial_report(
            error=Exception("Critical error occurred"),
            profile=profile,
            completed_sections=completed_sections
        )
        
        # Verify available sections are listed
        assert len(partial_report.available_sections) > 0, (
            "Partial report must list available sections"
        )
        
        # Verify completed sections are included
        for section in completed_sections:
            assert section in partial_report.available_sections, (
                f"Completed section '{section}' should be in available_sections"
            )
    
    @settings(max_examples=100)
    @given(
        profile=investment_profile_strategy(),
        completed_sections=st.lists(
            st.sampled_from([
                "savings_capacity",
                "profile_validation",
                "portfolio_allocation",
            ]),
            min_size=0,
            max_size=2,
            unique=True
        ),
    )
    def test_partial_report_lists_missing_sections(self, profile, completed_sections):
        """
        Property: Partial reports must list which sections are missing.
        
        This test verifies that partial reports indicate what analysis
        could not be completed due to the error.
        """
        from src.agents.investment_advisor import ErrorHandler
        
        # All possible sections
        all_sections = [
            "savings_capacity",
            "profile_validation",
            "portfolio_allocation",
            "market_data",
            "suggestions",
            "projections",
            "risk_assessment",
            "action_plan"
        ]
        
        # Create error handler
        error_handler = ErrorHandler()
        
        # Generate partial report
        partial_report = error_handler.generate_partial_report(
            error=Exception("Critical error occurred"),
            profile=profile,
            completed_sections=completed_sections
        )
        
        # Verify missing sections are listed
        assert len(partial_report.missing_sections) > 0, (
            "Partial report must list missing sections"
        )
        
        # Verify missing sections are actually missing
        for section in partial_report.missing_sections:
            assert section not in completed_sections, (
                f"Section '{section}' should not be in both missing and completed"
            )
    
    @settings(max_examples=100)
    @given(
        profile=investment_profile_strategy(),
    )
    def test_partial_report_includes_recommendations_text(self, profile):
        """
        Property: Partial reports must include textual recommendations.
        
        This test verifies that even when full analysis fails, the partial
        report provides some guidance to the user.
        """
        from src.agents.investment_advisor import ErrorHandler
        
        # Create error handler
        error_handler = ErrorHandler()
        
        # Generate partial report
        partial_report = error_handler.generate_partial_report(
            error=Exception("Critical error occurred"),
            profile=profile,
            completed_sections=["savings_capacity"]
        )
        
        # Verify recommendations text is present and non-empty
        assert partial_report.recommendations, (
            "Partial report must include recommendations text"
        )
        assert len(partial_report.recommendations) > 0, (
            "Recommendations text should not be empty"
        )
