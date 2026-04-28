# Investment Advisor Integration Guide

## Overview

The Investment Advisor Agent has been successfully integrated into the Main Controller, enabling seamless coordination between budget analysis and investment recommendations.

## Architecture

The Main Controller now orchestrates four agents in sequence:

1. **Transaction Classifier Agent** - Parses and categorizes transactions
2. **Spending Analyzer Agent** - Analyzes spending patterns and detects anomalies
3. **Budget Advisor Agent** - Generates recommendations and forecasts
4. **Investment Advisor Agent** - Provides personalized investment recommendations

## Key Features

### Shared State Integration (Requirement 9.1)

The Investment Advisor Agent retrieves spending analysis data from the shared state manager:

```python
# Spending analysis is automatically available after running process_transactions()
spending_analysis = state_manager.get('spending_analysis')
```

This ensures that investment recommendations are based on actual spending patterns and budget analysis.

### A2A Protocol Communication (Requirement 9.5)

The Investment Advisor communicates with other agents via the A2A protocol:

```python
# A2A handler is passed to the Investment Advisor
investment_report = investment_advisor.advise(
    profile=investment_profile,
    income=monthly_income,
    a2a_handler=a2a_handler
)
```

This enables holistic financial planning by allowing agents to share recommendations and insights.

### Error Handling

The integration includes comprehensive error handling:

- **Missing Spending Analysis**: Raises a clear `ValueError` if spending analysis is not available
- **Investment Advisor Failures**: Generates partial reports with available data
- **Graceful Degradation**: Budget analysis continues even if investment advisory fails

## Usage Examples

### Basic Usage

```python
from src.main_controller import MainController
from src.models.investment_models import (
    InvestmentProfile,
    RiskProfile,
    InvestmentGoal
)

# Initialize controller
controller = MainController()

# Step 1: Process transactions to generate spending analysis
final_report = controller.process_transactions(
    input_file="data/transactions.csv",
    output_dir="./output"
)

# Step 2: Generate investment recommendations
investment_profile = InvestmentProfile(
    risk_tolerance=RiskProfile.MODERATE,
    investment_horizon_years=10,
    investment_goals=[InvestmentGoal.RETIREMENT, InvestmentGoal.WEALTH_BUILDING],
    monthly_income=6000.0,
    current_emergency_fund=10000.0,
    tax_bracket="medium"
)

investment_report = controller.generate_investment_recommendations(
    investment_profile=investment_profile,
    output_dir="./output"
)
```

### Integrated Workflow

```python
# Process transactions AND generate investment recommendations in one call
investment_profile = InvestmentProfile(
    risk_tolerance=RiskProfile.AGGRESSIVE,
    investment_horizon_years=15,
    investment_goals=[InvestmentGoal.WEALTH_BUILDING],
    monthly_income=8000.0,
    current_emergency_fund=20000.0
)

final_report = controller.process_transactions(
    input_file="data/transactions.csv",
    output_dir="./output",
    investment_profile=investment_profile  # Optional parameter
)
```

## Component Integration

### State Manager

The Investment Advisor shares the same state manager instance with other agents:

```python
controller.investment_advisor.state_manager == controller.state_manager  # True
```

This ensures consistent data access across all agents.

### Callback Monitor

All agent activities are logged through the shared callback monitor:

```python
controller.investment_advisor.callback_monitor == controller.callback_monitor  # True

# Retrieve all logs
logs = controller.get_logs()
```

### A2A Protocol Handler

The A2A protocol handler enables cross-agent communication:

```python
# Investment recommendations are automatically communicated to other agents
controller.a2a_handler.has_messages("BudgetAdvisor")  # May be True
```

## Error Scenarios

### Scenario 1: Missing Spending Analysis

```python
# Attempting to generate investment recommendations without spending analysis
try:
    controller.generate_investment_recommendations(investment_profile)
except ValueError as e:
    print(e)  # "Spending analysis must be completed before generating investment recommendations..."
```

**Solution**: Run `process_transactions()` first to generate spending analysis.

### Scenario 2: Investment Advisor Failure

If the Investment Advisor encounters an error, the system:

1. Logs the error via callback monitor
2. Generates a partial investment report with available data
3. Saves the partial report to the output directory
4. Raises the exception for handling by the caller

### Scenario 3: Market Data Unavailable

The Investment Advisor gracefully handles market data failures:

- Falls back to historical averages
- Logs the limitation
- Continues with recommendation generation

## Output Files

The integration generates the following output files:

1. **Budget Report**: `output/budget_report_YYYYMMDD_HHMMSS.md`
2. **Investment Report**: `output/investment_report_YYYYMMDD_HHMMSS.md`
3. **Partial Reports** (if errors occur):
   - `output/partial_report_YYYYMMDD_HHMMSS.json`
   - `output/partial_investment_report_YYYYMMDD_HHMMSS.json`

## Requirements Satisfied

- ✓ **Requirement 9.1**: Investment Advisor retrieves spending analysis from shared state
- ✓ **Requirement 9.5**: Investment Advisor communicates via A2A protocol
- ✓ **Error Handling**: Graceful degradation with partial reports
- ✓ **State Management**: Consistent data sharing across agents
- ✓ **Logging**: Comprehensive callback monitoring

## Next Steps

1. Implement MCP tools for market data retrieval (Task 19)
2. Update CLI interface to support investment recommendations (Task 17 - already completed)
3. Add comprehensive documentation (Task 20)
4. Run integration tests (Task 21)
