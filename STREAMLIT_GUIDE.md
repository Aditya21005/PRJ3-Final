# Streamlit Frontend Guide

This guide explains how to run and use the current Streamlit interface for the Smart Budget and Expense Advisor.

## Quick Start

### 1. Install Dependencies

Install all project dependencies from the project root:

```bash
pip install -r requirements.txt
```

The Streamlit app depends on Streamlit, Pandas, Plotly, Pydantic, scikit-learn, TensorFlow, and the project modules under `src/`.

### 2. Run the Application

```bash
python -m streamlit run app.py
```

By default, Streamlit opens at:

```text
http://localhost:8501
```

If that port is already in use, choose another port:

```bash
python -m streamlit run app.py --server.port 8506
```

Latest launch check:

```text
Local URL: http://localhost:8506
```

## Main Sidebar Controls

### Output Currency

The app currently supports only:

- `USD ($)`
- `INR (₹)`

Choose the output currency before analyzing data. The selected currency is used for:

- Dashboard metrics
- Charts and hover labels
- Category tables
- Recommendations
- Forecasts
- Anomaly displays
- Saved Markdown reports

The internal calculations remain USD-normalized for consistency. INR output is converted only for display/reporting.

### Monthly Salary

Enter your monthly salary in the selected output currency. The app uses it to show:

- Spending as a percentage of salary
- Salary vs spending chart
- Estimated savings comparison

### Input Method

The app has three input modes:

1. **Upload File**
   - Upload a CSV or JSON file.
   - Click **Analyze Transactions**.

2. **Manual Entry**
   - Add transactions directly in the app.
   - Use quick-add buttons for common expenses.
   - Click **Analyze Transactions** after entering transactions.

3. **Sample Data**
   - Runs `data/sample_transactions.csv` if that file exists.
   - If the file is missing, use manual entry or upload your own CSV/JSON file.

## File Formats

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

Validation rules:

- `amount` must be greater than `0`.
- `date` should be ISO format, such as `2024-01-15T10:30:00`.
- `currency` must be `USD` or `INR`.
- EUR, GBP, and other currencies are intentionally rejected.

## Dashboard Tabs

### Overview Tab

Shows:

- Total spending
- Transaction count
- Number of categories
- Potential savings
- Spending distribution pie chart
- Category comparison bar chart
- Salary vs spending chart
- Category breakdown table

### Trends Tab

Shows:

- Monthly spending trend chart
- Category-wise trend lines
- Top merchant/category trend information when available

### Recommendations Tab

Shows AI-assisted budget recommendations:

- Current spending by category
- Recommended limits
- Potential savings
- AI-predicted next-month spending
- Model confidence
- Smart insight text
- Action items for budget planning, savings, and investment redirection

### Forecast Tab

Shows future expense prediction:

- 3-month projected spending
- Confidence intervals
- Next-month prediction
- Forecast model used
- Historical data points used
- Forecast assumptions

The app uses an LSTM predictor when TensorFlow is available and enough history exists. Otherwise, it uses a seasonal/trend fallback.

### Anomalies Tab

Shows unusual transactions detected by:

- Isolation Forest anomaly detection
- Statistical deviation fallback

Each anomaly includes:

- Transaction description
- Amount in selected output currency
- Category
- Severity
- Detection method
- Model score/confidence when available
- Reason for flagging

## AI Features in the Streamlit Flow

### Category Detection

- Uses TF-IDF + Multinomial Naive Bayes from scikit-learn.
- Training examples are stored in `data/category_training_data.csv`.
- Falls back to keyword/rule logic when ML confidence is not useful.

### Smart Recommendations

- Uses category spending history.
- Predicts next-month spending.
- Adds confidence and trend direction.
- Generates specific action items.

### Expense Prediction

- Uses TensorFlow/Keras LSTM when available.
- Falls back to trend/seasonal projection.
- Produces 3-month forecast and confidence intervals.

### Anomaly Detection

- Uses scikit-learn Isolation Forest on transaction amount and category.
- Also uses statistical fallback logic for suspicious deviations.

## Generated Files

When analysis runs, the app may create:

```text
logs/agent_activities.log
output/budget_report_<timestamp>.json
output/budget_report_<timestamp>.md
temp/<uploaded-or-manual-file>.json
```

These are runtime-generated files. They can be deleted safely when cleaning the project.

## Interactive Chart Features

Plotly charts support:

- Hover tooltips
- Zoom and pan
- Legend toggling
- Camera icon download as image
- Responsive resizing

## Common Workflows

### Monthly Budget Review

1. Select `USD ($)` or `INR (₹)`.
2. Enter monthly salary.
3. Upload last month’s transactions.
4. Review overview, recommendations, and anomalies.
5. Use the saved Markdown report from `output/`.

### Manual Quick Test

1. Choose **Manual Entry**.
2. Click **Add/Edit Transactions**.
3. Add a few transactions manually or use quick-add buttons.
4. Click **Analyze Transactions**.
5. Review the dashboard tabs.

### INR Output Review

1. Select `INR (₹)` in the sidebar.
2. Analyze the same dataset.
3. Confirm all metrics, charts, recommendations, forecast values, and anomalies display rupees.

## Troubleshooting

### Port Already in Use

Use another port:

```bash
python -m streamlit run app.py --server.port 8506
```

### Module Not Found

Install dependencies again:

```bash
pip install -r requirements.txt
```

Also confirm you are running the command from the project root:

```text
C:\Users\adity\Downloads\PRJ3-main\PRJ3-main
```

### File Upload Issues

Check that:

- The file is CSV or JSON.
- Required columns are present.
- Amounts are positive.
- Currency values are only `USD` or `INR`.
- Dates use ISO format.

### Sample Data Button Fails

The sample mode expects:

```text
data/sample_transactions.csv
```

If that file is not present, upload your own file or use manual entry.

### TensorFlow Is Slow or Unavailable

The app still works. It falls back to seasonal/trend forecasting if the LSTM model cannot run.

### INR Values Look Converted

This is expected. The app normalizes all values internally to USD, then converts display values to the selected output currency.

## Privacy and Security

- Analysis runs locally on your machine.
- Uploaded/manual transaction data is written only to local runtime files.
- No cloud storage is used by the Streamlit app.
- Runtime folders such as `logs/`, `output/`, and `temp/` can be removed after use.

## Useful Commands

Run Streamlit:

```bash
python -m streamlit run app.py
```

Run Streamlit on a custom port:

```bash
python -m streamlit run app.py --server.port 8506
```

Run key tests:

```bash
python -m pytest tests/unit/test_transaction_classifier.py tests/unit/test_data_models.py -q
python -m pytest tests/unit/test_budget_advisor.py tests/property/test_transaction_classifier_properties.py -q
python -m pytest tests/unit/test_spending_analyzer.py -q
```

Run syntax check:

```bash
python -m compileall app.py src config tests -q
```
