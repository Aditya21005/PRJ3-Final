"""Pydantic data models for investment advisor functionality."""

from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class RiskProfile(str, Enum):
    """Investment risk tolerance levels."""
    CONSERVATIVE = "Conservative"
    MODERATE = "Moderate"
    AGGRESSIVE = "Aggressive"


class InvestmentGoal(str, Enum):
    """Predefined investment goal categories."""
    RETIREMENT = "Retirement"
    WEALTH_BUILDING = "Wealth Building"
    EDUCATION = "Education"
    HOME_PURCHASE = "Home Purchase"
    INCOME_GENERATION = "Income Generation"


class AssetClass(str, Enum):
    """Investment asset class categories."""
    STOCKS = "Stocks"
    BONDS = "Bonds"
    GOLD = "Gold"
    REAL_ESTATE = "Real Estate"
    CASH = "Cash"
    CRYPTO = "Cryptocurrency"
    COMMODITIES = "Commodities"


class InvestmentProfile(BaseModel):
    """User investment profile with validation."""
    risk_tolerance: RiskProfile
    investment_horizon_years: int = Field(ge=1, le=40)
    investment_goals: List[InvestmentGoal]
    monthly_income: float = Field(gt=0)
    current_emergency_fund: float = Field(ge=0)
    tax_bracket: Optional[str] = None  # "low", "medium", "high"
    
    @validator('investment_horizon_years')
    def validate_horizon(cls, v):
        if v < 1 or v > 40:
            raise ValueError('Investment horizon must be between 1 and 40 years')
        return v


class ExistingPortfolio(BaseModel):
    """User's existing investment holdings."""
    holdings: Dict[AssetClass, float]  # Asset class to dollar amount
    total_value: float = Field(gt=0)
    
    @validator('holdings')
    def validate_holdings_sum(cls, v, values):
        if 'total_value' in values:
            calculated_total = sum(v.values())
            if abs(calculated_total - values['total_value']) > 0.01:
                raise ValueError('Holdings must sum to total_value')
        return v


class SavingsCapacity(BaseModel):
    """Calculated savings capacity and investable amount."""
    monthly_income: float
    monthly_expenses: float
    disposable_income: float
    emergency_fund_target: float
    current_emergency_fund: float
    emergency_fund_allocation: float
    investable_amount: float
    
    @validator('disposable_income')
    def validate_disposable(cls, v, values):
        if 'monthly_income' in values and 'monthly_expenses' in values:
            expected = values['monthly_income'] - values['monthly_expenses']
            if abs(v - expected) > 0.01:
                raise ValueError('Disposable income must equal income minus expenses')
        return v


class PortfolioAllocation(BaseModel):
    """Portfolio allocation across asset classes."""
    allocations: Dict[AssetClass, float]  # Asset class to percentage
    dollar_amounts: Dict[AssetClass, float]  # Asset class to dollar amount
    total_investment: float
    diversification_score: float = Field(ge=0, le=1)
    
    @validator('allocations')
    def validate_allocation_sum(cls, v):
        total = sum(v.values())
        if abs(total - 100.0) > 0.01:
            raise ValueError('Allocations must sum to 100%')
        return v
    
    @validator('allocations')
    def validate_min_asset_classes(cls, v):
        if len(v) < 4:
            raise ValueError('Portfolio must include at least 4 asset classes')
        return v


class InvestmentSuggestion(BaseModel):
    """Specific investment recommendation."""
    asset_class: AssetClass
    specific_vehicle: str  # e.g., "Vanguard Total Stock Market Index Fund"
    allocation_percentage: float
    dollar_amount: float
    rationale: str
    platform_recommendations: List[str]
    educational_content: Optional[str] = None
    tax_considerations: Optional[str] = None


class MarketData(BaseModel):
    """Market data for an asset class."""
    asset_class: AssetClass
    current_price: Optional[float] = None
    week_52_low: Optional[float] = None
    week_52_high: Optional[float] = None
    ytd_performance: Optional[float] = None
    trend: str  # "upward", "downward", "sideways"
    volatility: Optional[float] = None
    last_updated: datetime


class ReturnProjections(BaseModel):
    """Return projections for investment portfolio."""
    investment_horizon_years: int
    conservative_scenario: Dict[int, float]  # Year to projected value
    expected_scenario: Dict[int, float]
    optimistic_scenario: Dict[int, float]
    assumptions: List[str]
    disclaimer: str


class RiskAssessment(BaseModel):
    """Portfolio risk assessment metrics."""
    portfolio_volatility: float
    sharpe_ratio: Optional[float] = None
    risk_level: str  # "Low", "Medium", "High"
    horizon_risk_warning: Optional[str] = None
    correlation_adjusted_risk: float


class ActionStep(BaseModel):
    """Individual action step in implementation plan."""
    step_number: int
    description: str
    priority: str  # "High", "Medium", "Low"
    timeline: str  # e.g., "Week 1", "Month 1-2"
    resources_needed: List[str]
    estimated_time: str


class ActionPlan(BaseModel):
    """Complete action plan for implementing investment strategy."""
    steps: List[ActionStep]
    total_timeline: str
    rebalancing_frequency: str
    review_reminders: List[str]


class InvestmentReport(BaseModel):
    """Comprehensive investment recommendation report."""
    generated_at: datetime
    user_profile: InvestmentProfile
    savings_capacity: SavingsCapacity
    portfolio_allocation: PortfolioAllocation
    investment_suggestions: List[InvestmentSuggestion]
    market_data: List[MarketData]
    return_projections: ReturnProjections
    risk_assessment: RiskAssessment
    action_plan: ActionPlan
    educational_content: Dict[str, str]
    glossary: Dict[str, str]


class ValidationError(BaseModel):
    """Individual validation error detail."""
    field_name: str
    error_message: str
    provided_value: Any
    expected_format: str


class ValidationErrorReport(BaseModel):
    """Consolidated validation error report."""
    total_errors: int
    errors: List[ValidationError]
    timestamp: datetime


class PartialInvestmentReport(BaseModel):
    """Partial report when errors occur."""
    status: str = "partial"
    errors: List[str]
    available_sections: List[str]
    missing_sections: List[str]
    partial_data: Optional[InvestmentReport] = None
    recommendations: str  # Text explanation of what could be completed


class DataUnavailabilityNotice(BaseModel):
    """Notice about missing data and fallback strategies."""
    missing_data_type: str
    impact_on_recommendations: str
    fallback_strategy_used: str
    confidence_level: str  # "High", "Medium", "Low"
