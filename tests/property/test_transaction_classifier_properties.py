"""Property-based tests for Transaction Classifier Agent.

Feature: smart-budget-advisor
Validates transaction parsing, categorization, and currency normalization properties.
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from datetime import datetime
import tempfile
import csv
import json
from pathlib import Path

from src.agents import TransactionClassifierAgent
from src.utils import StateManager, CallbackMonitor
from src.tools.mcp_tools import NLPCategorizationTool
from src.models import (
    Transaction,
    CategorizedTransaction,
    Currency,
    TransactionCategory,
)


# Custom strategies for generating test data

@st.composite
def valid_transaction_dict(draw):
    """Generate a valid transaction dictionary."""
    return {
        "id": f"txn_{draw(st.integers(min_value=1000, max_value=999999))}",
        "date": draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2025, 12, 31)
        )).isoformat(),
        "description": draw(st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs', 'Cc')))),
        "amount": draw(st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False)),
        "currency": draw(st.sampled_from([c.value for c in Currency])),
        "merchant": draw(st.one_of(st.none(), st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs', 'Cc'))))),
    }


@st.composite
def transaction_list(draw, min_size=1, max_size=20):
    """Generate a list of valid transaction dictionaries."""
    num_transactions = draw(st.integers(min_value=min_size, max_value=max_size))
    transactions = []
    
    for i in range(num_transactions):
        txn = draw(valid_transaction_dict())
        # Ensure unique IDs
        txn["id"] = f"txn_{i}_{draw(st.integers(min_value=1000, max_value=9999))}"
        transactions.append(txn)
    
    return transactions


@given(transaction_list(min_size=1, max_size=50))
@settings(max_examples=100)
def test_transaction_parsing_completeness_csv(transactions):
    """
    Property 1: Transaction parsing completeness
    
    For any valid CSV or JSON file containing transaction data,
    parsing should extract all transaction records without loss.
    
    Feature: smart-budget-advisor, Property 1: Transaction parsing completeness
    Validates: Requirements 1.1
    """
    # Create temporary CSV file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='', encoding='utf-8') as f:
        temp_path = f.name
        
        # Write transactions to CSV
        if transactions:
            fieldnames = list(transactions[0].keys())
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(transactions)
    
    try:
        # Create agent
        state_manager = StateManager()
        callback_monitor = CallbackMonitor()
        agent = TransactionClassifierAgent(state_manager, callback_monitor)
        
        # Parse transactions
        parsed = agent.parse_transactions(temp_path)
        
        # Should extract all transactions
        assert len(parsed) == len(transactions), \
            f"Expected {len(transactions)} transactions, got {len(parsed)}"
        
        # Verify each transaction was parsed
        for i, (original, parsed_txn) in enumerate(zip(transactions, parsed)):
            assert parsed_txn["id"] == original["id"], \
                f"Transaction {i}: ID mismatch"
            assert parsed_txn["description"] == original["description"], \
                f"Transaction {i}: Description mismatch"
            assert abs(float(parsed_txn["amount"]) - float(original["amount"])) < 0.01, \
                f"Transaction {i}: Amount mismatch"
    
    finally:
        # Clean up temp file
        Path(temp_path).unlink(missing_ok=True)


@given(transaction_list(min_size=1, max_size=50))
@settings(max_examples=100)
def test_transaction_parsing_completeness_json(transactions):
    """
    Property 1: Transaction parsing completeness (JSON format)
    
    For any valid JSON file containing transaction data,
    parsing should extract all transaction records without loss.
    
    Feature: smart-budget-advisor, Property 1: Transaction parsing completeness
    Validates: Requirements 1.1
    """
    # Create temporary JSON file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        temp_path = f.name
        json.dump(transactions, f)
    
    try:
        # Create agent
        state_manager = StateManager()
        callback_monitor = CallbackMonitor()
        agent = TransactionClassifierAgent(state_manager, callback_monitor)
        
        # Parse transactions
        parsed = agent.parse_transactions(temp_path)
        
        # Should extract all transactions
        assert len(parsed) == len(transactions), \
            f"Expected {len(transactions)} transactions, got {len(parsed)}"
        
        # Verify each transaction was parsed
        for i, (original, parsed_txn) in enumerate(zip(transactions, parsed)):
            assert parsed_txn["id"] == original["id"], \
                f"Transaction {i}: ID mismatch"
            assert parsed_txn["description"] == original["description"], \
                f"Transaction {i}: Description mismatch"
            assert abs(float(parsed_txn["amount"]) - float(original["amount"])) < 0.01, \
                f"Transaction {i}: Amount mismatch"
    
    finally:
        # Clean up temp file
        Path(temp_path).unlink(missing_ok=True)


@given(transaction_list(min_size=1, max_size=50))
@settings(max_examples=100)
def test_transaction_parsing_completeness_json_wrapped(transactions):
    """
    Property 1: Transaction parsing completeness (JSON with wrapper)
    
    For any valid JSON file with transactions wrapped in an object,
    parsing should extract all transaction records without loss.
    
    Feature: smart-budget-advisor, Property 1: Transaction parsing completeness
    Validates: Requirements 1.1
    """
    # Create temporary JSON file with wrapper
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
        temp_path = f.name
        json.dump({"transactions": transactions}, f)
    
    try:
        # Create agent
        state_manager = StateManager()
        callback_monitor = CallbackMonitor()
        agent = TransactionClassifierAgent(state_manager, callback_monitor)
        
        # Parse transactions
        parsed = agent.parse_transactions(temp_path)
        
        # Should extract all transactions
        assert len(parsed) == len(transactions), \
            f"Expected {len(transactions)} transactions, got {len(parsed)}"
        
        # Verify each transaction was parsed
        for i, (original, parsed_txn) in enumerate(zip(transactions, parsed)):
            assert parsed_txn["id"] == original["id"], \
                f"Transaction {i}: ID mismatch"
    
    finally:
        # Clean up temp file
        Path(temp_path).unlink(missing_ok=True)



@given(
    st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False),
    st.sampled_from(list(Currency))
)
@settings(max_examples=100)
def test_currency_normalization_consistency(amount, currency):
    """
    Property 4: Currency normalization consistency
    
    For any transaction with a non-USD currency, normalizing to USD
    and then converting back should preserve the relative value within
    acceptable precision.
    
    Feature: smart-budget-advisor, Property 4: Currency normalization consistency
    Validates: Requirements 1.5
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    # Normalize to USD
    normalized_usd = agent.normalize_currency(amount, currency)
    
    # Verify normalization produces a positive value
    assert normalized_usd > 0, "Normalized amount should be positive"
    
    # For USD, should be unchanged
    if currency == Currency.USD:
        assert abs(normalized_usd - amount) < 0.01, \
            "USD normalization should not change the amount"
    
    # For other currencies, should apply exchange rate
    else:
        # Get the exchange rate from the agent's module
        from src.agents.transaction_classifier import EXCHANGE_RATES
        expected_rate = EXCHANGE_RATES.get(currency, 1.0)
        expected_normalized = amount * expected_rate
        
        assert abs(normalized_usd - expected_normalized) < 0.01, \
            f"Normalization should apply correct exchange rate for {currency}"
    
    # Round-trip test: convert back to original currency
    # (This tests consistency of the conversion)
    from src.agents.transaction_classifier import EXCHANGE_RATES
    rate = EXCHANGE_RATES.get(currency, 1.0)
    
    if rate > 0:
        converted_back = normalized_usd / rate
        # Should be close to original amount (within 0.1% tolerance)
        relative_error = abs(converted_back - amount) / amount if amount > 0 else 0
        assert relative_error < 0.001, \
            f"Round-trip conversion should preserve value (error: {relative_error:.4%})"


@given(
    st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False),
    st.sampled_from(list(Currency)),
    st.sampled_from(list(Currency))
)
@settings(max_examples=100)
def test_currency_normalization_transitivity(amount, currency1, currency2):
    """
    Property 4: Currency normalization consistency (transitivity)
    
    For any amount, converting from currency1 to USD and then to currency2
    should give the same result as converting directly through exchange rates.
    
    Feature: smart-budget-advisor, Property 4: Currency normalization consistency
    Validates: Requirements 1.5
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    # Convert currency1 to USD
    usd_amount = agent.normalize_currency(amount, currency1)
    
    # Convert USD to currency2 (inverse operation)
    from src.agents.transaction_classifier import EXCHANGE_RATES
    rate2 = EXCHANGE_RATES.get(currency2, 1.0)
    
    if rate2 > 0:
        currency2_amount = usd_amount / rate2
        
        # Direct conversion from currency1 to currency2
        rate1 = EXCHANGE_RATES.get(currency1, 1.0)
        direct_conversion = amount * (rate1 / rate2) if rate2 > 0 else amount
        
        # Should be equivalent (within small tolerance)
        if currency2_amount > 0:
            relative_error = abs(currency2_amount - direct_conversion) / currency2_amount
            assert relative_error < 0.001, \
                f"Transitive conversion should be consistent (error: {relative_error:.4%})"


@given(st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False))
@settings(max_examples=100)
def test_currency_normalization_usd_identity(amount):
    """
    Property 4: Currency normalization consistency (USD identity)
    
    For any USD amount, normalization should be the identity function.
    
    Feature: smart-budget-advisor, Property 4: Currency normalization consistency
    Validates: Requirements 1.5
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    # Normalize USD amount
    normalized = agent.normalize_currency(amount, Currency.USD)
    
    # Should be unchanged
    assert abs(normalized - amount) < 0.0001, \
        f"USD normalization should be identity: {amount} -> {normalized}"



@given(valid_transaction_dict())
@settings(max_examples=100, deadline=None)
def test_category_assignment_completeness(transaction_dict):
    """
    Property 5: Category assignment completeness
    
    For any processed transaction, it should be assigned exactly one
    valid category from the predefined TransactionCategory enum.
    
    Feature: smart-budget-advisor, Property 5: Category assignment completeness
    Validates: Requirements 2.1, 2.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    # Convert date string to datetime if needed
    if isinstance(transaction_dict['date'], str):
        transaction_dict['date'] = datetime.fromisoformat(transaction_dict['date'])
    
    # Validate and categorize transaction
    validated_txn = agent.validate_transaction(transaction_dict)
    categorized_txn = agent.categorize_transaction(validated_txn)
    
    # Should have exactly one category
    assert hasattr(categorized_txn, 'category'), \
        "Categorized transaction must have a category attribute"
    
    # Category should be a valid TransactionCategory
    assert isinstance(categorized_txn.category, TransactionCategory), \
        f"Category must be a TransactionCategory enum, got {type(categorized_txn.category)}"
    
    # Category should be one of the valid enum values
    valid_categories = set(TransactionCategory)
    assert categorized_txn.category in valid_categories, \
        f"Category {categorized_txn.category} is not a valid TransactionCategory"


@given(transaction_list(min_size=5, max_size=30))
@settings(max_examples=100)
def test_category_assignment_completeness_batch(transactions):
    """
    Property 5: Category assignment completeness (batch processing)
    
    For any batch of processed transactions, each should be assigned
    exactly one valid category.
    
    Feature: smart-budget-advisor, Property 5: Category assignment completeness
    Validates: Requirements 2.1, 2.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    valid_categories = set(TransactionCategory)
    
    for txn_dict in transactions:
        # Convert date string to datetime if needed
        if isinstance(txn_dict['date'], str):
            txn_dict['date'] = datetime.fromisoformat(txn_dict['date'])
        
        # Validate and categorize
        validated_txn = agent.validate_transaction(txn_dict)
        categorized_txn = agent.categorize_transaction(validated_txn)
        
        # Each transaction should have a valid category
        assert hasattr(categorized_txn, 'category'), \
            f"Transaction {categorized_txn.id} missing category"
        assert categorized_txn.category in valid_categories, \
            f"Transaction {categorized_txn.id} has invalid category: {categorized_txn.category}"


@given(
    st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs', 'Cc')))
)
@settings(max_examples=100)
def test_category_assignment_always_assigns(description):
    """
    Property 5: Category assignment completeness (always assigns)
    
    For any transaction description, categorization should always
    assign a category (even if it's UNCATEGORIZED).
    
    Feature: smart-budget-advisor, Property 5: Category assignment completeness
    Validates: Requirements 2.1, 2.4
    """
    # Create a minimal valid transaction
    transaction_dict = {
        "id": "test_txn_001",
        "date": datetime(2024, 1, 15),
        "description": description,
        "amount": 100.0,
        "currency": Currency.USD.value,
        "merchant": None,
    }
    
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    # Validate and categorize
    validated_txn = agent.validate_transaction(transaction_dict)
    categorized_txn = agent.categorize_transaction(validated_txn)
    
    # Should always have a category (never None or missing)
    assert categorized_txn.category is not None, \
        "Category should never be None"
    assert isinstance(categorized_txn.category, TransactionCategory), \
        "Category should be a TransactionCategory enum"



class MockCategorizationTool(NLPCategorizationTool):
    """Mock categorization tool that tracks invocations."""
    
    def __init__(self):
        super().__init__()
        self.invocation_count = 0
        self.invoked_descriptions = []
    
    def execute(self, **kwargs):
        """Track invocations and call parent."""
        self.invocation_count += 1
        self.invoked_descriptions.append(kwargs.get('description', ''))
        return super().execute(**kwargs)


@given(valid_transaction_dict())
@settings(max_examples=100)
def test_mcp_tool_invocation_for_categorization(transaction_dict):
    """
    Property 6: MCP tool invocation for categorization
    
    For any transaction requiring categorization, the NLP MCP tool
    should be invoked exactly once with the transaction description.
    
    Feature: smart-budget-advisor, Property 6: MCP tool invocation for categorization
    Validates: Requirements 2.2
    """
    # Create agent with mock tool
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    mock_tool = MockCategorizationTool()
    agent = TransactionClassifierAgent(state_manager, callback_monitor, mock_tool)
    
    # Convert date string to datetime if needed
    if isinstance(transaction_dict['date'], str):
        transaction_dict['date'] = datetime.fromisoformat(transaction_dict['date'])
    
    # Validate and categorize transaction
    validated_txn = agent.validate_transaction(transaction_dict)
    
    # Reset invocation count
    initial_count = mock_tool.invocation_count
    
    # Categorize
    categorized_txn = agent.categorize_transaction(validated_txn)
    
    # Tool should have been invoked exactly once
    assert mock_tool.invocation_count == initial_count + 1, \
        f"MCP tool should be invoked exactly once, was invoked {mock_tool.invocation_count - initial_count} times"
    
    # Tool should have been invoked with the transaction description
    assert transaction_dict['description'] in mock_tool.invoked_descriptions, \
        "MCP tool should be invoked with the transaction description"


@given(transaction_list(min_size=5, max_size=20))
@settings(max_examples=50)
def test_mcp_tool_invocation_for_each_transaction(transactions):
    """
    Property 6: MCP tool invocation for categorization (batch)
    
    For any batch of transactions, the NLP MCP tool should be invoked
    exactly once for each transaction.
    
    Feature: smart-budget-advisor, Property 6: MCP tool invocation for categorization
    Validates: Requirements 2.2
    """
    # Create agent with mock tool
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    mock_tool = MockCategorizationTool()
    agent = TransactionClassifierAgent(state_manager, callback_monitor, mock_tool)
    
    initial_count = mock_tool.invocation_count
    
    for txn_dict in transactions:
        # Convert date string to datetime if needed
        if isinstance(txn_dict['date'], str):
            txn_dict['date'] = datetime.fromisoformat(txn_dict['date'])
        
        # Validate and categorize
        validated_txn = agent.validate_transaction(txn_dict)
        agent.categorize_transaction(validated_txn)
    
    # Tool should have been invoked exactly once per transaction
    expected_invocations = len(transactions)
    actual_invocations = mock_tool.invocation_count - initial_count
    
    assert actual_invocations == expected_invocations, \
        f"MCP tool should be invoked {expected_invocations} times, was invoked {actual_invocations} times"
    
    # All descriptions should have been passed to the tool
    transaction_descriptions = [t['description'] for t in transactions]
    for desc in transaction_descriptions:
        assert desc in mock_tool.invoked_descriptions, \
            f"Description '{desc}' should have been passed to MCP tool"


@given(
    st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs', 'Cc')))
)
@settings(max_examples=100)
def test_mcp_tool_receives_correct_description(description):
    """
    Property 6: MCP tool invocation for categorization (correct input)
    
    For any transaction, the MCP tool should receive the exact
    transaction description as input.
    
    Feature: smart-budget-advisor, Property 6: MCP tool invocation for categorization
    Validates: Requirements 2.2
    """
    # Create a transaction with the given description
    transaction_dict = {
        "id": "test_txn_001",
        "date": datetime(2024, 1, 15),
        "description": description,
        "amount": 100.0,
        "currency": Currency.USD.value,
        "merchant": None,
    }
    
    # Create agent with mock tool
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    mock_tool = MockCategorizationTool()
    agent = TransactionClassifierAgent(state_manager, callback_monitor, mock_tool)
    
    # Validate and categorize
    validated_txn = agent.validate_transaction(transaction_dict)
    agent.categorize_transaction(validated_txn)
    
    # The exact description should have been passed to the tool
    assert description in mock_tool.invoked_descriptions, \
        f"MCP tool should receive exact description: '{description}'"



@given(valid_transaction_dict())
@settings(max_examples=100)
def test_categorized_transaction_structure(transaction_dict):
    """
    Property 7: Categorized transaction structure
    
    For any categorized transaction, it should contain both a category
    label and a confidence score between 0.0 and 1.0.
    
    Feature: smart-budget-advisor, Property 7: Categorized transaction structure
    Validates: Requirements 2.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    # Convert date string to datetime if needed
    if isinstance(transaction_dict['date'], str):
        transaction_dict['date'] = datetime.fromisoformat(transaction_dict['date'])
    
    # Validate and categorize transaction
    validated_txn = agent.validate_transaction(transaction_dict)
    categorized_txn = agent.categorize_transaction(validated_txn)
    
    # Should have category attribute
    assert hasattr(categorized_txn, 'category'), \
        "Categorized transaction must have a 'category' attribute"
    
    # Should have confidence_score attribute
    assert hasattr(categorized_txn, 'confidence_score'), \
        "Categorized transaction must have a 'confidence_score' attribute"
    
    # Category should be a TransactionCategory
    assert isinstance(categorized_txn.category, TransactionCategory), \
        f"Category must be TransactionCategory, got {type(categorized_txn.category)}"
    
    # Confidence score should be a float
    assert isinstance(categorized_txn.confidence_score, float), \
        f"Confidence score must be float, got {type(categorized_txn.confidence_score)}"
    
    # Confidence score should be between 0.0 and 1.0
    assert 0.0 <= categorized_txn.confidence_score <= 1.0, \
        f"Confidence score must be between 0.0 and 1.0, got {categorized_txn.confidence_score}"


@given(transaction_list(min_size=5, max_size=30))
@settings(max_examples=100)
def test_categorized_transaction_structure_batch(transactions):
    """
    Property 7: Categorized transaction structure (batch)
    
    For any batch of categorized transactions, each should have
    proper structure with category and confidence score.
    
    Feature: smart-budget-advisor, Property 7: Categorized transaction structure
    Validates: Requirements 2.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    for txn_dict in transactions:
        # Convert date string to datetime if needed
        if isinstance(txn_dict['date'], str):
            txn_dict['date'] = datetime.fromisoformat(txn_dict['date'])
        
        # Validate and categorize
        validated_txn = agent.validate_transaction(txn_dict)
        categorized_txn = agent.categorize_transaction(validated_txn)
        
        # Verify structure
        assert hasattr(categorized_txn, 'category'), \
            f"Transaction {categorized_txn.id} missing category"
        assert hasattr(categorized_txn, 'confidence_score'), \
            f"Transaction {categorized_txn.id} missing confidence_score"
        
        # Verify types and ranges
        assert isinstance(categorized_txn.category, TransactionCategory), \
            f"Transaction {categorized_txn.id} has invalid category type"
        assert isinstance(categorized_txn.confidence_score, float), \
            f"Transaction {categorized_txn.id} has invalid confidence_score type"
        assert 0.0 <= categorized_txn.confidence_score <= 1.0, \
            f"Transaction {categorized_txn.id} has confidence_score out of range: {categorized_txn.confidence_score}"


@given(valid_transaction_dict())
@settings(max_examples=100)
def test_categorized_transaction_has_normalized_amount(transaction_dict):
    """
    Property 7: Categorized transaction structure (normalized amount)
    
    For any categorized transaction, it should contain a normalized
    USD amount in addition to category and confidence score.
    
    Feature: smart-budget-advisor, Property 7: Categorized transaction structure
    Validates: Requirements 2.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    # Convert date string to datetime if needed
    if isinstance(transaction_dict['date'], str):
        transaction_dict['date'] = datetime.fromisoformat(transaction_dict['date'])
    
    # Validate and categorize transaction
    validated_txn = agent.validate_transaction(transaction_dict)
    categorized_txn = agent.categorize_transaction(validated_txn)
    
    # Should have normalized_amount_usd attribute
    assert hasattr(categorized_txn, 'normalized_amount_usd'), \
        "Categorized transaction must have 'normalized_amount_usd' attribute"
    
    # Normalized amount should be a positive float
    assert isinstance(categorized_txn.normalized_amount_usd, float), \
        f"Normalized amount must be float, got {type(categorized_txn.normalized_amount_usd)}"
    assert categorized_txn.normalized_amount_usd > 0, \
        f"Normalized amount must be positive, got {categorized_txn.normalized_amount_usd}"


@given(valid_transaction_dict())
@settings(max_examples=100)
def test_categorized_transaction_preserves_original_fields(transaction_dict):
    """
    Property 7: Categorized transaction structure (field preservation)
    
    For any categorized transaction, it should preserve all original
    transaction fields in addition to new categorization fields.
    
    Feature: smart-budget-advisor, Property 7: Categorized transaction structure
    Validates: Requirements 2.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    agent = TransactionClassifierAgent(state_manager, callback_monitor)
    
    # Convert date string to datetime if needed
    if isinstance(transaction_dict['date'], str):
        transaction_dict['date'] = datetime.fromisoformat(transaction_dict['date'])
    
    # Validate and categorize transaction
    validated_txn = agent.validate_transaction(transaction_dict)
    categorized_txn = agent.categorize_transaction(validated_txn)
    
    # Should preserve all original fields
    assert categorized_txn.id == transaction_dict['id'], \
        "ID should be preserved"
    assert categorized_txn.description == transaction_dict['description'], \
        "Description should be preserved"
    assert abs(categorized_txn.amount - transaction_dict['amount']) < 0.01, \
        "Amount should be preserved"
    assert categorized_txn.currency.value == transaction_dict['currency'], \
        "Currency should be preserved"
    
    # Should have new categorization fields
    assert hasattr(categorized_txn, 'category'), \
        "Should have category field"
    assert hasattr(categorized_txn, 'confidence_score'), \
        "Should have confidence_score field"
    assert hasattr(categorized_txn, 'normalized_amount_usd'), \
        "Should have normalized_amount_usd field"
