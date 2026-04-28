# Smart Budget and Expense Advisor

A Streamlit-based personal finance project that analyzes transactions, detects spending patterns, recommends budget improvements, forecasts future expenses, and supports USD/INR output selection.

## Latest Features

- **Streamlit Web App**: Upload files, enter transactions manually, or use the sample-data option when `data/sample_transactions.csv` is present.
- **USD and INR Support Only**: Input transaction currencies are restricted to `USD` and `INR`.
- **Output Currency Selector**: Choose `USD ($)` or `INR (₹)` in the sidebar; charts, metrics, recommendations, forecasts, anomalies, and saved reports use the selected output currency.
- **AI Category Detection**: Uses an ML-backed category detection model with TF-IDF + Naive Bayes and fallback rules.
- **AI Smart Recommendations**: Predicts next-month category spending and generates budget, savings, and investment-oriented action items.
- **AI Expense Prediction**: Uses an LSTM model when enough monthly history and TensorFlow are available, with a seasonal/trend fallback.
- **AI Anomaly Detection**: Uses Isolation Forest on transaction amount and category, plus statistical fallback detection.
- **Interactive Visualizations**: Plotly pie charts, bar charts, monthly trends, salary comparison, and expense forecast charts.
- **Report Generation**: Saves JSON and Markdown reports by default, with CSV summary support through the controller/CLI.
- **Validation and Error Handling**: Pydantic models validate transaction data and reject unsupported currencies or invalid amounts.

## Project Structure

```text
PRJ3-main/
├── app.py                         # Main Streamlit app
├── main.py                        # Legacy/demo workflow file
├── requirements.txt               # Python dependencies
├── setup.py                       # Optional package install config
├── pytest.ini                     # Test configuration
├── config/
│   ├── config.py                  # Currency, output, and agent settings
│   └── logging_config.py          # Logging setup
├── data/
│   └── category_training_data.csv # Training examples for category detection
├── docs/                          # Supporting project documentation
├── src/
│   ├── main_controller.py         # End-to-end orchestration
│   ├── cli.py                     # Command-line interface
│   ├── agents/
│   │   ├── transaction_classifier.py
│   │   ├── spending_analyzer.py
│   │   ├── budget_advisor.py
│   │   └── investment_advisor.py
│   ├── models/
│   │   ├── financial_models.py
│   │   └── investment_models.py
│   ├── tools/
│   │   └── mcp_tools.py
│   └── utils/
│       ├── a2a_protocol.py
│       ├── callback_monitor.py
│       └── state_manager.py
└── tests/
    ├── unit/
    ├── property/
    └── integration/
```

Generated folders such as `logs/`, `output/`, `temp/`, `__pycache__/`, `.pytest_cache/`, and `.hypothesis/` may appear while running the app or tests. They are not required source files.

## Requirements

- Python 3.9 or newer
- Recommended: Python 3.10+
- Works on Windows, macOS, and Linux

Main dependencies:

- Streamlit
- Pandas
- Plotly
- Pydantic
- scikit-learn
- TensorFlow
- pytest
- Hypothesis
- structlog

Install them with:

```bash
pip install -r requirements.txt
```

Optional editable install:

```bash
pip install -e .
```

## Run the Streamlit App

From the project root:

```bash
python -m streamlit run app.py
```

If port `8501` is already busy, use another port:

```bash
python -m streamlit run app.py --server.port 8505
```

Then open the local URL shown by Streamlit.

## How to Use the App

1. Open the Streamlit app.
2. Choose **Output Currency** in the sidebar:
   - `USD ($)`
   - `INR (₹)`
3. Enter your monthly salary in the selected currency.
4. Choose an input method:
   - **Upload File**: Upload a CSV or JSON transaction file.
   - **Manual Entry**: Add transactions inside the app.
   - **Sample Data**: Run the built-in sample-data option if `data/sample_transactions.csv` exists.
5. Click **Analyze Transactions**.
6. Review:
   - Overview metrics
   - Category spending charts
   - Monthly trends
   - Salary comparison
   - Budget recommendations
   - AI forecast
   - Anomaly detection results
7. Generated reports are saved under `output/` when analysis runs.

## Currency Behavior

The project currently supports only:

- `USD`
- `INR`

Transaction input can be in USD or INR. Internally, the system normalizes spending to USD for stable calculations:

```text
USD → same amount
INR → amount × 0.012 USD
```

The selected **Output Currency** is applied only when displaying or saving results. This means the same analysis can be shown in either dollars or rupees without changing the underlying calculations.

Example:

```text
Internal normalized value: 12.00 USD
Output as USD: $12.00
Output as INR: ₹1,000.00
```

Currencies like EUR and GBP are intentionally rejected by validation.

## Transaction Input Format

### CSV Format

Required columns:

```text
id,date,description,amount,currency,merchant
```

Example:

```csv
id,date,description,amount,currency,merchant
txn_001,2024-01-15T10:30:00,Starbucks Coffee,5.50,USD,Starbucks
txn_002,2024-01-16T14:20:00,Paid to Swiggy,500.00,INR,Swiggy
txn_003,2024-01-17T09:00:00,Uber ride to college,250.00,INR,Uber
```

### JSON Format

```json
[
  {
    "id": "txn_001",
    "date": "2024-01-15T10:30:00",
    "description": "Starbucks Coffee",
    "amount": 5.50,
    "currency": "USD",
    "merchant": "Starbucks"
  },
  {
    "id": "txn_002",
    "date": "2024-01-16T14:20:00",
    "description": "Paid to Swiggy",
    "amount": 500.00,
    "currency": "INR",
    "merchant": "Swiggy"
  }
]
```

Notes:

- `amount` must be greater than `0`.
- `date` should use ISO format such as `2024-01-15T10:30:00`.
- `currency` must be `USD` or `INR`.
- `merchant` can be blank in manual entry, but including it improves readability.

## AI Models and Logic

### 1. Category Detection

File: `src/tools/mcp_tools.py`

- Uses `CategoryDetectionModel`.
- Uses TF-IDF vectorization and Multinomial Naive Bayes.
- Training examples are stored in `data/category_training_data.csv`.
- Falls back to rule/keyword categorization when needed.

Categories include:

- Groceries
- Dining
- Transportation
- Utilities
- Entertainment
- Healthcare
- Shopping
- Housing
- Income
- Uncategorized

### 2. Smart Budget Recommendations

File: `src/agents/budget_advisor.py`

- Uses monthly category history.
- Predicts next-month spending per category.
- Adds model confidence, trend direction, and smart insights.
- Produces action items for budget planning, savings, and investment redirection.

### 3. Expense Prediction

File: `src/agents/budget_advisor.py`

- Uses `LSTMExpensePredictor` when TensorFlow is available and enough historical data exists.
- Falls back to seasonal/trend forecasting when LSTM cannot run.
- Generates 3-month projections with confidence intervals.

### 4. Anomaly Detection

File: `src/agents/spending_analyzer.py`

- Uses `IsolationForestAnomalyDetector` from scikit-learn.
- Features include normalized transaction amount and category.
- Flags unusual spending such as sudden large expenses.
- Falls back to statistical deviation detection.

## Reports and Output

The app/controller can generate:

- JSON report
- Markdown report
- CSV summary

Report contents include:

- Total spending
- Category totals and averages
- Top merchants
- Monthly trends
- Spending anomalies
- Budget recommendations
- AI smart insights
- 3-month expense forecast
- Model metadata such as confidence and detection method

When using Streamlit, generated files are saved to:

```text
output/
```

Logs are written to:

```text
logs/
```

These folders are generated at runtime and can be safely deleted when cleaning the project.

## Command-Line Usage

The Streamlit app is the recommended interface, but the CLI is still available.

Budget analysis:

```bash
python -m src.cli budget path/to/transactions.csv
```

With output options:

```bash
python -m src.cli budget path/to/transactions.csv --output-dir output --output-formats json markdown csv
```

Investment advisor command:

```bash
python -m src.cli invest --income 5000 --risk moderate --horizon 10
```

Note: the newest USD/INR output selector is implemented in the Streamlit/controller path. The CLI budget command uses the default USD output unless extended with a currency argument.

## Testing

Run the most relevant tests:

```bash
python -m pytest tests/unit/test_transaction_classifier.py -q
python -m pytest tests/unit/test_spending_analyzer.py -q
python -m pytest tests/unit/test_mcp_tools.py -q
python -m pytest tests/unit/test_budget_advisor.py -q
python -m pytest tests/unit/test_data_models.py -q
```

Run all tests:

```bash
python -m pytest
```

Run a syntax check:

```bash
python -m compileall app.py src config tests -q
```

## Current Verified Status

The latest verified checks were:

```text
33 passed  - transaction classifier tests
13 passed  - spending analyzer tests
41 passed  - MCP tools / category fallback tests
23 passed  - budget advisor tests
19 passed  - data model tests
```

The Streamlit app was also verified to launch successfully with:

```bash
python -m streamlit run app.py --server.headless true --server.port 8511
```

The verified Streamlit flow includes:

- Data Cleaning Preview after analysis
- Health Score / Financial Health overview
- Budget Limit Alerts in Recommendations
- Recurring Transactions and Subscriptions in Trends
- What-If & Goals tab
- Anomaly evaluation summary and table after analysis

## Important Files

- `app.py` - Streamlit frontend and output currency selector
- `src/main_controller.py` - Runs the full transaction → analysis → recommendation pipeline
- `src/models/financial_models.py` - Pydantic models and USD/INR currency validation
- `src/agents/transaction_classifier.py` - CSV/JSON parsing, validation, category assignment, currency normalization
- `src/agents/spending_analyzer.py` - Statistics, trends, Isolation Forest anomaly detection
- `src/agents/budget_advisor.py` - Smart recommendations, LSTM/fallback forecasting, Markdown report generation
- `src/tools/mcp_tools.py` - ML category detection, visualization helper, calculator tools
- `data/category_training_data.csv` - Training data for category detection
- `tests/` - Unit, property, and integration tests

## Troubleshooting

### Streamlit port is already in use

Use another port:

```bash
python -m streamlit run app.py --server.port 8505
```

### `ModuleNotFoundError` for a dependency

Install requirements again:

```bash
pip install -r requirements.txt
```

### TensorFlow is unavailable or slow

The app can still forecast expenses using the seasonal/trend fallback. TensorFlow is only needed for LSTM-based forecasting.

### Uploaded file fails validation

Check that:

- Required columns are present.
- Amounts are positive.
- Currency is `USD` or `INR` only.
- Dates use ISO format.

### INR output looks different from input amounts

The project performs analysis in USD-normalized values and converts the displayed output back to the selected currency. This is expected and keeps calculations consistent.

## Notes

- This project is for educational/personal finance analysis.
- Recommendations are generated from transaction history and should not replace professional financial advice.
- Runtime-generated folders like `logs/`, `output/`, and cache folders can be deleted safely.
