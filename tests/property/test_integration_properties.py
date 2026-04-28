"""Property-based tests for Investment Advisor integration with Smart Budget Advisor.

Feature: investment-advisor, Property 41: Spending data retrieval
Feature: investment-advisor, Property 45: A2A communication
Validates: Requirements 9.1, 9.5
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from datetime import datetime, timedelta
from typing import Dict, List

from src.agents.investment_advisor import InvestmentAdvisorAgent
from src.models.financial_models import (
    AnalysisReport,
    SpendingStats,
    TransactionCategory,
    Anomaly,
    Recommendation,
)
from src.models.investment_models import (
    InvestmentProfile,
    InvestmentReport,
    SavingsCapacity,
    PortfolioAllocation,
    InvestmentSuggestion,
    ActionPlan,
    ActionStep,
    ReturnProjections,
    RiskAssessment,
    MarketData,
    RiskProfile,
    InvestmentGoal,
    AssetClass,
)
from src.utils.state_manager import StateManager
from src.utils.a2a_protocol import A2AProtocolHandler


# Custom strategies for generating test data
@st.composite
def spending_stats_data(draw):
    """Generate valid spending statistics data."""
    period_start = datetime.now() - timedelta(days=30)
    period_end = datetime.now()
    
    # Generate category totals
    categories = [cat for cat in TransactionCategory if cat != TransactionCategory.INCOME]
    category_totals = {}
    category_averages = {}
    transaction_counts = {}
    
    for category in categories:
        amount = draw(st.floats(min_value=0.0, max_value=10000.0))
        count = draw(st.integers(min_value=0, max_value=100))
        category_totals[category] = amount
        category_averages[category] = amount / max(count, 1)
        transaction_counts[category] = count
    
    total_spending = sum(category_totals.values())
    
    return SpendingStats(
        period_start=period_start,
        period_end=period_end,
        total_spending=total_spending,
        category_totals=category_totals,
        category_averages=category_averages,
        transaction_counts=transaction_counts,
        top_merchants=[]
    )


@st.composite
def analysis_report_data(draw):
    """Generate valid analysis report data."""
    stats = draw(spending_stats_data())
    
    return AnalysisReport(
        stats=stats,
        anomalies=[],
        monthly_trends={},
        generated_at=datetime.now()
    )


@st.composite
def investment_report_data(draw):
    """Generate valid investment report data."""
    # Generate investment profile
    risk_tolerance = draw(st.sampled_from([RiskProfile.CONSERVATIVE, RiskProfile.MODERATE, RiskProfile.AGGRESSIVE]))
    horizon = draw(st.integers(min_value=1, max_value=40))
    income = draw(st.floats(min_value=1000.0, max_value=100000.0))
    
    profile = InvestmentProfile(
        risk_tolerance=risk_tolerance,
        investment_horizon_years=horizon,
        investment_goals=[InvestmentGoal.RETIREMENT],
        monthly_income=income,
        current_emergency_fund=0.0,
        tax_bracket="medium"
    )
    
    # Generate savings capacity
    expenses = draw(st.floats(min_value=0.0, max_value=income * 0.8))
    disposable = income - expenses
    emergency_target = expenses * 6.0
    emergency_allocation = disposable * 0.20
    investable = disposable - emergency_allocation
    
    savings_capacity = SavingsCapacity(
        monthly_income=income,
        monthly_expenses=expenses,
        disposable_income=disposable,
        emergency_fund_target=emergency_target,
        current_emergency_fund=0.0,
        emergency_fund_allocation=emergency_allocation,
        investable_amount=investable
    )
    
    # Generate portfolio allocation
    allocations = {
        AssetClass.STOCKS: 50.0,
        AssetClass.BONDS: 30.0,
        AssetClass.GOLD: 10.0,
        AssetClass.REAL_ESTATE: 10.0,
    }
    dollar_amounts = {k: (v / 100.0) * investable for k, v in allocations.items()}
    
    portfolio_allocation = PortfolioAllocation(
        allocations=allocations,
        dollar_amounts=dollar_amounts,
        total_investment=investable,
        diversification_score=0.75
    )
    
    # Generate investment suggestions
    suggestions = [
        InvestmentSuggestion(
            asset_class=AssetClass.STOCKS,
            specific_vehicle="Test Fund",
            allocation_percentage=50.0,
            dollar_amount=investable * 0.5,
            rationale="Test rationale",
            platform_recommendations=["Test Platform"],
            educational_content="Test content",
            tax_considerations="Test tax"
        )
    ]
    
    # Generate action plan
    action_plan = ActionPlan(
        steps=[
            ActionStep(
                step_number=1,
                description="Test step",
                priority="High",
                timeline="Week 1",
                resources_needed=["Test resource"],
                estimated_time="1 hour"
            )
        ],
        total_timeline="3 months",
        rebalancing_frequency="Quarterly",
        review_reminders=["Review in 3 months"]
    )
    
    # Generate return projections
    return_projections = ReturnProjections(
        investment_horizon_years=horizon,
        conservative_scenario={1: investable * 1.05},
        expected_scenario={1: investable * 1.10},
        optimistic_scenario={1: investable * 1.15},
        assumptions=["Test assumption"],
        disclaimer="Test disclaimer"
    )
    
    # Generate risk assessment
    risk_assessment = RiskAssessment(
        portfolio_volatility=15.0,
        sharpe_ratio=1.0,
        risk_level="Medium",
        horizon_risk_warning=None,
        correlation_adjusted_risk=14.0
    )
    
    # Generate market data
    market_data = [
        MarketData(
            asset_class=AssetClass.STOCKS,
            current_price=100.0,
            week_52_low=80.0,
            week_52_high=120.0,
            ytd_performance=10.0,
            trend="upward",
            volatility=18.0,
            last_updated=datetime.now()
        )
    ]
    
    return InvestmentReport(
        generated_at=datetime.now(),
        user_profile=profile,
        savings_capacity=savings_capacity,
        portfolio_allocation=portfolio_allocation,
        investment_suggestions=suggestions,
        market_data=market_data,
        return_projections=return_projections,
        risk_assessment=risk_assessment,
        action_plan=action_plan,
        educational_content={},
        glossary={}
    )


@given(analysis_report_data())
@settings(max_examples=100)
def test_spending_data_retrieval(analysis_report):
    """
    Property 41: Spending data retrieval
    For any Investment Advisor Agent execution, spending analysis data should be 
    retrieved from shared state at the start.
    
    Feature: investment-advisor, Property 41: Spending data retrieval
    Validates: Requirements 9.1
    """
    # Create state manager and store spending analysis
    state_manager = StateManager()
    state_manager.set('spending_analysis', analysis_report.dict())
    
    # Create Investment Advisor Agent
    agent = InvestmentAdvisorAgent(state_manager=state_manager)
    
    # Retrieve spending analysis
    retrieved = agent.retrieve_spending_analysis()
    
    # Should successfully retrieve the analysis
    assert retrieved is not None, "Should retrieve spending analysis from state"
    assert isinstance(retrieved, AnalysisReport), "Should return AnalysisReport object"
    
    # Verify data integrity
    assert abs(retrieved.stats.total_spending - analysis_report.stats.total_spending) < 0.01
    assert len(retrieved.stats.category_totals) == len(analysis_report.stats.category_totals)


@given(analysis_report_data())
@settings(max_examples=100)
def test_spending_data_retrieval_with_dict(analysis_report):
    """
    Property: Spending data retrieval should handle dict format.
    
    Tests that the agent can retrieve spending analysis stored as a dict
    and reconstruct it as an AnalysisReport object.
    """
    # Create state manager and store as dict
    state_manager = StateManager()
    state_manager.set('spending_analysis', analysis_report.dict())
    
    # Create Investment Advisor Agent
    agent = InvestmentAdvisorAgent(state_manager=state_manager)
    
    # Retrieve spending analysis
    retrieved = agent.retrieve_spending_analysis()
    
    # Should successfully retrieve and reconstruct
    assert retrieved is not None
    assert isinstance(retrieved, AnalysisReport)


def test_spending_data_retrieval_when_none():
    """
    Edge case: Should handle missing spending analysis gracefully.
    """
    # Create state manager without spending analysis
    state_manager = StateManager()
    
    # Create Investment Advisor Agent
    agent = InvestmentAdvisorAgent(state_manager=state_manager)
    
    # Retrieve spending analysis
    retrieved = agent.retrieve_spending_analysis()
    
    # Should return None when not available
    assert retrieved is None, "Should return None when spending analysis not in state"


def test_spending_data_retrieval_without_state_manager():
    """
    Edge case: Should handle missing state manager gracefully.
    """
    # Create Investment Advisor Agent without state manager
    agent = InvestmentAdvisorAgent(state_manager=None)
    
    # Retrieve spending analysis
    retrieved = agent.retrieve_spending_analysis()
    
    # Should return None when state manager not available
    assert retrieved is None, "Should return None when state manager not available"


@given(investment_report_data())
@settings(max_examples=100)
def test_a2a_communication(investment_report):
    """
    Property 45: A2A communication
    For any completed investment plan, recommendations should be communicated 
    to other agents via A2A protocol.
    
    Feature: investment-advisor, Property 45: A2A communication
    Validates: Requirements 9.5
    """
    # Create A2A handler
    a2a_handler = A2AProtocolHandler()
    
    # Create Investment Advisor Agent
    agent = InvestmentAdvisorAgent()
    
    # Communicate via A2A
    success = agent.communicate_via_a2a(investment_report, a2a_handler)
    
    # Should successfully communicate
    assert success, "Should successfully communicate via A2A protocol"
    
    # Verify message was sent
    assert a2a_handler.has_messages("BudgetAdvisor"), "Should have message for BudgetAdvisor"
    
    # Retrieve and verify message
    message = a2a_handler.receive_message("BudgetAdvisor")
    assert message is not None, "Should receive message"
    assert message.from_agent == "InvestmentAdvisor"
    assert message.to_agent == "BudgetAdvisor"
    assert 'savings_capacity' in message.payload
    assert 'portfolio_allocation' in message.payload


def test_a2a_communication_without_handler():
    """
    Edge case: Should handle missing A2A handler gracefully.
    """
    # Create minimal investment report
    profile = InvestmentProfile(
        risk_tolerance=RiskProfile.MODERATE,
        investment_horizon_years=10,
        investment_goals=[InvestmentGoal.RETIREMENT],
        monthly_income=5000.0,
        current_emergency_fund=0.0
    )
    
    savings_capacity = SavingsCapacity(
        monthly_income=5000.0,
        monthly_expenses=3000.0,
        disposable_income=2000.0,
        emergency_fund_target=18000.0,
        current_emergency_fund=0.0,
        emergency_fund_allocation=400.0,
        investable_amount=1600.0
    )
    
    portfolio_allocation = PortfolioAllocation(
        allocations={AssetClass.STOCKS: 50.0, AssetClass.BONDS: 30.0, AssetClass.GOLD: 10.0, AssetClass.REAL_ESTATE: 10.0},
        dollar_amounts={AssetClass.STOCKS: 800.0, AssetClass.BONDS: 480.0, AssetClass.GOLD: 160.0, AssetClass.REAL_ESTATE: 160.0},
        total_investment=1600.0,
        diversification_score=0.75
    )
    
    action_plan = ActionPlan(
        steps=[],
        total_timeline="3 months",
        rebalancing_frequency="Quarterly",
        review_reminders=[]
    )
    
    return_projections = ReturnProjections(
        investment_horizon_years=10,
        conservative_scenario={},
        expected_scenario={},
        optimistic_scenario={},
        assumptions=[],
        disclaimer=""
    )
    
    risk_assessment = RiskAssessment(
        portfolio_volatility=15.0,
        sharpe_ratio=1.0,
        risk_level="Medium",
        correlation_adjusted_risk=14.0
    )
    
    investment_report = InvestmentReport(
        generated_at=datetime.now(),
        user_profile=profile,
        savings_capacity=savings_capacity,
        portfolio_allocation=portfolio_allocation,
        investment_suggestions=[],
        market_data=[],
        return_projections=return_projections,
        risk_assessment=risk_assessment,
        action_plan=action_plan,
        educational_content={},
        glossary={}
    )
    
    # Create Investment Advisor Agent without A2A handler
    agent = InvestmentAdvisorAgent(state_manager=None)
    
    # Communicate via A2A
    success = agent.communicate_via_a2a(investment_report)
    
    # Should return False when handler not available
    assert not success, "Should return False when A2A handler not available"


@given(
    analysis_report_data(),
    st.floats(min_value=1000.0, max_value=100000.0),
    st.floats(min_value=0.0, max_value=50000.0)
)
@settings(max_examples=100)
def test_integration_workflow(analysis_report, income, current_emergency_fund):
    """
    Property: Complete integration workflow should work end-to-end.
    
    Tests that the agent can retrieve spending analysis, calculate savings capacity,
    and store results in shared state.
    """
    # Create state manager and store spending analysis
    state_manager = StateManager()
    state_manager.set('spending_analysis', analysis_report.dict())
    
    # Create Investment Advisor Agent
    agent = InvestmentAdvisorAgent(state_manager=state_manager)
    
    # Retrieve spending analysis
    retrieved_analysis = agent.retrieve_spending_analysis()
    assert retrieved_analysis is not None
    
    # Calculate savings capacity
    savings_capacity = agent.calculate_savings_capacity(
        retrieved_analysis,
        income,
        current_emergency_fund
    )
    
    # Verify savings capacity was stored in state
    stored_capacity = state_manager.get('savings_capacity')
    assert stored_capacity is not None
    
    # Verify data integrity
    assert abs(stored_capacity['monthly_income'] - income) < 0.01
