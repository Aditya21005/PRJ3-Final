"""Unit tests for Pydantic data models.

Tests specific examples, edge cases, and JSON serialization.
Requirements: 1.2, 9.4
"""

import pytest
from datetime import datetime
from pydantic import ValidationError

from app import format_money, goal_timeline_improvement, simulate_what_if
from src.models import (
    Currency,
    TransactionCategory,
    Transaction,
    CategorizedTransaction,
)


def test_output_currency_formatting():
    """Test USD-normalized values display in selected output currency."""
    assert format_money(12.0, "USD") == "$12.00"
    assert format_money(12.0, "INR") == "₹1,000.00"


def test_goal_timeline_improvement():
    result = goal_timeline_improvement(
        target_amount=1000.0,
        current_saved=0.0,
        monthly_contribution=100.0,
        extra_monthly_savings=100.0
    )

    assert result["current_months"] == 10.0
    assert result["improved_months"] == 5.0
    assert result["months_saved"] == 5.0


def test_what_if_simulation_amount_reduction():
    result = simulate_what_if(
        category_total=500.0,
        reduction_value=100.0,
        reduction_mode="Amount",
        extra_savings=50.0
    )

    assert result["new_category_spending"] == 400.0
    assert result["category_savings"] == 100.0
    assert result["total_extra_savings"] == 150.0


class TestTransactionValidation:
    """Test Transaction model validation with valid and invalid data."""
    
    def test_valid_transaction_creation(self):
        """Test creating a transaction with valid data."""
        transaction = Transaction(
            id="txn_001",
            date=datetime(2024, 1, 15, 10, 30),
            description="Grocery shopping at Whole Foods",
            amount=125.50,
            currency=Currency.USD,
            merchant="Whole Foods"
        )
        
        assert transaction.id == "txn_001"
        assert transaction.amount == 125.50
        assert transaction.currency == Currency.USD
        assert transaction.merchant == "Whole Foods"
    
    def test_transaction_with_minimal_fields(self):
        """Test transaction with only required fields."""
        transaction = Transaction(
            id="txn_002",
            date=datetime(2024, 1, 15),
            description="Coffee",
            amount=5.99
        )

        assert transaction.id == "txn_002"
        assert transaction.amount == 5.99
        assert transaction.currency == Currency.USD  # Default
        assert transaction.merchant is None

    def test_unsupported_currency_fails(self):
        """Test that currencies other than USD and INR are rejected."""
        with pytest.raises(ValidationError):
            Transaction(
                id="txn_eur",
                date=datetime(2024, 1, 15),
                description="Unsupported currency",
                amount=10.0,
                currency="EUR"
            )

    def test_transaction_negative_amount_fails(self):
        """Test that negative amounts are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            Transaction(
                id="txn_003",
                date=datetime(2024, 1, 15),
                description="Invalid transaction",
                amount=-50.00
            )
        
        errors = exc_info.value.errors()
        assert any("amount" in str(err["loc"]) for err in errors)
    
    def test_transaction_zero_amount_fails(self):
        """Test that zero amounts are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            Transaction(
                id="txn_004",
                date=datetime(2024, 1, 15),
                description="Zero transaction",
                amount=0.0
            )
        
        errors = exc_info.value.errors()
        assert any("amount" in str(err["loc"]) for err in errors)
    
    def test_transaction_missing_required_field_fails(self):
        """Test that missing required fields are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            Transaction(
                id="txn_005",
                date=datetime(2024, 1, 15),
                # Missing description
                amount=25.00
            )
        
        errors = exc_info.value.errors()
        assert any("description" in str(err["loc"]) for err in errors)


class TestCategorizedTransactionValidation:
    """Test CategorizedTransaction with confidence score bounds."""
    
    def test_valid_categorized_transaction(self):
        """Test creating a categorized transaction with valid data."""
        transaction = CategorizedTransaction(
            id="txn_006",
            date=datetime(2024, 1, 15),
            description="Starbucks Coffee",
            amount=6.50,
            currency=Currency.USD,
            merchant="Starbucks",
            category=TransactionCategory.DINING,
            confidence_score=0.95,
            normalized_amount_usd=6.50
        )
        
        assert transaction.category == TransactionCategory.DINING
        assert transaction.confidence_score == 0.95
        assert transaction.normalized_amount_usd == 6.50
    
    def test_confidence_score_at_lower_bound(self):
        """Test confidence score at minimum valid value (0.0)."""
        transaction = CategorizedTransaction(
            id="txn_007",
            date=datetime(2024, 1, 15),
            description="Unknown merchant",
            amount=10.00,
            category=TransactionCategory.UNCATEGORIZED,
            confidence_score=0.0,
            normalized_amount_usd=10.00
        )
        
        assert transaction.confidence_score == 0.0
    
    def test_confidence_score_at_upper_bound(self):
        """Test confidence score at maximum valid value (1.0)."""
        transaction = CategorizedTransaction(
            id="txn_008",
            date=datetime(2024, 1, 15),
            description="Rent payment",
            amount=1500.00,
            category=TransactionCategory.HOUSING,
            confidence_score=1.0,
            normalized_amount_usd=1500.00
        )
        
        assert transaction.confidence_score == 1.0
    
    def test_confidence_score_below_zero_fails(self):
        """Test that confidence scores below 0.0 are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            CategorizedTransaction(
                id="txn_009",
                date=datetime(2024, 1, 15),
                description="Invalid confidence",
                amount=20.00,
                category=TransactionCategory.SHOPPING,
                confidence_score=-0.1,
                normalized_amount_usd=20.00
            )
        
        errors = exc_info.value.errors()
        assert any("confidence_score" in str(err["loc"]) for err in errors)
    
    def test_confidence_score_above_one_fails(self):
        """Test that confidence scores above 1.0 are rejected."""
        with pytest.raises(ValidationError) as exc_info:
            CategorizedTransaction(
                id="txn_010",
                date=datetime(2024, 1, 15),
                description="Invalid confidence",
                amount=20.00,
                category=TransactionCategory.SHOPPING,
                confidence_score=1.5,
                normalized_amount_usd=20.00
            )
        
        errors = exc_info.value.errors()
        assert any("confidence_score" in str(err["loc"]) for err in errors)


class TestModelSerialization:
    """Test all model serialization to JSON."""
    
    def test_transaction_to_json(self):
        """Test Transaction serialization to JSON."""
        transaction = Transaction(
            id="txn_011",
            date=datetime(2024, 1, 15, 14, 30),
            description="Gas station",
            amount=45.00,
            currency=Currency.USD,
            merchant="Shell"
        )
        
        json_str = transaction.json()
        assert isinstance(json_str, str)
        assert "txn_011" in json_str
        assert "45.0" in json_str
        assert "Shell" in json_str
    
    def test_transaction_from_json(self):
        """Test Transaction deserialization from JSON."""
        transaction = Transaction(
            id="txn_012",
            date=datetime(2024, 1, 15),
            description="Restaurant",
            amount=75.00
        )
        
        json_str = transaction.json()
        reconstructed = Transaction.parse_raw(json_str)
        
        assert reconstructed.id == transaction.id
        assert reconstructed.amount == transaction.amount
        assert reconstructed.description == transaction.description
    
    def test_categorized_transaction_to_json(self):
        """Test CategorizedTransaction serialization to JSON."""
        transaction = CategorizedTransaction(
            id="txn_013",
            date=datetime(2024, 1, 15),
            description="Pharmacy",
            amount=35.00,
            category=TransactionCategory.HEALTHCARE,
            confidence_score=0.88,
            normalized_amount_usd=35.00
        )
        
        json_str = transaction.json()
        assert isinstance(json_str, str)
        assert "Healthcare" in json_str
        assert "0.88" in json_str
    
    def test_categorized_transaction_from_json(self):
        """Test CategorizedTransaction deserialization from JSON."""
        transaction = CategorizedTransaction(
            id="txn_014",
            date=datetime(2024, 1, 15),
            description="Movie tickets",
            amount=28.00,
            category=TransactionCategory.ENTERTAINMENT,
            confidence_score=0.92,
            normalized_amount_usd=28.00
        )
        
        json_str = transaction.json()
        reconstructed = CategorizedTransaction.parse_raw(json_str)
        
        assert reconstructed.id == transaction.id
        assert reconstructed.category == transaction.category
        assert reconstructed.confidence_score == transaction.confidence_score
        assert reconstructed.normalized_amount_usd == transaction.normalized_amount_usd
    
    def test_transaction_to_dict(self):
        """Test Transaction serialization to dictionary."""
        transaction = Transaction(
            id="txn_015",
            date=datetime(2024, 1, 15),
            description="Uber ride",
            amount=18.50,
            currency=Currency.USD
        )
        
        data_dict = transaction.dict()
        assert isinstance(data_dict, dict)
        assert data_dict["id"] == "txn_015"
        assert data_dict["amount"] == 18.50
        assert data_dict["currency"] == "USD"
