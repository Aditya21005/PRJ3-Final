"""Budget Advisor Agent (CrewAI-based).

This agent generates personalized budget recommendations and expense forecasts
based on spending analysis. It provides actionable insights and future projections.

Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 6.1, 6.2, 6.3, 6.4, 6.5
"""

import logging
import statistics
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from collections import defaultdict
from calendar import monthrange

from src.models.financial_models import (
    AnalysisReport,
    Recommendation,
    RegionalRecommendation,
    ForecastReport,
    FinalReport,
    TransactionCategory,
    BudgetAlert,
)
from src.tools.mcp_tools import CalculatorTool, MCPToolError
from src.utils.state_manager import StateManager
from src.utils.callback_monitor import CallbackMonitor
from src.utils.a2a_protocol import A2AProtocolHandler


logger = logging.getLogger(__name__)

USD_TO_INR = 1 / 0.012
SUPPORTED_OUTPUT_CURRENCIES = {"USD", "INR"}
PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}
TYPE_PRIORITY = {"warning": 0, "suggestion": 1, "positive": 2}
DISCRETIONARY_CATEGORIES = {
    TransactionCategory.DINING,
    TransactionCategory.ENTERTAINMENT,
    TransactionCategory.SHOPPING,
}
GLOBAL_NEEDS_CATEGORIES = {
    TransactionCategory.HOUSING,
    TransactionCategory.GROCERIES,
    TransactionCategory.TRANSPORTATION,
    TransactionCategory.UTILITIES,
    TransactionCategory.HEALTHCARE,
}
GLOBAL_WANTS_CATEGORIES = {
    TransactionCategory.DINING,
    TransactionCategory.ENTERTAINMENT,
    TransactionCategory.SHOPPING,
    TransactionCategory.UNCATEGORIZED,
}
INDIA_CATEGORY_SALARY_BUDGET_RATIOS = {
    TransactionCategory.HOUSING: 0.24,
    TransactionCategory.GROCERIES: 0.10,
    TransactionCategory.TRANSPORTATION: 0.08,
    TransactionCategory.UTILITIES: 0.06,
    TransactionCategory.HEALTHCARE: 0.05,
    TransactionCategory.DINING: 0.05,
    TransactionCategory.ENTERTAINMENT: 0.04,
    TransactionCategory.SHOPPING: 0.06,
    TransactionCategory.UNCATEGORIZED: 0.04,
}
GLOBAL_CATEGORY_SALARY_BUDGET_RATIOS = {
    TransactionCategory.HOUSING: 0.28,
    TransactionCategory.GROCERIES: 0.10,
    TransactionCategory.TRANSPORTATION: 0.05,
    TransactionCategory.UTILITIES: 0.04,
    TransactionCategory.HEALTHCARE: 0.03,
    TransactionCategory.DINING: 0.08,
    TransactionCategory.ENTERTAINMENT: 0.06,
    TransactionCategory.SHOPPING: 0.10,
    TransactionCategory.UNCATEGORIZED: 0.06,
}
CATEGORY_PRIORITY = [
    TransactionCategory.DINING,
    TransactionCategory.SHOPPING,
    TransactionCategory.TRANSPORTATION,
    TransactionCategory.GROCERIES,
    TransactionCategory.ENTERTAINMENT,
    TransactionCategory.UTILITIES,
    TransactionCategory.HEALTHCARE,
    TransactionCategory.HOUSING,
    TransactionCategory.UNCATEGORIZED,
]
REGION_LABELS = {"INR": "India", "USD": "Global"}
REGION_CATEGORY_EXAMPLES = {
    "INR": {
        TransactionCategory.DINING: ["Swiggy", "Zomato"],
        TransactionCategory.TRANSPORTATION: ["Ola", "Uber", "Metro"],
        TransactionCategory.SHOPPING: ["Flipkart", "Amazon"],
        TransactionCategory.GROCERIES: ["BigBasket", "Reliance"],
    },
    "USD": {
        TransactionCategory.DINING: ["Starbucks", "McDonalds", "Uber Eats"],
        TransactionCategory.TRANSPORTATION: ["Uber", "Lyft", "Fuel"],
        TransactionCategory.SHOPPING: ["Amazon", "Walmart", "Target"],
        TransactionCategory.GROCERIES: ["Whole Foods", "Costco"],
    },
}
REGION_SPECIFIC_ACTIONS = {
    "INR": {
        TransactionCategory.DINING: [
            "Reduce Swiggy/Zomato usage and cap delivery spending for the week.",
            "Keep one fixed outside-food budget for the month.",
        ],
        TransactionCategory.TRANSPORTATION: [
            "Shift repeat trips from Ola/Uber to metro or bus where practical.",
            "Group errands to reduce short ride-hailing trips.",
        ],
        TransactionCategory.SHOPPING: [
            "Pause Flipkart/Amazon impulse orders with a 24-hour rule.",
            "Move non-essential purchases to a wishlist before checkout.",
        ],
        TransactionCategory.GROCERIES: [
            "Compare BigBasket and Reliance-style baskets before reordering.",
            "Plan staple purchases weekly to avoid top-up overspending.",
        ],
    },
    "USD": {
        TransactionCategory.DINING: [
            "Reduce takeout and coffee spending with more planned meals.",
            "Cap convenience food spending before weekends begin.",
        ],
        TransactionCategory.TRANSPORTATION: [
            "Use carpooling or public transit for repeat trips where possible.",
            "Optimize fuel and parking spend by combining errands.",
        ],
        TransactionCategory.SHOPPING: [
            "Reduce online retail impulse buying with a 24-hour checkout pause.",
            "Remove saved cards from shopping apps to slow down fast purchases.",
        ],
        TransactionCategory.GROCERIES: [
            "Compare Whole Foods/Costco-style bulk buys against frequent top-up trips.",
            "Use a fixed grocery list to keep pantry spending predictable.",
        ],
    },
}
REGION_INVESTMENT_OPTIONS = {
    "INR": ["SIP mutual funds", "PPF", "RD"],
    "USD": ["401(k)", "Roth IRA", "S&P 500 index funds"],
}
REGION_INVESTMENT_COPY = {
    "INR": "Redirect surplus toward SIP mutual funds, PPF, or an RD once your monthly cash flow is stable.",
    "USD": "Redirect surplus toward a 401(k), Roth IRA, or broad S&P 500 index funds once cash flow is stable.",
}
REGION_EMERGENCY_COPY = {
    "INR": "Focus on protecting monthly savings and cash buffer before increasing investments.",
    "USD": "Protect cash flow and emergency reserves before increasing long-term investing.",
}
REGION_POSITIVE_COPY = {
    "INR": "Your recent discipline is creating room for stronger savings and faster goal progress.",
    "USD": "Your recent discipline is creating room for stronger saving and investing.",
}
REGION_TREND_WARNING = {
    "INR": "is increasing month-over-month and needs a tighter cap.",
    "USD": "is increasing month-over-month and needs a tighter cap.",
}
REGION_TREND_POSITIVE = {
    "INR": "is decreasing month-over-month — good job staying disciplined.",
    "USD": "is decreasing month-over-month — good job keeping it under control.",
}
REGION_BUCKET_COPY = {
    "INR": {
        "needs": "This category should still leave room for a 20–30% savings buffer.",
        "wants": "This discretionary category should stay tightly controlled to protect savings.",
    },
    "USD": {
        "needs": "This category belongs to the 50% needs bucket of the 50-30-20 rule.",
        "wants": "This category belongs to the 30% wants bucket of the 50-30-20 rule.",
    },
}
REGION_RECOMMENDATION_TITLES = {
    "INR": {
        TransactionCategory.DINING: "Cut food delivery drag",
        TransactionCategory.TRANSPORTATION: "Trim ride-hailing spend",
        TransactionCategory.SHOPPING: "Control marketplace impulse buying",
        TransactionCategory.GROCERIES: "Tighten household grocery planning",
    },
    "USD": {
        TransactionCategory.DINING: "Cut takeout and coffee drift",
        TransactionCategory.TRANSPORTATION: "Lower commute and fuel costs",
        TransactionCategory.SHOPPING: "Slow online retail impulse buys",
        TransactionCategory.GROCERIES: "Keep grocery runs predictable",
    },
}
REGION_GENERIC_ANOMALY_COPY = {
    "INR": {
        "high_value": "Large expense detected — review whether this purchase was necessary before it becomes a pattern.",
        "late_night": "Late-night UPI spending pattern detected — review convenience purchases made after hours.",
    },
    "USD": {
        "high_value": "Unusual high-value transaction detected — verify whether it was planned or discretionary.",
        "late_night": "Late-night online purchase pattern detected — check for fatigue-driven spending.",
    },
}
HEALTH_POSTURE_TITLES = {
    "aggressive_savings": {
        "INR": "Stabilize cash flow before stretching goals",
        "USD": "Rebuild cash flow before increasing wants",
    },
    "balanced": {
        "INR": "Keep balancing savings with daily spending",
        "USD": "Keep spending balanced across needs, wants, and savings",
    },
    "investment_focused": {
        "INR": "You have room to upgrade savings into investments",
        "USD": "You have room to lean into long-term investing",
    },
}
REGION_DEFAULT_SUMMARY = {
    "INR": "Focus first on delivery food, ride-hailing, and impulse shopping to protect monthly savings.",
    "USD": "Focus first on takeout, transport, and retail impulse spend to protect your monthly surplus.",
}
RECURRING_TITLE = {"INR": "Audit recurring subscriptions", "USD": "Audit recurring subscriptions"}
TREND_TITLE = {"INR": "Watch your spending trend", "USD": "Watch your spending trend"}
ANOMALY_TITLE = {"INR": "Review unusual spending", "USD": "Review unusual spending"}
POSITIVE_TITLE = {"INR": "Your spend trend is improving", "USD": "Your spend trend is improving"}
DEFAULT_CATEGORY_TITLE = {"INR": "Create a tighter monthly cap", "USD": "Create a tighter monthly cap"}
DEFAULT_CATEGORY_DESCRIPTION = {
    "INR": "Bring this category under a stricter monthly limit to free cash for savings and goals.",
    "USD": "Bring this category under a tighter monthly limit to free cash for savings and investments.",
}
LATE_NIGHT_START_HOUR = 22
EARLY_MORNING_END_HOUR = 5
UPI_STYLE_KEYWORDS = {"upi", "gpay", "phonepe", "paytm", "bharatpe"}
ONLINE_PURCHASE_KEYWORDS = {"amazon", "target", "walmart", "online", "order", "shop", "store"}
AGGRESSIVE_HEALTH_THRESHOLD = 50
INVESTMENT_HEALTH_THRESHOLD = 75
MIN_HEALTHY_SAVINGS_RATE = 0.20
MAX_RECURRING_LOAD = 0.20
MIN_REGIONAL_RECOMMENDATIONS = 3
MAX_REGIONAL_RECOMMENDATIONS = 6
DEFAULT_REGIONAL_CONFIDENCE = 0.72
ANOMALY_WARNING_CONFIDENCE = 0.84
SUBSCRIPTION_WARNING_CONFIDENCE = 0.79
HEALTH_POSTURE_CONFIDENCE = 0.82
POSITIVE_RECOMMENDATION_CONFIDENCE = 0.77
DEFAULT_SUMMARY_CONFIDENCE = 0.70
TREND_CONFIDENCE_BONUS = 0.08
ANOMALY_CONFIDENCE_BONUS = 0.10
SUBSCRIPTION_CONFIDENCE_BONUS = 0.06
DEFAULT_TREND_IMPACT = 20.0
DEFAULT_SUBSCRIPTION_IMPACT = 15.0
DEFAULT_POSITIVE_IMPACT = 10.0
CATEGORY_SALARY_BUDGET_RATIOS = GLOBAL_CATEGORY_SALARY_BUDGET_RATIOS
DEFAULT_REGION_CARD_COUNT = 4
DEFAULT_REGION = "USD"
DEFAULT_BUCKET = "wants"
DEFAULT_HEALTH_POSTURE = "balanced"
DEFAULT_ACTION_LIMIT = 4
DEFAULT_TOP_RECOMMENDATION_COUNT = 3
DEFAULT_RECURRING_COUNT = 2
DEFAULT_CATEGORY_CONFIDENCE = 0.76
DEFAULT_WARNING_TYPE = "warning"
DEFAULT_SUGGESTION_TYPE = "suggestion"
DEFAULT_POSITIVE_TYPE = "positive"
DEFAULT_FALLBACK_TITLE = "Start with your biggest spending category"
DEFAULT_FALLBACK_DESCRIPTION = "Focus on the highest-spend category first and tighten its next-month limit gradually."
DEFAULT_FALLBACK_IMPACT = 5.0
DEFAULT_FALLBACK_CONFIDENCE = 0.65
HIGH_VALUE_ANOMALY_MULTIPLIER = 0.35
LATE_NIGHT_ANOMALY_MULTIPLIER = 0.40
DISCRETIONARY_REDUCTION_FACTOR = 0.10
CATEGORY_SAVINGS_FLOOR = 1.0
MIN_CATEGORY_HISTORY_FOR_TREND = 2
TREND_DIRECTION_INCREASING = "increasing"
TREND_DIRECTION_DECREASING = "decreasing"
DEFAULT_MERCHANT_SEPARATOR = "/"
DEFAULT_AMOUNT_ROUND = 2
DEFAULT_PERCENT_ROUND = 1
DEFAULT_CONFIDENCE_ROUND = 2
DEFAULT_CARD_DESCRIPTION_LIMIT = 240
DEFAULT_CARD_TITLE_LIMIT = 120
DEFAULT_TOP_ANOMALY_COUNT = 1
DEFAULT_HIGH_VALUE_ANOMALY_KIND = "high_value"
DEFAULT_LATE_NIGHT_ANOMALY_KIND = "late_night"
DEFAULT_NEEDS_BUCKET = "needs"
DEFAULT_WANTS_BUCKET = "wants"

def normalize_output_currency(output_currency: str = "USD") -> str:
    currency = output_currency.upper()
    return currency if currency in SUPPORTED_OUTPUT_CURRENCIES else "USD"


def detect_user_region(currency: str) -> str:
    normalized_currency = normalize_output_currency(currency)
    return "INDIA" if normalized_currency == "INR" else "GLOBAL"


def currency_symbol(currency: str) -> str:
    normalized_currency = normalize_output_currency(currency)
    return "₹" if normalized_currency == "INR" else "$"


def convert_from_usd(amount: float, output_currency: str = "USD") -> float:
    currency = normalize_output_currency(output_currency)
    if currency == "INR":
        return amount * USD_TO_INR
    return amount


def format_money(amount: float, output_currency: str = "USD") -> str:
    currency = normalize_output_currency(output_currency)
    converted = convert_from_usd(amount, currency)
    return f"{currency_symbol(currency)}{converted:,.2f}"


def format_currency_value(amount: float, currency: str = "USD") -> str:
    return format_money(amount, currency)


class SmartRecommendationModel:
    """Lightweight spending-history model for recommendation insights."""

    def predict_for_analysis(self, analysis: AnalysisReport) -> Dict[TransactionCategory, Dict[str, Any]]:
        predictions = {}

        for category, current_total in analysis.stats.category_totals.items():
            if category == TransactionCategory.INCOME:
                continue

            history = self._category_history(analysis, category)
            prediction, confidence, trend = self._predict_next_month(history, current_total)

            predictions[category] = {
                'monthly_history': history,
                'predicted_next_month_spending': round(prediction, 2),
                'model_confidence': confidence,
                'trend_direction': trend,
            }

        return predictions

    def _category_history(self, analysis: AnalysisReport, category: TransactionCategory) -> List[float]:
        history = []

        for month in sorted(analysis.monthly_trends.keys()):
            month_data = analysis.monthly_trends[month]
            amount = month_data.get(category, month_data.get(category.value, 0.0))
            history.append(float(amount))

        return history

    def _predict_next_month(self, history: List[float], fallback: float) -> tuple[float, float, str]:
        if len(history) == 0:
            return fallback, 0.30, "stable"

        if len(history) == 1:
            return history[-1], 0.45, "stable"

        n = len(history)
        x_values = list(range(n))
        x_mean = statistics.mean(x_values)
        y_mean = statistics.mean(history)
        denominator = sum((x - x_mean) ** 2 for x in x_values)

        if denominator == 0:
            return history[-1], 0.45, "stable"

        slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_values, history)) / denominator
        intercept = y_mean - slope * x_mean
        prediction = max(0.0, intercept + slope * n)

        baseline = y_mean or max(history) or 1.0
        trend_ratio = slope / baseline
        if trend_ratio > 0.05:
            trend = "increasing"
        elif trend_ratio < -0.05:
            trend = "decreasing"
        else:
            trend = "stable"

        fitted = [intercept + slope * x for x in x_values]
        total_variance = sum((y - y_mean) ** 2 for y in history)
        residual_variance = sum((y - y_hat) ** 2 for y, y_hat in zip(history, fitted))
        r_squared = 1.0 if total_variance == 0 else max(0.0, 1 - residual_variance / total_variance)
        confidence = min(0.95, 0.50 + min(n, 6) * 0.05 + r_squared * 0.15)

        return prediction, round(confidence, 2), trend


class LSTMExpensePredictor:
    """LSTM-based expense predictor with safe fallback behavior."""

    def __init__(self, lookback_months: int = 3, epochs: int = 20):
        self.lookback_months = lookback_months
        self.epochs = epochs

    def monthly_totals_from_analysis(self, analysis: AnalysisReport) -> List[float]:
        totals = []

        for month in sorted(analysis.monthly_trends.keys()):
            month_data = analysis.monthly_trends[month]
            totals.append(float(sum(month_data.values())))

        return totals

    def predict(self, analysis: AnalysisReport, months: int = 3) -> Optional[Dict[str, Any]]:
        monthly_totals = self.monthly_totals_from_analysis(analysis)

        if len(monthly_totals) < self.lookback_months + 2:
            return None

        try:
            import numpy as np
            from tensorflow.keras.layers import Dense, LSTM
            from tensorflow.keras.models import Sequential
            from tensorflow.keras.optimizers import Adam
            from tensorflow.random import set_seed
        except ImportError as e:
            logger.warning(f"TensorFlow/Keras unavailable for LSTM expense prediction: {str(e)}")
            return None

        min_total = min(monthly_totals)
        max_total = max(monthly_totals)
        scale = max_total - min_total

        if scale == 0:
            projections = [round(max_total, 2) for _ in range(months)]
            return {
                'projections': projections,
                'model_used': 'lstm_time_series',
                'model_confidence': 0.60,
                'next_month_prediction': projections[0],
                'historical_points_used': len(monthly_totals),
            }

        scaled = [(value - min_total) / scale for value in monthly_totals]
        x_train = []
        y_train = []

        for index in range(len(scaled) - self.lookback_months):
            x_train.append(scaled[index:index + self.lookback_months])
            y_train.append(scaled[index + self.lookback_months])

        if not x_train:
            return None

        try:
            set_seed(42)
            x_array = np.array(x_train, dtype=float).reshape((len(x_train), self.lookback_months, 1))
            y_array = np.array(y_train, dtype=float)
            model = Sequential([
                LSTM(12, input_shape=(self.lookback_months, 1)),
                Dense(1),
            ])
            model.compile(optimizer=Adam(learning_rate=0.01), loss='mse')
            model.fit(x_array, y_array, epochs=self.epochs, batch_size=1, verbose=0)

            window = list(scaled[-self.lookback_months:])
            projections = []
            for _ in range(months):
                next_scaled = float(model.predict(
                    np.array(window, dtype=float).reshape((1, self.lookback_months, 1)),
                    verbose=0
                )[0][0])
                next_scaled = max(0.0, min(1.5, next_scaled))
                next_value = max(0.0, min_total + next_scaled * scale)
                projections.append(round(next_value, 2))
                window = window[1:] + [next_scaled]

            mean_total = statistics.mean(monthly_totals)
            volatility = statistics.pstdev(monthly_totals) / mean_total if mean_total > 0 and len(monthly_totals) > 1 else 0.0
            confidence = 0.65 + min(len(monthly_totals), 12) * 0.01 - min(volatility, 0.6) * 0.25
            confidence = round(max(0.35, min(0.85, confidence)), 2)

            return {
                'projections': projections,
                'model_used': 'lstm_time_series',
                'model_confidence': confidence,
                'next_month_prediction': projections[0],
                'historical_points_used': len(monthly_totals),
            }
        except Exception as e:
            logger.warning(f"LSTM expense prediction failed: {str(e)}")
            return None


class BudgetAdvisorAgent:
    """CrewAI-based agent for budget recommendations and forecasting.
    
    Analyzes spending patterns to generate personalized budget recommendations,
    calculate potential savings, and forecast future expenses.
    
    Attributes:
        state_manager: Shared state manager for retrieving/storing data
        callback_monitor: Monitor for logging agent lifecycle events
        a2a_handler: A2A protocol handler for agent communication
        calculator_tool: MCP tool for financial calculations
        agent_name: Name identifier for this agent
    """
    
    def __init__(
        self,
        state_manager: StateManager,
        callback_monitor: CallbackMonitor,
        a2a_handler: A2AProtocolHandler,
        calculator_tool: Optional[CalculatorTool] = None
    ):
        """Initialize the Budget Advisor Agent.
        
        Args:
            state_manager: StateManager instance for shared state
            callback_monitor: CallbackMonitor for logging
            a2a_handler: A2AProtocolHandler for agent communication
            calculator_tool: Optional calculator tool (creates default if None)
        """
        self.state_manager = state_manager
        self.callback_monitor = callback_monitor
        self.a2a_handler = a2a_handler
        self.calculator_tool = calculator_tool or CalculatorTool()
        self.smart_model = SmartRecommendationModel()
        self.expense_predictor = LSTMExpensePredictor()
        self.agent_name = "BudgetAdvisorAgent"

    def analyze_patterns(
        self,
        analysis: AnalysisReport
    ) -> Dict[TransactionCategory, Dict[str, Any]]:
        """Analyze spending patterns to identify optimization opportunities.
        
        Examines spending statistics to find categories with high spending,
        high variability, or anomalies that suggest optimization potential.
        
        Args:
            analysis: AnalysisReport with spending data
            
        Returns:
            Dictionary mapping categories to pattern analysis
            
        Requirements: 5.1
        """
        patterns = {}
        
        for category, total in analysis.stats.category_totals.items():
            # Skip income category
            if category == TransactionCategory.INCOME:
                continue
            
            # Calculate pattern metrics
            average = analysis.stats.category_averages.get(category, 0.0)
            count = analysis.stats.transaction_counts.get(category, 0)
            
            # Check for anomalies in this category
            category_anomalies = [
                a for a in analysis.anomalies
                if a.transaction.category == category
            ]
            
            # Determine if category has optimization potential
            # High spending categories (>15% of total) are high priority
            spending_percentage = (total / analysis.stats.total_spending * 100) if analysis.stats.total_spending > 0 else 0
            
            monthly_history = []
            for month in sorted(analysis.monthly_trends.keys()):
                month_data = analysis.monthly_trends[month]
                amount = month_data.get(category, month_data.get(category.value, 0.0))
                monthly_history.append(float(amount))

            patterns[category] = {
                'total_spending': total,
                'average_transaction': average,
                'transaction_count': count,
                'spending_percentage': spending_percentage,
                'anomaly_count': len(category_anomalies),
                'monthly_history': monthly_history,
                'has_optimization_potential': spending_percentage > 15 or len(category_anomalies) > 0
            }
        
        return patterns
    
    def _region_category_budget_ratios(self, region: str) -> Dict[TransactionCategory, float]:
        return INDIA_CATEGORY_SALARY_BUDGET_RATIOS if region == "INDIA" else GLOBAL_CATEGORY_SALARY_BUDGET_RATIOS

    def _category_budget_bucket(self, region: str, category: TransactionCategory) -> str:
        if region == "GLOBAL":
            return DEFAULT_NEEDS_BUCKET if category in GLOBAL_NEEDS_CATEGORIES else DEFAULT_WANTS_BUCKET
        return DEFAULT_WANTS_BUCKET if category in DISCRETIONARY_CATEGORIES else DEFAULT_NEEDS_BUCKET

    def calculate_category_budget_status(
        self,
        currency: str,
        monthly_salary_usd: Optional[float],
        category: TransactionCategory,
        category_spending_usd: float
    ) -> Dict[str, Any]:
        region = detect_user_region(currency)
        ratios = self._region_category_budget_ratios(region)
        ratio = ratios.get(category)
        category_target = monthly_salary_usd * ratio if monthly_salary_usd and ratio is not None else None
        category_usage_percentage = (
            (category_spending_usd / category_target) * 100
            if category_target and category_target > 0
            else None
        )

        if category_usage_percentage is None:
            budget_flag = None
        elif category_usage_percentage > 100:
            budget_flag = "OVER_BUDGET"
        else:
            budget_flag = "UNDER_BUDGET"

        return {
            "region": region,
            "budget_bucket": self._category_budget_bucket(region, category),
            "salary_budget_ratio": ratio,
            "category_target": round(category_target, DEFAULT_AMOUNT_ROUND) if category_target is not None else None,
            "category_usage_percentage": round(category_usage_percentage, DEFAULT_AMOUNT_ROUND) if category_usage_percentage is not None else None,
            "budget_flag": budget_flag,
        }

    def calculate_potential_savings(
        self,
        analysis: AnalysisReport,
        patterns: Dict[TransactionCategory, Dict[str, Any]],
        budget_limits: Dict[TransactionCategory, float],
        budget_alerts: Optional[List[BudgetAlert]] = None,
        output_currency: str = "USD",
    ) -> Dict[str, Any]:
        output_currency = normalize_output_currency(output_currency)
        category_breakdown: Dict[TransactionCategory, float] = {}
        significant_anomaly_categories = set()
        excluded_categories = {
            TransactionCategory.GROCERIES,
            TransactionCategory.UTILITIES,
        }

        for anomaly in analysis.anomalies:
            category = anomaly.transaction.category
            if category in excluded_categories or category not in DISCRETIONARY_CATEGORIES:
                continue
            if anomaly.deviation_percentage is None or abs(anomaly.deviation_percentage) < 50:
                continue
            significant_anomaly_categories.add(category)

        alerts_to_use = budget_alerts or self.generate_budget_alerts(patterns, budget_limits)
        for alert in alerts_to_use:
            category = alert.category
            if category in excluded_categories or category not in DISCRETIONARY_CATEGORIES:
                continue

            actual_spending = float(patterns.get(category, {}).get("total_spending", alert.current_spending))
            target_spending = float(alert.category_target if alert.category_target is not None else budget_limits.get(category, alert.limit))
            savings_amount = round(max(0.0, actual_spending - target_spending), 2)

            if savings_amount <= 0 and category not in significant_anomaly_categories:
                continue
            if savings_amount <= 0:
                continue

            category_breakdown[category] = savings_amount

        total_potential_savings = round(sum(category_breakdown.values()), 2)
        display_breakdown = {
            category: format_money(amount, output_currency)
            for category, amount in category_breakdown.items()
        }

        return {
            "total_potential_savings": total_potential_savings,
            "breakdown_per_category": category_breakdown,
            "display_total_potential_savings": format_money(total_potential_savings, output_currency),
            "display_breakdown_per_category": display_breakdown,
            "currency": output_currency,
        }

    def _anomaly_confidence(self, anomaly: Any) -> float:
        raw_score = anomaly.anomaly_score
        if raw_score is not None:
            return round(max(0.0, min(1.0, float(raw_score))), 2)

        if anomaly.model_confidence > 0:
            return round(max(0.0, min(1.0, anomaly.model_confidence)), 2)

        derived = abs(anomaly.deviation_percentage) / 100 if anomaly.deviation_percentage is not None else 0.0
        return round(max(0.0, min(1.0, derived)), 2)

    def _is_late_night_transaction(self, transaction: Any) -> bool:
        hour = transaction.date.hour
        return hour >= LATE_NIGHT_START_HOUR or hour <= EARLY_MORNING_END_HOUR

    def _merchant_anomaly_key(self, anomaly: Any) -> tuple[str, TransactionCategory]:
        merchant = (anomaly.transaction.merchant or anomaly.transaction.description or anomaly.transaction.category.value).strip().lower()
        return merchant, anomaly.transaction.category

    def _regional_category_guidance(self, output_currency: str, category: TransactionCategory) -> str:
        output_currency = normalize_output_currency(output_currency)

        if output_currency == "INR":
            if category == TransactionCategory.DINING:
                return "Reduce Swiggy/Zomato orders and set a tighter outside-food cap."
            if category == TransactionCategory.TRANSPORTATION:
                return "Shift more trips to metro or bus before relying on Ola/Uber."
            if category == TransactionCategory.SHOPPING:
                return "Control Flipkart/Amazon purchases with a 24-hour pause before checkout."
        else:
            if category == TransactionCategory.DINING:
                return "Reduce takeout and coffee spending with more planned meals."
            if category == TransactionCategory.TRANSPORTATION:
                return "Use carpooling and fuel optimization to lower commute costs."
            if category == TransactionCategory.SHOPPING:
                return "Reduce impulse buying by slowing online checkout decisions."

        actions = REGION_SPECIFIC_ACTIONS.get(output_currency, {}).get(category)
        if actions:
            return actions[0]

        return DEFAULT_CATEGORY_DESCRIPTION[output_currency]

    def _investment_guidance(self, output_currency: str) -> str:
        output_currency = normalize_output_currency(output_currency)
        if output_currency == "INR":
            return "Redirect recovered savings into SIP, PPF, or RD contributions."
        return "Redirect recovered savings into a 401(k), Roth IRA, or index fund allocation."

    def generate_anomaly_insights(
        self,
        analysis: AnalysisReport,
        output_currency: str = "USD"
    ) -> List[RegionalRecommendation]:
        output_currency = normalize_output_currency(output_currency)
        region_label = REGION_LABELS.get(output_currency, "Global")
        repeated_counts: Dict[tuple[str, TransactionCategory], int] = defaultdict(int)
        repeated_impacts: Dict[tuple[str, TransactionCategory], float] = defaultdict(float)
        insights: List[RegionalRecommendation] = []
        seen_repeated_keys = set()

        for anomaly in analysis.anomalies:
            key = self._merchant_anomaly_key(anomaly)
            repeated_counts[key] += 1
            repeated_impacts[key] += anomaly.transaction.normalized_amount_usd

        for anomaly in analysis.anomalies:
            transaction = anomaly.transaction
            merchant_name = transaction.merchant or transaction.description or transaction.category.value
            confidence = self._anomaly_confidence(anomaly)
            amount_text = format_money(transaction.normalized_amount_usd, output_currency)
            key = self._merchant_anomaly_key(anomaly)
            is_high_amount = (
                anomaly.severity == "high"
                or (anomaly.deviation_percentage is not None and abs(anomaly.deviation_percentage) >= 50)
                or transaction.normalized_amount_usd >= 100
            )

            if is_high_amount:
                insights.append(RegionalRecommendation(
                    region=region_label,
                    type=DEFAULT_WARNING_TYPE,
                    title="High amount warning",
                    description=(
                        f"{merchant_name} triggered an unusually large {amount_text} transaction. "
                        f"Review whether this {transaction.category.value.lower()} spend was planned."
                    ),
                    impact=round(transaction.normalized_amount_usd, 2),
                    confidence=confidence,
                ))

            if self._is_late_night_transaction(transaction):
                insights.append(RegionalRecommendation(
                    region=region_label,
                    type=DEFAULT_WARNING_TYPE,
                    title="Impulse spending warning",
                    description=(
                        f"This {amount_text} transaction happened at {transaction.date.strftime('%I:%M %p')}, "
                        f"which may signal fatigue-driven or convenience spending."
                    ),
                    impact=round(transaction.normalized_amount_usd, 2),
                    confidence=confidence,
                ))

            if repeated_counts[key] > 1 and key not in seen_repeated_keys:
                seen_repeated_keys.add(key)
                insights.append(RegionalRecommendation(
                    region=region_label,
                    type=DEFAULT_SUGGESTION_TYPE,
                    title="Habit spending insight",
                    description=(
                        f"{merchant_name} appears repeatedly in unusual {transaction.category.value.lower()} spending. "
                        f"This may be turning into a recurring habit worth capping."
                    ),
                    impact=round(repeated_impacts[key], 2),
                    confidence=confidence,
                ))

        insights.sort(key=lambda item: (TYPE_PRIORITY.get(item.type, 99), -item.impact))
        return insights

    def generate_trend_insights(
        self,
        analysis: AnalysisReport,
        smart_predictions: Optional[Dict[TransactionCategory, Dict[str, Any]]] = None,
        output_currency: str = "USD"
    ) -> List[RegionalRecommendation]:
        output_currency = normalize_output_currency(output_currency)
        region_key = output_currency
        region_label = REGION_LABELS.get(output_currency, "Global")
        smart_predictions = smart_predictions or self.smart_model.predict_for_analysis(analysis)
        insights: List[RegionalRecommendation] = []

        for category in CATEGORY_PRIORITY:
            prediction = smart_predictions.get(category)
            if not prediction:
                continue

            trend_direction = prediction.get("trend_direction", "stable")
            if trend_direction not in {TREND_DIRECTION_INCREASING, TREND_DIRECTION_DECREASING}:
                continue

            predicted_spending = float(prediction.get("predicted_next_month_spending") or 0.0)
            confidence = round(max(0.0, min(1.0, float(prediction.get("model_confidence", 0.0)))), 2)
            trend_copy = (
                REGION_TREND_WARNING[region_key]
                if trend_direction == TREND_DIRECTION_INCREASING
                else REGION_TREND_POSITIVE[region_key]
            )
            insight_type = DEFAULT_WARNING_TYPE if trend_direction == TREND_DIRECTION_INCREASING else DEFAULT_POSITIVE_TYPE
            title_prefix = "Category trend warning" if trend_direction == TREND_DIRECTION_INCREASING else "Category trend feedback"

            insights.append(RegionalRecommendation(
                region=region_label,
                type=insight_type,
                title=f"{title_prefix}: {category.value}",
                description=(
                    f"{category.value} spending is predicted at {format_money(predicted_spending, output_currency)} next month and {trend_copy}"
                ),
                impact=round(predicted_spending, 2),
                confidence=confidence,
            ))

        insights.sort(key=lambda item: (TYPE_PRIORITY.get(item.type, 99), -item.confidence, -item.impact))
        return insights

    def generate_regional_recommendations(
        self,
        analysis: AnalysisReport,
        patterns: Dict[TransactionCategory, Dict[str, Any]],
        budget_limits: Dict[TransactionCategory, float],
        smart_predictions: Optional[Dict[TransactionCategory, Dict[str, Any]]] = None,
        output_currency: str = "USD",
        monthly_salary_usd: Optional[float] = None,
    ) -> List[RegionalRecommendation]:
        output_currency = normalize_output_currency(output_currency)
        region_label = output_currency
        smart_predictions = smart_predictions or self.smart_model.predict_for_analysis(analysis)
        candidate_recommendations: List[tuple[int, float, RegionalRecommendation]] = []

        for category in CATEGORY_PRIORITY:
            pattern = patterns.get(category)
            if not pattern:
                continue

            current_spending = float(pattern.get("total_spending", 0.0))
            category_target = budget_limits.get(category)
            budget_status = self.calculate_category_budget_status(
                output_currency,
                monthly_salary_usd,
                category,
                current_spending,
            )
            if category_target is None or category_target <= 0:
                continue

            overage = round(max(0.0, current_spending - float(category_target)), 2)
            if overage <= 0:
                continue

            category_usage_percentage = float(budget_status.get("category_usage_percentage") or 0.0)
            confidence = round(min(0.95, 0.65 + min(category_usage_percentage / 200, 0.25)), 2)
            description = (
                f"{category.value} is using {category_usage_percentage:.1f}% of its salary-based target. "
                f"{self._regional_category_guidance(output_currency, category)} "
                f"{self._investment_guidance(output_currency)}"
            )
            candidate_recommendations.append((
                0,
                -overage,
                RegionalRecommendation(
                    region=region_label,
                    type=DEFAULT_WARNING_TYPE,
                    title=f"Over budget: {category.value}",
                    description=description,
                    impact=overage,
                    confidence=confidence,
                )
            ))

        high_confidence_anomalies = []
        repeated_counts: Dict[tuple[str, TransactionCategory], int] = defaultdict(int)
        for anomaly in analysis.anomalies:
            if self._anomaly_confidence(anomaly) >= 0.7:
                high_confidence_anomalies.append(anomaly)
                repeated_counts[self._merchant_anomaly_key(anomaly)] += 1

        for anomaly in high_confidence_anomalies:
            transaction = anomaly.transaction
            category = transaction.category
            confidence = self._anomaly_confidence(anomaly)
            description_parts = []
            merchant_name = transaction.merchant or transaction.description or category.value

            if transaction.normalized_amount_usd >= 100 or anomaly.severity == "high":
                description_parts.append(
                    f"High-confidence anomaly: {merchant_name} created an unusually large {format_money(transaction.normalized_amount_usd, output_currency)} {category.value.lower()} expense."
                )
            if self._is_late_night_transaction(transaction):
                description_parts.append(
                    f"This happened at {transaction.date.strftime('%I:%M %p')}, which may indicate impulse spending."
                )
            if repeated_counts[self._merchant_anomaly_key(anomaly)] > 1:
                description_parts.append(
                    f"This pattern is repeating and may be turning into a spending habit."
                )
            if not description_parts:
                description_parts.append(
                    f"High-confidence anomaly detected in {category.value.lower()} spending."
                )

            description_parts.append(self._regional_category_guidance(output_currency, category))
            candidate_recommendations.append((
                1,
                -transaction.normalized_amount_usd,
                RegionalRecommendation(
                    region=region_label,
                    type=DEFAULT_WARNING_TYPE,
                    title=f"Anomaly alert: {category.value}",
                    description=" ".join(description_parts),
                    impact=round(transaction.normalized_amount_usd, 2),
                    confidence=confidence,
                )
            ))

        for category in CATEGORY_PRIORITY:
            prediction = smart_predictions.get(category)
            if not prediction:
                continue

            trend_direction = prediction.get("trend_direction", "stable")
            if trend_direction not in {TREND_DIRECTION_INCREASING, TREND_DIRECTION_DECREASING}:
                continue

            predicted_spending = round(float(prediction.get("predicted_next_month_spending") or 0.0), 2)
            confidence = round(max(0.0, min(1.0, float(prediction.get("model_confidence", 0.0)))), 2)
            if trend_direction == TREND_DIRECTION_INCREASING:
                description = (
                    f"{category.value} spending is trending up toward {format_money(predicted_spending, output_currency)} next month. "
                    f"{self._regional_category_guidance(output_currency, category)}"
                )
                recommendation_type = DEFAULT_WARNING_TYPE
                title = f"Trend warning: {category.value}"
            else:
                description = (
                    f"{category.value} spending is decreasing toward {format_money(predicted_spending, output_currency)} next month. "
                    f"Keep this discipline going."
                )
                recommendation_type = DEFAULT_SUGGESTION_TYPE
                title = f"Trend progress: {category.value}"

            candidate_recommendations.append((
                2,
                -predicted_spending,
                RegionalRecommendation(
                    region=region_label,
                    type=recommendation_type,
                    title=title,
                    description=description,
                    impact=predicted_spending,
                    confidence=confidence,
                )
            ))

        candidate_recommendations.sort(key=lambda item: (item[0], item[1], -item[2].confidence))

        recommendations_by_priority: Dict[int, List[RegionalRecommendation]] = defaultdict(list)
        for priority, _, recommendation in candidate_recommendations:
            recommendations_by_priority[priority].append(recommendation)

        selected: List[RegionalRecommendation] = []
        seen_keys = set()

        def append_from_priority(priority: int, limit: int) -> None:
            for recommendation in recommendations_by_priority.get(priority, []):
                key = (recommendation.title, recommendation.description)
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                selected.append(recommendation)
                if len([item for item in selected if item in recommendations_by_priority.get(priority, [])]) >= limit:
                    break

        append_from_priority(0, 2)
        append_from_priority(1, 1)
        append_from_priority(2, 2)

        if len(selected) < 3:
            selected.append(
                RegionalRecommendation(
                    region=region_label,
                    type=DEFAULT_SUGGESTION_TYPE,
                    title="Investment next step",
                    description=self._investment_guidance(output_currency),
                    impact=0.0,
                    confidence=DEFAULT_SUMMARY_CONFIDENCE,
                )
            )

        return selected[:5]

    def calculate_budget_limits(
        self,
        patterns: Dict[TransactionCategory, Dict[str, Any]],
        monthly_salary_usd: Optional[float] = None,
        output_currency: str = "USD"
    ) -> Dict[TransactionCategory, float]:
        """Calculate recommended budget limits for each category.

        Determines appropriate spending limits based on historical patterns
        and optimization opportunities.

        Args:
            patterns: Pattern analysis from analyze_patterns

        Returns:
            Dictionary mapping categories to recommended budget limits

        Requirements: 5.2
        """
        budget_limits = {}
        monthly_salary_usd = monthly_salary_usd if monthly_salary_usd and monthly_salary_usd > 0 else None

        for category, pattern in patterns.items():
            current_spending = pattern['total_spending']

            if pattern['has_optimization_potential']:
                if pattern['spending_percentage'] > 20:
                    reduction_factor = 0.80
                elif pattern['spending_percentage'] > 15:
                    reduction_factor = 0.85
                else:
                    reduction_factor = 0.90

                if pattern['anomaly_count'] > 0:
                    reduction_factor -= 0.05

                behavior_limit = current_spending * max(0.70, reduction_factor)
            else:
                behavior_limit = current_spending

            budget_status = self.calculate_category_budget_status(
                output_currency,
                monthly_salary_usd,
                category,
                current_spending
            )
            category_target = budget_status['category_target']

            if category_target is not None:
                if current_spending > category_target:
                    recommended_limit = min(behavior_limit, category_target)
                else:
                    recommended_limit = min(behavior_limit, current_spending)
            else:
                recommended_limit = behavior_limit

            budget_limits[category] = round(recommended_limit, 2)

        return budget_limits

    def generate_budget_alerts(
        self,
        patterns: Dict[TransactionCategory, Dict[str, Any]],
        budget_limits: Dict[TransactionCategory, float],
        monthly_salary_usd: Optional[float] = None,
        output_currency: str = "USD"
    ) -> List[BudgetAlert]:
        alerts = []
        monthly_salary_usd = monthly_salary_usd if monthly_salary_usd and monthly_salary_usd > 0 else None

        for category, pattern in patterns.items():
            current_spending = pattern['total_spending']
            limit = budget_limits.get(category, current_spending)
            if limit <= 0:
                continue

            usage_percentage = (current_spending / limit) * 100
            overage = max(0.0, current_spending - limit)
            budget_status = self.calculate_category_budget_status(
                output_currency,
                monthly_salary_usd,
                category,
                current_spending
            )
            salary_budget_ratio = budget_status['salary_budget_ratio']
            category_target = budget_status['category_target']
            category_usage_percentage = budget_status['category_usage_percentage']
            budget_flag = budget_status['budget_flag']
            salary_usage_percentage = (current_spending / monthly_salary_usd * 100) if monthly_salary_usd else None

            if usage_percentage >= 110:
                severity = 'over_budget'
                message = f"{category.value} is {usage_percentage:.0f}% of the recommended limit."
            elif usage_percentage >= 90:
                severity = 'near_limit'
                message = f"{category.value} is close to the recommended limit."
            else:
                severity = 'within_limit'
                message = f"{category.value} is within the recommended limit."

            if category_target is not None and category_usage_percentage is not None:
                message = (
                    f"{category.value} uses {category_usage_percentage:.1f}% of its category target; "
                    f"target is {salary_budget_ratio * 100:.0f}% of salary."
                )

            alerts.append(BudgetAlert(
                category=category,
                current_spending=current_spending,
                limit=limit,
                overage=round(overage, 2),
                usage_percentage=round(usage_percentage, 2),
                severity=severity,
                message=message,
                category_target=category_target,
                category_usage_percentage=category_usage_percentage,
                budget_flag=budget_flag,
                salary_usage_percentage=round(salary_usage_percentage, 2) if salary_usage_percentage is not None else None,
                salary_budget_limit=category_target,
                salary_budget_ratio=salary_budget_ratio
            ))

        severity_order = {'over_budget': 0, 'near_limit': 1, 'within_limit': 2}
        alerts.sort(key=lambda alert: (severity_order.get(alert.severity, 3), -alert.usage_percentage))
        return alerts

    def generate_recommendations(
        self,
        patterns: Dict[TransactionCategory, Dict[str, Any]],
        budget_limits: Dict[TransactionCategory, float],
        smart_predictions: Optional[Dict[TransactionCategory, Dict[str, Any]]] = None,
        output_currency: str = "USD",
        monthly_salary_usd: Optional[float] = None
    ) -> List[Recommendation]:
        """Generate actionable budget recommendations.
        
        Creates specific recommendations for each category with action items
        and potential savings calculations.
        
        Args:
            patterns: Pattern analysis from analyze_patterns
            budget_limits: Budget limits from calculate_budget_limits
            
        Returns:
            List of Recommendation objects
            
        Requirements: 5.3, 5.4
        """
        recommendations = []
        smart_predictions = smart_predictions or {}
        output_currency = normalize_output_currency(output_currency)

        for category, pattern in patterns.items():
            current_spending = pattern['total_spending']
            recommended_limit = budget_limits.get(category, current_spending)
            
            salary_usage_percentage = (
                current_spending / monthly_salary_usd * 100
                if monthly_salary_usd and monthly_salary_usd > 0
                else None
            )

            # Calculate potential savings using MCP calculator tool
            try:
                result = self.calculator_tool.execute(
                    operation='savings',
                    values=[current_spending, recommended_limit]
                )
                potential_savings = result['result']
            except MCPToolError as e:
                logger.warning(f"Calculator tool failed for {category}: {str(e)}")
                potential_savings = current_spending - recommended_limit
            
            # Skip if no savings potential
            if potential_savings <= 0:
                continue
            
            # Determine priority based on savings amount and percentage
            savings_percentage = (potential_savings / current_spending * 100) if current_spending > 0 else 0
            
            if savings_percentage > 15 or potential_savings > 200:
                priority = "high"
            elif savings_percentage > 10 or potential_savings > 100:
                priority = "medium"
            else:
                priority = "low"
            
            smart_prediction = smart_predictions.get(category, {})
            predicted_spending = smart_prediction.get('predicted_next_month_spending')
            model_confidence = smart_prediction.get('model_confidence', 0.0)
            trend_direction = smart_prediction.get('trend_direction', 'stable')
            suggestion_types = self._recommendation_types(category, potential_savings)
            smart_insight = self._build_smart_insight(
                category,
                recommended_limit,
                potential_savings,
                predicted_spending,
                trend_direction,
                model_confidence,
                output_currency
            )

            # Generate action items based on category and smart model output
            action_items = self._generate_action_items(
                category,
                pattern,
                potential_savings,
                predicted_spending,
                suggestion_types,
                output_currency,
                salary_usage_percentage
            )

            recommendation = Recommendation(
                category=category,
                current_spending=current_spending,
                recommended_limit=recommended_limit,
                potential_savings=potential_savings,
                action_items=action_items,
                priority=priority,
                smart_insight=smart_insight,
                suggestion_types=suggestion_types,
                model_confidence=model_confidence,
                predicted_next_month_spending=predicted_spending
            )
            recommendations.append(recommendation)
        
        # Sort by priority and potential savings
        priority_order = {"high": 0, "medium": 1, "low": 2}
        recommendations.sort(
            key=lambda r: (priority_order[r.priority], -r.potential_savings)
        )
        
        return recommendations
    
    def _recommendation_types(
        self,
        category: TransactionCategory,
        potential_savings: float
    ) -> List[str]:
        suggestion_types = ["budget_planning"]

        if potential_savings > 0:
            suggestion_types.append("savings")

        if potential_savings >= 50 and category != TransactionCategory.UTILITIES:
            suggestion_types.append("investment")

        return suggestion_types

    def _build_smart_insight(
        self,
        category: TransactionCategory,
        recommended_limit: float,
        potential_savings: float,
        predicted_spending: Optional[float],
        trend_direction: str,
        model_confidence: float,
        output_currency: str = "USD"
    ) -> str:
        predicted_text = (
            f"The model predicts {format_money(predicted_spending, output_currency)} next month"
            if predicted_spending is not None
            else "The model used current spending as the baseline"
        )
        confidence_pct = model_confidence * 100
        return (
            f"{predicted_text} for {category.value}. Spending trend is {trend_direction}. "
            f"Set a {format_money(recommended_limit, output_currency)} limit to save about "
            f"{format_money(potential_savings, output_currency)} with {confidence_pct:.0f}% model confidence."
        )

    def _generate_action_items(
        self,
        category: TransactionCategory,
        pattern: Dict[str, Any],
        potential_savings: float,
        predicted_spending: Optional[float] = None,
        suggestion_types: Optional[List[str]] = None,
        output_currency: str = "USD",
        salary_usage_percentage: Optional[float] = None
    ) -> List[str]:
        """Generate category-specific action items.

        Args:
            category: Transaction category
            pattern: Pattern analysis for the category
            potential_savings: Potential savings amount
            predicted_spending: Smart model's next-month spending prediction
            suggestion_types: Recommendation focus areas

        Returns:
            List of actionable recommendations
        """
        action_items = []
        suggestion_types = suggestion_types or ["budget_planning", "savings"]
        output_currency = normalize_output_currency(output_currency)
        planned_limit = max(0.0, pattern['total_spending'] - potential_savings)
        baseline = predicted_spending if predicted_spending is not None else pattern['total_spending']

        if "budget_planning" in suggestion_types:
            salary_text = f" This category uses {salary_usage_percentage:.1f}% of salary." if salary_usage_percentage is not None else ""
            action_items.append(
                f"Budget planning: keep {category.value} spending under {format_money(planned_limit, output_currency)}; model baseline is {format_money(baseline, output_currency)}.{salary_text}"
            )

        if "savings" in suggestion_types:
            action_items.append(
                f"Savings: you can save {format_money(potential_savings, output_currency)} by reducing {category.value.lower()} expenses."
            )

        if "investment" in suggestion_types:
            action_items.append(
                f"Investment: redirect the saved {format_money(potential_savings, output_currency)} toward an emergency fund or monthly SIP/investment."
            )

        # Category-specific recommendations
        if category == TransactionCategory.GROCERIES:
            action_items.extend([
                "Plan meals weekly to reduce impulse purchases",
                "Use shopping lists and stick to them",
                "Compare prices across stores and use coupons"
            ])
        
        elif category == TransactionCategory.DINING:
            action_items.extend([
                "Reduce dining out frequency by cooking at home more often",
                "Set a monthly dining budget and track spending",
                "Look for restaurant deals and happy hour specials"
            ])
        
        elif category == TransactionCategory.TRANSPORTATION:
            action_items.extend([
                "Consider carpooling or public transportation",
                "Combine errands to reduce fuel costs",
                "Review insurance and maintenance costs for savings"
            ])
        
        elif category == TransactionCategory.ENTERTAINMENT:
            action_items.extend([
                "Review and cancel unused streaming subscriptions",
                "Look for free or low-cost entertainment options",
                "Set a monthly entertainment budget"
            ])
        
        elif category == TransactionCategory.SHOPPING:
            action_items.extend([
                "Implement a 24-hour rule before non-essential purchases",
                "Unsubscribe from promotional emails",
                "Create a shopping budget and track expenses"
            ])
        
        elif category == TransactionCategory.UTILITIES:
            action_items.extend([
                "Review utility plans for better rates",
                "Implement energy-saving measures",
                "Consider bundling services for discounts"
            ])
        
        else:
            # Generic recommendations
            action_items.extend([
                f"Set a monthly budget limit of {format_money(pattern['total_spending'] * 0.85, output_currency)}",
                "Track spending weekly to stay on target",
                "Look for alternatives or discounts"
            ])
        
        # Add anomaly-specific recommendations
        if pattern['anomaly_count'] > 0:
            action_items.append(
                f"Review {pattern['anomaly_count']} unusual transaction(s) to identify one-time vs recurring costs"
            )
        
        return action_items[:4]  # Limit to 4 action items

    def forecast_expenses(
        self,
        analysis: AnalysisReport,
        output_currency: str = "USD"
    ) -> ForecastReport:
        """Forecast future expenses for the next 3 months.

        Projects future spending based on historical patterns, accounting for
        seasonal variations and recurring expenses.

        Args:
            analysis: AnalysisReport with historical spending data

        Returns:
            ForecastReport with 3-month projections

        Requirements: 6.1, 6.2, 6.3, 6.4
        """
        current_date = datetime.now()
        output_currency = normalize_output_currency(output_currency)
        lstm_forecast = self.expense_predictor.predict(analysis, months=3)

        if lstm_forecast:
            monthly_projections = {}
            confidence_intervals = {}
            confidence_margin = max(0.10, 0.30 - lstm_forecast['model_confidence'] * 0.20)

            for i, projected_spending in enumerate(lstm_forecast['projections'], 1):
                target_month = current_date + timedelta(days=30 * i)
                month_name = target_month.strftime("%B %Y")
                lower_bound = projected_spending * (1 - confidence_margin)
                upper_bound = projected_spending * (1 + confidence_margin)
                monthly_projections[month_name] = round(projected_spending, 2)
                confidence_intervals[month_name] = (round(lower_bound, 2), round(upper_bound, 2))

            assumptions = [
                "Uses LSTM time-series model trained on monthly spending history",
                "Historical transaction data is arranged in chronological month order",
                "Predicts future expenses recursively from the latest spending window",
                "Confidence intervals reflect model confidence and data volatility"
            ]

            return ForecastReport(
                forecast_period="Next 3 months",
                monthly_projections=monthly_projections,
                confidence_intervals=confidence_intervals,
                assumptions=assumptions,
                model_used=lstm_forecast['model_used'],
                model_confidence=lstm_forecast['model_confidence'],
                next_month_prediction=lstm_forecast['next_month_prediction'],
                historical_points_used=lstm_forecast['historical_points_used']
            )

        monthly_trends = analysis.monthly_trends
        monthly_totals = self.expense_predictor.monthly_totals_from_analysis(analysis)

        if not monthly_trends:
            base_monthly_spending = analysis.stats.total_spending
        else:
            base_monthly_spending = statistics.mean(monthly_totals) if monthly_totals else analysis.stats.total_spending

        monthly_projections = {}
        confidence_intervals = {}
        assumptions = []

        for i in range(1, 4):
            target_month = current_date + timedelta(days=30 * i)
            month_name = target_month.strftime("%B %Y")
            seasonal_factor = self._calculate_seasonal_factor(target_month.month)
            trend_factor = self._calculate_trend_factor(monthly_totals) if len(monthly_totals) >= 2 else 1.0
            projected_spending = base_monthly_spending * seasonal_factor * trend_factor
            confidence_margin = 0.10 + (i - 1) * 0.05
            lower_bound = projected_spending * (1 - confidence_margin)
            upper_bound = projected_spending * (1 + confidence_margin)
            monthly_projections[month_name] = round(projected_spending, 2)
            confidence_intervals[month_name] = (round(lower_bound, 2), round(upper_bound, 2))

        assumptions.extend([
            f"Based on average monthly spending of {format_money(base_monthly_spending, output_currency)}",
            "Accounts for seasonal variations in spending patterns",
            "Assumes no major lifestyle changes or one-time expenses",
            "Confidence intervals widen for longer-term projections"
        ])

        if len(monthly_totals) >= 2:
            assumptions.append("Incorporates historical spending trend")

        return ForecastReport(
            forecast_period="Next 3 months",
            monthly_projections=monthly_projections,
            confidence_intervals=confidence_intervals,
            assumptions=assumptions,
            model_used="seasonal_trend_fallback",
            model_confidence=0.45 if monthly_totals else 0.30,
            next_month_prediction=next(iter(monthly_projections.values()), None),
            historical_points_used=len(monthly_totals)
        )
    
    def _calculate_seasonal_factor(self, month: int) -> float:
        """Calculate seasonal adjustment factor for a given month.
        
        Args:
            month: Month number (1-12)
            
        Returns:
            Seasonal adjustment factor (typically 0.9 to 1.2)
        """
        # Seasonal factors based on typical spending patterns
        seasonal_factors = {
            1: 0.95,   # January - post-holiday recovery
            2: 0.90,   # February - lowest spending
            3: 1.00,   # March - baseline
            4: 1.05,   # April - spring spending
            5: 1.05,   # May - spring spending
            6: 1.10,   # June - summer activities
            7: 1.10,   # July - summer activities
            8: 1.05,   # August - back to school
            9: 1.00,   # September - baseline
            10: 1.05,  # October - fall activities
            11: 1.15,  # November - holiday shopping begins
            12: 1.20,  # December - peak holiday spending
        }
        
        return seasonal_factors.get(month, 1.0)
    
    def _calculate_trend_factor(self, monthly_totals: List[float]) -> float:
        """Calculate spending trend factor from historical data.
        
        Args:
            monthly_totals: List of monthly spending totals
            
        Returns:
            Trend adjustment factor
        """
        if len(monthly_totals) < 2:
            return 1.0
        
        # Calculate simple linear trend
        # Compare recent months to earlier months
        mid_point = len(monthly_totals) // 2
        early_avg = statistics.mean(monthly_totals[:mid_point])
        recent_avg = statistics.mean(monthly_totals[mid_point:])
        
        if early_avg == 0:
            return 1.0
        
        # Calculate trend factor (capped at ±10% change)
        trend = (recent_avg / early_avg)
        return max(0.90, min(1.10, trend))

    def compile_final_report(
        self,
        analysis: AnalysisReport,
        recommendations: List[Recommendation],
        forecast: ForecastReport,
        output_currency: str = "USD"
    ) -> str:
        """Compile final budget report in Markdown format.
        
        Creates a comprehensive, well-formatted Markdown report with all
        analysis results, recommendations, and forecasts.
        
        Args:
            analysis: AnalysisReport with spending analysis
            recommendations: List of budget recommendations
            forecast: ForecastReport with expense projections
            
        Returns:
            Formatted Markdown report string
            
        Requirements: 5.5, 11.2
        """
        output_currency = normalize_output_currency(output_currency)
        lines = []

        # Header
        lines.append("# Personal Budget and Expense Analysis Report")
        lines.append("")
        lines.append(f"**Generated:** {datetime.now().strftime('%B %d, %Y at %I:%M %p')}")
        lines.append(f"**Analysis Period:** {analysis.stats.period_start.strftime('%Y-%m-%d')} to {analysis.stats.period_end.strftime('%Y-%m-%d')}")
        lines.append("")
        
        # Executive Summary
        lines.append("## Executive Summary")
        lines.append("")
        total_savings = sum(r.potential_savings for r in recommendations)
        lines.append(f"- **Total Spending:** {format_money(analysis.stats.total_spending, output_currency)}")
        lines.append(f"- **Categories Analyzed:** {len(analysis.stats.category_totals)}")
        lines.append(f"- **Anomalies Detected:** {len(analysis.anomalies)}")
        lines.append(f"- **Potential Monthly Savings:** {format_money(total_savings, output_currency)}")
        lines.append("")

        # Spending Breakdown
        lines.append("## Spending Breakdown by Category")
        lines.append("")
        lines.append("| Category | Total Spent | Avg Transaction | Count | % of Total |")
        lines.append("|----------|-------------|-----------------|-------|------------|")
        
        for category in sorted(analysis.stats.category_totals.keys(), key=lambda c: analysis.stats.category_totals[c], reverse=True):
            total = analysis.stats.category_totals[category]
            avg = analysis.stats.category_averages[category]
            count = analysis.stats.transaction_counts[category]
            percentage = (total / analysis.stats.total_spending * 100) if analysis.stats.total_spending > 0 else 0
            
            lines.append(f"| {category.value} | {format_money(total, output_currency)} | {format_money(avg, output_currency)} | {count} | {percentage:.1f}% |")
        
        lines.append("")
        
        # Anomalies
        if analysis.anomalies:
            lines.append("## Spending Anomalies")
            lines.append("")
            lines.append(f"Detected {len(analysis.anomalies)} unusual transactions:")
            lines.append("")
            
            for i, anomaly in enumerate(analysis.anomalies[:5], 1):  # Top 5 anomalies
                lines.append(f"### {i}. {anomaly.transaction.description}")
                lines.append(f"- **Amount:** {format_money(anomaly.transaction.normalized_amount_usd, output_currency)}")
                lines.append(f"- **Category:** {anomaly.transaction.category.value}")
                lines.append(f"- **Date:** {anomaly.transaction.date.strftime('%Y-%m-%d')}")
                lines.append(f"- **Severity:** {anomaly.severity.upper()}")
                lines.append(f"- **Reason:** {anomaly.reason}")
                lines.append("")

        # Budget Recommendations
        lines.append("## Budget Recommendations")
        lines.append("")
        
        if recommendations:
            lines.append("### Priority Recommendations")
            lines.append("")
            
            for i, rec in enumerate(recommendations, 1):
                lines.append(f"### {i}. {rec.category.value} - {rec.priority.upper()} Priority")
                lines.append("")
                lines.append(f"- **Current Spending:** {format_money(rec.current_spending, output_currency)}")
                lines.append(f"- **Recommended Limit:** {format_money(rec.recommended_limit, output_currency)}")
                lines.append(f"- **Potential Savings:** {format_money(rec.potential_savings, output_currency)}")
                if rec.predicted_next_month_spending is not None:
                    lines.append(f"- **AI Predicted Next Month:** {format_money(rec.predicted_next_month_spending, output_currency)}")
                if rec.suggestion_types:
                    labels = ', '.join(t.replace('_', ' ').title() for t in rec.suggestion_types)
                    lines.append(f"- **Suggestion Areas:** {labels}")
                if rec.smart_insight:
                    lines.append(f"- **AI Smart Insight:** {rec.smart_insight}")
                lines.append(f"- **Model Confidence:** {rec.model_confidence * 100:.0f}%")
                lines.append("")
                lines.append("**Action Items:**")
                for action in rec.action_items:
                    lines.append(f"- {action}")
                lines.append("")
        else:
            lines.append("No specific recommendations at this time. Your spending appears well-balanced.")
            lines.append("")
        
        # Expense Forecast
        lines.append("## 3-Month Expense Forecast")
        lines.append("")
        lines.append(f"- **Prediction Model:** {forecast.model_used.replace('_', ' ').title()}")
        lines.append(f"- **Model Confidence:** {forecast.model_confidence * 100:.0f}%")
        if forecast.next_month_prediction is not None:
            lines.append(f"- **Next Month Prediction:** {format_money(forecast.next_month_prediction, output_currency)}")
        lines.append(f"- **Historical Data Points Used:** {forecast.historical_points_used}")
        lines.append("")
        lines.append("| Month | Projected Spending | Confidence Interval |")
        lines.append("|-------|-------------------|---------------------|")
        
        for month, amount in forecast.monthly_projections.items():
            lower, upper = forecast.confidence_intervals[month]
            lines.append(f"| {month} | {format_money(amount, output_currency)} | {format_money(lower, output_currency)} - {format_money(upper, output_currency)} |")
        
        lines.append("")
        lines.append("**Forecast Assumptions:**")
        for assumption in forecast.assumptions:
            lines.append(f"- {assumption}")
        lines.append("")
        
        # Footer
        lines.append("---")
        lines.append("")
        lines.append("*This report is generated automatically based on your transaction history.*")
        lines.append("*Please review recommendations carefully and adjust based on your personal circumstances.*")
        
        return "\n".join(lines)

    def advise(
        self,
        analysis: AnalysisReport,
        output_currency: str = "USD",
        monthly_salary_usd: Optional[float] = None
    ) -> FinalReport:
        """Orchestrate complete budget advisory process.
        
        Performs comprehensive budget analysis including pattern analysis,
        budget limit calculation, recommendation generation, and forecasting.
        
        Args:
            analysis: AnalysisReport with spending analysis
            
        Returns:
            FinalReport with complete advisory results
            
        Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 6.1, 6.2, 6.3, 6.4, 6.5
        """
        start_time = datetime.now()
        output_currency = normalize_output_currency(output_currency)

        # Log agent start
        self.callback_monitor.on_agent_start(
            self.agent_name,
            {"analysis_period": f"{analysis.stats.period_start} to {analysis.stats.period_end}"}
        )
        
        try:
            logger.info("Starting budget advisory process")
            
            # Analyze spending patterns
            logger.info("Analyzing spending patterns")
            patterns = self.analyze_patterns(analysis)

            # Predict next-month category spending with lightweight regression
            logger.info("Generating smart recommendation predictions")
            smart_predictions = self.smart_model.predict_for_analysis(analysis)

            # Calculate budget limits
            logger.info("Calculating budget limits")
            budget_limits = self.calculate_budget_limits(patterns, monthly_salary_usd, output_currency)

            # Generate recommendations
            logger.info("Generating recommendations")
            recommendations = self.generate_recommendations(
                patterns,
                budget_limits,
                smart_predictions,
                output_currency,
                monthly_salary_usd
            )
            budget_alerts = self.generate_budget_alerts(patterns, budget_limits, monthly_salary_usd, output_currency)
            logger.info(f"Generated {len(recommendations)} recommendations")

            regional_recommendations = self.generate_regional_recommendations(
                analysis,
                patterns,
                budget_limits,
                smart_predictions,
                output_currency,
                monthly_salary_usd,
            )

            # Forecast expenses
            logger.info("Forecasting future expenses")
            forecast = self.forecast_expenses(analysis, output_currency)

            # Compile final report
            logger.info("Compiling final report")
            report_markdown = self.compile_final_report(analysis, recommendations, forecast, output_currency)
            
            # Create final report object
            total_savings = sum(r.potential_savings for r in recommendations)
            summary = (
                f"Analysis of {len(analysis.stats.category_totals)} spending categories "
                f"with {format_money(analysis.stats.total_spending, output_currency)} total spending. "
                f"Identified {format_money(total_savings, output_currency)} in potential monthly savings."
            )
            
            final_report = FinalReport(
                summary=summary,
                transaction_count=sum(analysis.stats.transaction_counts.values()),
                total_spending=analysis.stats.total_spending,
                analysis=analysis,
                recommendations=recommendations,
                regional_recommendations=regional_recommendations,
                forecast=forecast,
                generated_at=datetime.now(),
                data_period=f"{analysis.stats.period_start.strftime('%Y-%m-%d')} to {analysis.stats.period_end.strftime('%Y-%m-%d')}"
            )
            
            # Log intermediate output
            self.callback_monitor.on_agent_output(
                self.agent_name,
                {
                    "recommendations_count": len(recommendations),
                    "potential_savings": total_savings,
                    "smart_predictions_count": len(smart_predictions),
                    "forecast_months": 3
                }
            )
            
            # Store results in shared state
            self.state_manager.set("final_report", final_report.dict())
            self.state_manager.set("budget_alerts", [alert.dict() for alert in budget_alerts])
            self.state_manager.set("report_markdown", report_markdown)
            
            # Log completion
            duration = (datetime.now() - start_time).total_seconds()
            self.callback_monitor.on_agent_complete(self.agent_name, duration)
            
            logger.info(f"Budget advisory complete: {len(recommendations)} recommendations, {format_money(total_savings, output_currency)} potential savings")
            
            return final_report
        
        except Exception as e:
            # Log error
            self.callback_monitor.on_agent_error(self.agent_name, e)
            logger.error(f"Agent execution failed: {str(e)}")
            raise

    def process_from_state(
        self,
        output_currency: str = "USD",
        monthly_salary_usd: Optional[float] = None
    ) -> FinalReport:
        """Process analysis from shared state.
        
        Retrieves analysis report from state and generates budget advice.
        
        Returns:
            FinalReport with advisory results
            
        Raises:
            ValueError: If no analysis found in state
        """
        # Retrieve analysis from state
        analysis_dict = self.state_manager.get("analysis_report")
        
        if not analysis_dict:
            raise ValueError("No analysis report found in state")
        
        # Convert to AnalysisReport object
        analysis = AnalysisReport(**analysis_dict)

        # Perform advisory
        return self.advise(analysis, output_currency, monthly_salary_usd)
    
    def process_from_a2a(self) -> FinalReport:
        """Process analysis received via A2A protocol.
        
        Receives analysis report from another agent via A2A
        and generates budget advice.
        
        Returns:
            FinalReport with advisory results
            
        Raises:
            ValueError: If no message received or invalid payload
        """
        # Receive message from A2A protocol
        message = self.a2a_handler.receive_message(self.agent_name)
        
        if not message:
            raise ValueError("No message received via A2A protocol")
        
        # Extract analysis from payload
        if message.payload_type != "AnalysisReport":
            raise ValueError(f"Unexpected payload type: {message.payload_type}")
        
        # Convert payload to AnalysisReport object
        analysis = AnalysisReport(**message.payload)
        
        # Perform advisory
        return self.advise(analysis)
