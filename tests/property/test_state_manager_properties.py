"""Property-based tests for StateManager.

Feature: smart-budget-advisor
Validates state storage and thread-safety properties.
"""

import pytest
from hypothesis import given, strategies as st, settings
from datetime import datetime
import threading
import time

from src.utils import StateManager
from src.models import (
    Transaction,
    CategorizedTransaction,
    Currency,
    TransactionCategory,
)


# Custom strategies for generating test data
@st.composite
def valid_transaction_list(draw):
    """Generate a list of valid transactions."""
    num_transactions = draw(st.integers(min_value=1, max_value=20))
    transactions = []
    
    for i in range(num_transactions):
        transaction = Transaction(
            id=f"txn_{i}_{draw(st.integers(min_value=1000, max_value=9999))}",
            date=draw(st.datetimes(
                min_value=datetime(2020, 1, 1),
                max_value=datetime(2025, 12, 31)
            )),
            description=draw(st.text(min_size=1, max_size=100)),
            amount=draw(st.floats(min_value=0.01, max_value=10000.0)),
            currency=draw(st.sampled_from(list(Currency))),
            merchant=draw(st.one_of(st.none(), st.text(min_size=1, max_size=50))),
        )
        transactions.append(transaction)
    
    return transactions


@st.composite
def serializable_value(draw):
    """Generate serializable values for state storage."""
    return draw(st.one_of(
        st.integers(),
        st.floats(allow_nan=False, allow_infinity=False),
        st.text(),
        st.booleans(),
        st.lists(st.integers(), max_size=10),
        st.dictionaries(st.text(min_size=1, max_size=10), st.integers(), max_size=5),
    ))


@given(valid_transaction_list())
@settings(max_examples=100)
def test_state_storage_round_trip_transactions(transactions):
    """
    Property 3: State storage round-trip
    
    For any set of validated transactions stored in shared state,
    retrieving them should return equivalent transaction objects.
    
    Feature: smart-budget-advisor, Property 3: State storage round-trip
    Validates: Requirements 1.4, 12.1, 12.2
    """
    state_manager = StateManager()
    
    # Convert transactions to dictionaries for storage
    transaction_dicts = [t.dict() for t in transactions]
    
    # Store transactions in state
    state_manager.set("transactions", transaction_dicts)
    
    # Retrieve transactions from state
    retrieved = state_manager.get("transactions")
    
    # Should get back equivalent data
    assert retrieved is not None
    assert len(retrieved) == len(transaction_dicts)
    
    # Verify each transaction is equivalent
    for original, retrieved_dict in zip(transaction_dicts, retrieved):
        assert original["id"] == retrieved_dict["id"]
        assert original["description"] == retrieved_dict["description"]
        assert original["amount"] == retrieved_dict["amount"]
        assert original["currency"] == retrieved_dict["currency"]
        assert original["merchant"] == retrieved_dict["merchant"]
    
    # Verify retrieved data is a copy (not the same object)
    assert retrieved is not transaction_dicts


@given(st.text(min_size=1, max_size=50), serializable_value())
@settings(max_examples=100)
def test_state_storage_round_trip_generic(key, value):
    """
    Property 3: State storage round-trip (generic values)
    
    For any serializable value stored in state, retrieving it should
    return an equivalent value.
    
    Feature: smart-budget-advisor, Property 3: State storage round-trip
    Validates: Requirements 1.4, 12.1, 12.2
    """
    state_manager = StateManager()
    
    # Store value in state
    state_manager.set(key, value)
    
    # Retrieve value from state
    retrieved = state_manager.get(key)
    
    # Should get back equivalent value
    assert retrieved == value
    
    # Verify it's a copy (for mutable types)
    if isinstance(value, (list, dict)):
        assert retrieved is not value


@given(st.lists(st.tuples(st.text(min_size=1, max_size=20), st.integers()), min_size=1, max_size=10, unique_by=lambda x: x[0]))
@settings(max_examples=100)
def test_state_storage_multiple_keys(key_value_pairs):
    """
    Property 3: State storage round-trip (multiple keys)
    
    For any set of key-value pairs stored in state, all should be
    retrievable with their correct values.
    
    Feature: smart-budget-advisor, Property 3: State storage round-trip
    Validates: Requirements 1.4, 12.1, 12.2
    """
    state_manager = StateManager()
    
    # Store all key-value pairs
    for key, value in key_value_pairs:
        state_manager.set(key, value)
    
    # Retrieve and verify all pairs
    for key, expected_value in key_value_pairs:
        retrieved = state_manager.get(key)
        assert retrieved == expected_value
    
    # Verify all keys are present
    stored_keys = state_manager.keys()
    expected_keys = [k for k, _ in key_value_pairs]
    assert set(stored_keys) == set(expected_keys)


@given(st.text(min_size=1, max_size=50), serializable_value(), serializable_value())
@settings(max_examples=100)
def test_state_update_round_trip(key, initial_value, updated_value):
    """
    Property 3: State storage round-trip (updates)
    
    For any value updated in state, retrieving it should return
    the updated value, not the original.
    
    Feature: smart-budget-advisor, Property 3: State storage round-trip
    Validates: Requirements 1.4, 12.1, 12.2, 12.3
    """
    state_manager = StateManager()
    
    # Store initial value
    state_manager.set(key, initial_value)
    
    # Update the value
    state_manager.update(key, updated_value)
    
    # Retrieve should return updated value
    retrieved = state_manager.get(key)
    assert retrieved == updated_value
    assert retrieved != initial_value or initial_value == updated_value


@given(st.text(min_size=1, max_size=50), serializable_value())
@settings(max_examples=100)
def test_state_isolation_from_external_modifications(key, value):
    """
    Property 3: State storage round-trip (isolation)
    
    For any mutable value stored in state, external modifications
    to the original should not affect the stored value.
    
    Feature: smart-budget-advisor, Property 3: State storage round-trip
    Validates: Requirements 1.4, 12.1, 12.2
    """
    state_manager = StateManager()
    
    # Store value
    state_manager.set(key, value)
    
    # For mutable types, modify the original
    if isinstance(value, list) and len(value) > 0:
        original_length = len(value)
        value.append(999)
        
        # Retrieved value should not be affected
        retrieved = state_manager.get(key)
        assert len(retrieved) == original_length
        assert 999 not in retrieved
    
    elif isinstance(value, dict) and len(value) > 0:
        value["__modified__"] = True
        
        # Retrieved value should not be affected
        retrieved = state_manager.get(key)
        assert "__modified__" not in retrieved


@given(st.lists(st.tuples(st.text(min_size=1, max_size=20), st.integers()), min_size=5, max_size=20, unique_by=lambda x: x[0]))
@settings(max_examples=50)
def test_thread_safe_state_access(key_value_pairs):
    """
    Property 35: Thread-safe state access
    
    For any concurrent state updates from multiple threads,
    no data corruption should occur.
    
    Feature: smart-budget-advisor, Property 35: Thread-safe state access
    Validates: Requirements 12.5
    """
    state_manager = StateManager()
    errors = []
    
    def writer_thread(key, value):
        """Thread function to write to state."""
        try:
            state_manager.set(key, value)
            # Verify immediate read
            retrieved = state_manager.get(key)
            if retrieved != value:
                errors.append(f"Write-read mismatch for key {key}")
        except Exception as e:
            errors.append(f"Writer error: {str(e)}")
    
    def reader_thread(key, expected_value):
        """Thread function to read from state."""
        try:
            # Wait a bit to ensure writer has written
            time.sleep(0.001)
            retrieved = state_manager.get(key)
            if retrieved is not None and retrieved != expected_value:
                errors.append(f"Read mismatch for key {key}")
        except Exception as e:
            errors.append(f"Reader error: {str(e)}")
    
    # Create threads for concurrent access
    threads = []
    
    # Create writer threads
    for key, value in key_value_pairs:
        t = threading.Thread(target=writer_thread, args=(key, value))
        threads.append(t)
    
    # Create reader threads
    for key, value in key_value_pairs:
        t = threading.Thread(target=reader_thread, args=(key, value))
        threads.append(t)
    
    # Start all threads
    for t in threads:
        t.start()
    
    # Wait for all threads to complete
    for t in threads:
        t.join(timeout=5.0)
    
    # No errors should have occurred
    assert len(errors) == 0, f"Thread safety violations: {errors}"
    
    # Verify all data was stored correctly
    for key, expected_value in key_value_pairs:
        retrieved = state_manager.get(key)
        assert retrieved == expected_value, f"Final state corrupted for key {key}"


@given(st.lists(st.tuples(st.text(min_size=1, max_size=20), st.integers()), min_size=3, max_size=10, unique_by=lambda x: x[0]))
@settings(max_examples=50)
def test_concurrent_updates_no_corruption(key_value_pairs):
    """
    Property 35: Thread-safe state access (concurrent updates)
    
    For any concurrent updates to the same keys from multiple threads,
    the final state should contain valid data without corruption.
    
    Feature: smart-budget-advisor, Property 35: Thread-safe state access
    Validates: Requirements 12.5
    """
    state_manager = StateManager()
    errors = []
    
    # Pre-populate state
    for key, value in key_value_pairs:
        state_manager.set(key, value)
    
    def updater_thread(key, new_value):
        """Thread function to update state."""
        try:
            state_manager.update(key, new_value)
        except Exception as e:
            errors.append(f"Update error for key {key}: {str(e)}")
    
    # Create multiple updater threads for each key
    threads = []
    update_values = {}
    
    for key, _ in key_value_pairs:
        # Each key gets updated by 3 threads with different values
        for i in range(3):
            new_value = i * 1000
            t = threading.Thread(target=updater_thread, args=(key, new_value))
            threads.append(t)
            update_values[key] = new_value  # Track last update value
    
    # Start all threads
    for t in threads:
        t.start()
    
    # Wait for all threads to complete
    for t in threads:
        t.join(timeout=5.0)
    
    # No errors should have occurred
    assert len(errors) == 0, f"Thread safety violations: {errors}"
    
    # Verify state is not corrupted (all keys should have valid integer values)
    for key, _ in key_value_pairs:
        retrieved = state_manager.get(key)
        assert isinstance(retrieved, int), f"State corrupted for key {key}: {retrieved}"
        # Value should be one of the update values (0, 1000, or 2000)
        assert retrieved in [0, 1000, 2000], f"Unexpected value for key {key}: {retrieved}"


@given(st.text(min_size=1, max_size=50), st.lists(st.integers(), min_size=1, max_size=10))
@settings(max_examples=50)
def test_concurrent_reads_consistency(key, value):
    """
    Property 35: Thread-safe state access (concurrent reads)
    
    For any value in state, concurrent reads from multiple threads
    should all return the same consistent value.
    
    Feature: smart-budget-advisor, Property 35: Thread-safe state access
    Validates: Requirements 12.5
    """
    state_manager = StateManager()
    state_manager.set(key, value)
    
    results = []
    errors = []
    
    def reader_thread():
        """Thread function to read from state."""
        try:
            retrieved = state_manager.get(key)
            results.append(retrieved)
        except Exception as e:
            errors.append(f"Reader error: {str(e)}")
    
    # Create multiple reader threads
    threads = []
    num_readers = 10
    
    for _ in range(num_readers):
        t = threading.Thread(target=reader_thread)
        threads.append(t)
    
    # Start all threads
    for t in threads:
        t.start()
    
    # Wait for all threads to complete
    for t in threads:
        t.join(timeout=5.0)
    
    # No errors should have occurred
    assert len(errors) == 0, f"Thread safety violations: {errors}"
    
    # All reads should return the same value
    assert len(results) == num_readers
    for result in results:
        assert result == value, f"Inconsistent read: expected {value}, got {result}"
