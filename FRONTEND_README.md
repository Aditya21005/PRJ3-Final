# 💰 Smart Budget Advisor - Streamlit Frontend

## 🎉 What's New

I've created a beautiful, interactive web interface for your Smart Budget Advisor using Streamlit!

## 🚀 Quick Start

### Option 1: Using the Batch File (Windows)
```bash
run_app.bat
```

### Option 2: Manual Start
```bash
# Install dependencies
pip install streamlit plotly pandas

# Run the app
streamlit run app.py
```

The app will automatically open in your browser at `http://localhost:8501`

## ✨ Features

### 📊 Interactive Dashboard
- **Real-time Analysis**: Upload your transactions and get instant insights
- **Beautiful Visualizations**: Interactive charts powered by Plotly
- **Salary Comparison**: See your spending as a percentage of income

### 🎯 Key Sections

1. **Overview Tab**
   - Spending distribution pie chart
   - Category comparison bar chart
   - Salary vs spending analysis
   - Detailed category breakdown table

2. **Trends Tab**
   - Monthly spending trends over time
   - Top merchants analysis
   - Interactive line charts

3. **Recommendations Tab**
   - Personalized budget advice
   - Potential savings calculations
   - Actionable steps for each category
   - Priority-based recommendations

4. **Forecast Tab**
   - 3-month expense projections
   - Confidence intervals
   - Visual forecast chart
   - Transparent assumptions

5. **Anomalies Tab**
   - Unusual transaction detection
   - Severity indicators
   - Detailed anomaly analysis

### 💡 How to Use

1. **Enter Your Salary**
   - Input your monthly salary in the sidebar
   - See spending as % of income

2. **Upload Transactions**
   - Click "Choose a CSV or JSON file"
   - Or check "Use sample data" to try it out

3. **Analyze**
   - Click "🚀 Analyze Transactions"
   - Wait for processing (30-60 seconds)

4. **Explore**
   - Navigate through tabs
   - Hover over charts for details
   - Expand recommendations for action items

## 📊 Sample Data

The app includes sample data with 40 transactions. Click "Use sample data" to see it in action!

## 🎨 Features Highlights

### Interactive Charts
- **Hover Information**: Detailed data on hover
- **Zoom & Pan**: Click and drag to zoom
- **Download**: Save charts as images
- **Responsive**: Works on all screen sizes

### Smart Metrics
- **Total Spending**: See your overall expenses
- **Transaction Count**: Number of transactions analyzed
- **Anomalies**: Unusual spending detected
- **Potential Savings**: How much you can save

### Color-Coded Insights
- 🔴 High Priority - Immediate action needed
- 🟡 Medium Priority - Should address soon
- 🟢 Low Priority - Monitor and optimize

## 📁 File Formats

**CSV Example:**
```csv
id,date,description,amount,currency,merchant
txn_001,2024-01-15T10:30:00,Whole Foods Market,125.50,USD,Whole Foods
```

**JSON Example:**
```json
[
  {
    "id": "txn_001",
    "date": "2024-01-15T10:30:00",
    "description": "Whole Foods Market",
    "amount": 125.50,
    "currency": "USD",
    "merchant": "Whole Foods"
  }
]
```

## 🔧 Technical Details

### Built With
- **Streamlit**: Web framework
- **Plotly**: Interactive charts
- **Pandas**: Data manipulation
- **Python 3.10+**: Backend processing

### Architecture
- Frontend: Streamlit app (`app.py`)
- Backend: Smart Budget Advisor agents
- State Management: Session-based (no database)
- Processing: Real-time analysis

## 💻 Development

### Project Structure
```
smart-budget-advisor/
├── app.py                 # Streamlit frontend
├── src/                   # Backend agents
├── data/                  # Sample data
├── output/                # Generated reports
└── logs/                  # Activity logs
```

### Customization
You can customize:
- Color schemes in the CSS section
- Chart types and layouts
- Metrics displayed
- Tab organization

## 🐛 Troubleshooting

### Port Already in Use
```bash
streamlit run app.py --server.port 8502
```

### Module Not Found
```bash
pip install -r requirements.txt
```

### Slow Processing
- Normal for first run (30-60 seconds)
- Try sample data first
- Check logs for errors

## 📈 Performance

- **Small datasets** (<100 transactions): ~10 seconds
- **Medium datasets** (100-500 transactions): ~30 seconds
- **Large datasets** (500+ transactions): ~60 seconds

## 🔒 Privacy

- All processing happens locally
- No data sent to external servers
- Session-only storage
- No tracking or analytics

## 🎯 Next Steps

1. Run the app: `run_app.bat` or `streamlit run app.py`
2. Try with sample data first
3. Upload your own transactions
4. Explore all tabs and features
5. Implement top recommendations

## 📚 Documentation

- **Full Guide**: See `STREAMLIT_GUIDE.md`
- **Main README**: See `README.md`
- **API Docs**: See `docs/` folder

## 🎉 Enjoy!

Your Smart Budget Advisor now has a beautiful, interactive frontend! Start analyzing your finances with ease. 💰📊

---

**Questions?** Check the troubleshooting section or review the main documentation.
