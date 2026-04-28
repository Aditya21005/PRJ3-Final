"""Property-based tests for Savings Capacity Calculator.

Feature: investment-advisor, Property 1: Expense calculation correctness
Feature: investment-advisor, Property 2: Disposable income calculation
Feature: investment-advisor, Property 3: Emergency fund allocation when target not met
Feature: investment-advisor, Property 5: Savings capacity state round-trip
Validates: Requirements 1.1, 1.2, 1.3, 1.5
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from datetime import datetime, timedelta
from typing import Dict

from src.agents.investment_advisor import SavingsCapacityCalculator
from src.models.financial_models import (
    AnalysisReport,
    SpendingStats,
    TransactionCategory,
    Anomaly,
)
from src.models.investment_models import SavingsCapacity
from src.utils.state_manager import StateManager


# Custom strategies for generating test data
@st.composite
def spending_stats_data(draw):
    """Generate valid spending statistics data."""
    period_start = datetime.now() - timedelta(days=30)
    period_end = datetime.now()
    
    # Generate category totals (excluding INCOME for expenses)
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


@given(analysis_report_data())
@settings(max_examples=100)
def test_expense_calculation_correctness(analysis_report):
    """
    Property 1: Expense calculation correctness
    For any spending analysis data, the calculated total monthly expenses should 
    equal the sum of all category expenses (excluding INCOME).
    
    Feature: investment-advisor, Property 1: Expense calculation correctness
    Validates: Requirements 1.1
    """
    calculator = SavingsCapacityCalculator()
    
    # Calculate total expenses using the calculator
    calculated_expenses = calculator.calculate_total_expenses(analysis_report)
    
    # Calculate expected total by summing all non-INCOME categories
    expected_total = 0.0
    for category, amount in analysis_report.stats.category_totals.items():
        if category != TransactionCategory.INCOME:
            expected_total += amount
    
    # The calculated expenses should equal the sum of all expense categories
    assert abs(calculated_expenses - expected_total) < 0.01, \
        f"Expected {expected_total}, got {calculated_expenses}"


@given(
    st.floats(min_value=0.0, max_value=1000000.0),
    st.floats(min_value=0.0, max_value=1000000.0)
)
@settings(max_examples=100)
def test_disposable_income_calculation(income, expenses):
    """
    Property 2: Disposable income calculation
    For any monthly income and total expenses, disposable income should equal 
    income minus expenses.
    
    Feature: investment-advisor, Property 2: Disposable income calculation
    Validates: Requirements 1.2
    """
    calculator = SavingsCapacityCalculator()
    
    # Calculate disposable income
    disposable = calculator.calculate_disposable_income(income, expenses)
    
    # Should equal income minus expenses
    expected = income - expenses
    assert abs(disposable - expected) < 0.01, \
        f"Expected {expected}, got {disposable}"


@given(
    st.floats(min_value=0.01, max_value=100000.0),  # disposable_income > 0
    st.floats(min_value=0.0, max_value=50000.0),    # current_fund
    st.floats(min_value=0.01, max_value=100000.0)   # target > 0
)
@settings(max_examples=100)
def test_emergency_fund_allocation_when_below_target(disposable_income, current_fund, target):
    """
    Property 3: Emergency fund allocation when target not met
    For any disposable income where emergency fund is below target, the emergency 
    fund allocation should be exactly 20% of disposable income.
    
    Feature: investment-advisor, Property 3: Emergency fund allocation when target not met
    Validates: Requirements 1.3
    """
    calculator = SavingsCapacityCalculator()
    
    # Calculate emergency fund allocation
    allocation = calculator.calculate_emergency_fund_allocation(
        disposable_income,
        current_fund,
        target
    )
    
    if current_fund < target:
        # Should allocate 20% when below target
        expected = disposable_income * 0.20
        assert abs(allocation - expected) < 0.01, \
            f"Expected {expected} (20% of {disposable_income}), got {allocation}"
    else:
        # Should allocate 0 when target is met
        assert allocation == 0.0, \
            f"Expected 0.0 when fund meets target, got {allocation}"


@given(
    analysis_report_data(),
    st.floats(min_value=0.01, max_value=100000.0),  # income > 0
    st.floats(min_value=0.0, max_value=50000.0)     # current_emergency_fund >= 0
)
@settings(max_examples=100)
def test_savings_capacity_state_round_trip(analysis_report, income, current_emergency_fund):
    """
    Property 5: Savings capacity state round-trip
    For any calculated savings capacity stored in shared state, retrieving it 
    should return an equivalent SavingsCapacity object.
    
    Feature: investment-advisor, Property 5: Savings capacity state round-trip
    Validates: Requirements 1.5
    """
    state_manager = StateManager()
    calculator = SavingsCapacityCalculator(state_manager)
    
    # Calculate savings capacity
    original = calculator.calculate_savings_capacity(
        analysis_report,
        income,
        current_emergency_fund
    )
    
    # Store in state
    state_manager.set('savings_capacity', original.dict())
    
    # Retrieve from state
    retrieved_dict = state_manager.get('savings_capacity')
    
    # Reconstruct SavingsCapacity object
    reconstructed = SavingsCapacity(**retrieved_dict)
    
    # Should be equivalent
    assert abs(original.monthly_income - reconstructed.monthly_income) < 0.01
    assert abs(original.monthly_expenses - reconstructed.monthly_expenses) < 0.01
    assert abs(original.disposable_income - reconstructed.disposable_income) < 0.01
    assert abs(original.emergency_fund_target - reconstructed.emergency_fund_target) < 0.01
    assert abs(original.current_emergency_fund - reconstructed.current_emergency_fund) < 0.01
    assert abs(original.emergency_fund_allocation - reconstructed.emergency_fund_allocation) < 0.01
    assert abs(original.investable_amount - reconstructed.investable_amount) < 0.01


@given(
    analysis_report_data(),
    st.floats(min_value=0.01, max_value=100000.0),
    st.floats(min_value=0.0, max_value=50000.0)
)
@settings(max_examples=100)
def test_savings_capacity_pydantic_validation(analysis_report, income, current_emergency_fund):
    """
    Property: Savings capacity should satisfy Pydantic validation constraints.
    
    Ensures that the SavingsCapacity object created by the calculator always
    passes Pydantic validation, particularly the disposable income constraint.
    """
    calculator = SavingsCapacityCalculator()
    
    # Calculate savings capacity - should not raise ValidationError
    capacity = calculator.calculate_savings_capacity(
        analysis_report,
        income,
        current_emergency_fund
    )
    
    # Verify it's a valid SavingsCapacity object
    assert isinstance(capacity, SavingsCapacity)
    
    # Verify the disposable income constraint is satisfied
    expected_disposable = capacity.monthly_income - capacity.monthly_expenses
    assert abs(capacity.disposable_income - expected_disposable) < 0.01


@given(st.floats(min_value=0.0, max_value=10000.0))
@settings(max_examples=100)
def test_emergency_fund_target_calculation(monthly_expenses):
    """
    Property: Emergency fund target should always be 6 months of expenses.
    """
    calculator = SavingsCapacityCalculator()
    
    target = calculator.calculate_emergency_fund_target(monthly_expenses)
    
    expected = monthly_expenses * 6.0
    assert abs(target - expected) < 0.01, \
        f"Expected {expected}, got {target}"


@given(
    st.floats(min_value=0.0, max_value=10000.0),
    st.floats(min_value=0.0, max_value=5000.0)
)
@settings(max_examples=100)
def test_investable_amount_calculation(disposable_income, emergency_allocation):
    """
    Property: Investable amount should equal disposable income minus emergency allocation.
    """
    # Ensure emergency allocation doesn't exceed disposable income
    assume(emergency_allocation <= disposable_income)
    
    calculator = SavingsCapacityCalculator()
    
    investable = calculator.calculate_investable_amount(
        disposable_income,
        emergency_allocation
    )
    
    expected = disposable_income - emergency_allocation
    assert abs(investable - expected) < 0.01, \
        f"Expected {expected}, got {investable}"


def test_calculate_total_expenses_with_none():
    """
    Edge case: Should handle None spending analysis gracefully.
    """
    calculator = SavingsCapacityCalculator()
    
    expenses = calculator.calculate_total_expenses(None)
    
    assert expenses == 0.0, "Should return 0.0 for None spending analysis"
