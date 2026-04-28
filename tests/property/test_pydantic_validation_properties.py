"""Property-based tests for Pydantic validation consistency.

Feature: smart-budget-advisor, Property 2: Pydantic validation consistency
Validates: Requirements 1.2, 1.3, 9.1, 9.3
"""

import pytest
from hypothesis import given, strategies as st
from datetime import datetime, timedelta
from pydantic import ValidationError

from src.models import (
    Currency,
    TransactionCategory,
    Transaction,
    CategorizedTransaction,
    SpendingStats,
    Anomaly,
    AnalysisReport,
    Recommendation,
    ForecastReport,
    FinalReport,
    ErrorDetail,
)


# Custom strategies for generating test data
@st.composite
def valid_transaction_data(draw):
    """Generate valid transaction data."""
    return {
        "id": draw(st.text(min_size=1, max_size=50)),
        "date": draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
        "description": draw(st.text(min_size=1, max_size=200)),
        "amount": draw(st.floats(min_value=0.01, max_value=100000.0)),
        "currency": draw(st.sampled_from(list(Currency))),
        "merchant": draw(st.one_of(st.none(), st.text(min_size=1, max_size=100))),
    }


@st.composite
def invalid_transaction_data(draw):
    """Generate invalid transaction data (negative or zero amounts)."""
    return {
        "id": draw(st.text(min_size=1, max_size=50)),
        "date": draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
        "description": draw(st.text(min_size=1, max_size=200)),
        "amount": draw(st.floats(max_value=0.0)),  # Invalid: non-positive
        "currency": draw(st.sampled_from(list(Currency))),
        "merchant": draw(st.one_of(st.none(), st.text(min_size=1, max_size=100))),
    }


@st.composite
def valid_categorized_transaction_data(draw):
    """Generate valid categorized transaction data."""
    base_data = draw(valid_transaction_data())
    base_data.update({
        "category": draw(st.sampled_from(list(TransactionCategory))),
        "confidence_score": draw(st.floats(min_value=0.0, max_value=1.0)),
        "normalized_amount_usd": draw(st.floats(min_value=0.01, max_value=100000.0)),
    })
    return base_data


@st.composite
def invalid_categorized_transaction_data(draw):
    """Generate invalid categorized transaction data (confidence out of bounds)."""
    base_data = draw(valid_transaction_data())
    # Choose either invalid confidence score or invalid base amount
    choice = draw(st.integers(min_value=0, max_value=1))
    if choice == 0:
        # Invalid confidence score
        base_data.update({
            "category": draw(st.sampled_from(list(TransactionCategory))),
            "confidence_score": draw(st.one_of(
                st.floats(max_value=-0.01),
                st.floats(min_value=1.01, max_value=10.0)
            )),
            "normalized_amount_usd": draw(st.floats(min_value=0.01, max_value=100000.0)),
        })
    else:
        # Invalid base amount
        base_data["amount"] = draw(st.floats(max_value=0.0))
        base_data.update({
            "category": draw(st.sampled_from(list(TransactionCategory))),
            "confidence_score": draw(st.floats(min_value=0.0, max_value=1.0)),
            "normalized_amount_usd": draw(st.floats(min_value=0.01, max_value=100000.0)),
        })
    return base_data


@given(valid_transaction_data())
def test_valid_transaction_always_succeeds(transaction_data):
    """
    Property: For any valid transaction data, validation should succeed.
    
    Feature: smart-budget-advisor, Property 2: Pydantic validation consistency
    Validates: Requirements 1.2, 9.1
    """
    # Valid data should always create a valid Transaction object
    transaction = Transaction(**transaction_data)
    
    # Verify the transaction was created successfully
    assert transaction.id == transaction_data["id"]
    assert transaction.amount > 0
    assert transaction.currency in Currency
    assert transaction.description == transaction_data["description"]


@given(invalid_transaction_data())
def test_invalid_transaction_always_fails(transaction_data):
    """
    Property: For any invalid transaction data, validation should fail with specific error details.
    
    Feature: smart-budget-advisor, Property 2: Pydantic validation consistency
    Validates: Requirements 1.2, 1.3, 9.3
    """
    # Invalid data should always raise ValidationError
    with pytest.raises(ValidationError) as exc_info:
        Transaction(**transaction_data)
    
    # Verify error details are provided
    error = exc_info.value
    assert len(error.errors()) > 0
    
    # Check that error contains field information
    for err in error.errors():
        assert "loc" in err  # Field location
        assert "msg" in err  # Error message
        assert "type" in err  # Error type


@given(valid_categorized_transaction_data())
def test_valid_categorized_transaction_always_succeeds(transaction_data):
    """
    Property: For any valid categorized transaction data, validation should succeed.
    
    Feature: smart-budget-advisor, Property 2: Pydantic validation consistency
    Validates: Requirements 1.2, 9.1
    """
    # Valid data should always create a valid CategorizedTransaction object
    transaction = CategorizedTransaction(**transaction_data)
    
    # Verify the transaction was created successfully
    assert transaction.category in TransactionCategory
    assert 0.0 <= transaction.confidence_score <= 1.0
    assert transaction.normalized_amount_usd > 0


@given(invalid_categorized_transaction_data())
def test_invalid_categorized_transaction_always_fails(transaction_data):
    """
    Property: For any invalid categorized transaction data, validation should fail with specific error details.
    
    Feature: smart-budget-advisor, Property 2: Pydantic validation consistency
    Validates: Requirements 1.2, 1.3, 9.3
    """
    # Invalid data should always raise ValidationError
    with pytest.raises(ValidationError) as exc_info:
        CategorizedTransaction(**transaction_data)
    
    # Verify error details are provided
    error = exc_info.value
    assert len(error.errors()) > 0
    
    # Check that error contains field information and reason
    for err in error.errors():
        assert "loc" in err  # Which field failed
        assert "msg" in err  # Reason for failure
        assert "type" in err  # Error type


@given(valid_transaction_data())
def test_transaction_serialization_round_trip(transaction_data):
    """
    Property: For any valid transaction, serialization to dict and back should preserve data.
    
    Feature: smart-budget-advisor, Property 2: Pydantic validation consistency
    Validates: Requirements 9.1, 9.3
    """
    # Create transaction
    original = Transaction(**transaction_data)
    
    # Serialize to dict
    serialized = original.dict()
    
    # Deserialize back
    reconstructed = Transaction(**serialized)
    
    # Should be equivalent
    assert original.id == reconstructed.id
    assert original.amount == reconstructed.amount
    assert original.description == reconstructed.description
    assert original.currency == reconstructed.currency
    assert original.merchant == reconstructed.merchant


@given(valid_categorized_transaction_data())
def test_categorized_transaction_json_serialization(transaction_data):
    """
    Property: For any valid categorized transaction, JSON serialization should succeed.
    
    Feature: smart-budget-advisor, Property 2: Pydantic validation consistency
    Validates: Requirements 9.1, 9.4
    """
    # Create transaction
    transaction = CategorizedTransaction(**transaction_data)
    
    # Should be able to serialize to JSON
    json_str = transaction.json()
    assert isinstance(json_str, str)
    assert len(json_str) > 0
    
    # Should be able to deserialize from JSON
    reconstructed = CategorizedTransaction.parse_raw(json_str)
    assert reconstructed.id == transaction.id
    assert reconstructed.category == transaction.category
    assert reconstructed.confidence_score == transaction.confidence_score
