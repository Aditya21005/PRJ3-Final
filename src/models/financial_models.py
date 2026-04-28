"""Pydantic data models for financial data validation and structure."""

from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class Currency(str, Enum):
    """Supported currency types."""
    USD = "USD"
    INR = "INR"


class TransactionCategory(str, Enum):
    """Predefined expense categories."""
    GROCERIES = "Groceries"
    DINING = "Dining"
    TRANSPORTATION = "Transportation"
    UTILITIES = "Utilities"
    ENTERTAINMENT = "Entertainment"
    HEALTHCARE = "Healthcare"
    SHOPPING = "Shopping"
    HOUSING = "Housing"
    INCOME = "Income"
    UNCATEGORIZED = "Uncategorized"


class Transaction(BaseModel):
    """Base transaction model with validation."""
    id: str
    date: datetime
    description: str
    amount: float = Field(gt=0)
    currency: Currency = Currency.USD
    merchant: Optional[str] = None
    is_anomaly_ground_truth: Optional[bool] = None
    
    @validator('amount')
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError('Amount must be positive')
        return v


class CategorizedTransaction(Transaction):
    """Transaction with category and confidence score."""
    category: TransactionCategory
    confidence_score: float = Field(ge=0.0, le=1.0)
    normalized_amount_usd: float


class SpendingStats(BaseModel):
    """Aggregated spending statistics for a period."""
    period_start: datetime
    period_end: datetime
    total_spending: float
    category_totals: Dict[TransactionCategory, float]
    category_averages: Dict[TransactionCategory, float]
    transaction_counts: Dict[TransactionCategory, int]
    top_merchants: List[tuple[str, float]]


class RecurringTransaction(BaseModel):
    """Detected recurring transaction or subscription."""
    merchant: str
    description: str
    category: TransactionCategory
    average_amount: float
    occurrences: int
    frequency: str
    next_expected_date: Optional[datetime] = None
    is_subscription: bool = False
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class BudgetAlert(BaseModel):
    """Budget limit alert for a spending category."""
    category: TransactionCategory
    current_spending: float
    limit: float
    overage: float
    usage_percentage: float
    severity: str
    message: str
    category_target: Optional[float] = None
    category_usage_percentage: Optional[float] = None
    budget_flag: Optional[str] = None
    salary_usage_percentage: Optional[float] = None
    salary_budget_limit: Optional[float] = None
    salary_budget_ratio: Optional[float] = None


class DataCleaningPreview(BaseModel):
    """Summary of how uploaded data was interpreted."""
    total_rows: int = 0
    parsed_rows: int = 0
    valid_rows: int = 0
    failed_rows: int = 0
    generated_ids: int = 0
    mapped_columns: Dict[str, str] = Field(default_factory=dict)
    selected_amount_sources: Dict[str, int] = Field(default_factory=dict)
    category_hint_rows: int = 0
    validation_examples: List[str] = Field(default_factory=list)


class Anomaly(BaseModel):
    """Detected spending anomaly."""
    transaction: CategorizedTransaction
    deviation_percentage: float
    reason: str
    severity: str  # "low", "medium", "high"
    detection_method: str = "statistical_deviation"
    anomaly_score: Optional[float] = None
    model_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class AnomalyEvaluationMetrics(BaseModel):
    """Evaluation metrics for anomaly predictions."""
    ground_truth_count: int
    predicted_count: int
    accuracy: float = Field(default=0.0, ge=0.0, le=1.0)
    precision: float = Field(default=0.0, ge=0.0, le=1.0)
    recall: float = Field(default=0.0, ge=0.0, le=1.0)
    f1_score: float = Field(default=0.0, ge=0.0, le=1.0)
    false_positives: int = 0
    false_negatives: int = 0


class AnalysisReport(BaseModel):
    """Comprehensive spending analysis report."""
    stats: SpendingStats
    anomalies: List[Anomaly]
    monthly_trends: Dict[str, Dict[TransactionCategory, float]]
    generated_at: datetime
    recurring_transactions: List[RecurringTransaction] = Field(default_factory=list)
    anomaly_evaluation: Optional[AnomalyEvaluationMetrics] = None


class Recommendation(BaseModel):
    """Budget recommendation for a category."""
    category: TransactionCategory
    current_spending: float
    recommended_limit: float
    potential_savings: float
    action_items: List[str]
    priority: str  # "high", "medium", "low"
    smart_insight: Optional[str] = None
    suggestion_types: List[str] = Field(default_factory=list)
    model_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    predicted_next_month_spending: Optional[float] = None


class RegionalRecommendation(BaseModel):
    """Region-aware recommendation card."""
    region: str
    type: str
    title: str
    description: str
    impact: float
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class ForecastReport(BaseModel):
    """Future expense forecast."""
    forecast_period: str  # e.g., "Next 3 months"
    monthly_projections: Dict[str, float]
    confidence_intervals: Dict[str, tuple[float, float]]
    assumptions: List[str]
    model_used: str = "seasonal_trend"
    model_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    next_month_prediction: Optional[float] = None
    historical_points_used: int = 0


class FinalReport(BaseModel):
    """Complete financial analysis report."""
    summary: str
    transaction_count: int
    total_spending: float
    analysis: AnalysisReport
    recommendations: List[Recommendation]
    regional_recommendations: List[RegionalRecommendation] = Field(default_factory=list)
    forecast: ForecastReport
    generated_at: datetime
    data_period: str


class A2AMessage(BaseModel):
    """Base Agent-to-Agent protocol message."""
    message_id: str
    from_agent: str
    to_agent: str
    timestamp: datetime
    payload_type: str
    payload: dict


class TransactionMessage(A2AMessage):
    """A2A message containing categorized transactions."""
    payload: List[CategorizedTransaction]


class AnalysisMessage(A2AMessage):
    """A2A message containing analysis report."""
    payload: AnalysisReport


class ErrorDetail(BaseModel):
    """Detailed error information."""
    error_type: str
    message: str
    timestamp: datetime
    context: Dict[str, Any]


class ValidationErrorReport(BaseModel):
    """Consolidated validation error report."""
    total_errors: int
    errors: List[ErrorDetail]
    failed_records: List[dict]


class PartialReport(BaseModel):
    """Partial report when errors occur."""
    status: str = "partial"
    errors: List[ErrorDetail]
    available_data: FinalReport
    missing_sections: List[str]
