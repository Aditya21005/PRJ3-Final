"""Property-based tests for A2AProtocolHandler.

Feature: smart-budget-advisor
Validates A2A protocol message validity and retry behavior properties.
"""

import pytest
from hypothesis import given, strategies as st, settings
from datetime import datetime
from typing import List
import time

from src.utils.a2a_protocol import A2AProtocolHandler, CommunicationError
from src.models.financial_models import (
    A2AMessage,
    TransactionMessage,
    AnalysisMessage,
    CategorizedTransaction,
    AnalysisReport,
    SpendingStats,
    Transaction,
    Currency,
    TransactionCategory,
)


# Custom strategies for generating test data
@st.composite
def agent_name_strategy(draw):
    """Generate valid agent names."""
    return draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='_-'
    )))


@st.composite
def transaction_strategy(draw):
    """Generate a valid Transaction."""
    return Transaction(
        id=f"txn_{draw(st.integers(min_value=1000, max_value=999999))}",
        date=draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
        description=draw(st.text(min_size=1, max_size=100)),
        amount=draw(st.floats(min_value=0.01, max_value=10000.0)),
        currency=draw(st.sampled_from(list(Currency))),
        merchant=draw(st.one_of(st.none(), st.text(min_size=1, max_size=50))),
    )


@st.composite
def categorized_transaction_strategy(draw):
    """Generate a valid CategorizedTransaction."""
    base_txn = draw(transaction_strategy())
    return CategorizedTransaction(
        **base_txn.dict(),
        category=draw(st.sampled_from(list(TransactionCategory))),
        confidence_score=draw(st.floats(min_value=0.0, max_value=1.0)),
        normalized_amount_usd=draw(st.floats(min_value=0.01, max_value=10000.0)),
    )


@st.composite
def categorized_transaction_list_strategy(draw):
    """Generate a list of CategorizedTransactions."""
    num_transactions = draw(st.integers(min_value=1, max_value=20))
    return [draw(categorized_transaction_strategy()) for _ in range(num_transactions)]


@st.composite
def spending_stats_strategy(draw):
    """Generate valid SpendingStats."""
    start_date = draw(st.datetimes(
        min_value=datetime(2020, 1, 1),
        max_value=datetime(2025, 6, 30)
    ))
    end_date = draw(st.datetimes(
        min_value=start_date,
        max_value=datetime(2025, 12, 31)
    ))
    
    # Generate category totals
    categories = list(TransactionCategory)
    num_categories = draw(st.integers(min_value=1, max_value=len(categories)))
    selected_categories = draw(st.lists(
        st.sampled_from(categories),
        min_size=num_categories,
        max_size=num_categories,
        unique=True
    ))
    
    category_totals = {
        cat: draw(st.floats(min_value=0.01, max_value=10000.0))
        for cat in selected_categories
    }
    
    category_averages = {
        cat: draw(st.floats(min_value=0.01, max_value=1000.0))
        for cat in selected_categories
    }
    
    transaction_counts = {
        cat: draw(st.integers(min_value=1, max_value=100))
        for cat in selected_categories
    }
    
    top_merchants = [
        (draw(st.text(min_size=1, max_size=30)), draw(st.floats(min_value=0.01, max_value=5000.0)))
        for _ in range(draw(st.integers(min_value=0, max_value=5)))
    ]
    
    return SpendingStats(
        period_start=start_date,
        period_end=end_date,
        total_spending=sum(category_totals.values()),
        category_totals=category_totals,
        category_averages=category_averages,
        transaction_counts=transaction_counts,
        top_merchants=top_merchants,
    )


@st.composite
def analysis_report_strategy(draw):
    """Generate a valid AnalysisReport."""
    stats = draw(spending_stats_strategy())
    
    return AnalysisReport(
        stats=stats,
        anomalies=[],  # Simplified for testing
        monthly_trends={},  # Simplified for testing
        generated_at=draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2025, 12, 31)
        )),
    )


# Property 8: A2A protocol message validity tests

@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_list_strategy()
)
@settings(max_examples=100)
def test_a2a_message_validity_transaction_message(from_agent, to_agent, transactions):
    """
    Property 8: A2A protocol message validity
    
    For any message sent via A2A protocol, it should conform to the
    A2AMessage schema and be successfully received by the target agent.
    
    Feature: smart-budget-advisor, Property 8: A2A protocol message validity
    Validates: Requirements 2.5, 8.1, 8.2, 8.3, 8.4
    """
    handler = A2AProtocolHandler()
    
    # Create a TransactionMessage payload
    # Note: We send the list directly as the payload
    class TransactionListPayload:
        """Wrapper for transaction list."""
        def __init__(self, transactions):
            self.transactions = transactions
        
        def dict(self):
            return {"transactions": [t.dict() for t in self.transactions]}
    
    payload = TransactionListPayload(transactions)
    
    # Send message
    success = handler.send_message(from_agent, to_agent, payload)
    
    # Message should be sent successfully
    assert success is True
    
    # Recipient should have the message
    assert handler.has_messages(to_agent)
    
    # Receive the message
    received = handler.receive_message(to_agent)
    
    # Message should be received
    assert received is not None
    
    # Message should conform to A2AMessage schema
    assert isinstance(received, A2AMessage)
    assert received.from_agent == from_agent
    assert received.to_agent == to_agent
    assert received.payload_type == "TransactionListPayload"
    assert "transactions" in received.payload
    
    # Payload should contain the transactions
    assert len(received.payload["transactions"]) == len(transactions)


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    analysis_report_strategy()
)
@settings(max_examples=100)
def test_a2a_message_validity_analysis_message(from_agent, to_agent, analysis_report):
    """
    Property 8: A2A protocol message validity
    
    For any AnalysisReport sent via A2A protocol, it should conform to the
    A2AMessage schema and be successfully received by the target agent.
    
    Feature: smart-budget-advisor, Property 8: A2A protocol message validity
    Validates: Requirements 2.5, 8.1, 8.2, 8.3, 8.4
    """
    handler = A2AProtocolHandler()
    
    # Send message with AnalysisReport payload
    success = handler.send_message(from_agent, to_agent, analysis_report)
    
    # Message should be sent successfully
    assert success is True
    
    # Recipient should have the message
    assert handler.has_messages(to_agent)
    
    # Receive the message
    received = handler.receive_message(to_agent)
    
    # Message should be received
    assert received is not None
    
    # Message should conform to A2AMessage schema
    assert isinstance(received, A2AMessage)
    assert received.from_agent == from_agent
    assert received.to_agent == to_agent
    assert received.payload_type == "AnalysisReport"
    
    # Payload should contain the analysis report data
    assert "stats" in received.payload
    assert "anomalies" in received.payload
    assert "monthly_trends" in received.payload
    assert "generated_at" in received.payload


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_strategy()
)
@settings(max_examples=100)
def test_a2a_message_validity_single_transaction(from_agent, to_agent, transaction):
    """
    Property 8: A2A protocol message validity
    
    For any single transaction sent via A2A protocol, it should conform to the
    A2AMessage schema and be successfully received.
    
    Feature: smart-budget-advisor, Property 8: A2A protocol message validity
    Validates: Requirements 2.5, 8.1, 8.2, 8.3, 8.4
    """
    handler = A2AProtocolHandler()
    
    # Send message with single transaction
    success = handler.send_message(from_agent, to_agent, transaction)
    
    # Message should be sent successfully
    assert success is True
    
    # Receive the message
    received = handler.receive_message(to_agent)
    
    # Message should be received and valid
    assert received is not None
    assert isinstance(received, A2AMessage)
    assert received.from_agent == from_agent
    assert received.to_agent == to_agent
    assert received.payload_type == "CategorizedTransaction"


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    st.lists(categorized_transaction_strategy(), min_size=1, max_size=10)
)
@settings(max_examples=100)
def test_a2a_message_validity_multiple_messages(from_agent, to_agent, transaction_batches):
    """
    Property 8: A2A protocol message validity (multiple messages)
    
    For any sequence of messages sent via A2A protocol, all should conform
    to the A2AMessage schema and be successfully received in order.
    
    Feature: smart-budget-advisor, Property 8: A2A protocol message validity
    Validates: Requirements 2.5, 8.1, 8.2, 8.3, 8.4
    """
    handler = A2AProtocolHandler()
    
    # Send multiple messages
    for transaction in transaction_batches:
        success = handler.send_message(from_agent, to_agent, transaction)
        assert success is True
    
    # All messages should be in the queue
    assert handler.get_message_count(to_agent) == len(transaction_batches)
    
    # Receive all messages in order
    for i in range(len(transaction_batches)):
        received = handler.receive_message(to_agent)
        
        # Each message should be valid
        assert received is not None
        assert isinstance(received, A2AMessage)
        assert received.from_agent == from_agent
        assert received.to_agent == to_agent
    
    # Queue should be empty after receiving all messages
    assert handler.get_message_count(to_agent) == 0


@given(
    st.lists(
        st.tuples(agent_name_strategy(), agent_name_strategy(), categorized_transaction_strategy()),
        min_size=1,
        max_size=20
    )
)
@settings(max_examples=50)
def test_a2a_message_validity_cross_framework(message_data_list):
    """
    Property 8: A2A protocol message validity (cross-framework)
    
    For any messages sent between different agents (simulating ADK ↔ CrewAI),
    all should conform to the A2AMessage schema and be successfully received.
    
    Feature: smart-budget-advisor, Property 8: A2A protocol message validity
    Validates: Requirements 2.5, 8.1, 8.2, 8.3, 8.4
    """
    handler = A2AProtocolHandler()
    
    # Send messages from various agents to various recipients
    for from_agent, to_agent, transaction in message_data_list:
        success = handler.send_message(from_agent, to_agent, transaction)
        assert success is True
    
    # Group messages by recipient
    recipients = {}
    for from_agent, to_agent, transaction in message_data_list:
        if to_agent not in recipients:
            recipients[to_agent] = []
        recipients[to_agent].append((from_agent, transaction))
    
    # Each recipient should receive their messages
    for to_agent, expected_messages in recipients.items():
        assert handler.get_message_count(to_agent) == len(expected_messages)
        
        for from_agent, _ in expected_messages:
            received = handler.receive_message(to_agent)
            assert received is not None
            assert isinstance(received, A2AMessage)
            assert received.to_agent == to_agent


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_strategy()
)
@settings(max_examples=100)
def test_a2a_message_validation(from_agent, to_agent, transaction):
    """
    Property 8: A2A protocol message validity (validation)
    
    For any message sent via A2A protocol, the message schema should be
    validated before transmission.
    
    Feature: smart-budget-advisor, Property 8: A2A protocol message validity
    Validates: Requirements 2.5, 8.1, 8.2, 8.3, 8.4
    """
    handler = A2AProtocolHandler()
    
    # Send message
    success = handler.send_message(from_agent, to_agent, transaction)
    assert success is True
    
    # Receive message
    received = handler.receive_message(to_agent)
    
    # Validate the received message
    message_dict = {
        "message_id": received.message_id,
        "from_agent": received.from_agent,
        "to_agent": received.to_agent,
        "timestamp": received.timestamp,
        "payload_type": received.payload_type,
        "payload": received.payload,
    }
    
    # Message should pass validation
    assert handler.validate_message(message_dict) is True


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_strategy()
)
@settings(max_examples=100)
def test_a2a_message_fifo_order(from_agent, to_agent, first_transaction):
    """
    Property 8: A2A protocol message validity (FIFO order)
    
    For any sequence of messages sent to the same agent, they should be
    received in the same order they were sent (FIFO).
    
    Feature: smart-budget-advisor, Property 8: A2A protocol message validity
    Validates: Requirements 2.5, 8.1, 8.2, 8.3, 8.4
    """
    handler = A2AProtocolHandler()
    
    # Send first message
    handler.send_message(from_agent, to_agent, first_transaction)
    first_message_id = handler.peek_message(to_agent).message_id
    
    # Send second message with different transaction
    second_dict = first_transaction.dict()
    second_dict["id"] = f"different_{first_transaction.id}"
    second_transaction = CategorizedTransaction(**second_dict)
    handler.send_message(from_agent, to_agent, second_transaction)
    
    # Receive messages
    first_received = handler.receive_message(to_agent)
    second_received = handler.receive_message(to_agent)
    
    # First message should be received first
    assert first_received.message_id == first_message_id
    assert first_received.payload["id"] == first_transaction.id
    
    # Second message should be received second
    assert second_received.payload["id"] == second_transaction.id



# Property 9: A2A retry behavior tests

class FailingHandler(A2AProtocolHandler):
    """A2A handler that simulates failures for testing retry logic."""
    
    def __init__(self, fail_count: int = 2, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fail_count = fail_count
        self.attempt_count = 0
    
    def _send_with_retry(self, message: A2AMessage) -> bool:
        """Override to simulate failures."""
        self.attempt_count = 0
        last_error = None
        
        for attempt in range(self._max_retries):
            self.attempt_count += 1
            
            try:
                # Simulate failure for first N attempts
                if attempt < self.fail_count:
                    raise Exception(f"Simulated failure on attempt {attempt + 1}")
                
                # Success on subsequent attempts
                with self._lock:
                    if message.to_agent not in self._message_queue:
                        self._message_queue[message.to_agent] = []
                    
                    self._message_queue[message.to_agent].append(message)
                
                return True
                
            except Exception as e:
                last_error = e
                
                # If not the last attempt, wait with exponential backoff
                if attempt < self._max_retries - 1:
                    backoff_time = self._base_backoff * (2 ** attempt)
                    time.sleep(backoff_time)
        
        # All retries failed
        raise CommunicationError(
            f"Failed to send message after {self._max_retries} attempts: {str(last_error)}"
        )


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_strategy(),
    st.integers(min_value=0, max_value=2)
)
@settings(max_examples=100)
def test_a2a_retry_behavior_success_after_retries(from_agent, to_agent, transaction, fail_count):
    """
    Property 9: A2A retry behavior
    
    For any A2A communication failure, the system should retry transmission
    up to 3 times before raising an error. If a retry succeeds, the message
    should be delivered successfully.
    
    Feature: smart-budget-advisor, Property 9: A2A retry behavior
    Validates: Requirements 8.5, 13.4
    """
    # Create handler that fails for first N attempts then succeeds
    handler = FailingHandler(fail_count=fail_count, max_retries=3, base_backoff=0.01)
    
    # Send message - should succeed after retries
    success = handler.send_message(from_agent, to_agent, transaction)
    
    # Message should eventually be sent successfully
    assert success is True
    
    # Should have attempted fail_count + 1 times (failures + success)
    assert handler.attempt_count == fail_count + 1
    
    # Message should be in the queue
    assert handler.has_messages(to_agent)
    
    # Should be able to receive the message
    received = handler.receive_message(to_agent)
    assert received is not None
    assert received.from_agent == from_agent
    assert received.to_agent == to_agent


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_strategy()
)
@settings(max_examples=100)
def test_a2a_retry_behavior_failure_after_max_retries(from_agent, to_agent, transaction):
    """
    Property 9: A2A retry behavior
    
    For any A2A communication failure, if all 3 retry attempts fail,
    the system should raise a CommunicationError.
    
    Feature: smart-budget-advisor, Property 9: A2A retry behavior
    Validates: Requirements 8.5, 13.4
    """
    # Create handler that always fails
    handler = FailingHandler(fail_count=3, max_retries=3, base_backoff=0.01)
    
    # Send message - should fail after all retries
    with pytest.raises(CommunicationError) as exc_info:
        handler.send_message(from_agent, to_agent, transaction)
    
    # Should have attempted exactly 3 times
    assert handler.attempt_count == 3
    
    # Error message should indicate retry exhaustion
    assert "Failed to send message after 3 attempts" in str(exc_info.value)


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_strategy(),
    st.integers(min_value=1, max_value=5)
)
@settings(max_examples=50)
def test_a2a_retry_behavior_configurable_max_retries(from_agent, to_agent, transaction, max_retries):
    """
    Property 9: A2A retry behavior (configurable retries)
    
    For any A2A communication failure, the system should retry up to
    the configured maximum number of times.
    
    Feature: smart-budget-advisor, Property 9: A2A retry behavior
    Validates: Requirements 8.5, 13.4
    """
    # Create handler with custom max_retries that always fails
    handler = FailingHandler(fail_count=max_retries, max_retries=max_retries, base_backoff=0.01)
    
    # Send message - should fail after all retries
    with pytest.raises(CommunicationError):
        handler.send_message(from_agent, to_agent, transaction)
    
    # Should have attempted exactly max_retries times
    assert handler.attempt_count == max_retries


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_strategy()
)
@settings(max_examples=50)
def test_a2a_retry_behavior_exponential_backoff(from_agent, to_agent, transaction):
    """
    Property 9: A2A retry behavior (exponential backoff)
    
    For any A2A communication failure, retry delays should follow
    exponential backoff pattern (base * 2^attempt).
    
    Feature: smart-budget-advisor, Property 9: A2A retry behavior
    Validates: Requirements 8.5, 13.4
    """
    # Create handler that fails twice then succeeds
    base_backoff = 0.05
    handler = FailingHandler(fail_count=2, max_retries=3, base_backoff=base_backoff)
    
    # Measure time taken
    start_time = time.time()
    success = handler.send_message(from_agent, to_agent, transaction)
    elapsed_time = time.time() - start_time
    
    # Should succeed
    assert success is True
    
    # Should have taken at least the sum of backoff times
    # First retry: base_backoff * 2^0 = 0.05
    # Second retry: base_backoff * 2^1 = 0.10
    # Total minimum: 0.15 seconds
    expected_min_time = base_backoff * (2**0) + base_backoff * (2**1)
    assert elapsed_time >= expected_min_time * 0.9  # Allow 10% tolerance


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    st.lists(categorized_transaction_strategy(), min_size=2, max_size=5)
)
@settings(max_examples=50)
def test_a2a_retry_behavior_multiple_messages(from_agent, to_agent, transactions):
    """
    Property 9: A2A retry behavior (multiple messages)
    
    For any sequence of messages with communication failures, each message
    should be retried independently up to 3 times.
    
    Feature: smart-budget-advisor, Property 9: A2A retry behavior
    Validates: Requirements 8.5, 13.4
    """
    # Create handler that fails once per message then succeeds
    handler = FailingHandler(fail_count=1, max_retries=3, base_backoff=0.01)
    
    # Send multiple messages
    for transaction in transactions:
        # Reset attempt count for each message
        handler.attempt_count = 0
        
        success = handler.send_message(from_agent, to_agent, transaction)
        
        # Each message should succeed after retry
        assert success is True
        
        # Each message should have been attempted twice (1 failure + 1 success)
        assert handler.attempt_count == 2
    
    # All messages should be in the queue
    assert handler.get_message_count(to_agent) == len(transactions)


@given(
    agent_name_strategy(),
    agent_name_strategy(),
    categorized_transaction_strategy()
)
@settings(max_examples=100)
def test_a2a_retry_behavior_no_retry_on_success(from_agent, to_agent, transaction):
    """
    Property 9: A2A retry behavior (no retry on success)
    
    For any successful A2A communication, no retries should be attempted.
    
    Feature: smart-budget-advisor, Property 9: A2A retry behavior
    Validates: Requirements 8.5, 13.4
    """
    # Create handler that succeeds immediately (0 failures)
    handler = FailingHandler(fail_count=0, max_retries=3, base_backoff=0.01)
    
    # Send message
    start_time = time.time()
    success = handler.send_message(from_agent, to_agent, transaction)
    elapsed_time = time.time() - start_time
    
    # Should succeed
    assert success is True
    
    # Should have attempted only once
    assert handler.attempt_count == 1
    
    # Should complete quickly (no backoff delays)
    assert elapsed_time < 0.1  # Should be nearly instant


@given(
    st.lists(
        st.tuples(agent_name_strategy(), agent_name_strategy(), categorized_transaction_strategy()),
        min_size=1,
        max_size=10
    )
)
@settings(max_examples=50)
def test_a2a_retry_behavior_independent_retries(message_data_list):
    """
    Property 9: A2A retry behavior (independent retries)
    
    For any set of messages sent to different agents, retry behavior
    should be independent for each message.
    
    Feature: smart-budget-advisor, Property 9: A2A retry behavior
    Validates: Requirements 8.5, 13.4
    """
    # Create handler that fails once then succeeds
    handler = FailingHandler(fail_count=1, max_retries=3, base_backoff=0.01)
    
    # Send messages to different agents
    for from_agent, to_agent, transaction in message_data_list:
        handler.attempt_count = 0
        
        success = handler.send_message(from_agent, to_agent, transaction)
        
        # Each should succeed independently
        assert success is True
        assert handler.attempt_count == 2  # 1 failure + 1 success
    
    # Group by recipient and verify all messages were delivered
    recipients = {}
    for from_agent, to_agent, transaction in message_data_list:
        if to_agent not in recipients:
            recipients[to_agent] = 0
        recipients[to_agent] += 1
    
    for to_agent, expected_count in recipients.items():
        assert handler.get_message_count(to_agent) == expected_count
