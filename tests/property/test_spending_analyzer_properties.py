"""Property-based tests for Spending Analyzer Agent.

Feature: smart-budget-advisor
Validates aggregation, statistics, anomaly detection, and analysis properties.
"""

import pytest
from hypothesis import given, strategies as st, settings, assume, HealthCheck
from datetime import datetime, timedelta
from typing import List

from src.agents.spending_analyzer import SpendingAnalyzerAgent
from src.utils import StateManager, CallbackMonitor, A2AProtocolHandler
from src.tools.mcp_tools import VisualizationTool
from src.models import (
    CategorizedTransaction,
    Currency,
    TransactionCategory,
    SpendingStats,
    Anomaly,
    AnalysisReport,
)


# Custom strategies for generating test data

@st.composite
def categorized_transaction(draw):
    """Generate a valid categorized transaction."""
    txn_id = f"txn_{draw(st.integers(min_value=1000, max_value=999999))}"
    date = draw(st.datetimes(
        min_value=datetime(2024, 1, 1),
        max_value=datetime(2024, 12, 31)
    ))
    description = draw(st.text(min_size=1, max_size=100, alphabet=st.characters(blacklist_categories=('Cs', 'Cc'))))
    amount = draw(st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False))
    currency = draw(st.sampled_from(list(Currency)))
    merchant = draw(st.one_of(st.none(), st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs', 'Cc')))))
    category = draw(st.sampled_from(list(TransactionCategory)))
    confidence_score = draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))
    normalized_amount_usd = draw(st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False))
    
    return CategorizedTransaction(
        id=txn_id,
        date=date,
        description=description,
        amount=amount,
        currency=currency,
        merchant=merchant,
        category=category,
        confidence_score=confidence_score,
        normalized_amount_usd=normalized_amount_usd
    )


@st.composite
def transaction_list(draw, min_size=1, max_size=50):
    """Generate a list of categorized transactions."""
    num_transactions = draw(st.integers(min_value=min_size, max_value=max_size))
    transactions = []
    
    for i in range(num_transactions):
        txn = draw(categorized_transaction())
        # Ensure unique IDs
        txn.id = f"txn_{i}_{draw(st.integers(min_value=1000, max_value=9999))}"
        transactions.append(txn)
    
    return transactions


@given(transaction_list(min_size=1, max_size=50))
@settings(max_examples=100)
def test_aggregation_correctness(transactions):
    """
    Property 10: Aggregation correctness
    
    For any set of categorized transactions, aggregating by category
    should produce totals that sum to the overall total spending.
    
    Feature: smart-budget-advisor, Property 10: Aggregation correctness
    Validates: Requirements 3.1
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Calculate statistics
    stats = agent.calculate_statistics(transactions)
    
    # Sum of category totals should equal total spending
    category_sum = sum(stats.category_totals.values())
    
    # Allow small floating point error
    assert abs(category_sum - stats.total_spending) < 0.01, \
        f"Sum of category totals ({category_sum:.2f}) should equal total spending ({stats.total_spending:.2f})"
    
    # Total spending should equal sum of all transaction amounts
    expected_total = sum(txn.normalized_amount_usd for txn in transactions)
    assert abs(stats.total_spending - expected_total) < 0.01, \
        f"Total spending ({stats.total_spending:.2f}) should equal sum of transaction amounts ({expected_total:.2f})"



@given(transaction_list(min_size=5, max_size=50))
@settings(max_examples=100)
def test_aggregation_correctness_per_category(transactions):
    """
    Property 10: Aggregation correctness (per category)
    
    For any set of transactions, the sum of amounts in each category
    should match the category total in the statistics.
    
    Feature: smart-budget-advisor, Property 10: Aggregation correctness
    Validates: Requirements 3.1
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Calculate statistics
    stats = agent.calculate_statistics(transactions)
    
    # Manually calculate expected totals per category
    expected_totals = {}
    for txn in transactions:
        if txn.category not in expected_totals:
            expected_totals[txn.category] = 0.0
        expected_totals[txn.category] += txn.normalized_amount_usd
    
    # Verify each category total matches
    for category, expected_total in expected_totals.items():
        actual_total = stats.category_totals.get(category, 0.0)
        assert abs(actual_total - expected_total) < 0.01, \
            f"Category {category.value} total mismatch: expected {expected_total:.2f}, got {actual_total:.2f}"
    
    # Verify no extra categories in stats
    for category in stats.category_totals:
        assert category in expected_totals, \
            f"Unexpected category {category.value} in statistics"


@given(transaction_list(min_size=1, max_size=50))
@settings(max_examples=100)
def test_statistical_calculation_accuracy(transactions):
    """
    Property 11: Statistical calculation accuracy
    
    For any category with N transactions totaling amount A,
    the average should equal A/N and the count should equal N.
    
    Feature: smart-budget-advisor, Property 11: Statistical calculation accuracy
    Validates: Requirements 3.2
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Calculate statistics
    stats = agent.calculate_statistics(transactions)
    
    # Group transactions by category manually
    category_groups = {}
    for txn in transactions:
        if txn.category not in category_groups:
            category_groups[txn.category] = []
        category_groups[txn.category].append(txn)
    
    # Verify statistics for each category
    for category, txns in category_groups.items():
        # Count should match
        expected_count = len(txns)
        actual_count = stats.transaction_counts.get(category, 0)
        assert actual_count == expected_count, \
            f"Category {category.value} count mismatch: expected {expected_count}, got {actual_count}"
        
        # Total should match
        expected_total = sum(t.normalized_amount_usd for t in txns)
        actual_total = stats.category_totals.get(category, 0.0)
        assert abs(actual_total - expected_total) < 0.01, \
            f"Category {category.value} total mismatch"
        
        # Average should be total / count
        expected_average = expected_total / expected_count
        actual_average = stats.category_averages.get(category, 0.0)
        assert abs(actual_average - expected_average) < 0.01, \
            f"Category {category.value} average mismatch: expected {expected_average:.2f}, got {actual_average:.2f}"


@given(transaction_list(min_size=1, max_size=50))
@settings(max_examples=100)
def test_analysis_output_structure(transactions):
    """
    Property 12: Analysis output structure
    
    For any completed spending analysis, the output should be a valid
    AnalysisReport conforming to the Pydantic schema.
    
    Feature: smart-budget-advisor, Property 12: Analysis output structure
    Validates: Requirements 3.3, 9.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Perform analysis
    report = agent.analyze(transactions)
    
    # Should be an AnalysisReport instance
    assert isinstance(report, AnalysisReport), \
        f"Report should be AnalysisReport, got {type(report)}"
    
    # Should have all required fields
    assert hasattr(report, 'stats'), "Report must have 'stats' field"
    assert hasattr(report, 'anomalies'), "Report must have 'anomalies' field"
    assert hasattr(report, 'monthly_trends'), "Report must have 'monthly_trends' field"
    assert hasattr(report, 'generated_at'), "Report must have 'generated_at' field"
    
    # Stats should be SpendingStats
    assert isinstance(report.stats, SpendingStats), \
        f"Stats should be SpendingStats, got {type(report.stats)}"
    
    # Anomalies should be a list
    assert isinstance(report.anomalies, list), \
        f"Anomalies should be list, got {type(report.anomalies)}"
    
    # Each anomaly should be an Anomaly instance
    for anomaly in report.anomalies:
        assert isinstance(anomaly, Anomaly), \
            f"Each anomaly should be Anomaly, got {type(anomaly)}"
    
    # Monthly trends should be a dict
    assert isinstance(report.monthly_trends, dict), \
        f"Monthly trends should be dict, got {type(report.monthly_trends)}"
    
    # Generated_at should be a datetime
    assert isinstance(report.generated_at, datetime), \
        f"Generated_at should be datetime, got {type(report.generated_at)}"
    
    # Report should be serializable to dict (Pydantic validation)
    report_dict = report.dict()
    assert isinstance(report_dict, dict), \
        "Report should be serializable to dict"
    
    # Should be able to reconstruct from dict
    reconstructed = AnalysisReport(**report_dict)
    assert isinstance(reconstructed, AnalysisReport), \
        "Report should be reconstructable from dict"


class MockVisualizationTool(VisualizationTool):
    """Mock visualization tool that tracks invocations."""
    
    def __init__(self):
        super().__init__()
        self.invocation_count = 0
        self.invoked_data = []
    
    def execute(self, **kwargs):
        """Track invocations and call parent."""
        self.invocation_count += 1
        self.invoked_data.append(kwargs.get('data', {}))
        return super().execute(**kwargs)


@given(transaction_list(min_size=5, max_size=50))
@settings(max_examples=100)
def test_mcp_visualization_tool_invocation(transactions):
    """
    Property 13: MCP visualization tool invocation
    
    For any spending summary generation, the visualization MCP tool
    should be invoked with valid spending data.
    
    Feature: smart-budget-advisor, Property 13: MCP visualization tool invocation
    Validates: Requirements 3.4
    """
    # Create agent with mock tool
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    mock_tool = MockVisualizationTool()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler, mock_tool)
    
    # Calculate statistics
    stats = agent.calculate_statistics(transactions)
    
    # Reset invocation count
    initial_count = mock_tool.invocation_count
    
    # Generate visualizations
    visualizations = agent.generate_visualizations(stats)
    
    # Tool should have been invoked at least once
    assert mock_tool.invocation_count > initial_count, \
        "Visualization tool should be invoked at least once"
    
    # Each invocation should have non-empty data
    for data in mock_tool.invoked_data[initial_count:]:
        assert isinstance(data, dict), \
            "Visualization data should be a dictionary"
        assert len(data) > 0, \
            "Visualization data should not be empty"
        
        # All values should be numeric
        for key, value in data.items():
            assert isinstance(value, (int, float)), \
                f"Visualization data values should be numeric, got {type(value)} for key {key}"
            assert value >= 0, \
                f"Visualization data values should be non-negative, got {value} for key {key}"


@given(transaction_list(min_size=1, max_size=50))
@settings(max_examples=100)
def test_analysis_state_propagation(transactions):
    """
    Property 14: Analysis state propagation
    
    For any completed analysis, the spending trends should be stored
    in shared state and retrievable by other agents.
    
    Feature: smart-budget-advisor, Property 14: Analysis state propagation
    Validates: Requirements 3.5, 12.3, 12.4
    """
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Perform analysis
    report = agent.analyze(transactions)
    
    # Analysis report should be stored in state
    stored_report = state_manager.get("analysis_report")
    assert stored_report is not None, \
        "Analysis report should be stored in state"
    
    # Stored report should be a dict (serialized)
    assert isinstance(stored_report, dict), \
        f"Stored report should be dict, got {type(stored_report)}"
    
    # Should be able to reconstruct AnalysisReport from stored data
    reconstructed = AnalysisReport(**stored_report)
    assert isinstance(reconstructed, AnalysisReport), \
        "Should be able to reconstruct AnalysisReport from state"
    
    # Key fields should match
    assert abs(reconstructed.stats.total_spending - report.stats.total_spending) < 0.01, \
        "Total spending should match in reconstructed report"
    assert len(reconstructed.anomalies) == len(report.anomalies), \
        "Anomaly count should match in reconstructed report"
    assert len(reconstructed.monthly_trends) == len(report.monthly_trends), \
        "Monthly trends count should match in reconstructed report"



@st.composite
def transactions_with_anomaly(draw):
    """Generate transactions with a planted anomaly."""
    # Generate base transactions in a category
    category = draw(st.sampled_from(list(TransactionCategory)))
    base_amount = draw(st.floats(min_value=50.0, max_value=200.0, allow_nan=False, allow_infinity=False))
    
    # Create 5-10 normal transactions around base amount
    num_normal = draw(st.integers(min_value=5, max_value=10))
    transactions = []
    
    for i in range(num_normal):
        # Normal transactions vary by ±20% from base
        amount = base_amount * draw(st.floats(min_value=0.8, max_value=1.2, allow_nan=False, allow_infinity=False))
        txn = CategorizedTransaction(
            id=f"txn_normal_{i}",
            date=datetime(2024, 6, draw(st.integers(min_value=1, max_value=28))),
            description=f"Normal transaction {i}",
            amount=amount,
            currency=Currency.USD,
            merchant=f"Merchant {i}",
            category=category,
            confidence_score=0.9,
            normalized_amount_usd=amount
        )
        transactions.append(txn)
    
    # Add anomalous transaction (3x the base amount)
    anomaly_amount = base_amount * 3.5
    anomaly_txn = CategorizedTransaction(
        id="txn_anomaly",
        date=datetime(2024, 6, 15),
        description="Anomalous transaction",
        amount=anomaly_amount,
        currency=Currency.USD,
        merchant="Anomaly Merchant",
        category=category,
        confidence_score=0.9,
        normalized_amount_usd=anomaly_amount
    )
    transactions.append(anomaly_txn)
    
    return transactions, anomaly_txn


@given(transactions_with_anomaly())
@settings(max_examples=100)
def test_anomaly_detection_completeness(transactions_and_anomaly):
    """
    Property 15: Anomaly detection completeness
    
    For any transaction that deviates more than 2 standard deviations
    from the category average, it should be flagged as an anomaly.
    
    Feature: smart-budget-advisor, Property 15: Anomaly detection completeness
    Validates: Requirements 4.1
    """
    transactions, planted_anomaly = transactions_and_anomaly
    
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Detect anomalies
    anomalies = agent.detect_anomalies(transactions, deviation_threshold=2.0)
    
    # Should detect at least one anomaly
    assert len(anomalies) > 0, \
        "Should detect at least one anomaly when planted anomaly is present"
    
    # The planted anomaly should be in the detected anomalies
    anomaly_ids = [a.transaction.id for a in anomalies]
    assert planted_anomaly.id in anomaly_ids, \
        f"Planted anomaly {planted_anomaly.id} should be detected"


@given(transaction_list(min_size=10, max_size=50))
@settings(max_examples=100)
def test_anomaly_detection_no_false_positives_uniform(transactions):
    """
    Property 15: Anomaly detection completeness (no false positives)
    
    For transactions with uniform amounts (no real anomalies),
    no anomalies should be detected.
    
    Feature: smart-budget-advisor, Property 15: Anomaly detection completeness
    Validates: Requirements 4.1
    """
    # Make all transactions have similar amounts (within 10% variation)
    base_amount = 100.0
    for i, txn in enumerate(transactions):
        txn.normalized_amount_usd = base_amount * (0.95 + (i % 10) * 0.01)
        txn.category = TransactionCategory.GROCERIES  # Same category
    
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Detect anomalies with standard threshold
    anomalies = agent.detect_anomalies(transactions, deviation_threshold=2.0)
    
    # Should detect no anomalies (or very few) since amounts are uniform
    assert len(anomalies) == 0, \
        f"Should not detect anomalies in uniform data, but detected {len(anomalies)}"


@given(transactions_with_anomaly())
@settings(max_examples=100)
def test_anomaly_record_structure(transactions_and_anomaly):
    """
    Property 16: Anomaly record structure
    
    For any detected anomaly, it should include the transaction,
    deviation percentage, reason, and severity level.
    
    Feature: smart-budget-advisor, Property 16: Anomaly record structure
    Validates: Requirements 4.2
    """
    transactions, _ = transactions_and_anomaly
    
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Detect anomalies
    anomalies = agent.detect_anomalies(transactions)
    
    # Check structure of each detected anomaly
    for anomaly in anomalies:
        # Should be an Anomaly instance
        assert isinstance(anomaly, Anomaly), \
            f"Anomaly should be Anomaly type, got {type(anomaly)}"
        
        # Should have transaction field
        assert hasattr(anomaly, 'transaction'), \
            "Anomaly must have 'transaction' field"
        assert isinstance(anomaly.transaction, CategorizedTransaction), \
            "Anomaly transaction should be CategorizedTransaction"
        
        # Should have deviation_percentage field
        assert hasattr(anomaly, 'deviation_percentage'), \
            "Anomaly must have 'deviation_percentage' field"
        assert isinstance(anomaly.deviation_percentage, float), \
            "Deviation percentage should be float"
        
        # Should have reason field
        assert hasattr(anomaly, 'reason'), \
            "Anomaly must have 'reason' field"
        assert isinstance(anomaly.reason, str), \
            "Reason should be string"
        assert len(anomaly.reason) > 0, \
            "Reason should not be empty"
        
        # Should have severity field
        assert hasattr(anomaly, 'severity'), \
            "Anomaly must have 'severity' field"
        assert anomaly.severity in ['low', 'medium', 'high'], \
            f"Severity should be 'low', 'medium', or 'high', got '{anomaly.severity}'"


@given(transactions_with_anomaly())
@settings(max_examples=100)
def test_anomaly_inclusion_in_output(transactions_and_anomaly):
    """
    Property 17: Anomaly inclusion in output
    
    For any analysis with detected anomalies, all flagged transactions
    should appear in the AnalysisReport.anomalies list.
    
    Feature: smart-budget-advisor, Property 17: Anomaly inclusion in output
    Validates: Requirements 4.4
    """
    transactions, planted_anomaly = transactions_and_anomaly
    
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Perform full analysis
    report = agent.analyze(transactions)
    
    # Report should have anomalies field
    assert hasattr(report, 'anomalies'), \
        "AnalysisReport must have 'anomalies' field"
    
    # Anomalies should be a list
    assert isinstance(report.anomalies, list), \
        "Anomalies should be a list"
    
    # If anomalies were detected, they should be in the report
    if len(report.anomalies) > 0:
        # Each anomaly should be an Anomaly instance
        for anomaly in report.anomalies:
            assert isinstance(anomaly, Anomaly), \
                "Each anomaly in report should be Anomaly type"
        
        # The planted anomaly should be detected
        anomaly_ids = [a.transaction.id for a in report.anomalies]
        assert planted_anomaly.id in anomaly_ids, \
            "Planted anomaly should be included in analysis report"


@given(transaction_list(min_size=1, max_size=20))
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
def test_anomaly_inclusion_in_output_empty_case(transactions):
    """
    Property 17: Anomaly inclusion in output (empty case)
    
    For any analysis with no anomalies, the anomalies list should
    be empty but present in the report.
    
    Feature: smart-budget-advisor, Property 17: Anomaly inclusion in output
    Validates: Requirements 4.4
    """
    # Make all transactions uniform to avoid anomalies
    for i, txn in enumerate(transactions):
        txn.normalized_amount_usd = 100.0
        txn.category = TransactionCategory.GROCERIES
    
    # Create agent
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    agent = SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)
    
    # Perform analysis
    report = agent.analyze(transactions)
    
    # Report should have anomalies field
    assert hasattr(report, 'anomalies'), \
        "AnalysisReport must have 'anomalies' field even when empty"
    
    # Anomalies should be a list
    assert isinstance(report.anomalies, list), \
        "Anomalies should be a list"
    
    # Should be empty or very small
    assert len(report.anomalies) == 0, \
        "Should have no anomalies for uniform data"
