"""Streamlit Frontend for Smart Budget and Expense Advisor.

This application provides an interactive web interface for analyzing financial
transactions, viewing spending patterns, and receiving personalized budget recommendations.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
from datetime import datetime
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.main_controller import MainController
from src.models.financial_models import FinalReport, TransactionCategory


USD_TO_INR = 1 / 0.012
SUPPORTED_OUTPUT_CURRENCIES = {"USD": "USD ($)", "INR": "INR (₹)"}


def normalize_output_currency(currency: str) -> str:
    return currency if currency in SUPPORTED_OUTPUT_CURRENCIES else "USD"


def currency_symbol(currency: str) -> str:
    return "₹" if normalize_output_currency(currency) == "INR" else "$"


def convert_from_usd(amount: float, currency: str) -> float:
    if normalize_output_currency(currency) == "INR":
        return amount * USD_TO_INR
    return amount


def convert_to_usd(amount: float, currency: str) -> float:
    if normalize_output_currency(currency) == "INR":
        return amount / USD_TO_INR
    return amount


def format_money(amount_usd: float, currency: str) -> str:
    return f"{currency_symbol(currency)}{convert_from_usd(amount_usd, currency):,.2f}"


def markdown_safe_money_text(text: str) -> str:
    return text.replace("$", "\\$")


# Page configuration
st.set_page_config(
    page_title="Smart Budget Advisor",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .recommendation-card {
        background-color: #e8f4f8;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 4px solid #1f77b4;
    }
    .anomaly-card {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 4px solid #ffc107;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables."""
    if 'report' not in st.session_state:
        st.session_state.report = None
    if 'salary' not in st.session_state:
        st.session_state.salary = 5000.0
    if 'processed' not in st.session_state:
        st.session_state.processed = False
    if 'manual_transactions' not in st.session_state:
        st.session_state.manual_transactions = []
    if 'input_mode' not in st.session_state:
        st.session_state.input_mode = 'file'  # 'file' or 'manual'
    if 'output_currency' not in st.session_state:
        st.session_state.output_currency = 'USD'
    if 'salary_currency' not in st.session_state:
        st.session_state.salary_currency = 'USD'
    if 'data_cleaning_preview' not in st.session_state:
        st.session_state.data_cleaning_preview = None
    if 'budget_alerts' not in st.session_state:
        st.session_state.budget_alerts = []
    if 'financial_goal' not in st.session_state:
        st.session_state.financial_goal = {
            'name': 'Laptop',
            'target_amount': 1000.0,
            'current_saved': 0.0,
            'monthly_contribution': 100.0
        }


def save_manual_transactions_to_file(transactions):
    """Save manually entered transactions to a temporary JSON file."""
    temp_dir = Path("temp")
    temp_dir.mkdir(exist_ok=True)
    temp_file = temp_dir / "manual_transactions.json"
    
    with open(temp_file, 'w') as f:
        json.dump(transactions, f, indent=2)
    
    return str(temp_file)


def process_transactions(file_path: str, salary: float, output_currency: str, salary_currency: str):
    """Process transactions and generate report."""
    try:
        with st.spinner("🔄 Processing transactions..."):
            # Initialize controller
            log_file = Path("logs") / "agent_activities.log"
            controller = MainController(log_file=log_file)
            
            # Process transactions
            output_currency = normalize_output_currency(output_currency)
            final_report = controller.process_transactions(
                input_file=file_path,
                output_dir="./output",
                output_formats=['json', 'markdown'],
                output_currency=output_currency,
                monthly_salary_usd=convert_to_usd(salary, salary_currency)
            )
            
            # Store in session state
            st.session_state.report = final_report
            st.session_state.salary = salary
            st.session_state.salary_currency = salary_currency
            st.session_state.output_currency = output_currency
            st.session_state.data_cleaning_preview = controller.state_manager.get("data_cleaning_preview")
            st.session_state.budget_alerts = controller.state_manager.get("budget_alerts", [])
            st.session_state.processed = True
            
            return final_report
    except Exception as e:
        st.error(f"Error processing transactions: {str(e)}")
        return None


def process_manual_transactions(transactions, salary: float, output_currency: str, salary_currency: str):
    """Process manually entered transactions."""
    if not transactions:
        st.error("No transactions to process!")
        return None
    
    # Save to temporary file
    temp_file = save_manual_transactions_to_file(transactions)
    
    # Process using the standard flow
    return process_transactions(temp_file, salary, output_currency, salary_currency)


def safe_months_count(report: FinalReport) -> int:
    return max(1, len(report.analysis.monthly_trends) if report.analysis.monthly_trends else 1)


def current_goal_usd(output_currency: str) -> dict:
    goal = st.session_state.financial_goal
    return {
        'name': goal.get('name') or 'Goal',
        'target_amount': convert_to_usd(float(goal.get('target_amount', 0.0)), output_currency),
        'current_saved': convert_to_usd(float(goal.get('current_saved', 0.0)), output_currency),
        'monthly_contribution': convert_to_usd(float(goal.get('monthly_contribution', 0.0)), output_currency),
    }


def months_to_goal(target_amount: float, current_saved: float, monthly_contribution: float) -> float:
    remaining = max(0.0, target_amount - current_saved)
    if remaining == 0:
        return 0.0
    if monthly_contribution <= 0:
        return float('inf')
    return remaining / monthly_contribution


def goal_timeline_improvement(target_amount: float, current_saved: float, monthly_contribution: float, extra_monthly_savings: float) -> dict:
    current_months = months_to_goal(target_amount, current_saved, monthly_contribution)
    improved_months = months_to_goal(target_amount, current_saved, monthly_contribution + max(0.0, extra_monthly_savings))
    months_saved = 0.0 if current_months == float('inf') else max(0.0, current_months - improved_months)
    return {
        'current_months': current_months,
        'improved_months': improved_months,
        'months_saved': months_saved
    }


def calculate_budget_alerts(report: FinalReport, custom_limits: dict | None = None) -> list:
    stored_alerts = st.session_state.get('budget_alerts', [])
    if stored_alerts and custom_limits is None:
        severity_order = {'over_budget': 0, 'near_limit': 1, 'within_limit': 2}
        return sorted(stored_alerts, key=lambda alert: (severity_order.get(alert.get('severity'), 3), -alert.get('usage_percentage', 0)))

    alerts = []
    custom_limits = custom_limits or {}

    for rec in report.recommendations:
        limit = custom_limits.get(rec.category.value, rec.recommended_limit)
        if limit <= 0:
            continue
        usage = (rec.current_spending / limit) * 100
        overage = max(0.0, rec.current_spending - limit)
        if usage >= 110:
            severity = 'over_budget'
        elif usage >= 90:
            severity = 'near_limit'
        else:
            severity = 'within_limit'
        alerts.append({
            'category': rec.category.value,
            'current_spending': rec.current_spending,
            'limit': limit,
            'overage': overage,
            'usage_percentage': usage,
            'severity': severity,
            'message': f"{rec.category.value} is using {usage:.0f}% of its budget limit.",
            'salary_usage_percentage': None,
            'salary_budget_limit': None,
            'salary_budget_ratio': None
        })

    severity_order = {'over_budget': 0, 'near_limit': 1, 'within_limit': 2}
    return sorted(alerts, key=lambda alert: (severity_order.get(alert.get('severity'), 3), -alert.get('usage_percentage', 0)))


def calculate_salary_summary(report: FinalReport, salary: float, output_currency: str, salary_currency: str | None = None) -> dict:
    salary_usd = convert_to_usd(salary, salary_currency or output_currency)
    months_count = safe_months_count(report)
    avg_monthly_spending = report.total_spending / months_count
    remaining_balance_usd = max(0.0, salary_usd - avg_monthly_spending) if salary_usd > 0 else 0.0
    spending_ratio = (avg_monthly_spending / salary_usd) if salary_usd > 0 else 1.0
    savings_rate = max(0.0, remaining_balance_usd / salary_usd) if salary_usd > 0 else 0.0
    return {
        'salary_usd': salary_usd,
        'avg_monthly_spending': avg_monthly_spending,
        'remaining_balance_usd': remaining_balance_usd,
        'spending_ratio': spending_ratio,
        'savings_rate': savings_rate,
    }


def calculate_financial_health_score(report: FinalReport, salary: float, output_currency: str, alerts: list | None = None, salary_currency: str | None = None) -> dict:
    salary_summary = calculate_salary_summary(report, salary, output_currency, salary_currency)
    salary_usd = salary_summary['salary_usd']
    avg_monthly_spending = salary_summary['avg_monthly_spending']
    total_savings = sum(rec.potential_savings for rec in report.recommendations)
    recurring_total = sum(item.average_amount for item in report.analysis.recurring_transactions)
    alerts = alerts or []

    score = 100.0
    spending_ratio = salary_summary['spending_ratio']
    savings_rate = salary_summary['savings_rate']
    remaining_balance_usd = salary_summary['remaining_balance_usd']

    if spending_ratio > 0.90:
        score -= 30
    elif spending_ratio > 0.75:
        score -= 20
    elif spending_ratio > 0.60:
        score -= 10

    if savings_rate < 0.10:
        score -= 20
    elif savings_rate < 0.20:
        score -= 10

    score -= min(15, len(report.analysis.anomalies) * 2)
    score -= min(15, sum(1 for alert in alerts if alert.get('severity') == 'over_budget') * 5)
    if salary_usd > 0 and recurring_total / salary_usd > 0.20:
        score -= 10
    if report.total_spending > 0 and total_savings / report.total_spending > 0.10:
        score -= 5

    score = max(0, min(100, round(score)))
    if score >= 80:
        status = 'Excellent'
    elif score >= 65:
        status = 'Good'
    elif score >= 45:
        status = 'Needs Attention'
    else:
        status = 'Critical'

    tips = []
    if spending_ratio > 0.75:
        tips.append('Reduce monthly spending below 75% of salary.')
    if savings_rate < 0.20:
        tips.append('Aim for at least a 20% monthly savings rate.')
    if report.analysis.anomalies:
        tips.append('Review unusual transactions before they become recurring costs.')
    if recurring_total > 0:
        tips.append('Audit recurring subscriptions and cancel low-value services.')
    if total_savings > 0:
        tips.append('Apply recommendation savings directly toward your active goal.')

    return {
        'score': score,
        'status': status,
        'tips': tips[:4],
        'avg_monthly_spending': avg_monthly_spending,
        'savings_rate': savings_rate,
        'recurring_total': recurring_total,
        'remaining_balance_usd': remaining_balance_usd,
        'spending_ratio': spending_ratio,
    }


def simulate_what_if(category_total: float, reduction_value: float, reduction_mode: str, extra_savings: float = 0.0) -> dict:
    if reduction_mode == 'Percent':
        category_savings = category_total * max(0.0, reduction_value) / 100
    else:
        category_savings = min(category_total, max(0.0, reduction_value))
    total_extra_savings = category_savings + max(0.0, extra_savings)
    return {
        'new_category_spending': max(0.0, category_total - category_savings),
        'category_savings': category_savings,
        'total_extra_savings': total_extra_savings
    }


def create_category_pie_chart(report: FinalReport, output_currency: str):
    """Create pie chart for spending by category."""
    categories = []
    amounts = []
    
    for category, amount in report.analysis.stats.category_totals.items():
        categories.append(category.value)
        amounts.append(convert_from_usd(amount, output_currency))
    
    fig = px.pie(
        values=amounts,
        names=categories,
        title="Spending Distribution by Category",
        hole=0.4,
        color_discrete_sequence=px.colors.qualitative.Set3
    )
    
    fig.update_traces(
        textposition='inside',
        textinfo='percent+label',
        hovertemplate=f'<b>%{{label}}</b><br>Amount: {currency_symbol(output_currency)}%{{value:,.2f}}<br>Percentage: %{{percent}}<extra></extra>'
    )
    
    fig.update_layout(
        showlegend=True,
        height=500,
        font=dict(size=12)
    )
    
    return fig


def create_category_bar_chart(report: FinalReport, output_currency: str):
    """Create bar chart for spending by category."""
    categories = []
    amounts = []
    
    for category, amount in sorted(
        report.analysis.stats.category_totals.items(),
        key=lambda x: x[1],
        reverse=True
    ):
        categories.append(category.value)
        amounts.append(convert_from_usd(amount, output_currency))
    
    fig = go.Figure(data=[
        go.Bar(
            x=categories,
            y=amounts,
            marker_color='lightblue',
            text=[f'{currency_symbol(output_currency)}{amt:,.2f}' for amt in amounts],
            textposition='outside',
            hovertemplate=f'<b>%{{x}}</b><br>Amount: {currency_symbol(output_currency)}%{{y:,.2f}}<extra></extra>'
        )
    ])
    
    fig.update_layout(
        title="Spending by Category",
        xaxis_title="Category",
        yaxis_title=f"Amount ({currency_symbol(output_currency)})",
        height=500,
        showlegend=False
    )
    
    return fig


def create_monthly_trend_chart(report: FinalReport, output_currency: str):
    """Create line chart for monthly spending trends."""
    monthly_data = report.analysis.monthly_trends
    
    if not monthly_data:
        return None
    
    # Prepare data
    months = sorted(monthly_data.keys())
    
    # Get all categories
    all_categories = set()
    for month_data in monthly_data.values():
        all_categories.update(month_data.keys())
    
    # Create traces for each category
    fig = go.Figure()
    
    for category in all_categories:
        amounts = [convert_from_usd(monthly_data[month].get(category, 0), output_currency) for month in months]
        
        fig.add_trace(go.Scatter(
            x=months,
            y=amounts,
            mode='lines+markers',
            name=category.value,
            hovertemplate=f'<b>%{{fullData.name}}</b><br>Month: %{{x}}<br>Amount: {currency_symbol(output_currency)}%{{y:,.2f}}<extra></extra>'
        ))
    
    fig.update_layout(
        title="Monthly Spending Trends by Category",
        xaxis_title="Month",
        yaxis_title=f"Amount ({currency_symbol(output_currency)})",
        height=500,
        hovermode='x unified'
    )
    
    return fig


def create_forecast_chart(report: FinalReport, output_currency: str):
    """Create chart for expense forecast."""
    forecast = report.forecast
    
    months = list(forecast.monthly_projections.keys())
    projections = [convert_from_usd(amount, output_currency) for amount in forecast.monthly_projections.values()]

    # Get confidence intervals
    lower_bounds = [convert_from_usd(forecast.confidence_intervals[month][0], output_currency) for month in months]
    upper_bounds = [convert_from_usd(forecast.confidence_intervals[month][1], output_currency) for month in months]
    
    fig = go.Figure()
    
    # Add confidence interval
    fig.add_trace(go.Scatter(
        x=months + months[::-1],
        y=upper_bounds + lower_bounds[::-1],
        fill='toself',
        fillcolor='rgba(31, 119, 180, 0.2)',
        line=dict(color='rgba(255,255,255,0)'),
        name='Confidence Interval',
        showlegend=True,
        hoverinfo='skip'
    ))
    
    # Add projection line
    fig.add_trace(go.Scatter(
        x=months,
        y=projections,
        mode='lines+markers',
        name='Projected Spending',
        line=dict(color='#1f77b4', width=3),
        marker=dict(size=10),
        hovertemplate=f'<b>%{{x}}</b><br>Projected: {currency_symbol(output_currency)}%{{y:,.2f}}<extra></extra>'
    ))
    
    fig.update_layout(
        title="3-Month Expense Forecast",
        xaxis_title="Month",
        yaxis_title=f"Amount ({currency_symbol(output_currency)})",
        height=400,
        hovermode='x unified'
    )
    
    return fig


def create_salary_comparison_chart(report: FinalReport, salary: float, output_currency: str, salary_currency: str | None = None):
    """Create chart comparing spending to salary."""
    salary_summary = calculate_salary_summary(report, salary, output_currency, salary_currency)
    salary_usd = salary_summary['salary_usd']
    avg_monthly_spending = salary_summary['avg_monthly_spending']
    spending_pct = salary_summary['spending_ratio'] * 100
    savings_usd = salary_summary['remaining_balance_usd']

    fig = go.Figure(data=[
        go.Bar(
            x=['Monthly Salary', 'Avg Monthly Spending', 'Remaining Balance'],
            y=[convert_from_usd(salary_usd, output_currency), convert_from_usd(avg_monthly_spending, output_currency), convert_from_usd(savings_usd, output_currency)],
            marker_color=['#2ecc71', '#e74c3c', '#3498db'],
            text=[format_money(salary_usd, output_currency), format_money(avg_monthly_spending, output_currency), format_money(savings_usd, output_currency)],
            textposition='outside',
            hovertemplate=f'<b>%{{x}}</b><br>Amount: {currency_symbol(output_currency)}%{{y:,.2f}}<extra></extra>'
        )
    ])

    fig.update_layout(
        title=f"Salary vs Spending Analysis (Spending: {spending_pct:.1f}% of salary)",
        yaxis_title=f"Amount ({currency_symbol(output_currency)})",
        height=400,
        showlegend=False
    )

    return fig


def display_sidebar():
    """Display sidebar with input controls."""
    st.sidebar.markdown("## 💰 Smart Budget Advisor")
    st.sidebar.markdown("---")
    
    st.sidebar.markdown("### Currency")
    selected_currency_label = st.sidebar.selectbox(
        "Output Currency",
        options=list(SUPPORTED_OUTPUT_CURRENCIES.values()),
        index=list(SUPPORTED_OUTPUT_CURRENCIES).index(st.session_state.output_currency),
        help="All results, charts, and saved reports will use this currency"
    )
    output_currency = next(
        currency for currency, label in SUPPORTED_OUTPUT_CURRENCIES.items()
        if label == selected_currency_label
    )
    st.session_state.output_currency = output_currency

    # Salary input
    st.sidebar.markdown("### Your Financial Profile")
    selected_salary_currency_label = st.sidebar.selectbox(
        "Salary Currency",
        options=list(SUPPORTED_OUTPUT_CURRENCIES.values()),
        index=list(SUPPORTED_OUTPUT_CURRENCIES).index(st.session_state.salary_currency),
        help="Choose the currency of your salary/income input"
    )
    salary_currency = next(
        currency for currency, label in SUPPORTED_OUTPUT_CURRENCIES.items()
        if label == selected_salary_currency_label
    )
    st.session_state.salary_currency = salary_currency
    salary = st.sidebar.number_input(
        f"Monthly Salary ({currency_symbol(salary_currency)})",
        min_value=0.0,
        value=st.session_state.salary,
        step=100.0,
        help=f"Enter your monthly salary in {salary_currency}; it will be converted internally before budget analysis"
    )
    
    st.sidebar.markdown("---")
    
    st.sidebar.markdown("### Financial Goal")
    goal = st.session_state.financial_goal
    goal['name'] = st.sidebar.text_input("Goal Name", value=goal.get('name', 'Laptop'))
    goal['target_amount'] = st.sidebar.number_input(
        f"Goal Target ({currency_symbol(output_currency)})",
        min_value=0.0,
        value=float(goal.get('target_amount', 1000.0)),
        step=100.0
    )
    goal['current_saved'] = st.sidebar.number_input(
        f"Current Saved ({currency_symbol(output_currency)})",
        min_value=0.0,
        value=float(goal.get('current_saved', 0.0)),
        step=100.0
    )
    goal['monthly_contribution'] = st.sidebar.number_input(
        f"Monthly Goal Contribution ({currency_symbol(output_currency)})",
        min_value=0.0,
        value=float(goal.get('monthly_contribution', 100.0)),
        step=50.0
    )
    st.session_state.financial_goal = goal

    # Input mode selection
    st.sidebar.markdown("### Input Method")
    input_mode = st.sidebar.radio(
        "Choose input method:",
        ["📁 Upload File", "✏️ Manual Entry", "📊 Sample Data"],
        index=0 if st.session_state.input_mode == 'file' else 1
    )
    
    st.sidebar.markdown("---")
    
    if input_mode == "📁 Upload File":
        st.session_state.input_mode = 'file'
        
        # File upload
        st.sidebar.markdown("### Upload Transactions")
        uploaded_file = st.sidebar.file_uploader(
            "Choose a CSV or JSON file",
            type=['csv', 'json'],
            help="Upload your transaction data file"
        )
        
        # Process button
        if st.sidebar.button("🚀 Analyze Transactions", type="primary"):
            if uploaded_file is not None:
                # Save uploaded file temporarily
                temp_path = Path("temp") / uploaded_file.name
                temp_path.parent.mkdir(exist_ok=True)
                
                with open(temp_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                process_transactions(str(temp_path), salary, output_currency, salary_currency)
            else:
                st.sidebar.error("Please upload a file")
    
    elif input_mode == "✏️ Manual Entry":
        st.session_state.input_mode = 'manual'
        st.sidebar.markdown("### Manual Transaction Entry")
        st.sidebar.info("💡 Add transactions below, then click 'Analyze'")
        
        # Button to show manual entry form in main area
        if st.sidebar.button("➕ Add/Edit Transactions", type="secondary"):
            st.session_state.show_manual_form = True
        
        # Show transaction count
        if st.session_state.manual_transactions:
            st.sidebar.success(f"✅ {len(st.session_state.manual_transactions)} transactions entered")
        
        # Process button
        if st.sidebar.button("🚀 Analyze Transactions", type="primary"):
            if st.session_state.manual_transactions:
                process_manual_transactions(st.session_state.manual_transactions, salary, output_currency, salary_currency)
            else:
                st.sidebar.error("Please add transactions first")
    
    else:  # Sample Data
        st.session_state.input_mode = 'sample'
        st.sidebar.markdown("### Sample Data")
        st.sidebar.info("Using 40 sample transactions")
        
        # Process button
        if st.sidebar.button("🚀 Analyze Transactions", type="primary"):
            file_path = "data/sample_transactions.csv"
            process_transactions(file_path, salary, output_currency, salary_currency)
    
    st.sidebar.markdown("---")
    
    # Info section
    with st.sidebar.expander("ℹ️ About"):
        st.markdown("""
        **Smart Budget Advisor** uses AI agents to:
        - 📊 Analyze your spending patterns
        - 🔍 Detect unusual transactions
        - 💡 Generate personalized recommendations
        - 📈 Forecast future expenses
        
        **Input Methods:**
        - 📁 Upload CSV/JSON file
        - ✏️ Enter transactions manually
        - 📊 Use sample data
        """)
    
    return salary, output_currency, salary_currency


def display_data_cleaning_preview():
    preview = st.session_state.get('data_cleaning_preview')
    if not preview:
        return

    with st.expander("Data Cleaning Preview", expanded=False):
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Rows Detected", preview.get('total_rows', 0))
        col2.metric("Valid Rows", preview.get('valid_rows', 0))
        col3.metric("Failed Rows", preview.get('failed_rows', 0))
        col4.metric("Generated IDs", preview.get('generated_ids', 0))

        mapped_columns = preview.get('mapped_columns', {})
        if mapped_columns:
            st.markdown("**Detected Column Mapping**")
            st.dataframe(
                pd.DataFrame([
                    {'Source Column': source, 'Used As': target}
                    for source, target in mapped_columns.items()
                ]),
                use_container_width=True,
                hide_index=True
            )

        amount_sources = preview.get('selected_amount_sources', {})
        if amount_sources:
            st.markdown("**Amount Sources Used**")
            st.write(', '.join(f"{source}: {count}" for source, count in amount_sources.items()))

        if preview.get('category_hint_rows'):
            st.info(f"Used category hints for {preview['category_hint_rows']} row(s).")

        for example in preview.get('validation_examples', []):
            st.warning(example)


def display_main_content(report: FinalReport, salary: float, output_currency: str, salary_currency: str):
    """Display main content area with analysis results."""
    
    # Header
    st.markdown('<p class="main-header">💰 Smart Budget & Expense Analysis</p>', unsafe_allow_html=True)
    
    alerts = calculate_budget_alerts(report)
    health = calculate_financial_health_score(report, salary, output_currency, alerts, salary_currency)
    display_data_cleaning_preview()

    # Key metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "Total Spending",
            format_money(report.total_spending, output_currency),
            delta=None
        )
    
    with col2:
        st.metric(
            "Transactions",
            f"{report.transaction_count}",
            delta=None
        )
    
    with col3:
        st.metric(
            "Anomalies",
            f"{len(report.analysis.anomalies)}",
            delta=None
        )
    
    with col4:
        total_savings = sum(r.potential_savings for r in report.recommendations)
        st.metric(
            "Potential Savings",
            format_money(total_savings, output_currency),
            delta=f"{(total_savings/report.total_spending*100):.1f}%" if report.total_spending > 0 else "0%"
        )

    with col5:
        st.metric(
            "Health Score",
            f"{health['score']}/100",
            delta=health['status']
        )

    st.markdown("---")
    
    # Tabs for different views
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Overview",
        "📈 Trends",
        "💡 Recommendations",
        "🔮 Forecast",
        "⚠️ Anomalies",
        "🎯 What-If & Goals"
    ])
    
    with tab1:
        display_overview_tab(report, salary, output_currency, salary_currency)
    
    with tab2:
        display_trends_tab(report, output_currency)
    
    with tab3:
        display_recommendations_tab(report, output_currency)
    
    with tab4:
        display_forecast_tab(report, output_currency)
    
    with tab5:
        display_anomalies_tab(report, output_currency)

    with tab6:
        display_what_if_goals_tab(report, salary, output_currency, salary_currency)


def display_overview_tab(report: FinalReport, salary: float, output_currency: str, salary_currency: str):
    """Display overview tab content."""
    st.markdown("### 📊 Spending Overview")
    alerts = calculate_budget_alerts(report)
    health = calculate_financial_health_score(report, salary, output_currency, alerts, salary_currency)
    salary_summary = calculate_salary_summary(report, salary, output_currency, salary_currency)

    health_col1, health_col2, health_col3 = st.columns(3)
    health_col1.metric("Financial Health", f"{health['score']}/100", health['status'])
    health_col2.metric("Estimated Savings Rate", f"{health['savings_rate'] * 100:.1f}%")
    health_col3.metric("Recurring Load", format_money(health['recurring_total'], output_currency))

    salary_col1, salary_col2, salary_col3 = st.columns(3)
    salary_col1.metric("Avg Monthly Spending", format_money(salary_summary['avg_monthly_spending'], output_currency))
    salary_col2.metric("Remaining Balance", format_money(salary_summary['remaining_balance_usd'], output_currency))
    salary_col3.metric("Salary Usage", f"{salary_summary['spending_ratio'] * 100:.1f}%")

    evaluation = report.analysis.anomaly_evaluation
    if evaluation is not None:
        st.markdown("### Anomaly Evaluation")
        eval_col1, eval_col2, eval_col3, eval_col4 = st.columns(4)
        eval_col1.metric("Accuracy", f"{evaluation.accuracy * 100:.1f}%")
        eval_col2.metric("Precision", f"{evaluation.precision * 100:.1f}%")
        eval_col3.metric("Recall", f"{evaluation.recall * 100:.1f}%")
        eval_col4.metric("F1 Score", f"{evaluation.f1_score * 100:.1f}%")

    if health['tips']:
        with st.expander("Health Improvement Tips", expanded=True):
            for tip in health['tips']:
                st.markdown(f"- {tip}")

    col1, col2 = st.columns(2)
    
    with col1:
        # Pie chart
        fig_pie = create_category_pie_chart(report, output_currency)
        st.plotly_chart(fig_pie, use_container_width=True)
    
    with col2:
        # Bar chart
        fig_bar = create_category_bar_chart(report, output_currency)
        st.plotly_chart(fig_bar, use_container_width=True)
    
    # Salary comparison
    st.markdown("### 💵 Salary vs Spending")
    fig_salary = create_salary_comparison_chart(report, salary, output_currency, salary_currency)
    st.plotly_chart(fig_salary, use_container_width=True)
    
    # Category breakdown table
    st.markdown("### 📋 Category Breakdown")
    
    category_data = []
    for category, total in sorted(
        report.analysis.stats.category_totals.items(),
        key=lambda x: x[1],
        reverse=True
    ):
        avg = report.analysis.stats.category_averages[category]
        count = report.analysis.stats.transaction_counts[category]
        pct = (total / report.total_spending * 100) if report.total_spending > 0 else 0
        
        category_data.append({
            'Category': category.value,
            'Total': format_money(total, output_currency),
            'Average': format_money(avg, output_currency),
            'Count': count,
            '% of Total': f'{pct:.1f}%'
        })
    
    df = pd.DataFrame(category_data)
    st.dataframe(df, use_container_width=True, hide_index=True)


def display_trends_tab(report: FinalReport, output_currency: str):
    """Display trends tab content."""
    st.markdown("### 📈 Monthly Spending Trends")

    st.markdown("### Recurring Transactions and Subscriptions")
    display_recurring_transactions(report, output_currency)

    fig_trends = create_monthly_trend_chart(report, output_currency)
    if fig_trends:
        st.plotly_chart(fig_trends, use_container_width=True)
    else:
        st.info("Not enough data to display monthly trends")
    
    # Top merchants
    if report.analysis.stats.top_merchants:
        st.markdown("### 🏪 Top Merchants")
        
        merchant_data = []
        for merchant, amount in report.analysis.stats.top_merchants[:10]:
            pct = (amount / report.total_spending * 100) if report.total_spending > 0 else 0
            merchant_data.append({
                'Merchant': merchant,
                'Total Spent': format_money(amount, output_currency),
                '% of Total': f'{pct:.1f}%'
            })
        
        df = pd.DataFrame(merchant_data)
        st.dataframe(df, use_container_width=True, hide_index=True)


def display_goal_based_recommendations(report: FinalReport, output_currency: str):
    goal = current_goal_usd(output_currency)
    if goal['target_amount'] <= 0 or not report.recommendations:
        return

    best_recommendations = [rec for rec in report.recommendations if rec.potential_savings > 0]
    if not best_recommendations:
        return

    st.markdown("### Goal-Based Recommendations")
    for rec in best_recommendations[:3]:
        timeline = goal_timeline_improvement(
            goal['target_amount'],
            goal['current_saved'],
            goal['monthly_contribution'],
            rec.potential_savings
        )
        if timeline['months_saved'] <= 0:
                st.info(markdown_safe_money_text(
                f"Apply {format_money(rec.potential_savings, output_currency)} from {rec.category.value} toward your {goal['name']} goal."
            ))
        else:
            st.info(markdown_safe_money_text(
                f"Reduce {rec.category.value} by {format_money(rec.potential_savings, output_currency)}/month "
                f"to reach your {goal['name']} goal {timeline['months_saved']:.1f} months earlier."
            ))


def display_recommendations_tab(report: FinalReport, output_currency: str):
    """Display recommendations tab content."""
    st.markdown("### 💡 Personalized Budget Recommendations")

    alerts = calculate_budget_alerts(report)
    if alerts:
        st.markdown("### Budget Limit Alerts")
        alert_data = []
        for alert in alerts:
            if isinstance(alert.get('category'), TransactionCategory):
                category_label = alert['category'].value
            else:
                category_label = str(alert.get('category'))
            salary_usage = alert.get('salary_usage_percentage')
            salary_budget_limit = alert.get('salary_budget_limit')
            salary_budget_ratio = alert.get('salary_budget_ratio')
            alert_data.append({
                'Category': category_label,
                'Status': str(alert.get('severity', '')).replace('_', ' ').title(),
                'Current': format_money(float(alert.get('current_spending', 0.0)), output_currency),
                'Salary Usage': f"{float(salary_usage):.1f}%" if salary_usage is not None else "—",
                'Salary Target': f"{float(salary_budget_ratio) * 100:.0f}%" if salary_budget_ratio is not None else "—",
                'Salary Budget': format_money(float(salary_budget_limit), output_currency) if salary_budget_limit is not None else "—",
                'Recommended Limit': format_money(float(alert.get('limit', 0.0)), output_currency),
                'Limit Usage': f"{float(alert.get('usage_percentage', 0.0)):.0f}%"
            })
        st.dataframe(pd.DataFrame(alert_data), use_container_width=True, hide_index=True)

    if not report.recommendations:
        st.info("No specific recommendations at this time. Your spending appears well-balanced!")
        return

    # Summary
    total_savings = sum(r.potential_savings for r in report.recommendations)
    st.success(f"💰 Potential Monthly Savings: **{format_money(total_savings, output_currency)}**")
    display_goal_based_recommendations(report, output_currency)

    # Display each recommendation
    for i, rec in enumerate(report.recommendations, 1):
        priority_colors = {
            'high': '🔴',
            'medium': '🟡',
            'low': '🟢'
        }
        
        with st.expander(
            f"{priority_colors[rec.priority]} {i}. {rec.category.value} - {rec.priority.upper()} Priority",
            expanded=(i <= 3)
        ):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Current Spending", format_money(rec.current_spending, output_currency))
            
            with col2:
                st.metric("Recommended Limit", format_money(rec.recommended_limit, output_currency))
            
            with col3:
                st.metric("Potential Savings", format_money(rec.potential_savings, output_currency))
            
            if rec.smart_insight:
                st.markdown("**AI Smart Insight:**")
                st.info(markdown_safe_money_text(rec.smart_insight))

            if rec.predicted_next_month_spending is not None or rec.suggestion_types:
                st.markdown("**AI Model Details:**")
                detail_col1, detail_col2, detail_col3 = st.columns(3)

                with detail_col1:
                    if rec.predicted_next_month_spending is not None:
                        st.metric("Predicted Next Month", format_money(rec.predicted_next_month_spending, output_currency))

                with detail_col2:
                    st.metric("Model Confidence", f"{rec.model_confidence * 100:.0f}%")

                with detail_col3:
                    if rec.suggestion_types:
                        labels = [item.replace('_', ' ').title() for item in rec.suggestion_types]
                        st.write(", ".join(labels))

            st.markdown("**Action Items:**")
            for action in rec.action_items:
                st.markdown(f"- {markdown_safe_money_text(action)}")


def display_recurring_transactions(report: FinalReport, output_currency: str):
    recurring = report.analysis.recurring_transactions
    if not recurring:
        st.info("No recurring transactions or subscriptions detected yet.")
        return

    data = []
    for item in recurring:
        data.append({
            'Merchant': item.merchant,
            'Category': item.category.value,
            'Average Amount': format_money(item.average_amount, output_currency),
            'Occurrences': item.occurrences,
            'Frequency': item.frequency.title(),
            'Subscription': 'Yes' if item.is_subscription else 'Likely Recurring',
            'Confidence': f"{item.confidence * 100:.0f}%"
        })
    st.dataframe(pd.DataFrame(data), use_container_width=True, hide_index=True)


def display_forecast_tab(report: FinalReport, output_currency: str):
    """Display forecast tab content."""
    st.markdown("### 🔮 3-Month Expense Forecast")

    detail_col1, detail_col2, detail_col3, detail_col4 = st.columns(4)
    with detail_col1:
        st.metric("Prediction Model", report.forecast.model_used.replace('_', ' ').title())
    with detail_col2:
        if report.forecast.next_month_prediction is not None:
            st.metric("Next Month Prediction", format_money(report.forecast.next_month_prediction, output_currency))
    with detail_col3:
        st.metric("Model Confidence", f"{report.forecast.model_confidence * 100:.0f}%")
    with detail_col4:
        st.metric("History Points", report.forecast.historical_points_used)

    # Forecast chart
    fig_forecast = create_forecast_chart(report, output_currency)
    st.plotly_chart(fig_forecast, use_container_width=True)

    # Forecast table
    st.markdown("### 📅 Monthly Projections")
    
    forecast_data = []
    for month, amount in report.forecast.monthly_projections.items():
        lower, upper = report.forecast.confidence_intervals[month]
        forecast_data.append({
            'Month': month,
            'Projected': format_money(amount, output_currency),
            'Lower Bound': format_money(lower, output_currency),
            'Upper Bound': format_money(upper, output_currency)
        })
    
    df = pd.DataFrame(forecast_data)
    st.dataframe(df, use_container_width=True, hide_index=True)
    
    # Assumptions
    with st.expander("📝 Forecast Assumptions"):
        for assumption in report.forecast.assumptions:
            st.markdown(f"- {assumption}")


def display_anomalies_tab(report: FinalReport, output_currency: str):
    """Display anomalies tab content."""
    st.markdown("### ⚠️ Unusual Transactions")

    evaluation = report.analysis.anomaly_evaluation
    if evaluation is not None:
        st.markdown("### Anomaly Evaluation Table")
        evaluation_rows = [{
            'Ground Truth Anomalies': evaluation.ground_truth_count,
            'Predicted Anomalies': evaluation.predicted_count,
            'Accuracy': f"{evaluation.accuracy * 100:.1f}%",
            'Precision': f"{evaluation.precision * 100:.1f}%",
            'Recall': f"{evaluation.recall * 100:.1f}%",
            'F1 Score': f"{evaluation.f1_score * 100:.1f}%",
            'False Positives': evaluation.false_positives,
            'False Negatives': evaluation.false_negatives,
        }]
        st.dataframe(pd.DataFrame(evaluation_rows), use_container_width=True, hide_index=True)

    if not report.analysis.anomalies:
        st.success("✅ No unusual spending patterns detected after stabilization!")
        return

    st.warning(f"Detected {len(report.analysis.anomalies)} stabilized unusual transaction(s)")

    for i, anomaly in enumerate(report.analysis.anomalies, 1):
        severity_colors = {
            'high': '🔴',
            'medium': '🟡',
            'low': '🟢'
        }
        
        with st.expander(
            f"{severity_colors[anomaly.severity]} {i}. {anomaly.transaction.description}",
            expanded=(i <= 3)
        ):
            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric("Amount", format_money(anomaly.transaction.normalized_amount_usd, output_currency))

            with col2:
                st.metric("Category", anomaly.transaction.category.value)

            with col3:
                st.metric("Deviation", f"{anomaly.deviation_percentage:.1f}%")

            model_col1, model_col2, model_col3 = st.columns(3)

            with model_col1:
                st.metric("Detection Model", anomaly.detection_method.replace('_', ' ').title())

            with model_col2:
                if anomaly.anomaly_score is not None:
                    st.metric("Anomaly Score", f"{anomaly.anomaly_score:.4f}")

            with model_col3:
                st.metric("Model Confidence", f"{anomaly.model_confidence * 100:.0f}%")

            st.markdown(f"**Date:** {anomaly.transaction.date.strftime('%Y-%m-%d')}")
            st.markdown(f"**Merchant:** {anomaly.transaction.merchant}")
            st.markdown(f"**Severity:** {anomaly.severity.upper()}")
            st.markdown(f"**Reason:** {anomaly.reason}")


def display_what_if_goals_tab(report: FinalReport, salary: float, output_currency: str, salary_currency: str):
    st.markdown("### What-If Savings Simulator")

    if not report.analysis.stats.category_totals:
        st.info("No category spending is available for simulation.")
        return

    categories = sorted(report.analysis.stats.category_totals.keys(), key=lambda category: category.value)
    selected_category = st.selectbox(
        "Choose category to adjust",
        options=categories,
        format_func=lambda category: category.value
    )
    category_total = report.analysis.stats.category_totals[selected_category]

    mode = st.radio("Reduction Type", ["Percent", "Amount"], horizontal=True)
    if mode == "Percent":
        reduction_value = st.slider("Reduce selected category by", min_value=0.0, max_value=100.0, value=10.0, step=5.0)
        reduction_usd = reduction_value
    else:
        reduction_input = st.number_input(
            f"Monthly reduction ({currency_symbol(output_currency)})",
            min_value=0.0,
            value=float(convert_from_usd(min(category_total, category_total * 0.10), output_currency)),
            step=10.0
        )
        reduction_usd = convert_to_usd(reduction_input, output_currency)

    extra_input = st.number_input(
        f"Extra monthly savings ({currency_symbol(output_currency)})",
        min_value=0.0,
        value=0.0,
        step=10.0
    )
    simulation = simulate_what_if(category_total, reduction_usd, mode, convert_to_usd(extra_input, output_currency))
    salary_usd = convert_to_usd(salary, salary_currency)
    months_count = safe_months_count(report)
    avg_monthly_spending = report.total_spending / months_count
    new_monthly_spending = max(0.0, avg_monthly_spending - simulation['total_extra_savings'])
    new_savings_rate = ((salary_usd - new_monthly_spending) / salary_usd) if salary_usd > 0 else 0.0

    col1, col2, col3 = st.columns(3)
    col1.metric("New Category Spending", format_money(simulation['new_category_spending'], output_currency))
    col2.metric("Additional Monthly Savings", format_money(simulation['total_extra_savings'], output_currency))
    col3.metric("Simulated Savings Rate", f"{max(0.0, new_savings_rate) * 100:.1f}%")

    goal = current_goal_usd(output_currency)
    timeline = goal_timeline_improvement(
        goal['target_amount'],
        goal['current_saved'],
        goal['monthly_contribution'],
        simulation['total_extra_savings']
    )
    st.markdown("### Goal Impact")
    if timeline['current_months'] == float('inf'):
        st.info(f"Add a monthly contribution to estimate your {goal['name']} goal timeline.")
    elif timeline['months_saved'] > 0:
        st.success(
            f"This scenario can move your {goal['name']} goal from {timeline['current_months']:.1f} months "
            f"to {timeline['improved_months']:.1f} months, saving {timeline['months_saved']:.1f} months."
        )
    else:
        st.info(f"Your {goal['name']} goal is already on track with the current inputs.")


def display_manual_entry_form(output_currency: str):
    """Display manual transaction entry form."""
    st.markdown('<p class="main-header">✏️ Manual Transaction Entry</p>', unsafe_allow_html=True)
    
    st.markdown("""
    Enter your transactions below. You can add multiple transactions and they will be automatically analyzed.
    """)
    
    # Display existing transactions
    if st.session_state.manual_transactions:
        st.markdown("### 📋 Current Transactions")
        
        # Convert to DataFrame for display
        df = pd.DataFrame(st.session_state.manual_transactions)
        st.dataframe(df, use_container_width=True)
        
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("🗑️ Clear All", type="secondary"):
                st.session_state.manual_transactions = []
                st.rerun()
        
        st.markdown("---")
    
    # Add new transaction form
    st.markdown("### ➕ Add New Transaction")
    
    with st.form("transaction_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        
        with col1:
            txn_id = st.text_input(
                "Transaction ID",
                value=f"txn_{len(st.session_state.manual_transactions) + 1:03d}",
                help="Unique identifier for this transaction"
            )
            
            description = st.text_input(
                "Description *",
                placeholder="e.g., Whole Foods Market - Groceries",
                help="What was this transaction for?"
            )
            
            amount = st.number_input(
                f"Amount ({currency_symbol(output_currency)}) *",
                min_value=0.01,
                value=50.0,
                step=0.01,
                help=f"Transaction amount in {output_currency}"
            )
        
        with col2:
            date = st.date_input(
                "Date *",
                value=datetime.now(),
                help="When did this transaction occur?"
            )
            
            merchant = st.text_input(
                "Merchant",
                placeholder="e.g., Whole Foods",
                help="Where did you make this purchase?"
            )
            
            currency = st.selectbox(
                "Currency",
                options=["USD", "INR"],
                index=0 if output_currency == "USD" else 1,
                help="Transaction currency"
            )
        
        submitted = st.form_submit_button("➕ Add Transaction", type="primary")
        
        if submitted:
            if not description:
                st.error("Please enter a description")
            else:
                # Create transaction object
                new_transaction = {
                    "id": txn_id,
                    "date": date.strftime("%Y-%m-%dT%H:%M:%S"),
                    "description": description,
                    "amount": amount,
                    "currency": currency,
                    "merchant": merchant if merchant else description.split()[0]
                }
                
                # Add to session state
                st.session_state.manual_transactions.append(new_transaction)
                st.success(f"✅ Added transaction: {description}")
                st.rerun()
    
    # Quick add buttons
    st.markdown("### 🚀 Quick Add Common Expenses")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button(f"🛒 Groceries ({currency_symbol(output_currency)}100)"):
            st.session_state.manual_transactions.append({
                "id": f"txn_{len(st.session_state.manual_transactions) + 1:03d}",
                "date": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                "description": "Grocery Shopping",
                "amount": 100.0,
                "currency": output_currency,
                "merchant": "Supermarket"
            })
            st.rerun()
    
    with col2:
        if st.button(f"☕ Coffee ({currency_symbol(output_currency)}5)"):
            st.session_state.manual_transactions.append({
                "id": f"txn_{len(st.session_state.manual_transactions) + 1:03d}",
                "date": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                "description": "Coffee Shop",
                "amount": 5.0,
                "currency": output_currency,
                "merchant": "Starbucks"
            })
            st.rerun()
    
    with col3:
        if st.button(f"⛽ Gas ({currency_symbol(output_currency)}50)"):
            st.session_state.manual_transactions.append({
                "id": f"txn_{len(st.session_state.manual_transactions) + 1:03d}",
                "date": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                "description": "Gas Station - Fuel",
                "amount": 50.0,
                "currency": output_currency,
                "merchant": "Shell"
            })
            st.rerun()
    
    with col4:
        if st.button(f"🍕 Dining ({currency_symbol(output_currency)}30)"):
            st.session_state.manual_transactions.append({
                "id": f"txn_{len(st.session_state.manual_transactions) + 1:03d}",
                "date": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
                "description": "Restaurant - Dinner",
                "amount": 30.0,
                "currency": output_currency,
                "merchant": "Restaurant"
            })
            st.rerun()


def main():
    """Main application entry point."""
    initialize_session_state()
    
    # Initialize show_manual_form if not exists
    if 'show_manual_form' not in st.session_state:
        st.session_state.show_manual_form = False
    
    # Display sidebar
    salary, output_currency, salary_currency = display_sidebar()
    
    # Check if manual entry form should be shown
    if st.session_state.input_mode == 'manual' and st.session_state.show_manual_form:
        display_manual_entry_form(output_currency)
        
        # Button to go back
        if st.button("⬅️ Back to Dashboard"):
            st.session_state.show_manual_form = False
            st.rerun()
        return
    
    # Display main content
    if st.session_state.processed and st.session_state.report:
        display_main_content(st.session_state.report, salary, output_currency, salary_currency)
    else:
        # Welcome screen
        st.markdown('<p class="main-header">💰 Welcome to Smart Budget Advisor</p>', unsafe_allow_html=True)
        
        st.markdown("""
        ### Get Started
        
        1. **Enter your monthly salary** in the sidebar
        2. **Choose your input method:**
           - 📁 Upload CSV/JSON file
           - ✏️ Enter transactions manually
           - 📊 Use sample data
        3. **Click "Analyze Transactions"** to get personalized insights
        
        ### What You'll Get
        
        - 📊 **Comprehensive spending analysis** across categories
        - 📈 **Monthly trend visualization** to track patterns
        - 💡 **Personalized recommendations** to optimize your budget
        - 🔮 **3-month expense forecast** for better planning
        - ⚠️ **Anomaly detection** to catch unusual spending
        
        ### Features
        
        - **AI-Powered Analysis**: Multi-agent system for intelligent insights
        - **Interactive Visualizations**: Beautiful charts and graphs
        - **Actionable Recommendations**: Specific steps to save money
        - **Salary Comparison**: See spending as % of income
        - **Manual Entry**: Add transactions on-the-fly with instant analysis
        """)
        
        # Sample data preview
        with st.expander("📄 Sample Data Format"):
            st.markdown("""
            **CSV Format:**
            ```
            id,date,description,amount,currency,merchant
            txn_001,2024-01-15T10:30:00,Whole Foods Market,125.50,USD,Whole Foods
            txn_002,2024-01-16T14:20:00,Starbucks Coffee,5.75,USD,Starbucks
            ```
            
            **JSON Format:**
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
            """)


if __name__ == "__main__":
    main()
