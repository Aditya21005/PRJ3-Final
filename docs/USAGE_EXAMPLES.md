# Usage Examples and Expected Outputs

## Table of Contents

1. [Basic Usage](#basic-usage)
2. [Input File Examples](#input-file-examples)
3. [Command Line Options](#command-line-options)
4. [Expected Output Examples](#expected-output-examples)
5. [Common Use Cases](#common-use-cases)
6. [Troubleshooting Examples](#troubleshooting-examples)

## Basic Usage

### Minimal Example

Process a transaction file with default settings:

```bash
smart-budget-advisor data/sample_transactions.csv
```

**Expected Output**:
```
Smart Budget and Expense Advisor v1.0.0
========================================

Processing transactions from: data/sample_transactions.csv
Format detected: CSV

[1/3] Transaction Classifier Agent
  ✓ Parsed 40 transactions
  ✓ Validated 40 transactions (0 errors)
  ✓ Categorized 40 transactions
  ✓ Normalized currency values

[2/3] Spending Analyzer Agent
  ✓ Aggregated spending by category
  ✓ Calculated statistics
  ✓ Detected 2 anomalies
  ✓ Generated visualizations

[3/3] Budget Advisor Agent
  ✓ Analyzed spending patterns
  ✓ Calculated budget limits
  ✓ Generated 5 recommendations
  ✓ Forecasted next 3 months

Report Generation
  ✓ Saved JSON report: output/financial_report_2024-01-15.json
  ✓ Saved Markdown report: output/financial_report_2024-01-15.md

Summary:
  Total Transactions: 40
  Total Spending: $2,847.50
  Period: Jan 2024 - Apr 2024
  Anomalies Detected: 2
  Recommendations: 5

✓ Analysis complete! Reports saved to: output/
```

## Input File Examples

### CSV Format

**File**: `data/my_transactions.csv`

```csv
id,date,description,amount,currency,merchant
txn_001,2024-01-15T10:30:00,Whole Foods Market - Weekly Groceries,125.50,USD,Whole Foods
txn_002,2024-01-16T14:20:00,Starbucks Coffee - Morning Latte,5.75,USD,Starbucks
txn_003,2024-01-17T09:15:00,Shell Gas Station - Fuel,45.00,USD,Shell
txn_004,2024-01-18T19:45:00,Netflix Subscription - Monthly,15.99,USD,Netflix
```

**Required Columns**:
- `id`: Unique transaction identifier
- `date`: ISO 8601 format (YYYY-MM-DDTHH:MM:SS)
- `description`: Transaction description
- `amount`: Positive number
- `currency`: USD, EUR, GBP, or INR
- `merchant`: Merchant name (optional)

### JSON Format

**File**: `data/my_transactions.json`

```json
[
  {
    "id": "txn_001",
    "date": "2024-01-15T10:30:00",
    "description": "Whole Foods Market - Weekly Groceries",
    "amount": 125.50,
    "currency": "USD",
    "merchant": "Whole Foods"
  },
  {
    "id": "txn_002",
    "date": "2024-01-16T14:20:00",
    "description": "Starbucks Coffee - Morning Latte",
    "amount": 5.75,
    "currency": "USD",
    "merchant": "Starbucks"
  }
]
```

**Required Fields**:
- Same as CSV columns
- Must be valid JSON array
- Dates in ISO 8601 format

## Command Line Options

### Specify Output Directory

```bash
smart-budget-advisor data/transactions.csv --output-dir reports/january
```

Creates reports in `reports/january/` directory.

### Choose Output Formats

```bash
# JSON only
smart-budget-advisor data/transactions.csv --output-formats json

# Markdown only
smart-budget-advisor data/transactions.csv --output-formats markdown

# Multiple formats
smart-budget-advisor data/transactions.csv --output-formats json markdown csv
```

### Verbose Logging

```bash
smart-budget-advisor data/transactions.csv --verbose
```

**Output with verbose mode**:
```
[DEBUG] Initializing Transaction Classifier Agent
[DEBUG] Loading file: data/transactions.csv
[DEBUG] Detected format: CSV
[INFO] Parsing 40 transactions
[DEBUG] Transaction txn_001: Whole Foods Market - $125.50
[DEBUG] Categorizing: Whole Foods Market
[DEBUG] NLP Tool response: category=Groceries, confidence=0.95
[INFO] Categorized 40/40 transactions
...
```

### Complete Example with All Options

```bash
smart-budget-advisor data/transactions.csv \
  --output-dir reports/2024-01 \
  --output-formats json markdown csv \
  --verbose
```

**Short form**:
```bash
smart-budget-advisor data/transactions.csv -o reports/2024-01 -f json markdown csv -v
```

## Expected Output Examples

### JSON Report

**File**: `output/financial_report_2024-01-15.json`

```json
{
  "summary": "Financial analysis for 40 transactions from Jan 2024 to Apr 2024. Total spending: $2,847.50. Detected 2 anomalies and generated 5 recommendations.",
  "transaction_count": 40,
  "total_spending": 2847.50,
  "data_period": "2024-01-05 to 2024-04-08",
  "generated_at": "2024-01-15T10:45:30Z",
  "analysis": {
    "stats": {
      "period_start": "2024-01-05T00:00:00",
      "period_end": "2024-04-08T23:59:59",
      "total_spending": 2847.50,
      "category_totals": {
        "Groceries": 1045.85,
        "Dining": 425.30,
        "Transportation": 286.55,
        "Utilities": 322.50,
        "Entertainment": 195.48,
        "Shopping": 572.82
      },
      "category_averages": {
        "Groceries": 104.59,
        "Dining": 42.53,
        "Transportation": 47.76,
        "Utilities": 80.63,
        "Entertainment": 48.87,
        "Shopping": 114.56
      },
      "transaction_counts": {
        "Groceries": 10,
        "Dining": 10,
        "Transportation": 6,
        "Utilities": 4,
        "Entertainment": 4,
        "Shopping": 5
      },
      "top_merchants": [
        ["Whole Foods", 450.25],
        ["Costco", 245.80],
        ["Target", 214.99]
      ]
    },
    "anomalies": [
      {
        "transaction": {
          "id": "txn_026",
          "date": "2024-03-03T12:20:00",
          "description": "Costco - Bulk Shopping",
          "amount": 245.80,
          "category": "Groceries",
          "confidence_score": 0.92
        },
        "deviation_percentage": 135.0,
        "reason": "Transaction amount 135% above category average",
        "severity": "high"
      }
    ],
    "monthly_trends": {
      "2024-01": {
        "Groceries": 329.45,
        "Dining": 91.30,
        "Transportation": 77.50
      },
      "2024-02": {
        "Groceries": 248.05,
        "Dining": 107.10,
        "Transportation": 67.25
      },
      "2024-03": {
        "Groceries": 468.35,
        "Dining": 227.90,
        "Transportation": 141.80
      }
    }
  },
  "recommendations": [
    {
      "category": "Groceries",
      "current_spending": 1045.85,
      "recommended_limit": 900.00,
      "potential_savings": 145.85,
      "action_items": [
        "Consider meal planning to reduce grocery costs",
        "Look for sales and use coupons",
        "Buy generic brands where possible"
      ],
      "priority": "high"
    },
    {
      "category": "Dining",
      "current_spending": 425.30,
      "recommended_limit": 350.00,
      "potential_savings": 75.30,
      "action_items": [
        "Reduce dining out frequency",
        "Pack lunch for work",
        "Cook more meals at home"
      ],
      "priority": "medium"
    }
  ],
  "forecast": {
    "forecast_period": "Next 3 months",
    "monthly_projections": {
      "2024-05": 725.50,
      "2024-06": 740.25,
      "2024-07": 755.00
    },
    "confidence_intervals": {
      "2024-05": [650.00, 800.00],
      "2024-06": [665.00, 815.00],
      "2024-07": [680.00, 830.00]
    },
    "assumptions": [
      "Based on 3-month historical average",
      "Assumes no major lifestyle changes",
      "Accounts for 2% monthly inflation"
    ]
  }
}
```

### Markdown Report

**File**: `output/financial_report_2024-01-15.md`

```markdown
# Financial Analysis Report

**Generated**: January 15, 2024 at 10:45 AM
**Period**: January 5, 2024 - April 8, 2024
**Total Transactions**: 40
**Total Spending**: $2,847.50

---

## Executive Summary

Financial analysis for 40 transactions from Jan 2024 to Apr 2024. Total spending: $2,847.50. Detected 2 anomalies and generated 5 recommendations for budget optimization.

---

## Spending Overview

### By Category

| Category        | Total     | Average   | Count | % of Total |
|----------------|-----------|-----------|-------|------------|
| Groceries      | $1,045.85 | $104.59   | 10    | 36.7%      |
| Shopping       | $572.82   | $114.56   | 5     | 20.1%      |
| Dining         | $425.30   | $42.53    | 10    | 14.9%      |
| Utilities      | $322.50   | $80.63    | 4     | 11.3%      |
| Transportation | $286.55   | $47.76    | 6     | 10.1%      |
| Entertainment  | $195.48   | $48.87    | 4     | 6.9%       |

### Top Merchants

1. **Whole Foods** - $450.25 (10 transactions)
2. **Costco** - $245.80 (1 transaction)
3. **Target** - $214.99 (2 transactions)
4. **Shell** - $198.35 (4 transactions)
5. **Starbucks** - $23.75 (4 transactions)

---

## Monthly Trends

### January 2024
- **Total**: $686.24
- **Top Category**: Groceries ($329.45)
- **Transactions**: 12

### February 2024
- **Total**: $845.89
- **Top Category**: Groceries ($248.05)
- **Transactions**: 13

### March 2024
- **Total**: $1,215.38
- **Top Category**: Groceries ($468.35)
- **Transactions**: 13

### April 2024 (Partial)
- **Total**: $99.99
- **Top Category**: Shopping ($35.80)
- **Transactions**: 2

---

## Anomaly Detection

### High Priority Anomalies

**1. Costco - Bulk Shopping**
- **Date**: March 3, 2024
- **Amount**: $245.80
- **Category**: Groceries
- **Deviation**: 135% above average
- **Severity**: High
- **Reason**: Transaction amount significantly exceeds typical grocery spending

**2. Best Buy - Laptop Accessories**
- **Date**: February 18, 2024
- **Amount**: $149.99
- **Category**: Shopping
- **Deviation**: 31% above average
- **Severity**: Medium
- **Reason**: Unusual electronics purchase

---

## Budget Recommendations

### 1. Groceries (High Priority)
**Current Spending**: $1,045.85
**Recommended Limit**: $900.00
**Potential Savings**: $145.85

**Action Items**:
- Consider meal planning to reduce grocery costs
- Look for sales and use coupons
- Buy generic brands where possible
- Reduce bulk purchases unless necessary

### 2. Dining (Medium Priority)
**Current Spending**: $425.30
**Recommended Limit**: $350.00
**Potential Savings**: $75.30

**Action Items**:
- Reduce dining out frequency from 10 to 7 times per month
- Pack lunch for work
- Cook more meals at home
- Use restaurant deals and promotions

### 3. Shopping (Medium Priority)
**Current Spending**: $572.82
**Recommended Limit**: $450.00
**Potential Savings**: $122.82

**Action Items**:
- Create a shopping list before purchases
- Wait 24 hours before non-essential purchases
- Compare prices online before buying
- Avoid impulse purchases

### 4. Transportation (Low Priority)
**Current Spending**: $286.55
**Recommended Limit**: $275.00
**Potential Savings**: $11.55

**Action Items**:
- Consider carpooling or public transit
- Combine errands to reduce trips
- Monitor fuel efficiency

### 5. Entertainment (Low Priority)
**Current Spending**: $195.48
**Recommended Limit**: $180.00
**Potential Savings**: $15.48

**Action Items**:
- Look for free entertainment options
- Share streaming subscriptions
- Take advantage of discounts and promotions

**Total Potential Savings**: $371.00 per month

---

## Expense Forecast

### Next 3 Months Projection

| Month      | Projected | Confidence Range    | Notes                    |
|-----------|-----------|---------------------|--------------------------|
| May 2024  | $725.50   | $650.00 - $800.00   | Based on historical avg  |
| June 2024 | $740.25   | $665.00 - $815.00   | +2% inflation adjustment |
| July 2024 | $755.00   | $680.00 - $830.00   | +2% inflation adjustment |

**Assumptions**:
- Based on 3-month historical average
- Assumes no major lifestyle changes
- Accounts for 2% monthly inflation
- Seasonal variations considered

**Recommendations**:
- If you implement all budget recommendations, projected spending could be reduced to $600-650/month
- Monitor spending closely in March (historically highest spending month)
- Build emergency fund with savings

---

## Conclusion

Your spending analysis reveals opportunities for optimization, particularly in Groceries, Dining, and Shopping categories. By implementing the recommended budget limits, you could save approximately $371 per month ($4,452 annually).

**Next Steps**:
1. Review and implement high-priority recommendations
2. Set up budget tracking for recommended limits
3. Monitor spending weekly to stay on track
4. Re-run analysis in 30 days to measure progress

---

*Report generated by Smart Budget and Expense Advisor v1.0.0*
```

### CSV Summary Report

**File**: `output/financial_summary_2024-01-15.csv`

```csv
Category,Total_Spending,Average_Transaction,Transaction_Count,Percentage,Recommended_Limit,Potential_Savings
Groceries,1045.85,104.59,10,36.7,900.00,145.85
Shopping,572.82,114.56,5,20.1,450.00,122.82
Dining,425.30,42.53,10,14.9,350.00,75.30
Utilities,322.50,80.63,4,11.3,300.00,22.50
Transportation,286.55,47.76,6,10.1,275.00,11.55
Entertainment,195.48,48.87,4,6.9,180.00,15.48
```

## Common Use Cases

### Use Case 1: Monthly Budget Review

**Scenario**: Review spending at the end of each month

```bash
# Process January transactions
smart-budget-advisor data/january_2024.csv -o reports/monthly/jan -f markdown

# View the report
cat reports/monthly/jan/financial_report_*.md
```

### Use Case 2: Quarterly Financial Planning

**Scenario**: Analyze spending trends over a quarter

```bash
# Combine multiple months
cat data/jan.csv data/feb.csv data/mar.csv > data/q1_2024.csv

# Generate comprehensive report
smart-budget-advisor data/q1_2024.csv -o reports/quarterly/q1 -f json markdown csv -v
```

### Use Case 3: Anomaly Investigation

**Scenario**: Identify unusual spending patterns

```bash
# Run analysis with verbose output
smart-budget-advisor data/transactions.csv -v 2>&1 | grep "anomaly"

# Review anomalies in JSON report
cat output/financial_report_*.json | jq '.analysis.anomalies'
```

### Use Case 4: Budget Optimization

**Scenario**: Get actionable recommendations

```bash
# Generate report
smart-budget-advisor data/transactions.csv

# Extract recommendations
cat output/financial_report_*.json | jq '.recommendations[] | {category, potential_savings, action_items}'
```

### Use Case 5: Expense Forecasting

**Scenario**: Plan for future expenses

```bash
# Generate forecast
smart-budget-advisor data/historical_transactions.csv

# View forecast
cat output/financial_report_*.json | jq '.forecast'
```

## Troubleshooting Examples

### Error: Invalid CSV Format

**Problem**:
```
Error: Failed to parse CSV file
Details: Missing required column 'amount'
```

**Solution**:
Ensure CSV has all required columns:
```csv
id,date,description,amount,currency,merchant
```

### Error: Invalid Date Format

**Problem**:
```
ValidationError: Invalid date format for transaction txn_005
Expected: ISO 8601 (YYYY-MM-DDTHH:MM:SS)
Received: 01/15/2024
```

**Solution**:
Use ISO 8601 format:
```csv
txn_005,2024-01-15T10:30:00,Description,100.00,USD,Merchant
```

### Error: Negative Amount

**Problem**:
```
ValidationError: Amount must be positive
Transaction: txn_010, Amount: -50.00
```

**Solution**:
Use positive amounts only. For refunds, mark separately:
```csv
txn_010,2024-01-15T10:30:00,Refund - Store Name,50.00,USD,Store
```

### Warning: Low Confidence Categorization

**Output**:
```
Warning: Low confidence categorization for txn_015
Description: "XYZ Corp Payment"
Category: Uncategorized (confidence: 0.15)
```

**Solution**:
Provide more descriptive transaction descriptions:
```csv
txn_015,2024-01-15T10:30:00,XYZ Corp - Office Supplies,75.00,USD,XYZ Corp
```

### Error: MCP Tool Unavailable

**Problem**:
```
Warning: NLP Categorization Tool unavailable
Falling back to rule-based categorization
```

**Solution**:
1. Check if MCP servers are running
2. Verify configuration in `config/config.py`
3. System will continue with fallback categorization

## Advanced Examples

### Filtering by Date Range

```bash
# Extract specific date range from CSV
awk -F',' '$2 >= "2024-01-01" && $2 <= "2024-01-31"' data/all_transactions.csv > data/january.csv

# Process filtered data
smart-budget-advisor data/january.csv
```

### Combining Multiple Sources

```bash
# Merge CSV files
cat data/bank1.csv data/bank2.csv | sort -t',' -k2 > data/combined.csv

# Remove duplicate headers
sed -i '2,${/^id,date,/d}' data/combined.csv

# Process combined data
smart-budget-advisor data/combined.csv
```

### Automated Monthly Reports

```bash
#!/bin/bash
# monthly_report.sh

MONTH=$(date +%Y-%m)
INPUT="data/transactions_${MONTH}.csv"
OUTPUT="reports/${MONTH}"

smart-budget-advisor "$INPUT" -o "$OUTPUT" -f json markdown csv

echo "Report generated: $OUTPUT"
```

### Custom Analysis with jq

```bash
# Top 5 spending categories
cat output/financial_report_*.json | jq -r '.analysis.stats.category_totals | to_entries | sort_by(.value) | reverse | .[0:5] | .[] | "\(.key): $\(.value)"'

# All high-severity anomalies
cat output/financial_report_*.json | jq '.analysis.anomalies[] | select(.severity == "high")'

# Total potential savings
cat output/financial_report_*.json | jq '[.recommendations[].potential_savings] | add'
```

## Tips and Best Practices

1. **Consistent Data Format**: Use the same CSV/JSON structure for all imports
2. **Descriptive Transactions**: Include merchant and description for better categorization
3. **Regular Analysis**: Run monthly for best insights
4. **Review Anomalies**: Investigate high-severity anomalies promptly
5. **Track Progress**: Compare reports month-over-month
6. **Implement Recommendations**: Start with high-priority items
7. **Backup Data**: Keep copies of transaction files
8. **Version Reports**: Use dated output directories

## Getting Help

```bash
# Show help
smart-budget-advisor --help

# Show version
smart-budget-advisor --version

# Enable debug logging
smart-budget-advisor data.csv --verbose --debug
```

For more information, see:
- [README.md](../README.md) - Installation and setup
- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture
- [MCP_TOOLS.md](MCP_TOOLS.md) - MCP tool configuration
- [A2A_PROTOCOL.md](A2A_PROTOCOL.md) - Agent communication
