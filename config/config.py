"""Configuration settings for Smart Budget and Expense Advisor."""

from pathlib import Path
from typing import Dict, Any

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# Data directories
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
LOG_DIR = PROJECT_ROOT / "logs"

# Ensure directories exist
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

# Currency settings
BASE_CURRENCY = "USD"
SUPPORTED_CURRENCIES = ["USD", "INR"]

# Exchange rates (placeholder - should be fetched from API in production)
EXCHANGE_RATES: Dict[str, float] = {
    "USD": 1.0,
    "INR": 0.012
}

# Anomaly detection settings
ANOMALY_DEVIATION_THRESHOLD = 2.0  # Standard deviations

# A2A Protocol settings
A2A_MAX_RETRIES = 3
A2A_RETRY_DELAY = 1.0  # seconds
A2A_EXPONENTIAL_BACKOFF = True

# MCP Tool settings
MCP_TOOL_RETRY_ATTEMPTS = 1
MCP_TOOL_TIMEOUT = 30  # seconds

# Forecasting settings
FORECAST_MONTHS = 3

# Agent settings
AGENT_SETTINGS: Dict[str, Any] = {
    "transaction_classifier": {
        "framework": "ADK",
        "name": "Transaction Classifier Agent",
        "description": "Extracts, validates, and categorizes financial transactions"
    },
    "spending_analyzer": {
        "framework": "CrewAI",
        "name": "Spending Analyzer Agent",
        "description": "Analyzes spending patterns and detects anomalies"
    },
    "budget_advisor": {
        "framework": "CrewAI",
        "name": "Budget Advisor Agent",
        "description": "Generates recommendations and forecasts expenses"
    }
}

# Output format settings
SUPPORTED_OUTPUT_FORMATS = ["json", "markdown", "csv"]
DEFAULT_OUTPUT_FORMAT = "markdown"

# Validation settings
CONFIDENCE_SCORE_MIN = 0.0
CONFIDENCE_SCORE_MAX = 1.0
MIN_TRANSACTIONS_FOR_ANALYSIS = 5
