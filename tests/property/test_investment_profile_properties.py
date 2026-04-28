"""Property-based tests for Investment Profile validation.

Feature: investment-advisor, Property 6: Investment profile validation consistency
Feature: investment-advisor, Property 7: Risk tolerance validation
Feature: investment-advisor, Property 8: Investment horizon bounds
Validates: Requirements 2.1, 2.2, 2.3
"""

import pytest
from hypothesis import given, strategies as st, settings
from pydantic import ValidationError

from src.models.investment_models import (
    InvestmentProfile,
    RiskProfile,
    InvestmentGoal,
)


# Custom strategies for generating test data
@st.composite
def valid_investment_profile_data(draw):
    """Generate valid investment profile data."""
    return {
        "risk_tolerance": draw(st.sampled_from(list(RiskProfile))),
        "investment_horizon_years": draw(st.integers(min_value=1, max_value=40)),
        "investment_goals": draw(st.lists(
            st.sampled_from(list(InvestmentGoal)),
            min_size=1,
            max_size=5,
            unique=True
        )),
        "monthly_income": draw(st.floats(min_value=0.01, max_value=1000000.0)),
        "current_emergency_fund": draw(st.floats(min_value=0.0, max_value=500000.0)),
        "tax_bracket": draw(st.one_of(
            st.none(),
            st.sampled_from(["low", "medium", "high"])
        )),
    }


@st.composite
def invalid_investment_profile_data(draw):
    """Generate invalid investment profile data."""
    # Choose which field to make invalid
    invalid_field = draw(st.sampled_from([
        "risk_tolerance",
        "investment_horizon_years",
        "monthly_income",
        "current_emergency_fund"
    ]))
    
    data = {
        "risk_tolerance": draw(st.sampled_from(list(RiskProfile))),
        "investment_horizon_years": draw(st.integers(min_value=1, max_value=40)),
        "investment_goals": draw(st.lists(
            st.sampled_from(list(InvestmentGoal)),
            min_size=1,
            max_size=5,
            unique=True
        )),
        "monthly_income": draw(st.floats(min_value=0.01, max_value=1000000.0)),
        "current_emergency_fund": draw(st.floats(min_value=0.0, max_value=500000.0)),
        "tax_bracket": draw(st.one_of(
            st.none(),
            st.sampled_from(["low", "medium", "high"])
        )),
    }
    
    # Make the selected field invalid
    if invalid_field == "risk_tolerance":
        data["risk_tolerance"] = draw(st.text(min_size=1, max_size=20).filter(
            lambda x: x not in ["Conservative", "Moderate", "Aggressive"]
        ))
    elif invalid_field == "investment_horizon_years":
        data["investment_horizon_years"] = draw(st.one_of(
            st.integers(max_value=0),
            st.integers(min_value=41, max_value=100)
        ))
    elif invalid_field == "monthly_income":
        data["monthly_income"] = draw(st.floats(max_value=0.0))
    elif invalid_field == "current_emergency_fund":
        data["current_emergency_fund"] = draw(st.floats(max_value=-0.01))
    
    return data


@given(valid_investment_profile_data())
@settings(max_examples=100)
def test_valid_investment_profile_always_succeeds(profile_data):
    """
    Property 6: Investment profile validation consistency
    For any valid investment profile input, Pydantic validation should succeed 
    with a valid InvestmentProfile object.
    
    Feature: investment-advisor, Property 6: Investment profile validation consistency
    Validates: Requirements 2.1
    """
    # Valid data should always create a valid InvestmentProfile object
    profile = InvestmentProfile(**profile_data)
    
    # Verify the profile was created successfully
    assert profile.risk_tolerance in RiskProfile
    assert 1 <= profile.investment_horizon_years <= 40
    assert len(profile.investment_goals) > 0
    assert all(goal in InvestmentGoal for goal in profile.investment_goals)
    assert profile.monthly_income > 0
    assert profile.current_emergency_fund >= 0


@given(invalid_investment_profile_data())
@settings(max_examples=100)
def test_invalid_investment_profile_always_fails(profile_data):
    """
    Property 6: Investment profile validation consistency
    For any invalid investment profile input, Pydantic validation should fail 
    with specific field errors.
    
    Feature: investment-advisor, Property 6: Investment profile validation consistency
    Validates: Requirements 2.1
    """
    # Invalid data should always raise ValidationError
    with pytest.raises(ValidationError) as exc_info:
        InvestmentProfile(**profile_data)
    
    # Verify error details are provided
    error = exc_info.value
    assert len(error.errors()) > 0
    
    # Check that error contains field information
    for err in error.errors():
        assert "loc" in err  # Field location
        assert "msg" in err  # Error message
        assert "type" in err  # Error type


@given(st.text(min_size=1, max_size=50))
@settings(max_examples=100)
def test_risk_tolerance_validation(risk_value):
    """
    Property 7: Risk tolerance validation
    For any risk tolerance value, it should be accepted if and only if it equals 
    "Conservative", "Moderate", or "Aggressive".
    
    Feature: investment-advisor, Property 7: Risk tolerance validation
    Validates: Requirements 2.2
    """
    valid_values = ["Conservative", "Moderate", "Aggressive"]
    
    profile_data = {
        "risk_tolerance": risk_value,
        "investment_horizon_years": 10,
        "investment_goals": [InvestmentGoal.RETIREMENT],
        "monthly_income": 5000.0,
        "current_emergency_fund": 10000.0,
    }
    
    if risk_value in valid_values:
        # Should succeed for valid values
        profile = InvestmentProfile(**profile_data)
        assert profile.risk_tolerance.value == risk_value
    else:
        # Should fail for invalid values
        with pytest.raises(ValidationError) as exc_info:
            InvestmentProfile(**profile_data)
        
        # Verify error is about risk_tolerance field
        error = exc_info.value
        error_fields = [err["loc"][0] for err in error.errors()]
        assert "risk_tolerance" in error_fields


@given(st.integers(min_value=-10, max_value=50))
@settings(max_examples=100)
def test_investment_horizon_bounds(horizon_years):
    """
    Property 8: Investment horizon bounds
    For any investment horizon value, it should be accepted if and only if it is 
    between 1 and 40 years inclusive.
    
    Feature: investment-advisor, Property 8: Investment horizon bounds
    Validates: Requirements 2.3
    """
    profile_data = {
        "risk_tolerance": RiskProfile.MODERATE,
        "investment_horizon_years": horizon_years,
        "investment_goals": [InvestmentGoal.WEALTH_BUILDING],
        "monthly_income": 5000.0,
        "current_emergency_fund": 10000.0,
    }
    
    if 1 <= horizon_years <= 40:
        # Should succeed for valid range
        profile = InvestmentProfile(**profile_data)
        assert profile.investment_horizon_years == horizon_years
    else:
        # Should fail for values outside range
        with pytest.raises(ValidationError) as exc_info:
            InvestmentProfile(**profile_data)
        
        # Verify error is about investment_horizon_years field
        error = exc_info.value
        error_fields = [err["loc"][0] for err in error.errors()]
        assert "investment_horizon_years" in error_fields


@given(valid_investment_profile_data())
@settings(max_examples=100)
def test_investment_profile_serialization_round_trip(profile_data):
    """
    Property: For any valid investment profile, serialization to dict and back 
    should preserve data.
    
    Feature: investment-advisor, Property 6: Investment profile validation consistency
    Validates: Requirements 2.1
    """
    # Create profile
    original = InvestmentProfile(**profile_data)
    
    # Serialize to dict
    serialized = original.dict()
    
    # Deserialize back
    reconstructed = InvestmentProfile(**serialized)
    
    # Should be equivalent
    assert original.risk_tolerance == reconstructed.risk_tolerance
    assert original.investment_horizon_years == reconstructed.investment_horizon_years
    assert original.investment_goals == reconstructed.investment_goals
    assert original.monthly_income == reconstructed.monthly_income
    assert original.current_emergency_fund == reconstructed.current_emergency_fund
    assert original.tax_bracket == reconstructed.tax_bracket
