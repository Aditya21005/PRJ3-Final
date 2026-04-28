# Quick Start Guide

## Getting Started in 3 Steps

### 1. Install Dependencies

```bash
# Make sure you're in the project directory
cd FinsightSavant

# Activate virtual environment (if not already activated)
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Mac/Linux

# Install dependencies (if not already installed)
pip install -r requirements.txt
```

### 2. Run Budget Analysis

Analyze your transactions and get budget recommendations:

```bash
# Using sample data
python -m src.cli data/sample_transactions.csv

# Using your own CSV file
python -m src.cli data/your_transactions.csv

# With custom output directory
python -m src.cli data/transactions.csv --output-dir reports

# With specific output formats
python -m src.cli data/transactions.csv --output-formats json markdown csv

# With verbose logging
python -m src.cli data/transactions.csv --verbose
```

**What you'll get:**
- Transaction categorization (Groceries, Dining, Transportation, etc.)
- Spending analysis with trends and patterns
- Anomaly detection (unusual spending)
- Personalized budget recommendations
- 3-month expense forecasts
- Comprehensive reports in JSON and Markdown formats

### 3. Get Investment Recommendations

Get personalized investment advice based on your financial profile:

```bash
# Basic investment advice
python -m src.cli invest --income 5000 --risk moderate --horizon 10

# With emergency fund information
python -m src.cli invest --income 6000 --risk aggressive --horizon 20 --emergency-fund 15000

# With tax bracket for tax-efficient recommendations
python -m src.cli invest --income 8000 --risk conservative --horizon 5 --tax-bracket high

# With existing portfolio (will prompt for details)
python -m src.cli invest --income 7000 --risk moderate --horizon 15 --existing-portfolio

# Manual expense input (if no spending data available)
python -m src.cli invest --manual-expenses
```

**What you'll get:**
- Savings capacity analysis
- Risk-based portfolio allocation across 4+ asset classes
- Specific investment suggestions (stocks, bonds, gold, real estate)
- Market data and trends
- Return projections (conservative, expected, optimistic)
- Risk assessment and volatility analysis
- Step-by-step action plan
- Tax-efficient strategies
- Educational content

## Input File Format

### CSV Format

Your CSV file should have these columns:

```csv
id,date,description,amount,currency,merchant
txn_001,2024-01-15T10:30:00,Whole Foods Market,125.50,USD,Whole Foods
txn_002,2024-01-16T14:20:00,Starbucks Coffee,5.75,USD,Starbucks
txn_003,2024-01-17T09:15:00,Shell Gas Station,45.00,USD,Shell
```

**Required columns:**
- `id`: Unique transaction identifier
- `date`: ISO 8601 format (YYYY-MM-DDTHH:MM:SS)
- `description`: Transaction description
- `amount`: Positive number
- `currency`: USD, EUR, GBP, or INR
- `merchant`: Merchant name

### JSON Format

```json
[
  {
    "id": "txn_001",
    "date": "2024-01-15T10:30:00",
    "description": "Whole Foods Market - Weekly Groceries",
    "amount": 125.50,
    "currency": "USD",
    "merchant": "Whole Foods"
  }
]
```

## Output Files

Reports are saved to the `output/` directory (or your specified directory):

- **JSON Report**: `budget_report_YYYYMMDD_HHMMSS.json` - Machine-readable data
- **Markdown Report**: `budget_report_YYYYMMDD_HHMMSS.md` - Human-readable formatted report
- **Investment Report**: `investment_report_YYYYMMDD_HHMMSS.md` - Investment recommendations

## Common Commands

### Budget Analysis

```bash
# Quick analysis with sample data
python -m src.cli data/sample_transactions.csv

# Monthly review
python -m src.cli data/january_2024.csv -o reports/monthly

# Quarterly analysis with all formats
python -m src.cli data/q1_2024.csv -f json markdown csv

# Debug mode
python -m src.cli data/transactions.csv --verbose
```

### Investment Advisory

```bash
# Conservative investor (low risk)
python -m src.cli invest --income 5000 --risk conservative --horizon 5

# Moderate investor (balanced)
python -m src.cli invest --income 6000 --risk moderate --horizon 10

# Aggressive investor (high risk)
python -m src.cli invest --income 8000 --risk aggressive --horizon 20

# With full details
python -m src.cli invest \
  --income 7000 \
  --risk moderate \
  --horizon 15 \
  --emergency-fund 20000 \
  --tax-bracket medium \
  --existing-portfolio
```

## Troubleshooting

### "Module not found" error
```bash
# Make sure you're in the project directory and venv is activated
cd FinsightSavant
venv\Scripts\activate
pip install -r requirements.txt
```

### "File not found" error
```bash
# Check that your data file exists
dir data\  # Windows
# ls data/  # Mac/Linux

# Use the correct path
python -m src.cli data\your_file.csv  # Windows
# python -m src.cli data/your_file.csv  # Mac/Linux
```

### CSV parsing errors
- Ensure all required columns are present
- Use ISO 8601 date format: `2024-01-15T10:30:00`
- Amounts should be positive numbers
- No empty rows or columns

### Need help?
```bash
# Show help
python -m src.cli --help

# Show budget command help
python -m src.cli budget --help

# Show invest command help
python -m src.cli invest --help

# Show version
python -m src.cli --version
```

## Next Steps

1. **Try the sample data**: `python -m src.cli data/sample_transactions.csv`
2. **Review the output**: Check the `output/` directory for generated reports
3. **Use your own data**: Create a CSV file with your transactions
4. **Get investment advice**: Run the invest command with your financial profile
5. **Read the full documentation**: See `README.md` for detailed information

## Running Tests

Verify everything is working:

```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/unit/          # Unit tests
pytest tests/property/      # Property-based tests
pytest tests/integration/   # Integration tests

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=src
```

## Project Structure

```
FinsightSavant/
├── data/                    # Input transaction files
│   ├── sample_transactions.csv
│   └── sample_transactions.json
├── output/                  # Generated reports
├── src/                     # Source code
│   ├── agents/             # AI agents
│   ├── models/             # Data models
│   ├── tools/              # MCP tools
│   └── cli.py              # Command-line interface
├── tests/                   # Test suite
├── config/                  # Configuration
└── logs/                    # Application logs
```

## Support

- **Documentation**: See `README.md` and files in `docs/` directory
- **Examples**: Check `docs/USAGE_EXAMPLES.md`
- **Architecture**: See `docs/ARCHITECTURE.md`
- **Issues**: Enable verbose mode with `--verbose` for debugging

---

**Ready to start?** Run: `python -m src.cli data/sample_transactions.csv`
