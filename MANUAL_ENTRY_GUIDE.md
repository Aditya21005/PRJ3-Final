# ✏️ Manual Transaction Entry Guide

## Overview

The Smart Budget Advisor now supports **manual transaction entry**! You can input your expenses directly in the app without needing to create CSV or JSON files.

## 🚀 How to Use Manual Entry

### Step 1: Select Manual Entry Mode

1. Open the Streamlit app
2. In the sidebar, select **"✏️ Manual Entry"** from the input method options

### Step 2: Add Transactions

Click **"➕ Add/Edit Transactions"** in the sidebar to open the entry form.

#### Option A: Use the Form

Fill in the transaction details:
- **Transaction ID**: Auto-generated (e.g., txn_001)
- **Description**: What you bought (e.g., "Whole Foods Market - Groceries")
- **Amount**: How much you spent (e.g., 125.50)
- **Date**: When the transaction occurred
- **Merchant**: Where you made the purchase
- **Currency**: USD, EUR, GBP, or INR

Click **"➕ Add Transaction"** to save.

#### Option B: Quick Add Buttons

Use the quick add buttons for common expenses:
- 🛒 **Groceries** - $100
- ☕ **Coffee** - $5
- ⛽ **Gas** - $50
- 🍕 **Dining** - $30

These add transactions instantly with one click!

### Step 3: Review Your Transactions

- All added transactions appear in a table
- You can see: ID, Date, Description, Amount, Currency, Merchant
- Use **"🗑️ Clear All"** to start over

### Step 4: Analyze

1. Go back to the sidebar
2. You'll see: "✅ X transactions entered"
3. Click **"🚀 Analyze Transactions"**
4. Wait 30-60 seconds for processing
5. View your personalized insights!

## 💡 Tips & Tricks

### Quick Entry Workflow

1. **Batch Entry**: Add all your transactions at once
2. **Daily Updates**: Add new transactions as they happen
3. **Monthly Review**: Enter a month's worth of expenses

### Best Practices

- **Be Descriptive**: Use clear descriptions (e.g., "Starbucks Coffee" not just "Coffee")
- **Include Merchants**: Helps with categorization
- **Consistent Dates**: Enter transactions in chronological order
- **Check Amounts**: Double-check before adding

### Common Use Cases

#### Track Daily Expenses
```
Morning: Coffee - $5
Lunch: Restaurant - $15
Evening: Groceries - $50
```

#### Monthly Budget Review
```
Add all transactions from the month
Analyze to see spending patterns
Implement recommendations
```

#### What-If Scenarios
```
Enter hypothetical expenses
See how they affect your budget
Make informed spending decisions
```

## 🎯 Example Workflow

### Scenario: Weekly Expense Tracking

**Monday:**
- ☕ Coffee: $5
- 🍕 Lunch: $12

**Tuesday:**
- ⛽ Gas: $45
- 🛒 Groceries: $80

**Wednesday:**
- ☕ Coffee: $5
- 🍕 Dinner: $35

**Thursday:**
- 🛒 Groceries: $60
- 💊 Pharmacy: $25

**Friday:**
- ☕ Coffee: $5
- 🍕 Dinner with friends: $50

**Total: $322**

Click **Analyze** to see:
- Spending by category
- Comparison to your salary
- Recommendations to save money
- Forecast for next month

## 🔄 Real-Time Updates

The app automatically updates when you:
- Add a new transaction
- Clear all transactions
- Use quick add buttons

No need to refresh or reload!

## 📊 What Gets Analyzed

Your manually entered transactions go through the same AI-powered analysis:

1. **Automatic Categorization**
   - Groceries, Dining, Transportation, etc.
   - Based on description and merchant

2. **Spending Analysis**
   - Total spending by category
   - Average transaction amounts
   - Top merchants

3. **Anomaly Detection**
   - Unusual spending patterns
   - Transactions that deviate from normal

4. **Personalized Recommendations**
   - Budget limits for each category
   - Specific action items
   - Potential savings

5. **3-Month Forecast**
   - Future expense projections
   - Confidence intervals
   - Planning insights

## 🎨 Features

### Transaction Table
- **Sortable**: Click column headers
- **Searchable**: Use browser search (Ctrl+F)
- **Exportable**: Copy data to clipboard

### Quick Add Buttons
- **One-Click Entry**: Add common expenses instantly
- **Customizable Amounts**: Edit after adding
- **Smart Defaults**: Reasonable amounts pre-filled

### Form Validation
- **Required Fields**: Description and amount
- **Amount Validation**: Must be positive
- **Date Picker**: Easy date selection
- **Currency Support**: Multiple currencies

## 🔧 Advanced Tips

### Bulk Entry

For many transactions, consider:
1. Enter 5-10 transactions
2. Analyze to see patterns
3. Add more if needed
4. Re-analyze for updated insights

### Category Optimization

Help the AI categorize better:
- **Good**: "Whole Foods Market - Weekly Groceries"
- **Better**: "Whole Foods - Groceries"
- **Best**: "Groceries at Whole Foods"

### Merchant Names

Be consistent with merchant names:
- ✅ "Starbucks" (always)
- ❌ "Starbucks", "starbucks", "STARBUCKS" (mixed)

## 📱 Mobile-Friendly

The manual entry form works great on mobile:
- Touch-friendly buttons
- Responsive layout
- Easy form filling
- Quick add buttons

## 🆚 Manual Entry vs File Upload

### Use Manual Entry When:
- ✅ You have few transactions (<50)
- ✅ You want to add expenses on-the-go
- ✅ You don't have a CSV/JSON file
- ✅ You want to test the app quickly

### Use File Upload When:
- ✅ You have many transactions (>50)
- ✅ You export from your bank
- ✅ You have existing data files
- ✅ You want to analyze historical data

## 🎉 Benefits

### Convenience
- No file creation needed
- Add expenses anytime
- Instant analysis

### Flexibility
- Mix and match entry methods
- Update transactions easily
- Quick what-if scenarios

### Speed
- Faster than creating files
- One-click common expenses
- Real-time updates

## 🔒 Privacy

- All data stays in your browser session
- Nothing saved to disk
- Cleared when you close the browser
- No external data transmission

## 💾 Saving Your Data

To save your manually entered transactions:

1. After analysis, check the `output/` folder
2. Your data is saved in JSON format
3. You can re-upload this file later
4. Or continue adding to it

## 🆘 Troubleshooting

### "Please add transactions first"
- You haven't added any transactions yet
- Click "Add/Edit Transactions" first

### Transactions not showing
- Click "Add Transaction" button in the form
- Check for validation errors
- Ensure description is filled

### Analysis taking long
- Normal for first run (30-60 seconds)
- More transactions = longer processing
- Check logs for errors

## 🎯 Pro Tips

1. **Start Small**: Add 5-10 transactions to test
2. **Use Quick Add**: Faster for common expenses
3. **Be Consistent**: Use same merchant names
4. **Review Before Analyze**: Check all transactions
5. **Save Results**: Download reports after analysis

## 📈 Example Results

After entering 20 transactions totaling $500:

- **Groceries**: $200 (40%)
- **Dining**: $150 (30%)
- **Transportation**: $100 (20%)
- **Other**: $50 (10%)

**Recommendations**:
- Reduce dining by 20% → Save $30/month
- Optimize grocery shopping → Save $40/month
- **Total Potential Savings**: $70/month

## 🚀 Get Started Now!

1. Open the app: `streamlit run app.py`
2. Select "✏️ Manual Entry"
3. Click "Add/Edit Transactions"
4. Start adding your expenses!

Happy budgeting! 💰📊
