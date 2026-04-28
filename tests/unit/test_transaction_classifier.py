"""Unit tests for Transaction Classifier Agent.

Tests specific examples, edge cases, and error handling for the
Transaction Classifier Agent.

Requirements: 1.1, 1.2, 1.5, 2.1
"""

import pytest
import tempfile
import csv
import json
from pathlib import Path
from datetime import datetime
from pydantic import ValidationError

from src.agents import TransactionClassifierAgent
from src.utils import StateManager, CallbackMonitor
from src.tools.mcp_tools import CategoryDetectionModel, NLPCategorizationTool
from src.models import (
    Transaction,
    CategorizedTransaction,
    Currency,
    TransactionCategory,
)


@pytest.fixture
def agent():
    """Create a Transaction Classifier Agent for testing."""
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    return TransactionClassifierAgent(state_manager, callback_monitor)


@pytest.fixture
def sample_csv_file():
    """Create a sample CSV file with transactions."""
    transactions = [
        {
            "id": "txn_001",
            "date": "2024-01-15T10:30:00",
            "description": "Starbucks Coffee",
            "amount": "5.50",
            "currency": "USD",
            "merchant": "Starbucks"
        },
        {
            "id": "txn_002",
            "date": "2024-01-16T14:20:00",
            "description": "Uber ride downtown",
            "amount": "15.75",
            "currency": "USD",
            "merchant": "Uber"
        },
        {
            "id": "txn_003",
            "date": "2024-01-17T09:00:00",
            "description": "Whole Foods groceries",
            "amount": "87.32",
            "currency": "USD",
            "merchant": "Whole Foods"
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='', encoding='utf-8') as f:
        temp_path = f.name
        fieldnames = list(transactions[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(transactions)
    
    yield temp_path
    
    # Cleanup
    Path(temp_path).unlink(missing_ok=True)


@pytest.fixture
def sample_json_file():
    """Create a sample JSON file with transactions."""
    transactions = [
        {
            "id": "txn_001",
            "date": "2024-01-15T10:30:00",
            "description": "Amazon purchase",
            "amount": 45.99,
            "currency": "USD",
            "merchant": "Amazon"
        },
        {
            "id": "txn_002",
            "date": "2024-01-16T14:20:00",
            "description": "Netflix subscription",
            "amount": 15.99,
            "currency": "USD",
            "merchant": "Netflix"
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        temp_path = f.name
        json.dump(transactions, f)
    
    yield temp_path
    
    # Cleanup
    Path(temp_path).unlink(missing_ok=True)


def test_parse_csv_file(agent, sample_csv_file):
    """Test parsing of sample CSV file.
    
    Requirements: 1.1
    """
    parsed = agent.parse_transactions(sample_csv_file)
    
    assert len(parsed) == 3
    assert parsed[0]["id"] == "txn_001"
    assert parsed[0]["description"] == "Starbucks Coffee"
    assert parsed[0]["amount"] == 5.50
    assert parsed[1]["description"] == "Uber ride downtown"
    assert parsed[2]["description"] == "Whole Foods groceries"


def test_parse_json_file(agent, sample_json_file):
    """Test parsing of sample JSON file.

    Requirements: 1.1
    """
    parsed = agent.parse_transactions(sample_json_file)

    assert len(parsed) == 2
    assert parsed[0]["id"] == "txn_001"
    assert parsed[0]["description"] == "Amazon purchase"
    assert parsed[0]["amount"] == 45.99
    assert parsed[1]["description"] == "Netflix subscription"


def test_source_category_hint_maps_to_project_category(agent):
    row = {
        "Date": "2024-01-01T00:00:00",
        "Description": "Monthly Spotify",
        "Amount_USD": "9.99",
        "Category_Normalized": "Music",
        "Account Name": "Credit Card"
    }

    normalized = agent._normalize_transaction_row(row, 0)
    source_category = normalized.pop('_source_category')
    normalized.pop('_source_category_text')
    normalized.pop('_transaction_type')
    normalized.pop('_account_name')
    validated = agent.validate_transaction(normalized)
    categorized = agent.categorize_transaction(validated, source_category)

    assert categorized.category == TransactionCategory.ENTERTAINMENT
    assert categorized.confidence_score == 0.95


def test_data_cleaning_preview_tracks_dataset_mapping(agent):
    transactions = [
        {
            "Date": "2024-01-01T00:00:00",
            "Description": "Amazon",
            "Amount_USD": "13.09",
            "Category_Normalized": "Shopping"
        }
    ]

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='', encoding='utf-8') as f:
        temp_path = f.name
        writer = csv.DictWriter(f, fieldnames=list(transactions[0].keys()))
        writer.writeheader()
        writer.writerows(transactions)

    try:
        agent.process_all(temp_path)
    finally:
        Path(temp_path).unlink(missing_ok=True)

    preview = agent.state_manager.get("data_cleaning_preview")
    assert preview["total_rows"] == 1
    assert preview["valid_rows"] == 1
    assert preview["generated_ids"] == 1
    assert preview["mapped_columns"]["Amount_USD"] == "amount"
    assert preview["category_hint_rows"] == 1


def test_parse_transactions_preserves_is_anomaly_ground_truth(agent):
    transactions = [
        {
            "Date": "2024-01-01T00:00:00",
            "Description": "Late night coffee",
            "Amount_USD": "13.09",
            "Category": "Food",
            "is_anomaly": "1",
        }
    ]

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='', encoding='utf-8') as f:
        temp_path = f.name
        writer = csv.DictWriter(f, fieldnames=list(transactions[0].keys()))
        writer.writeheader()
        writer.writerows(transactions)

    try:
        parsed = agent.parse_transactions(temp_path)
    finally:
        Path(temp_path).unlink(missing_ok=True)

    assert parsed[0]["is_anomaly_ground_truth"] is True


def test_categorized_transaction_preserves_is_anomaly_ground_truth(agent):
    transaction = Transaction(
        id="txn_truth",
        date=datetime(2024, 1, 1, 0, 0, 0),
        description="Suspicious merchant",
        amount=250.0,
        currency=Currency.USD,
        merchant="Merchant",
        is_anomaly_ground_truth=True,
    )

    categorized = agent.categorize_transaction(transaction, TransactionCategory.SHOPPING)

    assert categorized.is_anomaly_ground_truth is True


def test_category_hint_food_maps_to_dining(agent):
    row = {
        "Date": "2024-01-01T00:00:00",
        "Description": "Campus meal",
        "Amount_USD": "12.50",
        "Category": "Food",
    }

    normalized = agent._normalize_transaction_row(row, 0)
    assert normalized["_source_category"] == TransactionCategory.DINING


def test_conservative_fallback_uses_merchant_signal_when_nlp_returns_uncategorized(agent):
    transaction = Transaction(
        id="txn_shell",
        date=datetime(2024, 1, 15),
        description="Fuel refill",
        amount=40.0,
        currency=Currency.USD,
        merchant="Shell",
    )

    categorized = agent.categorize_transaction(transaction)

    assert categorized.category == TransactionCategory.TRANSPORTATION
    assert categorized.confidence_score > 0.0


def test_truly_unknown_transaction_can_remain_uncategorized(agent):
    transaction = Transaction(
        id="txn_unknown",
        date=datetime(2024, 1, 20),
        description="XYZ123 unknown merchant",
        amount=50.0,
        currency=Currency.USD,
    )

    categorized = agent.categorize_transaction(transaction)

    assert categorized.category in TransactionCategory
    assert categorized.category == TransactionCategory.UNCATEGORIZED
    assert 0.0 <= categorized.confidence_score <= 1.0


def test_parse_nonexistent_file(agent):
    """Test parsing of nonexistent file raises error.
    
    Requirements: 1.1
    """
    with pytest.raises(ValueError, match="File not found"):
        agent.parse_transactions("nonexistent_file.csv")


def test_parse_unsupported_format(agent):
    """Test parsing of unsupported file format raises error.
    
    Requirements: 1.1
    """
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        temp_path = f.name
        f.write("some text")
    
    try:
        with pytest.raises(ValueError, match="Unsupported file format"):
            agent.parse_transactions(temp_path)
    finally:
        Path(temp_path).unlink(missing_ok=True)


def test_validate_valid_transaction(agent):
    """Test validation of valid transaction.
    
    Requirements: 1.2
    """
    transaction_dict = {
        "id": "txn_001",
        "date": datetime(2024, 1, 15, 10, 30),
        "description": "Test transaction",
        "amount": 100.0,
        "currency": "USD",
        "merchant": "Test Merchant"
    }
    
    validated = agent.validate_transaction(transaction_dict)
    
    assert isinstance(validated, Transaction)
    assert validated.id == "txn_001"
    assert validated.amount == 100.0


def test_validate_transaction_missing_required_field(agent):
    """Test validation error when required field is missing.
    
    Requirements: 1.2
    """
    transaction_dict = {
        "id": "txn_001",
        "date": datetime(2024, 1, 15),
        # Missing description
        "amount": 100.0,
        "currency": "USD"
    }
    
    with pytest.raises(ValidationError):
        agent.validate_transaction(transaction_dict)


def test_validate_transaction_negative_amount(agent):
    """Test validation error for negative amount.
    
    Requirements: 1.2
    """
    transaction_dict = {
        "id": "txn_001",
        "date": datetime(2024, 1, 15),
        "description": "Test",
        "amount": -50.0,  # Negative amount
        "currency": "USD"
    }
    
    with pytest.raises(ValidationError):
        agent.validate_transaction(transaction_dict)


def test_validate_transaction_zero_amount(agent):
    """Test validation error for zero amount.
    
    Requirements: 1.2
    """
    transaction_dict = {
        "id": "txn_001",
        "date": datetime(2024, 1, 15),
        "description": "Test",
        "amount": 0.0,  # Zero amount
        "currency": "USD"
    }
    
    with pytest.raises(ValidationError):
        agent.validate_transaction(transaction_dict)


def test_currency_normalization_usd(agent):
    """Test currency normalization for USD (should be unchanged).
    
    Requirements: 1.5
    """
    normalized = agent.normalize_currency(100.0, Currency.USD)
    assert normalized == 100.0


def test_only_usd_and_inr_are_supported_currencies():
    """Test project only supports USD and INR currencies."""
    assert {currency.value for currency in Currency} == {"USD", "INR"}


def test_currency_normalization_inr(agent):
    """Test currency normalization for INR.
    
    Requirements: 1.5
    """
    normalized = agent.normalize_currency(100.0, Currency.INR)
    # INR rate is 0.012
    assert abs(normalized - 1.2) < 0.01


def test_categorize_starbucks_transaction(agent):
    """Test categorization of Starbucks transaction as Dining.
    
    Requirements: 2.1
    """
    transaction = Transaction(
        id="txn_001",
        date=datetime(2024, 1, 15),
        description="Starbucks Coffee",
        amount=5.50,
        currency=Currency.USD
    )
    
    categorized = agent.categorize_transaction(transaction)
    
    assert isinstance(categorized, CategorizedTransaction)
    assert categorized.category == TransactionCategory.DINING
    assert 0.0 <= categorized.confidence_score <= 1.0


def test_categorize_uber_transaction(agent):
    """Test categorization of Uber transaction as Transportation.
    
    Requirements: 2.1
    """
    transaction = Transaction(
        id="txn_002",
        date=datetime(2024, 1, 16),
        description="Uber ride downtown",
        amount=15.75,
        currency=Currency.USD
    )
    
    categorized = agent.categorize_transaction(transaction)
    
    assert categorized.category == TransactionCategory.TRANSPORTATION
    assert 0.0 <= categorized.confidence_score <= 1.0


def test_categorize_grocery_transaction(agent):
    """Test categorization of grocery transaction.
    
    Requirements: 2.1
    """
    transaction = Transaction(
        id="txn_003",
        date=datetime(2024, 1, 17),
        description="Whole Foods groceries",
        amount=87.32,
        currency=Currency.USD
    )
    
    categorized = agent.categorize_transaction(transaction)
    
    assert categorized.category == TransactionCategory.GROCERIES
    assert 0.0 <= categorized.confidence_score <= 1.0


def test_categorize_amazon_transaction(agent):
    """Test categorization of Amazon transaction as Shopping.
    
    Requirements: 2.1
    """
    transaction = Transaction(
        id="txn_004",
        date=datetime(2024, 1, 18),
        description="Amazon purchase electronics",
        amount=299.99,
        currency=Currency.USD
    )
    
    categorized = agent.categorize_transaction(transaction)
    
    assert categorized.category == TransactionCategory.SHOPPING
    assert 0.0 <= categorized.confidence_score <= 1.0


def test_categorize_netflix_transaction(agent):
    """Test categorization of Netflix transaction as Entertainment.
    
    Requirements: 2.1
    """
    transaction = Transaction(
        id="txn_005",
        date=datetime(2024, 1, 19),
        description="Netflix subscription",
        amount=15.99,
        currency=Currency.USD
    )
    
    categorized = agent.categorize_transaction(transaction)
    
    assert categorized.category == TransactionCategory.ENTERTAINMENT
    assert 0.0 <= categorized.confidence_score <= 1.0


def test_categorize_unknown_transaction(agent):
    """Test categorization of unknown transaction as UNCATEGORIZED.
    
    Requirements: 2.1
    """
    transaction = Transaction(
        id="txn_006",
        date=datetime(2024, 1, 20),
        description="XYZ123 unknown merchant",
        amount=50.0,
        currency=Currency.USD
    )
    
    categorized = agent.categorize_transaction(transaction)
    
    # Should still categorize (possibly as UNCATEGORIZED)
    assert isinstance(categorized, CategorizedTransaction)
    assert 0.0 <= categorized.confidence_score <= 1.0


def test_categorize_with_currency_normalization(agent):
    """Test that categorization includes currency normalization.

    Requirements: 1.5, 2.1
    """
    transaction = Transaction(
        id="txn_007",
        date=datetime(2024, 1, 21),
        description="Coffee shop",
        amount=100.0,
        currency=Currency.INR
    )

    categorized = agent.categorize_transaction(transaction)

    # Should have normalized amount
    assert hasattr(categorized, 'normalized_amount_usd')
    # INR to USD: 100 * 0.012 = 1.2
    assert abs(categorized.normalized_amount_usd - 1.2) < 0.01


def test_category_detection_model_predicts_teacher_examples():
    """Test Naive Bayes category model with teacher-style examples."""
    model = CategoryDetectionModel()

    swiggy = model.predict("Paid to Swiggy for lunch")
    uber = model.predict("Uber ride to college")

    assert model.is_trained
    assert swiggy['category'] == TransactionCategory.DINING
    assert uber['category'] == TransactionCategory.TRANSPORTATION
    assert 0.0 <= swiggy['confidence_score'] <= 1.0
    assert 0.0 <= uber['confidence_score'] <= 1.0


def test_nlp_tool_uses_ml_for_contextual_unseen_words():
    """Test ML categorization handles contextual wording beyond exact keyword rules."""
    tool = NLPCategorizationTool()
    result = tool.execute(description="Ordered biryani from Swiggy after class")

    assert result['category'] == TransactionCategory.DINING
    assert result['confidence_score'] > 0.0


def test_classifier_agent_categorizes_teacher_examples(agent):
    """Test classifier agent assigns categories using the ML-backed tool."""
    swiggy_txn = Transaction(
        id="txn_swiggy",
        date=datetime(2024, 1, 22),
        description="Paid to Swiggy",
        amount=500.0,
        currency=Currency.INR
    )
    uber_txn = Transaction(
        id="txn_uber",
        date=datetime(2024, 1, 23),
        description="Uber ride",
        amount=250.0,
        currency=Currency.INR
    )

    swiggy = agent.categorize_transaction(swiggy_txn)
    uber = agent.categorize_transaction(uber_txn)

    assert swiggy.category == TransactionCategory.DINING
    assert uber.category == TransactionCategory.TRANSPORTATION
    assert swiggy.confidence_score > 0.0
    assert uber.confidence_score > 0.0


def test_region_aware_india_merchant_override(agent):
    swiggy_txn = Transaction(
        id="txn_india_swiggy",
        date=datetime(2024, 1, 22),
        description="Monthly essentials order",
        amount=500.0,
        currency=Currency.INR,
        merchant="Swiggy"
    )
    ola_txn = Transaction(
        id="txn_india_ola",
        date=datetime(2024, 1, 23),
        description="Commute expense",
        amount=250.0,
        currency=Currency.INR,
        merchant="Ola"
    )

    swiggy = agent.categorize_transaction(swiggy_txn)
    ola = agent.categorize_transaction(ola_txn)

    assert swiggy.category == TransactionCategory.DINING
    assert ola.category == TransactionCategory.TRANSPORTATION
    assert swiggy.confidence_score == pytest.approx(0.98)
    assert ola.confidence_score == pytest.approx(0.98)


def test_region_aware_global_merchant_override(agent):
    starbucks_txn = Transaction(
        id="txn_global_starbucks",
        date=datetime(2024, 1, 24),
        description="Office supplies",
        amount=8.5,
        currency=Currency.USD,
        merchant="Starbucks"
    )
    walmart_txn = Transaction(
        id="txn_global_walmart",
        date=datetime(2024, 1, 25),
        description="Weekend stock-up",
        amount=64.0,
        currency=Currency.USD,
        merchant="Walmart"
    )

    starbucks = agent.categorize_transaction(starbucks_txn)
    walmart = agent.categorize_transaction(walmart_txn)

    assert starbucks.category == TransactionCategory.DINING
    assert walmart.category == TransactionCategory.GROCERIES
    assert starbucks.confidence_score == pytest.approx(0.98)
    assert walmart.confidence_score == pytest.approx(0.98)


def test_source_category_takes_precedence_over_merchant_override(agent):
    transaction = Transaction(
        id="txn_source_override",
        date=datetime(2024, 1, 26),
        description="Cafe visit",
        amount=12.0,
        currency=Currency.USD,
        merchant="Starbucks"
    )

    categorized = agent.categorize_transaction(transaction, TransactionCategory.SHOPPING)

    assert categorized.category == TransactionCategory.SHOPPING
    assert categorized.confidence_score == pytest.approx(0.95)


def test_process_all_integration(agent, sample_csv_file):
    """Test complete processing pipeline with CSV file.
    
    Requirements: 1.1, 1.2, 2.1
    """
    categorized_transactions = agent.process_all(sample_csv_file)
    
    # Should process all transactions
    assert len(categorized_transactions) == 3
    
    # All should be categorized
    for txn in categorized_transactions:
        assert isinstance(txn, CategorizedTransaction)
        assert hasattr(txn, 'category')
        assert hasattr(txn, 'confidence_score')
        assert hasattr(txn, 'normalized_amount_usd')
    
    # Should store in state
    stored = agent.state_manager.get("categorized_transactions")
    assert stored is not None
    assert len(stored) == 3


def test_process_all_with_validation_errors(agent):
    """Test processing with some invalid transactions.
    
    Requirements: 1.2, 1.3
    """
    # Create CSV with some invalid transactions
    transactions = [
        {
            "id": "txn_001",
            "date": "2024-01-15T10:30:00",
            "description": "Valid transaction",
            "amount": "50.0",
            "currency": "USD",
            "merchant": "Test"
        },
        {
            "id": "txn_002",
            "date": "2024-01-16T10:30:00",
            "description": "Invalid amount",
            "amount": "-10.0",  # Invalid: negative
            "currency": "USD",
            "merchant": "Test"
        },
        {
            "id": "txn_003",
            "date": "2024-01-17T10:30:00",
            "description": "Another valid",
            "amount": "75.0",
            "currency": "USD",
            "merchant": "Test"
        }
    ]
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='', encoding='utf-8') as f:
        temp_path = f.name
        fieldnames = list(transactions[0].keys())
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(transactions)
    
    try:
        categorized_transactions = agent.process_all(temp_path)
        
        # Should process only valid transactions
        assert len(categorized_transactions) == 2
        
        # Should store validation errors
        errors = agent.state_manager.get("validation_errors")
        assert errors is not None
        assert errors["total_errors"] == 1
    
    finally:
        Path(temp_path).unlink(missing_ok=True)
