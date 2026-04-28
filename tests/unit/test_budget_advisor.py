"""Unit tests for Budget Advisor Agent.

Tests specific examples and edge cases for budget recommendations
and forecasting functionality.
"""

import pytest
from datetime import datetime, timedelta

from src.agents.budget_advisor import BudgetAdvisorAgent, LSTMExpensePredictor, SmartRecommendationModel
from src.models.financial_models import (
    AnalysisReport,
    SpendingStats,
    Anomaly,
    CategorizedTransaction,
    TransactionCategory,
    Currency,
    BudgetAlert,
)
from src.utils.state_manager import StateManager
from src.utils.callback_monitor import CallbackMonitor
from src.utils.a2a_protocol import A2AProtocolHandler


@pytest.fixture
def agent():
    """Create a Budget Advisor Agent for testing."""
    state_manager = StateManager()
    callback_monitor = CallbackMonitor()
    a2a_handler = A2AProtocolHandler()
    return BudgetAdvisorAgent(state_manager, callback_monitor, a2a_handler)


@pytest.fixture
def sample_analysis():
    """Create a sample analysis report for testing."""
    period_start = datetime.now() - timedelta(days=30)
    period_end = datetime.now()
    
    stats = SpendingStats(
        period_start=period_start,
        period_end=period_end,
        total_spending=2500.0,
        category_totals={
            TransactionCategory.GROCERIES: 600.0,
            TransactionCategory.DINING: 400.0,
            TransactionCategory.TRANSPORTATION: 300.0,
            TransactionCategory.ENTERTAINMENT: 200.0,
            TransactionCategory.UTILITIES: 500.0,
            TransactionCategory.SHOPPING: 500.0,
        },
        category_averages={
            TransactionCategory.GROCERIES: 60.0,
            TransactionCategory.DINING: 40.0,
            TransactionCategory.TRANSPORTATION: 30.0,
            TransactionCategory.ENTERTAINMENT: 20.0,
            TransactionCategory.UTILITIES: 50.0,
            TransactionCategory.SHOPPING: 50.0,
        },
        transaction_counts={
            TransactionCategory.GROCERIES: 10,
            TransactionCategory.DINING: 10,
            TransactionCategory.TRANSPORTATION: 10,
            TransactionCategory.ENTERTAINMENT: 10,
            TransactionCategory.UTILITIES: 10,
            TransactionCategory.SHOPPING: 10,
        },
        top_merchants=[("Walmart", 300.0), ("Starbucks", 200.0)]
    )
    
    return AnalysisReport(
        stats=stats,
        anomalies=[],
        monthly_trends={},
        generated_at=datetime.now()
    )


def test_budget_limit_calculation_with_sample_data(agent, sample_analysis):
    """Test budget limit calculation with known spending data.
    
    Requirements: 5.2
    """
    # Analyze patterns
    patterns = agent.analyze_patterns(sample_analysis)
    
    # Calculate budget limits
    budget_limits = agent.calculate_budget_limits(patterns)
    
    # Verify limits are calculated for all categories
    assert len(budget_limits) == 6
    
    # Verify high-spending categories get reduced limits
    # Groceries is 24% of total (600/2500), should get reduction
    assert budget_limits[TransactionCategory.GROCERIES] < 600.0
    
    # Verify all limits are positive
    for limit in budget_limits.values():
        assert limit > 0


def test_recommendation_generation(agent, sample_analysis):
    """Test recommendation generation with sample data.

    Requirements: 5.3
    """
    # Analyze patterns and calculate limits
    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns)

    # Generate recommendations
    recommendations = agent.generate_recommendations(patterns, budget_limits)

    # Should have recommendations for categories with savings potential
    assert len(recommendations) > 0

    # Each recommendation should have required fields
    for rec in recommendations:
        assert rec.category in TransactionCategory
        assert rec.current_spending > 0
        assert rec.recommended_limit > 0
        assert rec.potential_savings >= 0
        assert len(rec.action_items) > 0
        assert rec.priority in ["high", "medium", "low"]


def test_budget_limits_use_monthly_salary(agent, sample_analysis):
    patterns = agent.analyze_patterns(sample_analysis)

    limits_without_salary = agent.calculate_budget_limits(patterns)
    limits_with_salary = agent.calculate_budget_limits(patterns, monthly_salary_usd=3000.0)

    assert limits_with_salary[TransactionCategory.DINING] == pytest.approx(240.0)
    assert limits_with_salary[TransactionCategory.GROCERIES] == pytest.approx(300.0)
    assert limits_with_salary[TransactionCategory.DINING] < limits_without_salary[TransactionCategory.DINING]


def test_budget_alerts_include_salary_usage(agent, sample_analysis):
    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns, monthly_salary_usd=3000.0)

    alerts = agent.generate_budget_alerts(patterns, budget_limits, monthly_salary_usd=3000.0)
    dining_alert = next(alert for alert in alerts if alert.category == TransactionCategory.DINING)

    assert dining_alert.salary_usage_percentage == pytest.approx(13.33, rel=0.01)
    assert dining_alert.salary_budget_ratio == pytest.approx(0.08)
    assert dining_alert.salary_budget_limit == pytest.approx(240.0)
    assert "salary" in dining_alert.message


def test_recommendations_include_salary_usage_action(agent, sample_analysis):
    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns, monthly_salary_usd=3000.0)

    recommendations = agent.generate_recommendations(
        patterns,
        budget_limits,
        monthly_salary_usd=3000.0
    )
    dining_rec = next(rec for rec in recommendations if rec.category == TransactionCategory.DINING)

    assert dining_rec.recommended_limit == pytest.approx(240.0)
    assert any("uses 13.3% of salary" in item for item in dining_rec.action_items)


def test_calculate_potential_savings_returns_total_breakdown_and_display(agent, sample_analysis):
    sample_analysis.anomalies = [
        Anomaly(
            transaction=CategorizedTransaction(
                id="txn_dining_anomaly",
                date=datetime.now(),
                description="Late-night dinner",
                amount=120.0,
                currency=Currency.USD,
                merchant="Restaurant",
                category=TransactionCategory.DINING,
                confidence_score=0.9,
                normalized_amount_usd=120.0,
            ),
            deviation_percentage=80.0,
            reason="Unusually high dining expense",
            severity="high",
        )
    ]

    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns, monthly_salary_usd=3000.0)
    budget_alerts = [
        BudgetAlert(
            category=TransactionCategory.DINING,
            current_spending=400.0,
            limit=280.0,
            overage=120.0,
            usage_percentage=142.86,
            severity="over_budget",
            message="Dining is over budget.",
            category_target=240.0,
        ),
        BudgetAlert(
            category=TransactionCategory.SHOPPING,
            current_spending=500.0,
            limit=420.0,
            overage=80.0,
            usage_percentage=119.05,
            severity="over_budget",
            message="Shopping is over budget.",
            category_target=180.0,
        ),
        BudgetAlert(
            category=TransactionCategory.GROCERIES,
            current_spending=600.0,
            limit=480.0,
            overage=120.0,
            usage_percentage=125.0,
            severity="over_budget",
            message="Groceries is over budget.",
            category_target=300.0,
        ),
    ]

    savings = agent.calculate_potential_savings(
        sample_analysis,
        patterns,
        budget_limits,
        budget_alerts,
        output_currency="USD",
    )

    assert savings["total_potential_savings"] == pytest.approx(480.0)
    assert savings["breakdown_per_category"][TransactionCategory.DINING] == pytest.approx(160.0)
    assert savings["breakdown_per_category"][TransactionCategory.SHOPPING] == pytest.approx(320.0)
    assert TransactionCategory.GROCERIES not in savings["breakdown_per_category"]
    assert savings["display_total_potential_savings"] == "$480.00"
    assert savings["display_breakdown_per_category"][TransactionCategory.DINING] == "$160.00"
    assert savings["currency"] == "USD"


def test_calculate_potential_savings_excludes_essential_and_low_deviation_anomalies(agent, sample_analysis):
    sample_analysis.anomalies = [
        Anomaly(
            transaction=CategorizedTransaction(
                id="txn_utilities_anomaly",
                date=datetime.now(),
                description="Unexpected utility bill",
                amount=90.0,
                currency=Currency.USD,
                merchant="Utility Provider",
                category=TransactionCategory.UTILITIES,
                confidence_score=0.9,
                normalized_amount_usd=90.0,
            ),
            deviation_percentage=75.0,
            reason="Utility spike",
            severity="high",
        ),
        Anomaly(
            transaction=CategorizedTransaction(
                id="txn_low_dev_dining",
                date=datetime.now(),
                description="Small dining variance",
                amount=50.0,
                currency=Currency.USD,
                merchant="Cafe",
                category=TransactionCategory.DINING,
                confidence_score=0.8,
                normalized_amount_usd=50.0,
            ),
            deviation_percentage=30.0,
            reason="Low deviation dining variance",
            severity="medium",
        ),
    ]

    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns)
    budget_alerts = [
        BudgetAlert(
            category=TransactionCategory.UTILITIES,
            current_spending=500.0,
            limit=450.0,
            overage=50.0,
            usage_percentage=111.11,
            severity="over_budget",
            message="Utilities is over budget.",
            category_target=450.0,
        ),
        BudgetAlert(
            category=TransactionCategory.DINING,
            current_spending=400.0,
            limit=340.0,
            overage=60.0,
            usage_percentage=117.65,
            severity="over_budget",
            message="Dining is over budget.",
            category_target=340.0,
        )
    ]

    savings = agent.calculate_potential_savings(
        sample_analysis,
        patterns,
        budget_limits,
        budget_alerts,
        output_currency="USD",
    )

    assert TransactionCategory.UTILITIES not in savings["breakdown_per_category"]
    assert savings["breakdown_per_category"][TransactionCategory.DINING] == pytest.approx(60.0)
    assert savings["total_potential_savings"] == pytest.approx(60.0)


def test_calculate_potential_savings_formats_inr_display(agent, sample_analysis):
    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns, monthly_salary_usd=3000.0, output_currency="INR")
    budget_alerts = [
        BudgetAlert(
            category=TransactionCategory.DINING,
            current_spending=400.0,
            limit=280.0,
            overage=120.0,
            usage_percentage=142.86,
            severity="over_budget",
            message="Dining is over budget.",
            category_target=240.0,
        )
    ]

    savings = agent.calculate_potential_savings(
        sample_analysis,
        patterns,
        budget_limits,
        budget_alerts,
        output_currency="INR",
    )

    assert savings["display_total_potential_savings"].startswith("₹")
    assert savings["display_breakdown_per_category"][TransactionCategory.DINING].startswith("₹")
    assert savings["currency"] == "INR"


def test_generate_regional_recommendations_prioritizes_overspending_then_anomalies_then_trends(agent, sample_analysis):
    sample_analysis.anomalies = [
        Anomaly(
            transaction=CategorizedTransaction(
                id="txn_high_confidence",
                date=datetime(2026, 4, 15, 23, 10),
                description="Large dinner order",
                amount=140.0,
                currency=Currency.USD,
                merchant="Starbucks",
                category=TransactionCategory.DINING,
                confidence_score=0.9,
                normalized_amount_usd=140.0,
            ),
            deviation_percentage=72.0,
            reason="High dining spike",
            severity="high",
            anomaly_score=0.82,
        ),
        Anomaly(
            transaction=CategorizedTransaction(
                id="txn_low_confidence",
                date=datetime(2026, 4, 16, 14, 0),
                description="Minor grocery variance",
                amount=40.0,
                currency=Currency.USD,
                merchant="Whole Foods",
                category=TransactionCategory.GROCERIES,
                confidence_score=0.7,
                normalized_amount_usd=40.0,
            ),
            deviation_percentage=18.0,
            reason="Small grocery variance",
            severity="medium",
            anomaly_score=0.45,
        ),
    ]
    sample_analysis.monthly_trends = {
        "2026-01": {TransactionCategory.DINING: 320.0, TransactionCategory.GROCERIES: 650.0},
        "2026-02": {TransactionCategory.DINING: 360.0, TransactionCategory.GROCERIES: 600.0},
        "2026-03": {TransactionCategory.DINING: 420.0, TransactionCategory.GROCERIES: 540.0},
    }

    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns, monthly_salary_usd=3000.0, output_currency="USD")
    smart_predictions = agent.smart_model.predict_for_analysis(sample_analysis)

    recommendations = agent.generate_regional_recommendations(
        sample_analysis,
        patterns,
        budget_limits,
        smart_predictions,
        output_currency="USD",
        monthly_salary_usd=3000.0,
    )

    assert 3 <= len(recommendations) <= 5
    assert recommendations[0].title == "Over budget: Utilities"
    assert recommendations[1].title == "Over budget: Groceries"
    assert any(rec.title == "Anomaly alert: Dining" for rec in recommendations)
    assert any(rec.title == "Trend warning: Dining" for rec in recommendations)
    assert all("GROCERIES" not in rec.title.upper() or "Anomaly" not in rec.title for rec in recommendations)

    anomaly_rec = next(rec for rec in recommendations if rec.title == "Anomaly alert: Dining")
    assert anomaly_rec.confidence == pytest.approx(0.82)
    assert "takeout and coffee" in anomaly_rec.description
    assert "impulse spending" in anomaly_rec.description


def test_generate_regional_recommendations_uses_india_specific_guidance(agent, sample_analysis):
    sample_analysis.anomalies = [
        Anomaly(
            transaction=CategorizedTransaction(
                id="txn_india_transport",
                date=datetime(2026, 4, 15, 23, 20),
                description="Late ride home",
                amount=110.0,
                currency=Currency.INR,
                merchant="Ola",
                category=TransactionCategory.TRANSPORTATION,
                confidence_score=0.92,
                normalized_amount_usd=110.0,
            ),
            deviation_percentage=60.0,
            reason="Transport anomaly",
            severity="high",
            anomaly_score=0.85,
        )
    ]

    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns, monthly_salary_usd=3000.0, output_currency="INR")
    smart_predictions = {
        TransactionCategory.TRANSPORTATION: {
            "predicted_next_month_spending": 330.0,
            "model_confidence": 0.79,
            "trend_direction": "increasing",
            "monthly_history": [250.0, 290.0, 320.0],
        }
    }

    recommendations = agent.generate_regional_recommendations(
        sample_analysis,
        patterns,
        budget_limits,
        smart_predictions,
        output_currency="INR",
        monthly_salary_usd=3000.0,
    )

    assert 3 <= len(recommendations) <= 5
    assert all(rec.region == "INR" for rec in recommendations)
    assert any("metro or bus" in rec.description for rec in recommendations)
    assert any("SIP, PPF, or RD" in rec.description for rec in recommendations)


def test_advise_returns_unified_regional_recommendations(agent, sample_analysis):
    sample_analysis.anomalies = [
        Anomaly(
            transaction=CategorizedTransaction(
                id="txn_warning",
                date=datetime(2026, 4, 15, 22, 30),
                description="Unexpected large order",
                amount=125.0,
                currency=Currency.USD,
                merchant="Amazon",
                category=TransactionCategory.SHOPPING,
                confidence_score=0.9,
                normalized_amount_usd=125.0,
            ),
            deviation_percentage=65.0,
            reason="Large shopping spike",
            severity="high",
            anomaly_score=0.81,
        )
    ]
    sample_analysis.monthly_trends = {
        "2026-01": {TransactionCategory.DINING: 100.0, TransactionCategory.GROCERIES: 600.0},
        "2026-02": {TransactionCategory.DINING: 150.0, TransactionCategory.GROCERIES: 550.0},
        "2026-03": {TransactionCategory.DINING: 220.0, TransactionCategory.GROCERIES: 500.0},
    }

    report = agent.advise(sample_analysis, monthly_salary_usd=3000.0)

    assert 3 <= len(report.regional_recommendations) <= 5
    assert any(item.title.startswith("Over budget:") for item in report.regional_recommendations)
    assert any(item.title.startswith("Anomaly alert:") for item in report.regional_recommendations)
    assert any(item.title.startswith("Trend") for item in report.regional_recommendations)


def test_forecast_with_known_seasonal_patterns(agent, sample_analysis):
    """Test forecast generation with seasonal patterns.
    
    Requirements: 6.1, 6.2
    """
    # Generate forecast
    forecast = agent.forecast_expenses(sample_analysis)
    
    # Verify forecast structure
    assert forecast.forecast_period == "Next 3 months"
    assert len(forecast.monthly_projections) == 3
    assert len(forecast.confidence_intervals) == 3
    assert len(forecast.assumptions) > 0
    
    # Verify all projections are reasonable
    for month, amount in forecast.monthly_projections.items():
        assert amount > 0
        # Should be within reasonable range of current spending
        assert 0.5 * sample_analysis.stats.total_spending <= amount <= 2.0 * sample_analysis.stats.total_spending


def test_markdown_report_formatting(agent, sample_analysis):
    """Test Markdown report formatting.

    Requirements: 5.5
    """
    # Generate components
    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns)
    recommendations = agent.generate_recommendations(patterns, budget_limits)
    forecast = agent.forecast_expenses(sample_analysis)

    # Compile report
    report = agent.compile_final_report(sample_analysis, recommendations, forecast)

    # Verify report structure
    assert "# Personal Budget and Expense Analysis Report" in report
    assert "## Executive Summary" in report
    assert "## Spending Breakdown by Category" in report
    assert "## Budget Recommendations" in report
    assert "## 3-Month Expense Forecast" in report
    assert "Prediction Model" in report
    assert "Next Month Prediction" in report

    # Verify tables are present
    assert "|" in report
    assert "---" in report

    # Verify monetary values are formatted
    assert "$" in report


def test_analyze_patterns_identifies_high_spending(agent, sample_analysis):
    """Test that analyze_patterns correctly identifies high-spending categories."""
    patterns = agent.analyze_patterns(sample_analysis)
    
    # Groceries is 24% of total spending (600/2500)
    groceries_pattern = patterns[TransactionCategory.GROCERIES]
    assert groceries_pattern['spending_percentage'] == pytest.approx(24.0, rel=0.1)
    assert groceries_pattern['has_optimization_potential'] == True


def test_seasonal_factor_calculation(agent):
    """Test seasonal adjustment factors."""
    # December should have highest factor (holiday spending)
    december_factor = agent._calculate_seasonal_factor(12)
    assert december_factor == 1.20
    
    # February should have lowest factor
    february_factor = agent._calculate_seasonal_factor(2)
    assert february_factor == 0.90
    
    # All factors should be reasonable
    for month in range(1, 13):
        factor = agent._calculate_seasonal_factor(month)
        assert 0.8 <= factor <= 1.3


def test_empty_analysis_handling(agent):
    """Test handling of empty analysis data."""
    # Create minimal analysis
    stats = SpendingStats(
        period_start=datetime.now(),
        period_end=datetime.now(),
        total_spending=0.0,
        category_totals={},
        category_averages={},
        transaction_counts={},
        top_merchants=[]
    )
    
    analysis = AnalysisReport(
        stats=stats,
        anomalies=[],
        monthly_trends={},
        generated_at=datetime.now()
    )
    
    # Should handle gracefully
    patterns = agent.analyze_patterns(analysis)
    assert len(patterns) == 0
    
    budget_limits = agent.calculate_budget_limits(patterns)
    assert len(budget_limits) == 0
    
    recommendations = agent.generate_recommendations(patterns, budget_limits)
    assert len(recommendations) == 0


def test_lstm_expense_predictor_extracts_monthly_totals_in_time_order(sample_analysis):
    """Test LSTM helper arranges historical monthly data chronologically."""
    sample_analysis.monthly_trends = {
        "2026-03": {TransactionCategory.GROCERIES: 300.0, TransactionCategory.DINING: 50.0},
        "2026-01": {TransactionCategory.GROCERIES: 100.0, TransactionCategory.DINING: 25.0},
        "2026-02": {TransactionCategory.GROCERIES: 200.0, TransactionCategory.DINING: 40.0},
    }

    predictor = LSTMExpensePredictor()

    assert predictor.monthly_totals_from_analysis(sample_analysis) == [125.0, 240.0, 350.0]


def test_forecast_report_includes_expense_prediction_metadata(agent, sample_analysis):
    """Test forecast metadata remains available with fallback prediction."""
    forecast = agent.forecast_expenses(sample_analysis)

    assert forecast.model_used in ["seasonal_trend", "seasonal_trend_fallback", "lstm_time_series"]
    assert 0.0 <= forecast.model_confidence <= 1.0
    assert forecast.next_month_prediction is not None
    assert forecast.historical_points_used == 0


def test_lstm_expense_predictor_falls_back_with_insufficient_history(sample_analysis):
    """Test LSTM predictor returns no prediction when history is insufficient."""
    sample_analysis.monthly_trends = {
        "2026-01": {TransactionCategory.GROCERIES: 100.0},
        "2026-02": {TransactionCategory.GROCERIES: 120.0},
    }

    predictor = LSTMExpensePredictor()

    assert predictor.predict(sample_analysis) is None


def test_lstm_expense_predictor_returns_projection_when_tensorflow_available(sample_analysis):
    """Test LSTM model returns projections when TensorFlow is installed."""
    pytest.importorskip("tensorflow")
    sample_analysis.monthly_trends = {
        "2025-09": {TransactionCategory.GROCERIES: 100.0},
        "2025-10": {TransactionCategory.GROCERIES: 125.0},
        "2025-11": {TransactionCategory.GROCERIES: 150.0},
        "2025-12": {TransactionCategory.GROCERIES: 175.0},
        "2026-01": {TransactionCategory.GROCERIES: 200.0},
        "2026-02": {TransactionCategory.GROCERIES: 225.0},
    }

    predictor = LSTMExpensePredictor(epochs=1)
    forecast = predictor.predict(sample_analysis)

    assert forecast is not None
    assert forecast['model_used'] == "lstm_time_series"
    assert len(forecast['projections']) == 3
    assert forecast['next_month_prediction'] == forecast['projections'][0]
    assert forecast['historical_points_used'] == 6
    assert all(amount >= 0 for amount in forecast['projections'])


def test_smart_recommendation_model_predicts_from_monthly_history(sample_analysis):
    """Test smart model predicts next-month spending from monthly history."""
    sample_analysis.monthly_trends = {
        "2026-01": {TransactionCategory.DINING: 100.0},
        "2026-02": {TransactionCategory.DINING: 150.0},
        "2026-03": {TransactionCategory.DINING: 200.0},
    }

    model = SmartRecommendationModel()
    predictions = model.predict_for_analysis(sample_analysis)
    dining_prediction = predictions[TransactionCategory.DINING]

    assert dining_prediction['predicted_next_month_spending'] == pytest.approx(250.0)
    assert dining_prediction['trend_direction'] == "increasing"
    assert dining_prediction['model_confidence'] > 0.5
    assert dining_prediction['monthly_history'] == [100.0, 150.0, 200.0]


def test_recommendations_include_smart_budget_savings_and_investment_details(agent, sample_analysis):
    """Test generated recommendations include AI details and required suggestion areas."""
    sample_analysis.monthly_trends = {
        "2026-01": {TransactionCategory.GROCERIES: 450.0},
        "2026-02": {TransactionCategory.GROCERIES: 525.0},
        "2026-03": {TransactionCategory.GROCERIES: 600.0},
    }
    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns)
    smart_predictions = agent.smart_model.predict_for_analysis(sample_analysis)

    recommendations = agent.generate_recommendations(patterns, budget_limits, smart_predictions)
    groceries_rec = next(rec for rec in recommendations if rec.category == TransactionCategory.GROCERIES)

    assert groceries_rec.smart_insight
    assert groceries_rec.predicted_next_month_spending == pytest.approx(675.0)
    assert groceries_rec.model_confidence > 0.0
    assert groceries_rec.suggestion_types == ["budget_planning", "savings", "investment"]
    assert any("Budget planning:" in item for item in groceries_rec.action_items)
    assert any("Savings:" in item for item in groceries_rec.action_items)
    assert any("Investment:" in item for item in groceries_rec.action_items)


def test_smart_recommendations_fall_back_without_monthly_history(agent, sample_analysis):
    """Test smart recommendations remain valid without monthly history."""
    patterns = agent.analyze_patterns(sample_analysis)
    budget_limits = agent.calculate_budget_limits(patterns)
    smart_predictions = agent.smart_model.predict_for_analysis(sample_analysis)

    recommendations = agent.generate_recommendations(patterns, budget_limits, smart_predictions)
    groceries_rec = next(rec for rec in recommendations if rec.category == TransactionCategory.GROCERIES)

    assert smart_predictions[TransactionCategory.GROCERIES]['monthly_history'] == []
    assert groceries_rec.predicted_next_month_spending == pytest.approx(groceries_rec.current_spending)
    assert groceries_rec.model_confidence == 0.30
    assert groceries_rec.smart_insight
    assert "budget_planning" in groceries_rec.suggestion_types
    assert "savings" in groceries_rec.suggestion_types
