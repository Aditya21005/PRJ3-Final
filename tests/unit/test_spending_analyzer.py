"""Unit tests for Spending Analyzer Agent.

Tests specific examples and edge cases for spending analysis functionality.
"""

import pytest
from datetime import datetime
from src.agents.spending_analyzer import SpendingAnalyzerAgent
from src.utils import StateManager, CallbackMonitor, A2AProtocolHandler
from src.models import (
    CategorizedTransaction,
    Currency,
    TransactionCategory,
    SpendingStats,
    Anomaly,
)


@pytest.fixture
def agent():
    """Create a Spending Analyzer Agent for testing."""
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    return SpendingAnalyzerAgent(state_manager, callback_monitor, a2a_handler)


@pytest.fixture
def sample_transactions():
    """Create sample transactions for testing."""
    return [
        CategorizedTransaction(
            id="txn_001",
            date=datetime(2024, 6, 1),
            description="Grocery Store",
            amount=150.0,
            currency=Currency.USD,
            merchant="Whole Foods",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.95,
            normalized_amount_usd=150.0
        ),
        CategorizedTransaction(
            id="txn_002",
            date=datetime(2024, 6, 5),
            description="Restaurant",
            amount=75.0,
            currency=Currency.USD,
            merchant="Italian Bistro",
            category=TransactionCategory.DINING,
            confidence_score=0.90,
            normalized_amount_usd=75.0
        ),
        CategorizedTransaction(
            id="txn_003",
            date=datetime(2024, 6, 10),
            description="Grocery Store",
            amount=120.0,
            currency=Currency.USD,
            merchant="Trader Joe's",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.92,
            normalized_amount_usd=120.0
        ),
        CategorizedTransaction(
            id="txn_004",
            date=datetime(2024, 6, 15),
            description="Gas Station",
            amount=60.0,
            currency=Currency.USD,
            merchant="Shell",
            category=TransactionCategory.TRANSPORTATION,
            confidence_score=0.88,
            normalized_amount_usd=60.0
        ),
        CategorizedTransaction(
            id="txn_005",
            date=datetime(2024, 6, 20),
            description="Movie Theater",
            amount=45.0,
            currency=Currency.USD,
            merchant="AMC",
            category=TransactionCategory.ENTERTAINMENT,
            confidence_score=0.93,
            normalized_amount_usd=45.0
        ),
    ]


def test_aggregation_with_known_transaction_set(agent, sample_transactions):
    """Test aggregation with a known set of transactions."""
    # Calculate statistics
    stats = agent.calculate_statistics(sample_transactions)
    
    # Verify total spending
    expected_total = 150.0 + 75.0 + 120.0 + 60.0 + 45.0
    assert abs(stats.total_spending - expected_total) < 0.01
    
    # Verify category totals
    assert abs(stats.category_totals[TransactionCategory.GROCERIES] - 270.0) < 0.01
    assert abs(stats.category_totals[TransactionCategory.DINING] - 75.0) < 0.01
    assert abs(stats.category_totals[TransactionCategory.TRANSPORTATION] - 60.0) < 0.01
    assert abs(stats.category_totals[TransactionCategory.ENTERTAINMENT] - 45.0) < 0.01
    
    # Verify transaction counts
    assert stats.transaction_counts[TransactionCategory.GROCERIES] == 2
    assert stats.transaction_counts[TransactionCategory.DINING] == 1
    assert stats.transaction_counts[TransactionCategory.TRANSPORTATION] == 1
    assert stats.transaction_counts[TransactionCategory.ENTERTAINMENT] == 1


def test_statistics_calculation_with_sample_data(agent, sample_transactions):
    """Test statistics calculation with sample data."""
    stats = agent.calculate_statistics(sample_transactions)
    
    # Verify category averages
    groceries_avg = (150.0 + 120.0) / 2
    assert abs(stats.category_averages[TransactionCategory.GROCERIES] - groceries_avg) < 0.01
    
    dining_avg = 75.0
    assert abs(stats.category_averages[TransactionCategory.DINING] - dining_avg) < 0.01
    
    # Verify top merchants
    assert len(stats.top_merchants) > 0
    # Whole Foods should be in top merchants
    merchant_names = [m[0] for m in stats.top_merchants]
    assert "Whole Foods" in merchant_names


def test_anomaly_detection_with_planted_anomalies(agent):
    """Test anomaly detection with planted anomalies."""
    # Create transactions with one clear anomaly
    transactions = [
        CategorizedTransaction(
            id=f"txn_{i}",
            date=datetime(2024, 6, i+1),
            description=f"Normal transaction {i}",
            amount=100.0,
            currency=Currency.USD,
            merchant=f"Merchant {i}",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.9,
            normalized_amount_usd=100.0
        )
        for i in range(10)
    ]
    
    # Add anomalous transaction (5x normal amount)
    anomaly_txn = CategorizedTransaction(
        id="txn_anomaly",
        date=datetime(2024, 6, 15),
        description="Anomalous transaction",
        amount=500.0,
        currency=Currency.USD,
        merchant="Anomaly Merchant",
        category=TransactionCategory.GROCERIES,
        confidence_score=0.9,
        normalized_amount_usd=500.0
    )
    transactions.append(anomaly_txn)
    
    # Detect anomalies
    anomalies = agent.detect_anomalies(transactions)
    
    # Should detect the anomaly
    assert len(anomalies) > 0
    anomaly_ids = [a.transaction.id for a in anomalies]
    assert "txn_anomaly" in anomaly_ids


def test_isolation_forest_detects_sudden_high_expense(agent):
    """Test Isolation Forest flags a sudden high expense with model metadata."""
    pytest.importorskip("sklearn")
    transactions = [
        CategorizedTransaction(
            id=f"txn_normal_{i}",
            date=datetime(2024, 6, i + 1),
            description=f"Normal grocery transaction {i}",
            amount=100.0 + i,
            currency=Currency.USD,
            merchant=f"Merchant {i}",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.9,
            normalized_amount_usd=100.0 + i
        )
        for i in range(12)
    ]
    transactions.append(CategorizedTransaction(
        id="txn_high_expense",
        date=datetime(2024, 6, 20),
        description="Sudden high expense like ₹10,000",
        amount=10000.0,
        currency=Currency.INR,
        merchant="High Expense Merchant",
        category=TransactionCategory.GROCERIES,
        confidence_score=0.9,
        normalized_amount_usd=10000.0
    ))

    anomalies = agent.detect_anomalies(transactions)
    high_expense = next(a for a in anomalies if a.transaction.id == "txn_high_expense")

    assert high_expense.detection_method == "isolation_forest"
    assert high_expense.anomaly_score is not None
    assert 0.0 <= high_expense.model_confidence <= 1.0
    assert "Isolation Forest" in high_expense.reason


def test_recurring_subscription_detection(agent):
    transactions = [
        CategorizedTransaction(
            id=f"spotify_{index}",
            date=datetime(2024, month, 5),
            description="Spotify subscription",
            amount=9.99,
            currency=Currency.USD,
            merchant="Spotify",
            category=TransactionCategory.ENTERTAINMENT,
            confidence_score=0.95,
            normalized_amount_usd=9.99
        )
        for index, month in enumerate([1, 2, 3], 1)
    ]

    recurring = agent.detect_recurring_transactions(transactions)

    assert len(recurring) == 1
    assert recurring[0].merchant == "Spotify"
    assert recurring[0].is_subscription is True
    assert recurring[0].frequency == "monthly"


def test_visualization_generation(agent, sample_transactions):
    """Test visualization generation."""
    # Calculate statistics
    stats = agent.calculate_statistics(sample_transactions)
    
    # Generate visualizations
    visualizations = agent.generate_visualizations(stats)
    
    # Should generate at least one visualization
    assert len(visualizations) > 0
    
    # Should have category spending visualization
    assert 'category_spending' in visualizations
    assert isinstance(visualizations['category_spending'], str)
    assert len(visualizations['category_spending']) > 0


def test_empty_transaction_list(agent):
    """Test handling of empty transaction list."""
    empty_transactions = []
    
    # Should not crash
    stats = agent.calculate_statistics(empty_transactions)
    
    # Should return valid but empty stats
    assert stats.total_spending == 0.0
    assert len(stats.category_totals) == 0
    assert len(stats.transaction_counts) == 0


def test_single_transaction(agent):
    """Test handling of single transaction."""
    single_transaction = [
        CategorizedTransaction(
            id="txn_001",
            date=datetime(2024, 6, 1),
            description="Single transaction",
            amount=100.0,
            currency=Currency.USD,
            merchant="Test Merchant",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.9,
            normalized_amount_usd=100.0
        )
    ]
    
    stats = agent.calculate_statistics(single_transaction)
    
    # Should calculate correctly
    assert abs(stats.total_spending - 100.0) < 0.01
    assert stats.transaction_counts[TransactionCategory.GROCERIES] == 1
    assert abs(stats.category_averages[TransactionCategory.GROCERIES] - 100.0) < 0.01


def test_anomaly_detection_with_insufficient_data(agent):
    """Test anomaly detection with too few transactions."""
    # Only 2 transactions - not enough for meaningful anomaly detection
    transactions = [
        CategorizedTransaction(
            id="txn_001",
            date=datetime(2024, 6, 1),
            description="Transaction 1",
            amount=100.0,
            currency=Currency.USD,
            merchant="Merchant 1",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.9,
            normalized_amount_usd=100.0
        ),
        CategorizedTransaction(
            id="txn_002",
            date=datetime(2024, 6, 2),
            description="Transaction 2",
            amount=200.0,
            currency=Currency.USD,
            merchant="Merchant 2",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.9,
            normalized_amount_usd=200.0
        ),
    ]

    # Should not crash
    anomalies = agent.detect_anomalies(transactions)

    # Should return empty or minimal anomalies
    assert isinstance(anomalies, list)



def test_anomaly_evaluation_metrics_use_ground_truth_labels(agent):
    transactions = [
        CategorizedTransaction(
            id=f"txn_{index}",
            date=datetime(2024, 6, index + 1),
            description=f"Transaction {index}",
            amount=100.0,
            currency=Currency.USD,
            merchant=f"Merchant {index}",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.9,
            normalized_amount_usd=100.0,
            is_anomaly_ground_truth=(index == 4),
        )
        for index in range(5)
    ]

    anomalies = [
        Anomaly(
            transaction=transactions[4],
            deviation_percentage=180.0,
            reason="Large spike",
            severity="high",
            detection_method="isolation_forest",
            anomaly_score=0.88,
            model_confidence=0.91,
        )
    ]

    evaluation = agent.evaluate_anomalies(transactions, anomalies)

    assert evaluation is not None
    assert evaluation.ground_truth_count == 1
    assert evaluation.predicted_count == 1
    assert evaluation.accuracy == pytest.approx(1.0)
    assert evaluation.precision == pytest.approx(1.0)
    assert evaluation.recall == pytest.approx(1.0)
    assert evaluation.f1_score == pytest.approx(1.0)



def test_stabilize_anomalies_removes_weak_low_severity_flags(agent):
    base_txn = CategorizedTransaction(
        id="txn_low",
        date=datetime(2024, 6, 1),
        description="Minor variance",
        amount=110.0,
        currency=Currency.USD,
        merchant="Merchant",
        category=TransactionCategory.GROCERIES,
        confidence_score=0.9,
        normalized_amount_usd=110.0,
    )
    strong_txn = CategorizedTransaction(
        id="txn_high",
        date=datetime(2024, 6, 2),
        description="Large variance",
        amount=500.0,
        currency=Currency.USD,
        merchant="Merchant",
        category=TransactionCategory.GROCERIES,
        confidence_score=0.9,
        normalized_amount_usd=500.0,
    )

    anomalies = [
        Anomaly(
            transaction=base_txn,
            deviation_percentage=20.0,
            reason="Weak low anomaly",
            severity="low",
            detection_method="statistical_deviation",
            anomaly_score=2.1,
            model_confidence=0.4,
        ),
        Anomaly(
            transaction=strong_txn,
            deviation_percentage=160.0,
            reason="Strong anomaly",
            severity="high",
            detection_method="isolation_forest",
            anomaly_score=0.86,
            model_confidence=0.93,
        ),
    ]

    stabilized = agent._stabilize_anomalies(anomalies)

    assert [anomaly.transaction.id for anomaly in stabilized] == ["txn_high"]



def test_analyze_attaches_anomaly_evaluation(agent):
    transactions = [
        CategorizedTransaction(
            id=f"txn_{i}",
            date=datetime(2024, 6, i + 1),
            description=f"Normal transaction {i}",
            amount=100.0,
            currency=Currency.USD,
            merchant=f"Merchant {i}",
            category=TransactionCategory.GROCERIES,
            confidence_score=0.9,
            normalized_amount_usd=100.0,
            is_anomaly_ground_truth=False,
        )
        for i in range(10)
    ]
    anomaly_txn = CategorizedTransaction(
        id="txn_anomaly",
        date=datetime(2024, 6, 15),
        description="Anomalous transaction",
        amount=500.0,
        currency=Currency.USD,
        merchant="Anomaly Merchant",
        category=TransactionCategory.GROCERIES,
        confidence_score=0.9,
        normalized_amount_usd=500.0,
        is_anomaly_ground_truth=True,
    )
    transactions.append(anomaly_txn)

    report = agent.analyze(transactions)

    assert report.anomaly_evaluation is not None
    assert report.anomaly_evaluation.ground_truth_count == 1
    assert report.anomaly_evaluation.predicted_count >= 1
    assert 0.0 <= report.anomaly_evaluation.accuracy <= 1.0
    assert 0.0 <= report.anomaly_evaluation.precision <= 1.0
    assert 0.0 <= report.anomaly_evaluation.recall <= 1.0
    assert 0.0 <= report.anomaly_evaluation.f1_score <= 1.0



def test_benchmark_dataset_anomaly_count_is_stabilized(agent):
    import csv
    from pathlib import Path

    dataset_path = Path(__file__).resolve().parents[2] / "temp" / "perfect_transactions.csv"
    transactions = []

    with open(dataset_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            category = row['category']
            if category == 'Food':
                mapped_category = TransactionCategory.DINING
            elif category == 'Travel':
                mapped_category = TransactionCategory.TRANSPORTATION
            else:
                mapped_category = TransactionCategory(category)

            transactions.append(CategorizedTransaction(
                id=row['id'],
                date=datetime.fromisoformat(row['date']),
                description=row['merchant'],
                amount=float(row['amount']),
                currency=Currency(row['currency']),
                merchant=row['merchant'],
                category=mapped_category,
                confidence_score=0.95,
                normalized_amount_usd=float(row['amount']) * (0.012 if row['currency'] == 'INR' else 1.0),
                is_anomaly_ground_truth=bool(int(row['is_anomaly'])),
            ))

    anomalies = agent.detect_anomalies(transactions)

    assert 10 <= len(anomalies) <= 20
    assert all(anomaly.severity in {'high', 'medium', 'low'} for anomaly in anomalies)
    assert all(anomaly.model_confidence >= 0.0 for anomaly in anomalies)

    evaluation = agent.evaluate_anomalies(transactions, anomalies)
    assert evaluation is not None
    assert evaluation.ground_truth_count == 15
    assert evaluation.predicted_count == len(anomalies)
    assert 0.0 <= evaluation.accuracy <= 1.0
    assert 0.0 <= evaluation.precision <= 1.0
    assert 0.0 <= evaluation.recall <= 1.0
    assert 0.0 <= evaluation.f1_score <= 1.0
    assert evaluation.false_positives >= 0
    assert evaluation.false_negatives >= 0

    assert len(anomalies) < len(transactions)

