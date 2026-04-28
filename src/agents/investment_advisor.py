"""Investment Advisor Agent for personalized investment recommendations."""

from typing import Optional, Dict, List, Any
from datetime import datetime
import logging

from src.models.investment_models import (
    InvestmentProfile,
    ExistingPortfolio,
    SavingsCapacity,
    PortfolioAllocation,
    InvestmentSuggestion,
    MarketData,
    ReturnProjections,
    RiskAssessment,
    ActionPlan,
    ActionStep,
    InvestmentReport,
    RiskProfile,
    AssetClass,
    InvestmentGoal,
    DataUnavailabilityNotice,
    PartialInvestmentReport,
)
from src.models.financial_models import AnalysisReport, TransactionCategory

logger = logging.getLogger(__name__)


class SavingsCapacityCalculator:
    """
    Calculator for determining savings capacity and investable amounts.
    
    Analyzes spending patterns and income to calculate how much a user
    can realistically invest after accounting for expenses and emergency funds.
    """
    
    def __init__(self, state_manager=None):
        """
        Initialize the Savings Capacity Calculator.
        
        Args:
            state_manager: Shared state manager for accessing spending analysis
        """
        self.state_manager = state_manager
        self.logger = logging.getLogger(__name__)
    
    def calculate_total_expenses(self, spending_analysis: AnalysisReport) -> float:
        """
        Calculate total monthly expenses from spending analysis.
        
        Sums all expense categories from the spending analysis report,
        excluding income categories.
        
        Args:
            spending_analysis: Spending analysis report from Budget Advisor
            
        Returns:
            Total monthly expenses as a float
        """
        if spending_analysis is None:
            return 0.0
        
        total_expenses = 0.0
        category_totals = spending_analysis.stats.category_totals
        
        # Sum all categories except INCOME
        for category, amount in category_totals.items():
            if category != TransactionCategory.INCOME:
                total_expenses += amount
        
        return total_expenses
    
    def calculate_disposable_income(self, income: float, expenses: float) -> float:
        """
        Calculate disposable income (income minus expenses).
        
        Args:
            income: Monthly income
            expenses: Total monthly expenses
            
        Returns:
            Disposable income as a float
        """
        return income - expenses
    
    def calculate_emergency_fund_target(self, monthly_expenses: float) -> float:
        """
        Calculate emergency fund target (6 months of expenses).
        
        Args:
            monthly_expenses: Total monthly expenses
            
        Returns:
            Emergency fund target amount (6 months of expenses)
        """
        return monthly_expenses * 6.0
    
    def calculate_emergency_fund_allocation(
        self, 
        disposable_income: float, 
        current_fund: float, 
        target: float
    ) -> float:
        """
        Calculate emergency fund allocation (20% when below target).
        
        When the emergency fund is below target, allocates 20% of disposable
        income to building the fund. Returns 0 when target is met.
        
        Args:
            disposable_income: Monthly disposable income
            current_fund: Current emergency fund balance
            target: Target emergency fund amount
            
        Returns:
            Amount to allocate to emergency fund (20% of disposable income if below target, 0 otherwise)
        """
        if current_fund < target:
            return disposable_income * 0.20
        return 0.0
    
    def calculate_investable_amount(
        self, 
        disposable_income: float, 
        emergency_allocation: float
    ) -> float:
        """
        Calculate investable amount (disposable income minus emergency allocation).
        
        Args:
            disposable_income: Monthly disposable income
            emergency_allocation: Amount allocated to emergency fund
            
        Returns:
            Amount available for investment
        """
        return disposable_income - emergency_allocation
    
    def calculate_savings_capacity(
        self, 
        spending_analysis: Optional[AnalysisReport], 
        income: float,
        current_emergency_fund: float = 0.0
    ) -> SavingsCapacity:
        """
        Calculate complete savings capacity from spending analysis and income.
        
        Integrates all calculation methods to produce a complete SavingsCapacity
        object with all required fields.
        
        Args:
            spending_analysis: Spending analysis report from Budget Advisor (can be None)
            income: Monthly income
            current_emergency_fund: Current emergency fund balance
            
        Returns:
            SavingsCapacity object with all calculated values
        """
        # Calculate total expenses
        monthly_expenses = self.calculate_total_expenses(spending_analysis)
        
        # Calculate disposable income
        disposable_income = self.calculate_disposable_income(income, monthly_expenses)
        
        # Calculate emergency fund target
        emergency_fund_target = self.calculate_emergency_fund_target(monthly_expenses)
        
        # Calculate emergency fund allocation
        emergency_fund_allocation = self.calculate_emergency_fund_allocation(
            disposable_income,
            current_emergency_fund,
            emergency_fund_target
        )
        
        # Calculate investable amount
        investable_amount = self.calculate_investable_amount(
            disposable_income,
            emergency_fund_allocation
        )
        
        # Create and return SavingsCapacity object
        return SavingsCapacity(
            monthly_income=income,
            monthly_expenses=monthly_expenses,
            disposable_income=disposable_income,
            emergency_fund_target=emergency_fund_target,
            current_emergency_fund=current_emergency_fund,
            emergency_fund_allocation=emergency_fund_allocation,
            investable_amount=investable_amount
        )


class PortfolioAllocationEngine:
    """
    Engine for generating risk-appropriate portfolio allocations.
    
    Creates diversified portfolio allocations based on risk profile,
    investment horizon, and existing holdings. Ensures minimum diversification
    and validates allocation constraints.
    """
    
    def __init__(self):
        """Initialize the Portfolio Allocation Engine."""
        self.logger = logging.getLogger(__name__)
    
    def get_base_allocation(self, risk_profile: RiskProfile) -> Dict[AssetClass, float]:
        """
        Get base allocation template based on risk profile.
        
        Conservative: 70% bonds, 15% stocks, 10% gold, 5% cash
        Moderate: 50% stocks, 40% bonds, 5% gold, 5% real estate
        Aggressive: 70% stocks, 15% real estate, 10% bonds, 5% gold
        
        Args:
            risk_profile: User's risk tolerance level
            
        Returns:
            Dictionary mapping asset classes to allocation percentages
        """
        if risk_profile == RiskProfile.CONSERVATIVE:
            return {
                AssetClass.BONDS: 70.0,
                AssetClass.STOCKS: 15.0,
                AssetClass.GOLD: 10.0,
                AssetClass.CASH: 5.0,
            }
        elif risk_profile == RiskProfile.MODERATE:
            return {
                AssetClass.STOCKS: 50.0,
                AssetClass.BONDS: 40.0,
                AssetClass.GOLD: 5.0,
                AssetClass.REAL_ESTATE: 5.0,
            }
        elif risk_profile == RiskProfile.AGGRESSIVE:
            return {
                AssetClass.STOCKS: 70.0,
                AssetClass.REAL_ESTATE: 15.0,
                AssetClass.BONDS: 10.0,
                AssetClass.GOLD: 5.0,
            }
        else:
            raise ValueError(f"Unknown risk profile: {risk_profile}")
    
    def adjust_for_horizon(
        self, 
        allocation: Dict[AssetClass, float], 
        horizon: int,
        risk_profile: RiskProfile
    ) -> Dict[AssetClass, float]:
        """
        Adjust allocation for investment horizon.
        
        For short horizons (< 5 years), increases bond allocation to reduce volatility.
        For very short horizons (< 3 years), further increases bonds and cash.
        Respects minimum allocation constraints for each risk profile.
        
        Args:
            allocation: Base allocation dictionary
            horizon: Investment horizon in years
            risk_profile: User's risk tolerance (to respect constraints)
            
        Returns:
            Adjusted allocation dictionary
        """
        adjusted = allocation.copy()
        
        # Calculate current equity allocation (stocks + real estate)
        current_equity = (
            adjusted.get(AssetClass.STOCKS, 0.0) + 
            adjusted.get(AssetClass.REAL_ESTATE, 0.0)
        )
        
        # For short horizons, shift allocation toward bonds and cash
        # But respect minimum constraints for each risk profile
        if horizon < 3:
            # Very short horizon: significantly increase bonds/cash
            if AssetClass.STOCKS in adjusted:
                # Calculate maximum reduction that respects constraints
                if risk_profile == RiskProfile.AGGRESSIVE:
                    # Aggressive must maintain at least 70% equity
                    max_reduction = max(0.0, current_equity - 70.0)
                    stock_reduction = min(adjusted[AssetClass.STOCKS] * 0.3, 20.0, max_reduction)
                elif risk_profile == RiskProfile.CONSERVATIVE:
                    # Conservative can reduce more freely
                    stock_reduction = min(adjusted[AssetClass.STOCKS] * 0.3, 20.0)
                else:
                    # Moderate: maintain 40-60% equity range
                    max_reduction = max(0.0, current_equity - 40.0)
                    stock_reduction = min(adjusted[AssetClass.STOCKS] * 0.3, 20.0, max_reduction)
                
                adjusted[AssetClass.STOCKS] -= stock_reduction
                
                # Add to bonds
                if AssetClass.BONDS in adjusted:
                    adjusted[AssetClass.BONDS] += stock_reduction * 0.7
                else:
                    adjusted[AssetClass.BONDS] = stock_reduction * 0.7
                
                # Add to cash
                if AssetClass.CASH in adjusted:
                    adjusted[AssetClass.CASH] += stock_reduction * 0.3
                else:
                    adjusted[AssetClass.CASH] = stock_reduction * 0.3
        
        elif horizon < 5:
            # Short horizon: moderately increase bonds
            if AssetClass.STOCKS in adjusted:
                # Calculate maximum reduction that respects constraints
                if risk_profile == RiskProfile.AGGRESSIVE:
                    # Aggressive must maintain at least 70% equity
                    max_reduction = max(0.0, current_equity - 70.0)
                    stock_reduction = min(adjusted[AssetClass.STOCKS] * 0.15, 10.0, max_reduction)
                elif risk_profile == RiskProfile.CONSERVATIVE:
                    # Conservative can reduce more freely
                    stock_reduction = min(adjusted[AssetClass.STOCKS] * 0.15, 10.0)
                else:
                    # Moderate: maintain 40-60% equity range
                    max_reduction = max(0.0, current_equity - 40.0)
                    stock_reduction = min(adjusted[AssetClass.STOCKS] * 0.15, 10.0, max_reduction)
                
                adjusted[AssetClass.STOCKS] -= stock_reduction
                
                # Add to bonds
                if AssetClass.BONDS in adjusted:
                    adjusted[AssetClass.BONDS] += stock_reduction
                else:
                    adjusted[AssetClass.BONDS] = stock_reduction
        
        return adjusted
    
    def adjust_for_existing_portfolio(
        self, 
        target: Dict[AssetClass, float], 
        existing: Optional[ExistingPortfolio]
    ) -> Dict[AssetClass, float]:
        """
        Adjust target allocation to account for existing holdings.
        
        Calculates what new investments should be made to move toward
        the target allocation given existing holdings.
        
        Args:
            target: Target allocation percentages
            existing: Existing portfolio holdings (can be None)
            
        Returns:
            Adjusted allocation for new investments
        """
        if existing is None or not existing.holdings:
            return target
        
        # Calculate current allocation percentages
        total_value = existing.total_value
        current_allocation = {
            asset: (amount / total_value) * 100.0
            for asset, amount in existing.holdings.items()
        }
        
        # Calculate deviation from target
        adjusted = {}
        for asset in target:
            current_pct = current_allocation.get(asset, 0.0)
            target_pct = target[asset]
            
            # If under-allocated, increase new investment allocation
            if current_pct < target_pct:
                # Amplify the allocation to compensate
                adjusted[asset] = target_pct + (target_pct - current_pct) * 0.5
            else:
                # If over-allocated, reduce new investment allocation
                adjusted[asset] = max(0.0, target_pct - (current_pct - target_pct) * 0.5)
        
        # Normalize to 100%
        total = sum(adjusted.values())
        if total > 0:
            adjusted = {asset: (pct / total) * 100.0 for asset, pct in adjusted.items()}
        else:
            # If all adjustments resulted in 0, use target allocation
            adjusted = target
        
        return adjusted
    
    def ensure_diversification(
        self, 
        allocation: Dict[AssetClass, float]
    ) -> Dict[AssetClass, float]:
        """
        Ensure portfolio has minimum 4 asset classes.
        
        If fewer than 4 asset classes, adds small allocations to reach minimum.
        
        Args:
            allocation: Current allocation dictionary
            
        Returns:
            Allocation with at least 4 asset classes
        """
        if len(allocation) >= 4:
            return allocation
        
        # Need to add more asset classes
        diversified = allocation.copy()
        
        # Available asset classes not yet in portfolio
        available = [ac for ac in AssetClass if ac not in diversified]
        
        # How many more do we need?
        needed = 4 - len(diversified)
        
        if needed > 0 and available:
            # Take small amounts from largest allocations
            sorted_assets = sorted(diversified.items(), key=lambda x: x[1], reverse=True)
            
            # Reduce top allocations slightly
            reduction_per_asset = 1.0  # 1% per new asset
            total_reduction = reduction_per_asset * needed
            
            for i in range(min(needed, len(sorted_assets))):
                asset, pct = sorted_assets[i]
                if pct > reduction_per_asset:
                    diversified[asset] -= reduction_per_asset
            
            # Add new asset classes with small allocations
            for i in range(min(needed, len(available))):
                diversified[available[i]] = reduction_per_asset
        
        return diversified
    
    def validate_allocation_sum(self, allocation: Dict[AssetClass, float]) -> bool:
        """
        Validate that allocation percentages sum to 100%.
        
        Args:
            allocation: Allocation dictionary to validate
            
        Returns:
            True if sum equals 100% (within tolerance), False otherwise
        """
        total = sum(allocation.values())
        return abs(total - 100.0) <= 0.01
    
    def generate_portfolio_allocation(
        self,
        risk_profile: RiskProfile,
        investment_horizon: int,
        total_investment: float,
        existing_portfolio: Optional[ExistingPortfolio] = None
    ) -> PortfolioAllocation:
        """
        Generate complete portfolio allocation.
        
        Orchestrates all allocation steps: base allocation, horizon adjustment,
        existing portfolio adjustment, diversification, and validation.
        
        Args:
            risk_profile: User's risk tolerance
            investment_horizon: Investment horizon in years
            total_investment: Total amount to invest
            existing_portfolio: Optional existing holdings
            
        Returns:
            Complete PortfolioAllocation object
            
        Raises:
            ValueError: If allocation cannot be generated or validated
        """
        # Get base allocation for risk profile
        allocation = self.get_base_allocation(risk_profile)
        
        # Adjust for investment horizon (pass risk_profile to respect constraints)
        allocation = self.adjust_for_horizon(allocation, investment_horizon, risk_profile)
        
        # Adjust for existing portfolio
        allocation = self.adjust_for_existing_portfolio(allocation, existing_portfolio)
        
        # Ensure minimum diversification
        allocation = self.ensure_diversification(allocation)
        
        # Normalize to ensure exactly 100%
        total = sum(allocation.values())
        allocation = {asset: (pct / total) * 100.0 for asset, pct in allocation.items()}
        
        # Validate
        if not self.validate_allocation_sum(allocation):
            raise ValueError("Allocation percentages do not sum to 100%")
        
        if len(allocation) < 4:
            raise ValueError("Portfolio must include at least 4 asset classes")
        
        # Calculate dollar amounts
        dollar_amounts = {
            asset: (pct / 100.0) * total_investment
            for asset, pct in allocation.items()
        }
        
        # Calculate diversification score (simple: 1 - Herfindahl index)
        herfindahl = sum((pct / 100.0) ** 2 for pct in allocation.values())
        diversification_score = 1.0 - herfindahl
        
        # Create and return PortfolioAllocation
        return PortfolioAllocation(
            allocations=allocation,
            dollar_amounts=dollar_amounts,
            total_investment=total_investment,
            diversification_score=diversification_score
        )


class InvestmentSuggestionGenerator:
    """
    Generator for specific investment suggestions across asset classes.
    
    Creates actionable investment recommendations with rationale, educational
    content, and platform recommendations for each asset class.
    """
    
    def __init__(self):
        """Initialize the Investment Suggestion Generator."""
        self.logger = logging.getLogger(__name__)
    
    def generate_stock_suggestions(
        self, 
        allocation_pct: float, 
        amount: float, 
        risk: RiskProfile,
        profile: InvestmentProfile
    ) -> List[InvestmentSuggestion]:
        """
        Generate stock investment suggestions (index funds, ETFs, mutual funds).
        
        Args:
            allocation_pct: Percentage allocated to stocks
            amount: Dollar amount for stock investments
            risk: User's risk profile
            profile: Complete investment profile
            
        Returns:
            List of stock investment suggestions
        """
        suggestions = []
        
        # Conservative: Focus on dividend stocks and balanced funds
        if risk == RiskProfile.CONSERVATIVE:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="Vanguard Dividend Appreciation ETF (VIG)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Vanguard", "Fidelity", "Charles Schwab"],
                educational_content="",
                tax_considerations=""
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        # Moderate: Mix of index funds and growth
        elif risk == RiskProfile.MODERATE:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="Vanguard Total Stock Market Index Fund (VTSAX)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Vanguard", "Fidelity", "Charles Schwab", "Robinhood"],
                educational_content="",
                tax_considerations=""
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        # Aggressive: Growth stocks and sector ETFs
        elif risk == RiskProfile.AGGRESSIVE:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.STOCKS,
                specific_vehicle="Vanguard Growth ETF (VUG)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Vanguard", "Fidelity", "Charles Schwab", "Robinhood", "E*TRADE"],
                educational_content="",
                tax_considerations=""
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        return suggestions
    
    def generate_bond_suggestions(
        self, 
        allocation_pct: float, 
        amount: float, 
        tax_bracket: Optional[str],
        profile: InvestmentProfile
    ) -> List[InvestmentSuggestion]:
        """
        Generate bond investment suggestions (government, corporate, municipal bonds).
        
        Args:
            allocation_pct: Percentage allocated to bonds
            amount: Dollar amount for bond investments
            tax_bracket: User's tax bracket ("low", "medium", "high")
            profile: Complete investment profile
            
        Returns:
            List of bond investment suggestions
        """
        suggestions = []
        
        # High tax bracket: Prioritize municipal bonds
        if tax_bracket == "high":
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.BONDS,
                specific_vehicle="Vanguard Tax-Exempt Bond ETF (VTEB)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Vanguard", "Fidelity", "Charles Schwab"],
                educational_content="",
                tax_considerations="Municipal bonds offer tax-free interest income, which is particularly beneficial for investors in higher tax brackets."
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        # Medium/Low tax bracket: Total bond market or corporate bonds
        else:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.BONDS,
                specific_vehicle="Vanguard Total Bond Market Index Fund (VBTLX)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Vanguard", "Fidelity", "Charles Schwab"],
                educational_content="",
                tax_considerations="Bond interest is taxed as ordinary income. Consider holding bonds in tax-advantaged accounts like IRAs."
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        return suggestions
    
    def generate_gold_suggestions(
        self, 
        allocation_pct: float, 
        amount: float,
        profile: InvestmentProfile
    ) -> List[InvestmentSuggestion]:
        """
        Generate gold investment suggestions (physical gold, ETFs, sovereign bonds).
        
        Args:
            allocation_pct: Percentage allocated to gold
            amount: Dollar amount for gold investments
            profile: Complete investment profile
            
        Returns:
            List of gold investment suggestions
        """
        suggestions = []
        
        # For smaller amounts, recommend ETFs for convenience
        if amount < 10000:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.GOLD,
                specific_vehicle="SPDR Gold Shares (GLD)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Vanguard", "Fidelity", "Charles Schwab", "Robinhood"],
                educational_content="",
                tax_considerations="Gold ETFs are taxed as collectibles with a maximum 28% capital gains rate."
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        # For larger amounts, consider sovereign gold bonds or physical gold
        else:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.GOLD,
                specific_vehicle="Sovereign Gold Bonds (SGB) or Physical Gold",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Banks", "Post Offices", "Authorized Dealers"],
                educational_content="",
                tax_considerations="Sovereign Gold Bonds offer tax-free capital gains if held to maturity (8 years)."
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        return suggestions
    
    def generate_real_estate_suggestions(
        self, 
        allocation_pct: float, 
        amount: float,
        profile: InvestmentProfile
    ) -> List[InvestmentSuggestion]:
        """
        Generate real estate investment suggestions (REITs, crowdfunding, direct property).
        
        Args:
            allocation_pct: Percentage allocated to real estate
            amount: Dollar amount for real estate investments
            profile: Complete investment profile
            
        Returns:
            List of real estate investment suggestions
        """
        suggestions = []
        
        # For smaller amounts, recommend REITs
        if amount < 25000:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.REAL_ESTATE,
                specific_vehicle="Vanguard Real Estate ETF (VNQ)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Vanguard", "Fidelity", "Charles Schwab", "Robinhood"],
                educational_content="",
                tax_considerations="REIT dividends are typically taxed as ordinary income."
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        # For medium amounts, consider crowdfunding platforms
        elif amount < 100000:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.REAL_ESTATE,
                specific_vehicle="Real Estate Crowdfunding (Fundrise, RealtyMogul)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Fundrise", "RealtyMogul", "CrowdStreet"],
                educational_content="",
                tax_considerations="Crowdfunding returns may include both ordinary income and capital gains."
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        # For larger amounts, consider direct property investment
        else:
            suggestion = InvestmentSuggestion(
                asset_class=AssetClass.REAL_ESTATE,
                specific_vehicle="Direct Property Investment (Rental Property)",
                allocation_percentage=allocation_pct,
                dollar_amount=amount,
                rationale="",
                platform_recommendations=["Real Estate Agents", "Property Management Companies"],
                educational_content="",
                tax_considerations="Rental income is taxable, but you can deduct expenses, depreciation, and mortgage interest."
            )
            suggestion = self.add_rationale(suggestion, profile)
            suggestion = self.add_educational_content(suggestion)
            suggestions.append(suggestion)
        
        return suggestions
    
    def add_rationale(
        self, 
        suggestion: InvestmentSuggestion, 
        profile: InvestmentProfile
    ) -> InvestmentSuggestion:
        """
        Add rationale explaining why investment suits user profile.
        
        Args:
            suggestion: Investment suggestion to enhance
            profile: User's investment profile
            
        Returns:
            Suggestion with rationale added
        """
        # Build rationale based on asset class and profile
        rationale_parts = []
        
        # Risk alignment
        if suggestion.asset_class == AssetClass.STOCKS:
            if profile.risk_tolerance == RiskProfile.CONSERVATIVE:
                rationale_parts.append("This dividend-focused fund provides stock exposure with lower volatility, suitable for your conservative risk profile.")
            elif profile.risk_tolerance == RiskProfile.MODERATE:
                rationale_parts.append("This broad market index fund offers diversified stock exposure aligned with your moderate risk tolerance.")
            else:
                rationale_parts.append("This growth-oriented fund targets higher returns, matching your aggressive risk profile.")
        
        elif suggestion.asset_class == AssetClass.BONDS:
            rationale_parts.append("Bonds provide stable income and reduce portfolio volatility.")
            if profile.tax_bracket == "high":
                rationale_parts.append("Tax-exempt bonds maximize your after-tax returns given your tax bracket.")
        
        elif suggestion.asset_class == AssetClass.GOLD:
            rationale_parts.append("Gold serves as a hedge against inflation and market volatility, providing portfolio diversification.")
        
        elif suggestion.asset_class == AssetClass.REAL_ESTATE:
            rationale_parts.append("Real estate offers inflation protection and income generation through a different asset class.")
        
        elif suggestion.asset_class == AssetClass.CASH:
            rationale_parts.append("Cash provides liquidity and stability for your portfolio, earning interest while remaining accessible.")
        
        # Horizon alignment
        if profile.investment_horizon_years >= 10:
            rationale_parts.append(f"Your {profile.investment_horizon_years}-year horizon allows time to weather market fluctuations.")
        elif profile.investment_horizon_years >= 5:
            rationale_parts.append(f"Your {profile.investment_horizon_years}-year timeline is appropriate for this investment.")
        else:
            rationale_parts.append(f"Given your {profile.investment_horizon_years}-year horizon, this provides appropriate risk-return balance.")
        
        # Goal alignment
        if InvestmentGoal.RETIREMENT in profile.investment_goals:
            rationale_parts.append("This investment supports long-term retirement planning.")
        if InvestmentGoal.INCOME_GENERATION in profile.investment_goals:
            if suggestion.asset_class in [AssetClass.BONDS, AssetClass.REAL_ESTATE]:
                rationale_parts.append("This asset class generates regular income to meet your income generation goal.")
        
        # Combine rationale parts
        suggestion.rationale = " ".join(rationale_parts)
        return suggestion
    
    def add_educational_content(
        self, 
        suggestion: InvestmentSuggestion
    ) -> InvestmentSuggestion:
        """
        Add educational content explaining the investment.
        
        Args:
            suggestion: Investment suggestion to enhance
            
        Returns:
            Suggestion with educational content added
        """
        educational_content = {}
        
        # Stock education
        if suggestion.asset_class == AssetClass.STOCKS:
            if "Index Fund" in suggestion.specific_vehicle or "ETF" in suggestion.specific_vehicle:
                educational_content["What it is"] = "An index fund or ETF tracks a market index, providing instant diversification across many companies."
                educational_content["Benefits"] = "Low fees, broad diversification, and historically strong long-term returns."
                educational_content["Risks"] = "Market volatility means short-term losses are possible, but historically markets recover over time."
                educational_content["How to invest"] = "Open a brokerage account, search for the fund ticker symbol, and place a buy order."
        
        # Bond education
        elif suggestion.asset_class == AssetClass.BONDS:
            educational_content["What it is"] = "A bond fund invests in a diversified portfolio of bonds (loans to governments or corporations)."
            educational_content["Benefits"] = "Regular income, lower volatility than stocks, and portfolio stability."
            educational_content["Risks"] = "Interest rate risk (bond prices fall when rates rise) and inflation risk."
            educational_content["How to invest"] = "Purchase through a brokerage account like stocks, or directly from fund companies."
        
        # Gold education
        elif suggestion.asset_class == AssetClass.GOLD:
            if "ETF" in suggestion.specific_vehicle:
                educational_content["What it is"] = "A gold ETF tracks the price of gold, allowing you to invest without storing physical metal."
                educational_content["Benefits"] = "Inflation hedge, portfolio diversification, and easy to buy/sell."
                educational_content["Risks"] = "Gold doesn't generate income and can be volatile in the short term."
                educational_content["How to invest"] = "Buy through any brokerage account like a stock."
            else:
                educational_content["What it is"] = "Sovereign Gold Bonds are government securities denominated in grams of gold."
                educational_content["Benefits"] = "No storage concerns, earns interest (2.5% annually), and tax benefits if held to maturity."
                educational_content["Risks"] = "8-year lock-in period (though tradable on exchanges) and price volatility."
                educational_content["How to invest"] = "Purchase during issuance periods through banks, post offices, or online."
        
        # Real estate education
        elif suggestion.asset_class == AssetClass.REAL_ESTATE:
            if "REIT" in suggestion.specific_vehicle or "ETF" in suggestion.specific_vehicle:
                educational_content["What it is"] = "A REIT (Real Estate Investment Trust) owns and operates income-producing real estate."
                educational_content["Benefits"] = "Real estate exposure without property management, regular dividend income, and liquidity."
                educational_content["Risks"] = "Sensitive to interest rates and economic conditions affecting property values."
                educational_content["How to invest"] = "Purchase through a brokerage account like stocks."
            elif "Crowdfunding" in suggestion.specific_vehicle:
                educational_content["What it is"] = "Real estate crowdfunding pools money from investors to fund property projects."
                educational_content["Benefits"] = "Access to commercial real estate with smaller amounts, potential for higher returns."
                educational_content["Risks"] = "Illiquid (money locked up for years), project-specific risks, and platform risk."
                educational_content["How to invest"] = "Create an account on a crowdfunding platform and browse available projects."
            else:
                educational_content["What it is"] = "Direct ownership of rental property for income and appreciation."
                educational_content["Benefits"] = "Full control, tax benefits (depreciation), and leverage through mortgages."
                educational_content["Risks"] = "Requires active management, illiquid, and concentrated risk in one property."
                educational_content["How to invest"] = "Work with real estate agents, secure financing, and consider property management services."
        
        # Format educational content as a string
        if educational_content:
            formatted = "\n\n".join([f"**{key}:** {value}" for key, value in educational_content.items()])
            suggestion.educational_content = formatted
        
        return suggestion
    
    def generate_suggestions(
        self,
        allocation: PortfolioAllocation,
        profile: InvestmentProfile
    ) -> List[InvestmentSuggestion]:
        """
        Generate all investment suggestions based on portfolio allocation.
        
        Args:
            allocation: Portfolio allocation across asset classes
            profile: User's investment profile
            
        Returns:
            List of all investment suggestions
        """
        all_suggestions = []
        
        for asset_class, percentage in allocation.allocations.items():
            dollar_amount = allocation.dollar_amounts[asset_class]
            
            # Generate suggestions for each asset class
            if asset_class == AssetClass.STOCKS:
                suggestions = self.generate_stock_suggestions(
                    percentage, 
                    dollar_amount, 
                    profile.risk_tolerance,
                    profile
                )
                all_suggestions.extend(suggestions)
            
            elif asset_class == AssetClass.BONDS:
                suggestions = self.generate_bond_suggestions(
                    percentage, 
                    dollar_amount, 
                    profile.tax_bracket,
                    profile
                )
                all_suggestions.extend(suggestions)
            
            elif asset_class == AssetClass.GOLD:
                suggestions = self.generate_gold_suggestions(
                    percentage, 
                    dollar_amount,
                    profile
                )
                all_suggestions.extend(suggestions)
            
            elif asset_class == AssetClass.REAL_ESTATE:
                suggestions = self.generate_real_estate_suggestions(
                    percentage, 
                    dollar_amount,
                    profile
                )
                all_suggestions.extend(suggestions)
            
            elif asset_class == AssetClass.CASH:
                # Cash allocation - recommend high-yield savings or money market
                suggestion = InvestmentSuggestion(
                    asset_class=AssetClass.CASH,
                    specific_vehicle="High-Yield Savings Account or Money Market Fund",
                    allocation_percentage=percentage,
                    dollar_amount=dollar_amount,
                    rationale="",
                    platform_recommendations=["Marcus by Goldman Sachs", "Ally Bank", "Vanguard Money Market"],
                    educational_content="**What it is:** A savings account or money market fund that earns interest while keeping funds liquid.\n\n**Benefits:** FDIC insured (savings accounts), immediate access to funds, and no market risk.\n\n**Risks:** Returns may not keep pace with inflation.\n\n**How to invest:** Open an account online with a high-yield savings provider.",
                    tax_considerations="Interest earned is taxed as ordinary income."
                )
                suggestion = self.add_rationale(suggestion, profile)
                all_suggestions.append(suggestion)
        
        return all_suggestions


class MarketDataRetriever:
    """
    Retriever for market data using MCP tools.
    
    Fetches current market prices, trends, volatility, and historical returns
    for various asset classes. Implements error handling with fallback to
    historical averages when data is unavailable.
    """
    
    # Historical average returns for fallback (annual percentages)
    HISTORICAL_AVERAGES = {
        AssetClass.STOCKS: 10.0,
        AssetClass.BONDS: 5.0,
        AssetClass.GOLD: 7.5,
        AssetClass.REAL_ESTATE: 8.5,
        AssetClass.CASH: 2.0,
        AssetClass.CRYPTO: 15.0,
        AssetClass.COMMODITIES: 6.0,
    }
    
    # Historical volatility for fallback (annual standard deviation)
    HISTORICAL_VOLATILITY = {
        AssetClass.STOCKS: 18.0,
        AssetClass.BONDS: 6.0,
        AssetClass.GOLD: 15.0,
        AssetClass.REAL_ESTATE: 12.0,
        AssetClass.CASH: 0.5,
        AssetClass.CRYPTO: 80.0,
        AssetClass.COMMODITIES: 20.0,
    }
    
    def __init__(self, mcp_tool=None, callback_monitor=None):
        """
        Initialize the Market Data Retriever.
        
        Args:
            mcp_tool: MCP tool for market data retrieval (optional)
            callback_monitor: Callback monitor for logging data retrieval
        """
        self.mcp_tool = mcp_tool
        self.callback_monitor = callback_monitor
        self.logger = logging.getLogger(__name__)
        self.data_unavailable = []  # Track which data sources failed
    
    def get_asset_price(self, asset_class: AssetClass, symbol: str) -> Optional[float]:
        """
        Retrieve current price for an asset.
        
        Args:
            asset_class: Asset class category
            symbol: Asset symbol/ticker
            
        Returns:
            Current price or None if unavailable
        """
        if self.mcp_tool is None:
            self.logger.warning(f"MCP tool not available for {asset_class}")
            self.data_unavailable.append(f"{asset_class} price")
            return None
        
        try:
            # Attempt to retrieve price via MCP tool
            result = self.mcp_tool.execute(
                asset_class=asset_class.value,
                data_type='price',
                symbol=symbol
            )
            return result.get('value')
        except Exception as e:
            self.logger.warning(f"Failed to retrieve price for {symbol}: {str(e)}")
            self.data_unavailable.append(f"{asset_class} price")
            return None
    
    def get_52_week_range(self, asset_class: AssetClass, symbol: str) -> tuple[Optional[float], Optional[float]]:
        """
        Retrieve 52-week price range for an asset.
        
        Args:
            asset_class: Asset class category
            symbol: Asset symbol/ticker
            
        Returns:
            Tuple of (low, high) or (None, None) if unavailable
        """
        if self.mcp_tool is None:
            self.logger.warning(f"MCP tool not available for {asset_class}")
            self.data_unavailable.append(f"{asset_class} 52-week range")
            return (None, None)
        
        try:
            # Attempt to retrieve 52-week range via MCP tool
            result = self.mcp_tool.execute(
                asset_class=asset_class.value,
                data_type='52_week_range',
                symbol=symbol
            )
            range_tuple = result.get('value')
            if isinstance(range_tuple, tuple) and len(range_tuple) == 2:
                return range_tuple
            return (None, None)
        except Exception as e:
            self.logger.warning(f"Failed to retrieve 52-week range for {symbol}: {str(e)}")
            self.data_unavailable.append(f"{asset_class} 52-week range")
            return (None, None)
    
    def get_ytd_performance(self, asset_class: AssetClass, symbol: str) -> Optional[float]:
        """
        Retrieve year-to-date performance for an asset.
        
        Args:
            asset_class: Asset class category
            symbol: Asset symbol/ticker
            
        Returns:
            YTD performance percentage or None if unavailable
        """
        if self.mcp_tool is None:
            self.logger.warning(f"MCP tool not available for {asset_class}")
            self.data_unavailable.append(f"{asset_class} YTD performance")
            return None
        
        try:
            # Attempt to retrieve YTD performance via MCP tool
            result = self.mcp_tool.execute(
                asset_class=asset_class.value,
                data_type='ytd_performance',
                symbol=symbol
            )
            return result.get('value')
        except Exception as e:
            self.logger.warning(f"Failed to retrieve YTD performance for {symbol}: {str(e)}")
            self.data_unavailable.append(f"{asset_class} YTD performance")
            return None
    
    def analyze_trend(self, asset_class: AssetClass, symbol: str) -> str:
        """
        Analyze and classify market trend for an asset.
        
        Classifies trend as "upward", "downward", or "sideways" based on
        recent price movements.
        
        Args:
            asset_class: Asset class category
            symbol: Asset symbol/ticker
            
        Returns:
            Trend classification: "upward", "downward", or "sideways"
        """
        if self.mcp_tool is None:
            self.logger.warning(f"MCP tool not available for {asset_class}")
            self.data_unavailable.append(f"{asset_class} trend")
            return "sideways"  # Default to sideways when unavailable
        
        try:
            # Attempt to analyze trend via MCP tool
            result = self.mcp_tool.execute(
                asset_class=asset_class.value,
                data_type='trend',
                symbol=symbol
            )
            trend = result.get('value', 'sideways')
            
            # Validate trend value
            if trend not in ['upward', 'downward', 'sideways']:
                self.logger.warning(f"Invalid trend value '{trend}', defaulting to 'sideways'")
                return 'sideways'
            
            return trend
        except Exception as e:
            self.logger.warning(f"Failed to analyze trend for {symbol}: {str(e)}")
            self.data_unavailable.append(f"{asset_class} trend")
            return "sideways"
    
    def calculate_volatility(self, asset_class: AssetClass, symbol: str, period: int = 252) -> float:
        """
        Calculate volatility (standard deviation) for an asset.
        
        Args:
            asset_class: Asset class category
            symbol: Asset symbol/ticker
            period: Number of trading days for calculation (default: 252 = 1 year)
            
        Returns:
            Volatility as annual standard deviation percentage
        """
        if self.mcp_tool is None:
            self.logger.warning(f"MCP tool not available for {asset_class}, using historical average")
            self.data_unavailable.append(f"{asset_class} volatility")
            return self.HISTORICAL_VOLATILITY.get(asset_class, 15.0)
        
        try:
            # Attempt to calculate volatility via MCP tool
            result = self.mcp_tool.execute(
                asset_class=asset_class.value,
                data_type='volatility',
                symbol=symbol,
                period_years=period // 252  # Convert trading days to years
            )
            volatility = result.get('value')
            
            if volatility is None:
                raise ValueError("Volatility not returned by MCP tool")
            
            return volatility
        except Exception as e:
            self.logger.warning(f"Failed to calculate volatility for {symbol}: {str(e)}, using historical average")
            self.data_unavailable.append(f"{asset_class} volatility")
            return self.HISTORICAL_VOLATILITY.get(asset_class, 15.0)
    
    def get_historical_returns(self, asset_class: AssetClass, years: int = 10) -> List[float]:
        """
        Retrieve historical annual returns for an asset class.
        
        Args:
            asset_class: Asset class category
            years: Number of years of historical data to retrieve
            
        Returns:
            List of annual return percentages (fallback to historical average if unavailable)
        """
        if self.mcp_tool is None:
            self.logger.warning(f"MCP tool not available for {asset_class}, using historical average")
            self.data_unavailable.append(f"{asset_class} historical returns")
            # Return list with historical average repeated
            avg_return = self.HISTORICAL_AVERAGES.get(asset_class, 8.0)
            return [avg_return] * years
        
        try:
            # Attempt to retrieve historical returns via MCP tool
            result = self.mcp_tool.execute(
                asset_class=asset_class.value,
                data_type='historical_returns',
                period_years=years
            )
            returns = result.get('value', [])
            
            if not returns:
                raise ValueError("No historical returns returned by MCP tool")
            
            return returns
        except Exception as e:
            self.logger.warning(f"Failed to retrieve historical returns for {asset_class}: {str(e)}, using historical average")
            self.data_unavailable.append(f"{asset_class} historical returns")
            # Return list with historical average repeated
            avg_return = self.HISTORICAL_AVERAGES.get(asset_class, 8.0)
            return [avg_return] * years
    
    def get_market_data(self, asset_class: AssetClass, symbol: str = None) -> MarketData:
        """
        Retrieve comprehensive market data for an asset class.
        
        Attempts to retrieve all available market data via MCP tools,
        falling back to historical averages when data is unavailable.
        
        Args:
            asset_class: Asset class category
            symbol: Optional asset symbol/ticker (uses default if not provided)
            
        Returns:
            MarketData object with all available data
        """
        # Use default symbols if not provided
        if symbol is None:
            default_symbols = {
                AssetClass.STOCKS: 'SPY',
                AssetClass.BONDS: 'AGG',
                AssetClass.GOLD: 'GLD',
                AssetClass.REAL_ESTATE: 'VNQ',
                AssetClass.CASH: 'CASH',
                AssetClass.CRYPTO: 'BTC',
                AssetClass.COMMODITIES: 'DBC',
            }
            symbol = default_symbols.get(asset_class, 'UNKNOWN')
        
        # Log market data retrieval attempt
        if self.callback_monitor:
            self.callback_monitor.on_market_data_retrieval(
                agent_name="MarketDataRetriever",
                asset_class=asset_class.value,
                symbol=symbol,
                status='attempting'
            )
        
        # Retrieve all market data components
        current_price = self.get_asset_price(asset_class, symbol)
        week_52_low, week_52_high = self.get_52_week_range(asset_class, symbol)
        ytd_performance = self.get_ytd_performance(asset_class, symbol)
        trend = self.analyze_trend(asset_class, symbol)
        volatility = self.calculate_volatility(asset_class, symbol)
        
        # Log completion status
        if self.callback_monitor:
            status = 'partial' if self.data_unavailable else 'success'
            self.callback_monitor.on_market_data_retrieval(
                agent_name="MarketDataRetriever",
                asset_class=asset_class.value,
                symbol=symbol,
                status=status
            )
        
        # Create and return MarketData object
        return MarketData(
            asset_class=asset_class,
            current_price=current_price,
            week_52_low=week_52_low,
            week_52_high=week_52_high,
            ytd_performance=ytd_performance,
            trend=trend,
            volatility=volatility,
            last_updated=datetime.now()
        )
    
    def get_data_unavailability_notices(self) -> List[str]:
        """
        Get list of data sources that were unavailable.
        
        Returns:
            List of data source descriptions that failed
        """
        return list(set(self.data_unavailable))  # Remove duplicates


class ReturnProjectionCalculator:
    """
    Calculator for projecting investment returns across multiple scenarios.
    
    Uses historical data to project portfolio returns over the investment horizon,
    providing conservative, expected, and optimistic scenarios with appropriate
    disclaimers and assumptions.
    """
    
    # Historical average returns for asset classes (annual percentages)
    HISTORICAL_AVERAGES = {
        AssetClass.STOCKS: 10.0,
        AssetClass.BONDS: 5.0,
        AssetClass.GOLD: 7.5,
        AssetClass.REAL_ESTATE: 8.5,
        AssetClass.CASH: 2.0,
        AssetClass.CRYPTO: 15.0,
        AssetClass.COMMODITIES: 6.0,
    }
    
    # Historical return distributions for percentile calculations
    # These represent typical return distributions based on historical data
    HISTORICAL_DISTRIBUTIONS = {
        AssetClass.STOCKS: {
            '25th': 5.0,   # Conservative scenario
            '50th': 10.0,  # Expected scenario
            '75th': 15.0,  # Optimistic scenario
        },
        AssetClass.BONDS: {
            '25th': 2.0,
            '50th': 5.0,
            '75th': 7.0,
        },
        AssetClass.GOLD: {
            '25th': 3.0,
            '50th': 7.5,
            '75th': 12.0,
        },
        AssetClass.REAL_ESTATE: {
            '25th': 4.0,
            '50th': 8.5,
            '75th': 13.0,
        },
        AssetClass.CASH: {
            '25th': 1.0,
            '50th': 2.0,
            '75th': 3.0,
        },
        AssetClass.CRYPTO: {
            '25th': -5.0,
            '50th': 15.0,
            '75th': 40.0,
        },
        AssetClass.COMMODITIES: {
            '25th': 1.0,
            '50th': 6.0,
            '75th': 11.0,
        },
    }
    
    def __init__(self, market_data_retriever=None):
        """
        Initialize the Return Projection Calculator.
        
        Args:
            market_data_retriever: Optional MarketDataRetriever for historical data
        """
        self.market_data_retriever = market_data_retriever
        self.logger = logging.getLogger(__name__)
    
    def get_historical_average_return(self, asset_class: AssetClass, years: int = 10) -> float:
        """
        Get historical average return for an asset class.
        
        Attempts to retrieve actual historical data via market data retriever,
        falls back to predefined historical averages if unavailable.
        
        Args:
            asset_class: Asset class to get returns for
            years: Number of years of historical data to use
            
        Returns:
            Average annual return percentage
        """
        # Try to get actual historical data if retriever is available
        if self.market_data_retriever is not None:
            try:
                historical_returns = self.market_data_retriever.get_historical_returns(
                    asset_class, years
                )
                if historical_returns:
                    return sum(historical_returns) / len(historical_returns)
            except Exception as e:
                self.logger.warning(
                    f"Failed to retrieve historical returns for {asset_class}: {str(e)}"
                )
        
        # Fall back to predefined historical averages
        return self.HISTORICAL_AVERAGES.get(asset_class, 8.0)
    
    def calculate_percentile_return(
        self, 
        asset_class: AssetClass, 
        percentile: int
    ) -> float:
        """
        Calculate return at a specific percentile (25th, 50th, 75th).
        
        Uses historical return distributions to estimate returns at different
        percentiles for scenario planning.
        
        Args:
            asset_class: Asset class to calculate for
            percentile: Percentile to calculate (25, 50, or 75)
            
        Returns:
            Return percentage at the specified percentile
            
        Raises:
            ValueError: If percentile is not 25, 50, or 75
        """
        if percentile not in [25, 50, 75]:
            raise ValueError("Percentile must be 25, 50, or 75")
        
        percentile_key = f"{percentile}th"
        distribution = self.HISTORICAL_DISTRIBUTIONS.get(asset_class, {})
        
        return distribution.get(percentile_key, self.HISTORICAL_AVERAGES.get(asset_class, 8.0))
    
    def project_portfolio_return(
        self, 
        allocation: PortfolioAllocation, 
        horizon: int,
        initial_investment: float = None
    ) -> ReturnProjections:
        """
        Project portfolio returns for three scenarios over the investment horizon.
        
        Calculates conservative (25th percentile), expected (median), and 
        optimistic (75th percentile) scenarios based on portfolio allocation
        and historical return distributions.
        
        Args:
            allocation: Portfolio allocation across asset classes
            horizon: Investment horizon in years
            initial_investment: Initial investment amount (uses allocation.total_investment if None)
            
        Returns:
            ReturnProjections with three scenarios and assumptions
        """
        if initial_investment is None:
            initial_investment = allocation.total_investment
        
        # Calculate weighted returns for each scenario
        conservative_return = 0.0
        expected_return = 0.0
        optimistic_return = 0.0
        
        for asset_class, percentage in allocation.allocations.items():
            weight = percentage / 100.0
            
            # Get returns for each percentile
            conservative_return += weight * self.calculate_percentile_return(asset_class, 25)
            expected_return += weight * self.calculate_percentile_return(asset_class, 50)
            optimistic_return += weight * self.calculate_percentile_return(asset_class, 75)
        
        # Project values for each year in each scenario
        conservative_scenario = {}
        expected_scenario = {}
        optimistic_scenario = {}
        
        for year in range(1, horizon + 1):
            # Calculate compound growth for each scenario
            conservative_scenario[year] = initial_investment * (
                (1 + conservative_return / 100.0) ** year
            )
            expected_scenario[year] = initial_investment * (
                (1 + expected_return / 100.0) ** year
            )
            optimistic_scenario[year] = initial_investment * (
                (1 + optimistic_return / 100.0) ** year
            )
        
        # Generate assumptions and disclaimer
        assumptions = self.generate_assumptions(allocation, horizon)
        disclaimer = self._generate_disclaimer()
        
        # Add short-horizon warning if applicable
        if horizon < 3:
            disclaimer += "\n\n**WARNING:** Your investment horizon of less than 3 years is considered very short-term. Short-term investments are subject to significant volatility and market timing risk. You may experience losses or returns significantly different from projections. Consider whether you can afford to delay accessing these funds if markets decline."
        
        return ReturnProjections(
            investment_horizon_years=horizon,
            conservative_scenario=conservative_scenario,
            expected_scenario=expected_scenario,
            optimistic_scenario=optimistic_scenario,
            assumptions=assumptions,
            disclaimer=disclaimer
        )
    
    def calculate_confidence_interval(
        self, 
        returns: List[float], 
        confidence_level: float = 0.95
    ) -> tuple[float, float]:
        """
        Calculate confidence interval for return projections.
        
        Uses historical return data to estimate the range of likely outcomes
        at a given confidence level.
        
        Args:
            returns: List of historical returns
            confidence_level: Confidence level (default 0.95 for 95%)
            
        Returns:
            Tuple of (lower_bound, upper_bound) for the confidence interval
        """
        if not returns:
            return (0.0, 0.0)
        
        # Calculate mean and standard deviation
        mean = sum(returns) / len(returns)
        variance = sum((r - mean) ** 2 for r in returns) / len(returns)
        std_dev = variance ** 0.5
        
        # For 95% confidence, use approximately 2 standard deviations
        # For other confidence levels, adjust multiplier
        if confidence_level >= 0.99:
            multiplier = 2.576
        elif confidence_level >= 0.95:
            multiplier = 1.96
        elif confidence_level >= 0.90:
            multiplier = 1.645
        else:
            multiplier = 1.0
        
        lower_bound = mean - (multiplier * std_dev)
        upper_bound = mean + (multiplier * std_dev)
        
        return (lower_bound, upper_bound)
    
    def generate_assumptions(
        self, 
        allocation: PortfolioAllocation,
        horizon: int
    ) -> List[str]:
        """
        Generate list of assumptions underlying the projections.
        
        Documents the key assumptions used in return calculations to help
        users understand the basis for projections.
        
        Args:
            allocation: Portfolio allocation
            horizon: Investment horizon in years
            
        Returns:
            List of assumption statements
        """
        assumptions = []
        
        # General assumptions
        assumptions.append(
            "Projections are based on historical average returns for each asset class over the past 10-30 years."
        )
        assumptions.append(
            "Returns assume reinvestment of all dividends, interest, and capital gains."
        )
        assumptions.append(
            "Projections do not account for taxes, which will reduce actual returns."
        )
        assumptions.append(
            "Projections do not account for investment fees and expenses, which typically range from 0.05% to 1.0% annually."
        )
        assumptions.append(
            "Inflation is not explicitly modeled; returns shown are nominal (not inflation-adjusted)."
        )
        
        # Allocation-specific assumptions
        asset_classes = list(allocation.allocations.keys())
        if len(asset_classes) > 0:
            asset_list = ", ".join([ac.value for ac in asset_classes])
            assumptions.append(
                f"Portfolio allocation remains constant across {asset_list} throughout the investment period."
            )
        
        # Horizon-specific assumptions
        if horizon < 5:
            assumptions.append(
                f"Short investment horizon ({horizon} years) increases the impact of market timing and volatility on actual returns."
            )
        elif horizon >= 20:
            assumptions.append(
                f"Long investment horizon ({horizon} years) allows time for market fluctuations to average out, but projections become less certain over longer periods."
            )
        
        # Market assumptions
        assumptions.append(
            "Projections assume normal market conditions and do not account for extreme events (market crashes, economic crises, etc.)."
        )
        assumptions.append(
            "Historical patterns may not repeat; future returns could be significantly different from historical averages."
        )
        
        return assumptions
    
    def _generate_disclaimer(self) -> str:
        """
        Generate standard disclaimer about past performance.
        
        Returns:
            Disclaimer text
        """
        return (
            "**IMPORTANT DISCLAIMER:** Past performance does not guarantee future results. "
            "These projections are estimates based on historical data and should not be "
            "considered as predictions or guarantees of future performance. Actual returns "
            "may be significantly higher or lower than projected. All investments carry risk, "
            "including the potential loss of principal. You should carefully consider your "
            "financial situation, risk tolerance, and investment objectives before making "
            "investment decisions. Consider consulting with a qualified financial advisor "
            "for personalized advice."
        )


class RiskAssessmentEngine:
    """
    Engine for assessing portfolio risk and calculating risk metrics.
    
    Calculates portfolio volatility, Sharpe ratio, and provides risk warnings
    based on investment horizon and asset correlations.
    """
    
    # Historical volatility (standard deviation) for asset classes (annual %)
    ASSET_VOLATILITY = {
        AssetClass.STOCKS: 18.0,
        AssetClass.BONDS: 6.0,
        AssetClass.GOLD: 15.0,
        AssetClass.REAL_ESTATE: 12.0,
        AssetClass.CASH: 0.5,
        AssetClass.CRYPTO: 80.0,
        AssetClass.COMMODITIES: 20.0,
    }
    
    # Correlation matrix for asset classes (simplified)
    # Values range from -1 (perfect negative correlation) to 1 (perfect positive correlation)
    CORRELATION_MATRIX = {
        AssetClass.STOCKS: {
            AssetClass.STOCKS: 1.0,
            AssetClass.BONDS: 0.1,
            AssetClass.GOLD: -0.1,
            AssetClass.REAL_ESTATE: 0.6,
            AssetClass.CASH: 0.0,
            AssetClass.CRYPTO: 0.3,
            AssetClass.COMMODITIES: 0.4,
        },
        AssetClass.BONDS: {
            AssetClass.STOCKS: 0.1,
            AssetClass.BONDS: 1.0,
            AssetClass.GOLD: 0.2,
            AssetClass.REAL_ESTATE: 0.1,
            AssetClass.CASH: 0.3,
            AssetClass.CRYPTO: -0.1,
            AssetClass.COMMODITIES: 0.0,
        },
        AssetClass.GOLD: {
            AssetClass.STOCKS: -0.1,
            AssetClass.BONDS: 0.2,
            AssetClass.GOLD: 1.0,
            AssetClass.REAL_ESTATE: 0.0,
            AssetClass.CASH: 0.1,
            AssetClass.CRYPTO: 0.2,
            AssetClass.COMMODITIES: 0.5,
        },
        AssetClass.REAL_ESTATE: {
            AssetClass.STOCKS: 0.6,
            AssetClass.BONDS: 0.1,
            AssetClass.GOLD: 0.0,
            AssetClass.REAL_ESTATE: 1.0,
            AssetClass.CASH: 0.0,
            AssetClass.CRYPTO: 0.2,
            AssetClass.COMMODITIES: 0.3,
        },
        AssetClass.CASH: {
            AssetClass.STOCKS: 0.0,
            AssetClass.BONDS: 0.3,
            AssetClass.GOLD: 0.1,
            AssetClass.REAL_ESTATE: 0.0,
            AssetClass.CASH: 1.0,
            AssetClass.CRYPTO: 0.0,
            AssetClass.COMMODITIES: 0.0,
        },
        AssetClass.CRYPTO: {
            AssetClass.STOCKS: 0.3,
            AssetClass.BONDS: -0.1,
            AssetClass.GOLD: 0.2,
            AssetClass.REAL_ESTATE: 0.2,
            AssetClass.CASH: 0.0,
            AssetClass.CRYPTO: 1.0,
            AssetClass.COMMODITIES: 0.3,
        },
        AssetClass.COMMODITIES: {
            AssetClass.STOCKS: 0.4,
            AssetClass.BONDS: 0.0,
            AssetClass.GOLD: 0.5,
            AssetClass.REAL_ESTATE: 0.3,
            AssetClass.CASH: 0.0,
            AssetClass.CRYPTO: 0.3,
            AssetClass.COMMODITIES: 1.0,
        },
    }
    
    # Risk-free rate for Sharpe ratio calculation (annual %)
    RISK_FREE_RATE = 3.0
    
    def __init__(self, market_data_retriever=None):
        """
        Initialize the Risk Assessment Engine.
        
        Args:
            market_data_retriever: Optional MarketDataRetriever for real-time volatility data
        """
        self.market_data_retriever = market_data_retriever
        self.logger = logging.getLogger(__name__)
    
    def calculate_portfolio_volatility(
        self, 
        allocation: Dict[AssetClass, float]
    ) -> float:
        """
        Calculate portfolio volatility using standard deviations.
        
        Uses historical standard deviations for each asset class and
        portfolio weights to calculate overall portfolio volatility.
        Does not account for correlations (use adjust_risk_for_correlations for that).
        
        Args:
            allocation: Dictionary mapping asset classes to allocation percentages
            
        Returns:
            Portfolio volatility as annual standard deviation percentage
        """
        # Calculate weighted volatility (simple approach without correlations)
        portfolio_volatility = 0.0
        
        for asset_class, percentage in allocation.items():
            weight = percentage / 100.0
            
            # Get volatility for this asset class
            # Try to get real-time volatility if market data retriever is available
            if self.market_data_retriever is not None:
                try:
                    volatility = self.market_data_retriever.calculate_volatility(asset_class, 'DEFAULT')
                except Exception as e:
                    self.logger.warning(f"Failed to get real-time volatility for {asset_class}: {str(e)}")
                    volatility = self.ASSET_VOLATILITY.get(asset_class, 15.0)
            else:
                volatility = self.ASSET_VOLATILITY.get(asset_class, 15.0)
            
            # Add weighted contribution to portfolio volatility
            # Using simplified formula: sum of weighted volatilities
            # (This is an approximation; actual formula involves covariance matrix)
            portfolio_volatility += (weight ** 2) * (volatility ** 2)
        
        # Take square root to get standard deviation
        portfolio_volatility = portfolio_volatility ** 0.5
        
        return portfolio_volatility
    
    def calculate_sharpe_ratio(
        self, 
        expected_return: float, 
        volatility: float, 
        risk_free_rate: float = None
    ) -> float:
        """
        Calculate Sharpe ratio for risk-adjusted returns.
        
        Sharpe ratio = (Expected Return - Risk-Free Rate) / Volatility
        Higher values indicate better risk-adjusted returns.
        
        Args:
            expected_return: Expected annual return percentage
            volatility: Portfolio volatility (standard deviation) percentage
            risk_free_rate: Risk-free rate percentage (uses default if None)
            
        Returns:
            Sharpe ratio (dimensionless)
        """
        if risk_free_rate is None:
            risk_free_rate = self.RISK_FREE_RATE
        
        # Avoid division by zero
        if volatility == 0:
            return 0.0
        
        # Calculate Sharpe ratio
        sharpe_ratio = (expected_return - risk_free_rate) / volatility
        
        return sharpe_ratio
    
    def assess_horizon_risk(
        self, 
        horizon: int, 
        volatility: float
    ) -> str:
        """
        Assess risk based on investment horizon and volatility.
        
        Provides warnings about short-term volatility risks when
        investment horizon is short relative to portfolio volatility.
        
        Args:
            horizon: Investment horizon in years
            volatility: Portfolio volatility percentage
            
        Returns:
            Risk warning message (empty string if no warning needed)
        """
        # Short horizon with high volatility is risky
        if horizon < 3:
            if volatility > 15.0:
                return (
                    f"WARNING: Your investment horizon of {horizon} years is very short for a portfolio "
                    f"with {volatility:.1f}% volatility. Short-term market fluctuations could significantly "
                    f"impact your returns. You may experience losses or need to delay accessing your funds "
                    f"if markets decline. Consider a more conservative allocation or extending your timeline."
                )
            elif volatility > 10.0:
                return (
                    f"CAUTION: Your {horizon}-year investment horizon is short for a portfolio with "
                    f"{volatility:.1f}% volatility. Be prepared for potential short-term losses and "
                    f"consider whether you can delay accessing funds if needed."
                )
            else:
                return (
                    f"Your {horizon}-year investment horizon is short. While your portfolio volatility "
                    f"({volatility:.1f}%) is relatively low, short-term market movements can still affect returns."
                )
        
        elif horizon < 5:
            if volatility > 20.0:
                return (
                    f"CAUTION: Your {horizon}-year investment horizon combined with high portfolio volatility "
                    f"({volatility:.1f}%) means you should be prepared for significant short-term fluctuations. "
                    f"Ensure you won't need to access these funds during market downturns."
                )
            elif volatility > 15.0:
                return (
                    f"Your {horizon}-year investment horizon is moderate. With portfolio volatility of "
                    f"{volatility:.1f}%, expect some short-term fluctuations but time for recovery."
                )
        
        # Longer horizons with reasonable volatility don't need warnings
        return ""
    
    def calculate_correlation_matrix(
        self, 
        asset_classes: List[AssetClass]
    ) -> Dict[AssetClass, Dict[AssetClass, float]]:
        """
        Get correlation matrix for specified asset classes.
        
        Returns the correlation coefficients between each pair of asset classes.
        Uses predefined historical correlations.
        
        Args:
            asset_classes: List of asset classes in the portfolio
            
        Returns:
            Dictionary mapping each asset class to its correlations with others
        """
        correlation_matrix = {}
        
        for asset1 in asset_classes:
            correlation_matrix[asset1] = {}
            for asset2 in asset_classes:
                # Get correlation from predefined matrix
                correlation = self.CORRELATION_MATRIX.get(asset1, {}).get(asset2, 0.0)
                correlation_matrix[asset1][asset2] = correlation
        
        return correlation_matrix
    
    def adjust_risk_for_correlations(
        self, 
        allocation: Dict[AssetClass, float],
        volatility: float
    ) -> float:
        """
        Adjust portfolio risk calculation to account for asset correlations.
        
        Uses the correlation matrix to calculate a more accurate portfolio
        volatility that accounts for diversification benefits.
        
        Args:
            allocation: Dictionary mapping asset classes to allocation percentages
            volatility: Simple portfolio volatility (without correlations)
            
        Returns:
            Correlation-adjusted portfolio volatility percentage
        """
        asset_classes = list(allocation.keys())
        
        # Get correlation matrix
        correlations = self.calculate_correlation_matrix(asset_classes)
        
        # Calculate correlation-adjusted variance
        # Variance = sum over i,j of: weight_i * weight_j * volatility_i * volatility_j * correlation_ij
        adjusted_variance = 0.0
        
        for asset1 in asset_classes:
            weight1 = allocation[asset1] / 100.0
            vol1 = self.ASSET_VOLATILITY.get(asset1, 15.0)
            
            for asset2 in asset_classes:
                weight2 = allocation[asset2] / 100.0
                vol2 = self.ASSET_VOLATILITY.get(asset2, 15.0)
                correlation = correlations[asset1][asset2]
                
                # Add contribution to variance
                adjusted_variance += weight1 * weight2 * vol1 * vol2 * correlation
        
        # Take square root to get standard deviation
        adjusted_volatility = adjusted_variance ** 0.5
        
        return adjusted_volatility
    
    def assess_portfolio_risk(
        self,
        allocation: PortfolioAllocation,
        expected_return: float,
        investment_horizon: int
    ) -> RiskAssessment:
        """
        Perform complete risk assessment for a portfolio.
        
        Calculates all risk metrics and provides comprehensive risk assessment.
        
        Args:
            allocation: Portfolio allocation across asset classes
            expected_return: Expected annual return percentage
            investment_horizon: Investment horizon in years
            
        Returns:
            RiskAssessment object with all risk metrics
        """
        # Calculate portfolio volatility (simple)
        portfolio_volatility = self.calculate_portfolio_volatility(allocation.allocations)
        
        # Adjust for correlations
        correlation_adjusted_risk = self.adjust_risk_for_correlations(
            allocation.allocations,
            portfolio_volatility
        )
        
        # Calculate Sharpe ratio
        sharpe_ratio = self.calculate_sharpe_ratio(expected_return, correlation_adjusted_risk)
        
        # Determine risk level based on correlation-adjusted volatility
        if correlation_adjusted_risk < 8.0:
            risk_level = "Low"
        elif correlation_adjusted_risk < 15.0:
            risk_level = "Medium"
        else:
            risk_level = "High"
        
        # Assess horizon risk
        horizon_risk_warning = self.assess_horizon_risk(investment_horizon, correlation_adjusted_risk)
        
        # Create and return RiskAssessment
        return RiskAssessment(
            portfolio_volatility=correlation_adjusted_risk,
            sharpe_ratio=sharpe_ratio,
            risk_level=risk_level,
            horizon_risk_warning=horizon_risk_warning if horizon_risk_warning else None,
            correlation_adjusted_risk=correlation_adjusted_risk
        )


class ActionPlanGenerator:
    """
    Generator for creating step-by-step action plans for implementing investment strategies.
    
    Creates prioritized, time-sequenced action plans that guide users through
    the process of implementing their investment recommendations, from building
    emergency funds to opening accounts and making investments.
    """
    
    def __init__(self):
        """Initialize the Action Plan Generator."""
        self.logger = logging.getLogger(__name__)
    
    def create_emergency_fund_steps(
        self, 
        target: float, 
        current: float,
        monthly_allocation: float
    ) -> List[ActionStep]:
        """
        Create steps for building emergency fund.
        
        Prioritizes emergency fund building when current fund is below target.
        Provides specific steps with timeline based on monthly allocation.
        
        Args:
            target: Target emergency fund amount (6 months expenses)
            current: Current emergency fund balance
            monthly_allocation: Monthly amount allocated to emergency fund
            
        Returns:
            List of ActionStep objects for emergency fund building
        """
        steps = []
        
        if current >= target:
            # Emergency fund is adequate, no steps needed
            return steps
        
        # Calculate shortfall and timeline
        shortfall = target - current
        
        if monthly_allocation > 0:
            months_to_target = shortfall / monthly_allocation
        else:
            months_to_target = float('inf')
        
        # Step 1: Open high-yield savings account
        steps.append(ActionStep(
            step_number=1,
            description=f"Open a high-yield savings account for your emergency fund. Target: ${target:,.2f} (currently ${current:,.2f})",
            priority="High",
            timeline="Week 1",
            resources_needed=[
                "Government-issued ID",
                "Social Security Number",
                "Initial deposit (if required)"
            ],
            estimated_time="30-60 minutes"
        ))
        
        # Step 2: Set up automatic transfers
        steps.append(ActionStep(
            step_number=2,
            description=f"Set up automatic monthly transfer of ${monthly_allocation:,.2f} to emergency fund",
            priority="High",
            timeline="Week 1-2",
            resources_needed=[
                "Bank account information",
                "Online banking access"
            ],
            estimated_time="15-30 minutes"
        ))
        
        # Step 3: Track progress
        if months_to_target < float('inf'):
            timeline_desc = f"{int(months_to_target)} months" if months_to_target >= 1 else "less than 1 month"
            steps.append(ActionStep(
                step_number=3,
                description=f"Continue building emergency fund. At ${monthly_allocation:,.2f}/month, you'll reach your target in approximately {timeline_desc}",
                priority="High",
                timeline=f"Ongoing for {timeline_desc}",
                resources_needed=[
                    "Monthly budget discipline",
                    "Regular account monitoring"
                ],
                estimated_time="5 minutes per month"
            ))
        else:
            steps.append(ActionStep(
                step_number=3,
                description="Review your budget to find additional funds for emergency savings. Consider reducing discretionary expenses temporarily.",
                priority="High",
                timeline="Week 2-4",
                resources_needed=[
                    "Budget analysis from Smart Budget Advisor",
                    "Expense tracking"
                ],
                estimated_time="1-2 hours"
            ))
        
        return steps
    
    def create_account_opening_steps(
        self, 
        suggestions: List[InvestmentSuggestion]
    ) -> List[ActionStep]:
        """
        Create ordered steps for opening investment accounts.
        
        Provides specific instructions for opening accounts needed for
        the recommended investments, prioritizing tax-advantaged accounts.
        
        Args:
            suggestions: List of investment suggestions
            
        Returns:
            List of ActionStep objects for account opening
        """
        steps = []
        step_number = 1
        
        # Determine which types of accounts are needed
        needs_brokerage = False
        needs_retirement = False
        account_types = set()
        
        for suggestion in suggestions:
            if suggestion.asset_class in [AssetClass.STOCKS, AssetClass.BONDS]:
                if "401(k)" in suggestion.specific_vehicle or "IRA" in suggestion.specific_vehicle:
                    needs_retirement = True
                    account_types.add("retirement")
                else:
                    needs_brokerage = True
                    account_types.add("brokerage")
            elif suggestion.asset_class in [AssetClass.GOLD, AssetClass.REAL_ESTATE]:
                needs_brokerage = True
                account_types.add("brokerage")
        
        # Step: Open retirement account (prioritize tax-advantaged)
        if needs_retirement:
            steps.append(ActionStep(
                step_number=step_number,
                description="Open a tax-advantaged retirement account (IRA or Roth IRA) for tax-efficient investing",
                priority="High",
                timeline="Week 1-2",
                resources_needed=[
                    "Social Security Number",
                    "Employment information",
                    "Bank account for funding",
                    "Beneficiary information"
                ],
                estimated_time="45-90 minutes"
            ))
            step_number += 1
        
        # Step: Open brokerage account
        if needs_brokerage:
            # Get platform recommendations
            platforms = set()
            for suggestion in suggestions:
                platforms.update(suggestion.platform_recommendations[:2])  # Take top 2
            
            platform_list = ", ".join(list(platforms)[:3])  # Limit to 3 platforms
            
            steps.append(ActionStep(
                step_number=step_number,
                description=f"Open a brokerage account with a reputable platform (recommended: {platform_list})",
                priority="High",
                timeline="Week 2-3",
                resources_needed=[
                    "Government-issued ID",
                    "Social Security Number",
                    "Bank account for funding",
                    "Employment and financial information"
                ],
                estimated_time="30-60 minutes"
            ))
            step_number += 1
        
        # Step: Complete account verification
        if steps:
            steps.append(ActionStep(
                step_number=step_number,
                description="Complete identity verification and link your bank account for funding",
                priority="High",
                timeline="Week 2-3",
                resources_needed=[
                    "Bank account and routing numbers",
                    "Verification documents (if requested)"
                ],
                estimated_time="15-30 minutes"
            ))
            step_number += 1
        
        return steps
    
    def create_investment_steps(
        self, 
        suggestions: List[InvestmentSuggestion], 
        timeline_months: int
    ) -> List[ActionStep]:
        """
        Create phased investment steps with timeline.
        
        Breaks down investments into phases over the specified timeline (3-6 months)
        to implement dollar-cost averaging and reduce timing risk.
        
        Args:
            suggestions: List of investment suggestions
            timeline_months: Implementation timeline in months (3-6)
            
        Returns:
            List of ActionStep objects for making investments
        """
        steps = []
        step_number = 1
        
        # Ensure timeline is within bounds
        timeline_months = max(3, min(6, timeline_months))
        
        # Group suggestions by asset class for organized implementation
        by_asset_class = {}
        for suggestion in suggestions:
            asset_class = suggestion.asset_class
            if asset_class not in by_asset_class:
                by_asset_class[asset_class] = []
            by_asset_class[asset_class].append(suggestion)
        
        # Phase 1: Initial investments (Month 1)
        phase1_assets = []
        for asset_class in [AssetClass.BONDS, AssetClass.CASH]:
            if asset_class in by_asset_class:
                phase1_assets.extend(by_asset_class[asset_class])
        
        if phase1_assets:
            asset_names = ", ".join([s.specific_vehicle for s in phase1_assets])
            total_amount = sum([s.dollar_amount for s in phase1_assets])
            
            steps.append(ActionStep(
                step_number=step_number,
                description=f"Make initial investments in stable assets: {asset_names} (Total: ${total_amount:,.2f})",
                priority="High",
                timeline="Month 1",
                resources_needed=[
                    "Funded brokerage/retirement account",
                    "Investment research and understanding"
                ],
                estimated_time="1-2 hours"
            ))
            step_number += 1
        
        # Phase 2: Core equity investments (Month 2-3)
        phase2_assets = []
        for asset_class in [AssetClass.STOCKS]:
            if asset_class in by_asset_class:
                phase2_assets.extend(by_asset_class[asset_class])
        
        if phase2_assets:
            asset_names = ", ".join([s.specific_vehicle for s in phase2_assets])
            total_amount = sum([s.dollar_amount for s in phase2_assets])
            
            # Split into 2-3 purchases for dollar-cost averaging
            num_purchases = 2 if timeline_months <= 4 else 3
            amount_per_purchase = total_amount / num_purchases
            
            steps.append(ActionStep(
                step_number=step_number,
                description=f"Begin dollar-cost averaging into stocks: {asset_names}. Invest ${amount_per_purchase:,.2f} per month over {num_purchases} months",
                priority="High",
                timeline=f"Month 2-{1+num_purchases}",
                resources_needed=[
                    "Monthly investment budget",
                    "Market research and timing flexibility"
                ],
                estimated_time="30-60 minutes per purchase"
            ))
            step_number += 1
        
        # Phase 3: Alternative investments (Month 4-6)
        phase3_assets = []
        for asset_class in [AssetClass.GOLD, AssetClass.REAL_ESTATE]:
            if asset_class in by_asset_class:
                phase3_assets.extend(by_asset_class[asset_class])
        
        if phase3_assets:
            asset_names = ", ".join([s.specific_vehicle for s in phase3_assets])
            total_amount = sum([s.dollar_amount for s in phase3_assets])
            
            steps.append(ActionStep(
                step_number=step_number,
                description=f"Complete portfolio diversification with alternative assets: {asset_names} (Total: ${total_amount:,.2f})",
                priority="Medium",
                timeline=f"Month {timeline_months-2}-{timeline_months}",
                resources_needed=[
                    "Remaining investment funds",
                    "Understanding of alternative investments"
                ],
                estimated_time="1-2 hours"
            ))
            step_number += 1
        
        # Final step: Confirm full allocation
        steps.append(ActionStep(
            step_number=step_number,
            description="Review portfolio to confirm all investments are in place according to your allocation plan",
            priority="Medium",
            timeline=f"Month {timeline_months}",
            resources_needed=[
                "Account statements",
                "Portfolio allocation plan"
            ],
            estimated_time="30 minutes"
        ))
        
        return steps
    
    def recommend_platforms(self, investment_type: str) -> List[str]:
        """
        Recommend platforms or brokers for specific investment types.
        
        Provides platform recommendations based on the type of investment,
        considering factors like fees, ease of use, and features.
        
        Args:
            investment_type: Type of investment (e.g., "stocks", "bonds", "real_estate")
            
        Returns:
            List of recommended platform names
        """
        investment_type_lower = investment_type.lower()
        
        # Stock and ETF platforms
        if "stock" in investment_type_lower or "etf" in investment_type_lower:
            return [
                "Vanguard (low fees, excellent for index funds)",
                "Fidelity (no account minimums, great research tools)",
                "Charles Schwab (comprehensive platform, good customer service)",
                "Robinhood (commission-free, mobile-friendly for beginners)"
            ]
        
        # Bond platforms
        elif "bond" in investment_type_lower:
            return [
                "Vanguard (excellent bond fund selection)",
                "Fidelity (strong bond research and tools)",
                "Charles Schwab (good bond inventory)",
                "TreasuryDirect (for US government bonds directly)"
            ]
        
        # Gold platforms
        elif "gold" in investment_type_lower:
            return [
                "Vanguard (gold ETFs)",
                "Fidelity (gold funds and ETFs)",
                "Banks and Post Offices (for Sovereign Gold Bonds)",
                "Authorized dealers (for physical gold)"
            ]
        
        # Real estate platforms
        elif "real estate" in investment_type_lower or "reit" in investment_type_lower:
            return [
                "Vanguard (REIT ETFs and funds)",
                "Fundrise (real estate crowdfunding)",
                "RealtyMogul (commercial real estate crowdfunding)",
                "CrowdStreet (accredited investor real estate)"
            ]
        
        # Retirement accounts
        elif "retirement" in investment_type_lower or "ira" in investment_type_lower:
            return [
                "Vanguard (low-cost retirement accounts)",
                "Fidelity (excellent IRA options)",
                "Charles Schwab (comprehensive retirement planning)",
                "Employer 401(k) provider (maximize employer match first)"
            ]
        
        # Default recommendations
        else:
            return [
                "Vanguard (low fees, broad selection)",
                "Fidelity (no minimums, excellent tools)",
                "Charles Schwab (full-service platform)"
            ]
    
    def create_rebalancing_reminders(self, frequency: str) -> List[str]:
        """
        Create reminders for periodic portfolio review and rebalancing.
        
        Provides specific reminders about when and how to review and rebalance
        the portfolio to maintain target allocations.
        
        Args:
            frequency: Rebalancing frequency ("quarterly", "semi-annual", "annual")
            
        Returns:
            List of reminder strings
        """
        reminders = []
        
        # Frequency-specific reminders
        if frequency == "quarterly":
            reminders.append(
                "Review your portfolio every 3 months (March, June, September, December) to check if allocations have drifted from targets."
            )
            reminders.append(
                "Rebalance if any asset class has drifted more than 5% from its target allocation."
            )
        elif frequency == "semi-annual":
            reminders.append(
                "Review your portfolio every 6 months (June and December) to check if allocations have drifted from targets."
            )
            reminders.append(
                "Rebalance if any asset class has drifted more than 7% from its target allocation."
            )
        else:  # annual
            reminders.append(
                "Review your portfolio annually (recommend December) to check if allocations have drifted from targets."
            )
            reminders.append(
                "Rebalance if any asset class has drifted more than 10% from its target allocation."
            )
        
        # General reminders
        reminders.append(
            "Consider tax implications when rebalancing - use tax-advantaged accounts when possible to avoid capital gains taxes."
        )
        reminders.append(
            "When rebalancing, direct new contributions to under-weighted assets rather than selling over-weighted assets when possible."
        )
        reminders.append(
            "Review your investment goals and risk tolerance annually - your target allocation may need adjustment as your situation changes."
        )
        reminders.append(
            "Keep records of all rebalancing transactions for tax purposes."
        )
        reminders.append(
            "Set calendar reminders for your review dates to ensure consistent portfolio maintenance."
        )
        
        return reminders
    
    def order_steps_by_priority(self, steps: List[ActionStep]) -> List[ActionStep]:
        """
        Order action steps by priority and logical sequence.
        
        Ensures steps are in the correct order: emergency fund first,
        then account opening, then investments, with high-priority items first.
        
        Args:
            steps: List of ActionStep objects to order
            
        Returns:
            Ordered list of ActionStep objects with renumbered step_numbers
        """
        # Priority order: High > Medium > Low
        priority_order = {"High": 0, "Medium": 1, "Low": 2}
        
        # Sort by priority, then by original step number
        sorted_steps = sorted(
            steps,
            key=lambda s: (priority_order.get(s.priority, 3), s.step_number)
        )
        
        # Renumber steps sequentially
        for i, step in enumerate(sorted_steps, start=1):
            step.step_number = i
        
        return sorted_steps
    
    def generate_action_plan(
        self,
        suggestions: List[InvestmentSuggestion],
        capacity: SavingsCapacity,
        investment_horizon: int
    ) -> ActionPlan:
        """
        Generate complete action plan for implementing investment strategy.
        
        Orchestrates all action plan components: emergency fund steps,
        account opening, investment steps, and rebalancing reminders.
        
        Args:
            suggestions: List of investment suggestions
            capacity: Savings capacity calculation
            investment_horizon: Investment horizon in years
            
        Returns:
            Complete ActionPlan object
        """
        all_steps = []
        
        # Step 1: Emergency fund steps (if needed)
        emergency_steps = self.create_emergency_fund_steps(
            target=capacity.emergency_fund_target,
            current=capacity.current_emergency_fund,
            monthly_allocation=capacity.emergency_fund_allocation
        )
        all_steps.extend(emergency_steps)
        
        # Only proceed with investment steps if emergency fund is adequate or being built
        if capacity.current_emergency_fund >= capacity.emergency_fund_target or capacity.emergency_fund_allocation > 0:
            # Step 2: Account opening steps
            account_steps = self.create_account_opening_steps(suggestions)
            all_steps.extend(account_steps)
            
            # Step 3: Investment steps (phased over 3-6 months)
            # Use shorter timeline for shorter investment horizons
            if investment_horizon < 5:
                timeline_months = 3
            elif investment_horizon < 10:
                timeline_months = 4
            else:
                timeline_months = 6
            
            investment_steps = self.create_investment_steps(suggestions, timeline_months)
            all_steps.extend(investment_steps)
        
        # Order steps by priority
        ordered_steps = self.order_steps_by_priority(all_steps)
        
        # Determine total timeline
        if emergency_steps:
            # If building emergency fund, timeline is longer
            if capacity.emergency_fund_allocation > 0:
                months_to_emergency = (capacity.emergency_fund_target - capacity.current_emergency_fund) / capacity.emergency_fund_allocation
                total_timeline = f"{int(months_to_emergency)} months to build emergency fund, then 3-6 months for investments"
            else:
                total_timeline = "3-6 months (emergency fund needs attention first)"
        else:
            # No emergency fund needed, just investment timeline
            if investment_horizon < 5:
                total_timeline = "3 months"
            elif investment_horizon < 10:
                total_timeline = "4 months"
            else:
                total_timeline = "6 months"
        
        # Determine rebalancing frequency based on investment horizon
        if investment_horizon < 5:
            rebalancing_frequency = "semi-annual"
        elif investment_horizon < 15:
            rebalancing_frequency = "annual"
        else:
            rebalancing_frequency = "annual"
        
        # Create rebalancing reminders
        review_reminders = self.create_rebalancing_reminders(rebalancing_frequency)
        
        # Create and return ActionPlan
        return ActionPlan(
            steps=ordered_steps,
            total_timeline=total_timeline,
            rebalancing_frequency=rebalancing_frequency,
            review_reminders=review_reminders
        )


class TaxEfficiencyEngine:
    """
    Engine for implementing tax-efficient investment strategies.
    
    Prioritizes tax-advantaged accounts, recommends tax-efficient vehicles,
    considers municipal bonds for high tax brackets, and provides tax
    implications for each investment.
    """
    
    def __init__(self):
        """Initialize the Tax Efficiency Engine."""
        self.logger = logging.getLogger(__name__)
    
    def prioritize_tax_advantaged_accounts(
        self,
        suggestions: List[InvestmentSuggestion],
        tax_bracket: Optional[str]
    ) -> List[InvestmentSuggestion]:
        """
        Prioritize tax-advantaged accounts (401k, IRA, HSA) over taxable accounts.
        
        Reorders investment suggestions to place tax-advantaged accounts first,
        and adds recommendations for using these accounts when appropriate.
        
        Args:
            suggestions: List of investment suggestions
            tax_bracket: User's tax bracket ("low", "medium", "high")
            
        Returns:
            Reordered list with tax-advantaged accounts prioritized
        """
        # Separate tax-advantaged and taxable suggestions
        tax_advantaged = []
        taxable = []
        
        for suggestion in suggestions:
            vehicle_lower = suggestion.specific_vehicle.lower()
            
            # Check if this is a tax-advantaged account
            if any(keyword in vehicle_lower for keyword in ['401(k)', '401k', 'ira', 'roth', 'hsa']):
                tax_advantaged.append(suggestion)
            else:
                taxable.append(suggestion)
        
        # If no tax-advantaged accounts mentioned, add recommendation
        if not tax_advantaged and tax_bracket in ['medium', 'high']:
            self.logger.info("No tax-advantaged accounts found. Consider adding IRA recommendation.")
        
        # Return with tax-advantaged accounts first
        return tax_advantaged + taxable
    
    def favor_tax_efficient_vehicles(
        self,
        suggestions: List[InvestmentSuggestion],
        tax_bracket: Optional[str]
    ) -> List[InvestmentSuggestion]:
        """
        Favor tax-efficient vehicles (index funds) over actively managed funds for taxable accounts.
        
        Updates suggestions to prefer index funds and ETFs which have lower turnover
        and generate fewer taxable events compared to actively managed funds.
        
        Args:
            suggestions: List of investment suggestions
            tax_bracket: User's tax bracket ("low", "medium", "high")
            
        Returns:
            Updated suggestions with tax-efficient vehicles favored
        """
        updated_suggestions = []
        
        for suggestion in suggestions:
            # Check if this is a taxable account (not in retirement account)
            vehicle_lower = suggestion.specific_vehicle.lower()
            is_tax_advantaged = any(keyword in vehicle_lower for keyword in ['401(k)', '401k', 'ira', 'roth', 'hsa'])
            
            # For taxable accounts, ensure we're recommending tax-efficient vehicles
            if not is_tax_advantaged and suggestion.asset_class == AssetClass.STOCKS:
                # Prefer index funds and ETFs
                if 'index' not in vehicle_lower and 'etf' not in vehicle_lower:
                    # Update to recommend index fund or ETF instead
                    if 'vanguard' in vehicle_lower:
                        suggestion.specific_vehicle = "Vanguard Total Stock Market Index Fund (VTSAX) or ETF (VTI)"
                    else:
                        suggestion.specific_vehicle = suggestion.specific_vehicle + " (prefer index fund or ETF version for tax efficiency)"
                
                # Add tax efficiency note to rationale
                if "tax-efficient" not in suggestion.rationale.lower():
                    suggestion.rationale += " Index funds and ETFs are tax-efficient due to low turnover, minimizing capital gains distributions."
            
            updated_suggestions.append(suggestion)
        
        return updated_suggestions
    
    def consider_municipal_bonds(
        self,
        suggestions: List[InvestmentSuggestion],
        tax_bracket: Optional[str]
    ) -> List[InvestmentSuggestion]:
        """
        Consider municipal bonds for users in high tax brackets.
        
        For high tax bracket users with bond allocations, recommends or prioritizes
        municipal bonds which offer tax-free interest income.
        
        Args:
            suggestions: List of investment suggestions
            tax_bracket: User's tax bracket ("low", "medium", "high")
            
        Returns:
            Updated suggestions with municipal bonds for high tax brackets
        """
        if tax_bracket != "high":
            return suggestions
        
        updated_suggestions = []
        has_muni_bonds = False
        
        for suggestion in suggestions:
            # Check if this is a bond suggestion
            if suggestion.asset_class == AssetClass.BONDS:
                vehicle_lower = suggestion.specific_vehicle.lower()
                
                # Check if already recommending municipal bonds
                if 'municipal' in vehicle_lower or 'tax-exempt' in vehicle_lower or 'muni' in vehicle_lower:
                    has_muni_bonds = True
                    
                    # Even if already municipal, ensure rationale explains the benefit
                    if "municipal" not in suggestion.rationale.lower() and "tax-free" not in suggestion.rationale.lower():
                        suggestion.rationale = (
                            f"Municipal bonds are highly recommended for your high tax bracket. "
                            f"Tax-free interest income can provide better after-tax returns than taxable bonds. "
                            f"{suggestion.rationale}"
                        )
                    
                    # Ensure tax considerations mention municipal bond benefits
                    if suggestion.tax_considerations:
                        if "municipal" not in suggestion.tax_considerations.lower() and "tax-free" not in suggestion.tax_considerations.lower():
                            suggestion.tax_considerations = (
                                "Municipal bonds offer tax-free interest income at the federal level "
                                "(and often state level if you buy bonds from your state). "
                                "For high tax brackets, this can result in significantly higher after-tax returns. "
                                + suggestion.tax_considerations
                            )
                    else:
                        suggestion.tax_considerations = (
                            "Municipal bonds offer tax-free interest income at the federal level "
                            "(and often state level if you buy bonds from your state). "
                            "For high tax brackets, this can result in significantly higher after-tax returns."
                        )
                    
                    updated_suggestions.append(suggestion)
                else:
                    # For high tax bracket, switch to municipal bonds
                    suggestion.specific_vehicle = "Vanguard Tax-Exempt Bond ETF (VTEB) or Municipal Bond Fund"
                    
                    # Update rationale to explain municipal bond benefit
                    if "municipal" not in suggestion.rationale.lower():
                        suggestion.rationale = (
                            f"Municipal bonds are highly recommended for your high tax bracket. "
                            f"Tax-free interest income can provide better after-tax returns than taxable bonds. "
                            f"{suggestion.rationale}"
                        )
                    
                    # Ensure tax considerations mention municipal bond benefits
                    if suggestion.tax_considerations:
                        if "municipal" not in suggestion.tax_considerations.lower():
                            suggestion.tax_considerations = (
                                "Municipal bonds offer tax-free interest income at the federal level "
                                "(and often state level if you buy bonds from your state). "
                                "For high tax brackets, this can result in significantly higher after-tax returns. "
                                + suggestion.tax_considerations
                            )
                    else:
                        suggestion.tax_considerations = (
                            "Municipal bonds offer tax-free interest income at the federal level "
                            "(and often state level if you buy bonds from your state). "
                            "For high tax brackets, this can result in significantly higher after-tax returns."
                        )
                    
                    has_muni_bonds = True
                    updated_suggestions.append(suggestion)
            else:
                updated_suggestions.append(suggestion)
        
        return updated_suggestions
    
    def explain_tax_implications(
        self,
        suggestions: List[InvestmentSuggestion],
        tax_bracket: Optional[str]
    ) -> List[InvestmentSuggestion]:
        """
        Add tax implications explanation to each investment suggestion.
        
        Ensures every suggestion includes clear information about tax treatment,
        helping users understand the tax consequences of their investments.
        
        Args:
            suggestions: List of investment suggestions
            tax_bracket: User's tax bracket ("low", "medium", "high")
            
        Returns:
            Suggestions with comprehensive tax implications
        """
        updated_suggestions = []
        
        for suggestion in suggestions:
            # If tax considerations already exist, enhance them
            if not suggestion.tax_considerations or len(suggestion.tax_considerations) < 50:
                # Generate comprehensive tax implications based on asset class
                tax_impl = self._generate_tax_implications(
                    suggestion.asset_class,
                    suggestion.specific_vehicle,
                    tax_bracket
                )
                
                # Combine with existing if present
                if suggestion.tax_considerations:
                    suggestion.tax_considerations = f"{suggestion.tax_considerations} {tax_impl}"
                else:
                    suggestion.tax_considerations = tax_impl
            
            updated_suggestions.append(suggestion)
        
        return updated_suggestions
    
    def _generate_tax_implications(
        self,
        asset_class: AssetClass,
        vehicle: str,
        tax_bracket: Optional[str]
    ) -> str:
        """
        Generate detailed tax implications for an investment.
        
        Args:
            asset_class: Asset class of the investment
            vehicle: Specific investment vehicle
            tax_bracket: User's tax bracket
            
        Returns:
            Tax implications explanation
        """
        vehicle_lower = vehicle.lower()
        is_tax_advantaged = any(keyword in vehicle_lower for keyword in ['401(k)', '401k', 'ira', 'roth', 'hsa'])
        
        # Tax-advantaged accounts
        if is_tax_advantaged:
            if 'roth' in vehicle_lower:
                return (
                    "Roth accounts: Contributions are made with after-tax dollars, but qualified withdrawals "
                    "(after age 59½ and 5 years) are completely tax-free, including all growth. "
                    "No required minimum distributions (RMDs) during your lifetime."
                )
            elif 'hsa' in vehicle_lower:
                return (
                    "HSA (Health Savings Account): Triple tax advantage - contributions are tax-deductible, "
                    "growth is tax-free, and withdrawals for qualified medical expenses are tax-free. "
                    "After age 65, can withdraw for any purpose (taxed as ordinary income if not for medical expenses)."
                )
            else:  # Traditional 401(k) or IRA
                return (
                    "Traditional retirement accounts: Contributions may be tax-deductible (reducing current taxable income), "
                    "growth is tax-deferred, but withdrawals in retirement are taxed as ordinary income. "
                    "Required minimum distributions (RMDs) begin at age 73."
                )
        
        # Taxable account implications by asset class
        if asset_class == AssetClass.STOCKS:
            if 'index' in vehicle_lower or 'etf' in vehicle_lower:
                return (
                    "Index funds and ETFs are tax-efficient: Low turnover means fewer capital gains distributions. "
                    "Dividends are taxed annually (qualified dividends taxed at 0-20% depending on income). "
                    "Capital gains only realized when you sell (long-term gains taxed at 0-20% if held >1 year)."
                )
            else:
                return (
                    "Stock investments: Dividends are taxed annually as ordinary or qualified dividend income. "
                    "Capital gains are taxed when you sell (long-term rate of 0-20% if held >1 year, "
                    "short-term gains taxed as ordinary income). Actively managed funds may generate more taxable events."
                )
        
        elif asset_class == AssetClass.BONDS:
            if 'municipal' in vehicle_lower or 'tax-exempt' in vehicle_lower:
                return (
                    "Municipal bonds: Interest income is generally exempt from federal income tax "
                    "(and state tax if you buy bonds from your state). Capital gains from selling bonds "
                    "are still taxable. Particularly beneficial for high tax brackets."
                )
            else:
                return (
                    "Bond interest is taxed as ordinary income at your marginal tax rate. "
                    "Consider holding bonds in tax-advantaged accounts (IRA, 401k) to defer taxes. "
                    "Capital gains from selling bonds before maturity are taxed at capital gains rates."
                )
        
        elif asset_class == AssetClass.GOLD:
            if 'etf' in vehicle_lower:
                return (
                    "Gold ETFs are taxed as collectibles: Maximum 28% capital gains rate (higher than stocks). "
                    "No dividends or interest, so no annual tax liability until you sell. "
                    "Consider holding in IRA to avoid collectibles tax treatment."
                )
            else:
                return (
                    "Physical gold and gold investments are taxed as collectibles with a maximum 28% capital gains rate. "
                    "Sovereign Gold Bonds offer tax-free capital gains if held to maturity (8 years). "
                    "Interest earned on SGBs is taxable as ordinary income."
                )
        
        elif asset_class == AssetClass.REAL_ESTATE:
            if 'reit' in vehicle_lower:
                return (
                    "REIT dividends are typically taxed as ordinary income (not qualified dividends). "
                    "Some portion may be classified as return of capital (tax-deferred) or capital gains. "
                    "Consider holding REITs in tax-advantaged accounts to defer taxes on dividends."
                )
            elif 'crowdfunding' in vehicle_lower:
                return (
                    "Real estate crowdfunding: Income distributions are typically taxed as ordinary income. "
                    "May receive K-1 forms with various income types. Capital gains when property is sold. "
                    "Depreciation benefits may flow through to investors."
                )
            else:
                return (
                    "Direct real estate: Rental income is taxable as ordinary income, but you can deduct expenses, "
                    "mortgage interest, property taxes, and depreciation. Capital gains when sold (may qualify for "
                    "1031 exchange to defer taxes). Significant tax benefits but requires active management."
                )
        
        elif asset_class == AssetClass.CASH:
            return (
                "Interest earned on savings accounts and money market funds is taxed as ordinary income. "
                "You'll receive a 1099-INT form if you earn more than $10 in interest annually. "
                "No capital gains considerations since principal doesn't fluctuate."
            )
        
        else:
            return (
                "Tax treatment varies by specific investment. Consult with a tax professional to understand "
                "the specific tax implications for your situation and how to optimize your tax strategy."
            )
    
    def add_tax_professional_recommendation(
        self,
        suggestions: List[InvestmentSuggestion],
        tax_bracket: Optional[str]
    ) -> str:
        """
        Generate recommendation to consult a tax professional.
        
        Creates a comprehensive recommendation for users to seek professional
        tax advice, especially important for complex situations or high tax brackets.
        
        Args:
            suggestions: List of investment suggestions
            tax_bracket: User's tax bracket
            
        Returns:
            Tax professional consultation recommendation text
        """
        # Base recommendation
        recommendation = (
            "**Important: Consult a Tax Professional**\n\n"
            "Tax laws are complex and change frequently. The tax implications outlined above are general "
            "guidance and may not apply to your specific situation. We strongly recommend consulting with "
            "a qualified tax professional (CPA or tax attorney) who can:\n\n"
            "- Analyze your complete financial situation\n"
            "- Optimize your investment strategy for tax efficiency\n"
            "- Help you understand current tax laws and how they apply to you\n"
            "- Assist with tax-loss harvesting strategies\n"
            "- Plan for required minimum distributions (RMDs) from retirement accounts\n"
            "- Coordinate investment decisions with your overall tax planning\n"
        )
        
        # Add specific recommendations based on tax bracket
        if tax_bracket == "high":
            recommendation += (
                "\n**Especially Important for High Tax Brackets:**\n"
                "Given your high tax bracket, tax-efficient investing can significantly impact your after-tax returns. "
                "A tax professional can help you maximize the benefits of tax-advantaged accounts, municipal bonds, "
                "and other tax-efficient strategies that are particularly valuable at your income level."
            )
        
        # Add recommendations based on investment complexity
        has_real_estate = any(s.asset_class == AssetClass.REAL_ESTATE for s in suggestions)
        has_gold = any(s.asset_class == AssetClass.GOLD for s in suggestions)
        
        if has_real_estate or has_gold:
            recommendation += (
                "\n**Complex Investment Tax Treatment:**\n"
                "Your portfolio includes investments (real estate, gold, or other alternatives) with complex "
                "tax treatment. Professional guidance is especially valuable for understanding depreciation, "
                "collectibles taxation, K-1 forms, and other specialized tax considerations."
            )
        
        return recommendation
    
    def apply_tax_efficiency(
        self,
        suggestions: List[InvestmentSuggestion],
        tax_bracket: Optional[str]
    ) -> tuple[List[InvestmentSuggestion], str]:
        """
        Apply all tax efficiency strategies to investment suggestions.
        
        Orchestrates all tax efficiency methods: prioritizing tax-advantaged accounts,
        favoring tax-efficient vehicles, considering municipal bonds, explaining tax
        implications, and generating tax professional recommendation.
        
        Args:
            suggestions: List of investment suggestions
            tax_bracket: User's tax bracket ("low", "medium", "high")
            
        Returns:
            Tuple of (updated suggestions, tax professional recommendation)
        """
        # Step 1: Prioritize tax-advantaged accounts
        suggestions = self.prioritize_tax_advantaged_accounts(suggestions, tax_bracket)
        
        # Step 2: Favor tax-efficient vehicles for taxable accounts
        suggestions = self.favor_tax_efficient_vehicles(suggestions, tax_bracket)
        
        # Step 3: Consider municipal bonds for high tax brackets
        suggestions = self.consider_municipal_bonds(suggestions, tax_bracket)
        
        # Step 4: Explain tax implications for all investments
        suggestions = self.explain_tax_implications(suggestions, tax_bracket)
        
        # Step 5: Generate tax professional recommendation
        tax_professional_rec = self.add_tax_professional_recommendation(suggestions, tax_bracket)
        
        return suggestions, tax_professional_rec


class ExistingPortfolioAnalyzer:
    """
    Analyzer for existing investment portfolios.
    
    Validates existing portfolios, calculates current allocations, detects deviations
    from target allocations, generates rebalancing recommendations, adjusts new
    allocations to account for existing holdings, and detects portfolio concentration.
    """
    
    def __init__(self):
        """Initialize the Existing Portfolio Analyzer."""
        self.logger = logging.getLogger(__name__)
    
    def validate_existing_portfolio(self, portfolio_data: dict) -> ExistingPortfolio:
        """
        Validate existing portfolio data against Pydantic schema.
        
        Ensures that the portfolio data conforms to the ExistingPortfolio model,
        with holdings that sum to the total value.
        
        Args:
            portfolio_data: Dictionary containing portfolio holdings and total value
            
        Returns:
            Validated ExistingPortfolio object
            
        Raises:
            ValueError: If validation fails with specific error details
        """
        try:
            # Convert string keys to AssetClass enums if needed
            if 'holdings' in portfolio_data:
                holdings = {}
                for key, value in portfolio_data['holdings'].items():
                    # Handle both string and AssetClass enum keys
                    if isinstance(key, str):
                        try:
                            asset_class = AssetClass(key)
                            holdings[asset_class] = float(value)
                        except ValueError:
                            raise ValueError(f"Invalid asset class: {key}")
                    else:
                        holdings[key] = float(value)
                portfolio_data['holdings'] = holdings
            
            # Validate using Pydantic model
            portfolio = ExistingPortfolio(**portfolio_data)
            self.logger.info(f"Successfully validated existing portfolio with {len(portfolio.holdings)} holdings")
            return portfolio
            
        except Exception as e:
            self.logger.error(f"Portfolio validation failed: {str(e)}")
            raise ValueError(f"Invalid portfolio data: {str(e)}")
    
    def calculate_current_allocation(self, existing: ExistingPortfolio) -> Dict[AssetClass, float]:
        """
        Calculate current asset allocation percentages from holdings.
        
        Converts dollar amounts to percentage allocations, ensuring they sum to 100%.
        
        Args:
            existing: Existing portfolio with holdings
            
        Returns:
            Dictionary mapping asset classes to allocation percentages (summing to 100%)
        """
        if not existing.holdings or existing.total_value <= 0:
            return {}
        
        # Calculate percentage for each holding
        current_allocation = {}
        for asset_class, amount in existing.holdings.items():
            percentage = (amount / existing.total_value) * 100.0
            current_allocation[asset_class] = percentage
        
        # Verify sum equals 100% (within tolerance)
        total = sum(current_allocation.values())
        if abs(total - 100.0) > 0.01:
            self.logger.warning(f"Current allocation sum is {total}%, normalizing to 100%")
            # Normalize to exactly 100%
            current_allocation = {
                asset: (pct / total) * 100.0 
                for asset, pct in current_allocation.items()
            }
        
        self.logger.info(f"Calculated current allocation: {current_allocation}")
        return current_allocation
    
    def detect_allocation_deviation(
        self,
        current: Dict[AssetClass, float],
        target: Dict[AssetClass, float],
        threshold: float = 5.0
    ) -> Dict[AssetClass, float]:
        """
        Detect allocation deviations comparing current vs target allocations.
        
        Identifies asset classes where the current allocation differs from the
        target allocation by more than the threshold percentage.
        
        Args:
            current: Current allocation percentages
            target: Target allocation percentages
            threshold: Deviation threshold in percentage points (default: 5.0)
            
        Returns:
            Dictionary mapping asset classes to deviation amounts (positive = over-allocated, negative = under-allocated)
        """
        deviations = {}
        
        # Check all asset classes in either current or target
        all_assets = set(current.keys()) | set(target.keys())
        
        for asset in all_assets:
            current_pct = current.get(asset, 0.0)
            target_pct = target.get(asset, 0.0)
            deviation = current_pct - target_pct
            
            # Only include if deviation exceeds threshold
            if abs(deviation) > threshold:
                deviations[asset] = deviation
        
        if deviations:
            self.logger.info(f"Detected {len(deviations)} allocation deviations exceeding {threshold}%")
        else:
            self.logger.info(f"No significant allocation deviations detected (threshold: {threshold}%)")
        
        return deviations
    
    def generate_rebalancing_recommendations(
        self,
        existing: ExistingPortfolio,
        target: Dict[AssetClass, float],
        threshold: float = 5.0
    ) -> List[str]:
        """
        Generate rebalancing recommendations for misaligned portfolios.
        
        Provides specific actionable recommendations for rebalancing the portfolio
        to align with target allocations when deviations exceed the threshold.
        
        Args:
            existing: Existing portfolio with holdings
            target: Target allocation percentages
            threshold: Deviation threshold for triggering rebalancing (default: 5.0%)
            
        Returns:
            List of rebalancing recommendation strings
        """
        recommendations = []
        
        # Calculate current allocation
        current = self.calculate_current_allocation(existing)
        
        # Detect deviations
        deviations = self.detect_allocation_deviation(current, target, threshold)
        
        if not deviations:
            recommendations.append(
                "✓ Your portfolio is well-balanced and aligned with your target allocation. "
                "No immediate rebalancing needed."
            )
            return recommendations
        
        # Generate specific recommendations for each deviation
        recommendations.append(
            f"⚠️ Your portfolio has {len(deviations)} asset class(es) that deviate from "
            f"your target allocation by more than {threshold}%:"
        )
        recommendations.append("")
        
        # Sort by absolute deviation (largest first)
        sorted_deviations = sorted(deviations.items(), key=lambda x: abs(x[1]), reverse=True)
        
        for asset, deviation in sorted_deviations:
            current_pct = current.get(asset, 0.0)
            target_pct = target.get(asset, 0.0)
            current_amount = existing.holdings.get(asset, 0.0)
            target_amount = (target_pct / 100.0) * existing.total_value
            amount_diff = target_amount - current_amount
            
            if deviation > 0:
                # Over-allocated
                recommendations.append(
                    f"• **{asset.value}**: Currently {current_pct:.1f}% (${current_amount:,.2f}), "
                    f"target {target_pct:.1f}% (${target_amount:,.2f})\n"
                    f"  → **Reduce by ${abs(amount_diff):,.2f}** ({abs(deviation):.1f}% over-allocated)\n"
                    f"  → Consider selling some holdings or redirecting dividends/distributions"
                )
            else:
                # Under-allocated
                recommendations.append(
                    f"• **{asset.value}**: Currently {current_pct:.1f}% (${current_amount:,.2f}), "
                    f"target {target_pct:.1f}% (${target_amount:,.2f})\n"
                    f"  → **Increase by ${abs(amount_diff):,.2f}** ({abs(deviation):.1f}% under-allocated)\n"
                    f"  → Consider purchasing more or directing new investments here"
                )
        
        recommendations.append("")
        recommendations.append(
            "**Rebalancing Strategy:**\n"
            "1. For tax efficiency, prioritize rebalancing within tax-advantaged accounts first\n"
            "2. Use new contributions to buy under-allocated assets\n"
            "3. Redirect dividends and distributions to under-allocated assets\n"
            "4. Only sell over-allocated assets if necessary, being mindful of tax implications"
        )
        
        return recommendations
    
    def adjust_new_allocations(
        self,
        target: Dict[AssetClass, float],
        existing: Optional[ExistingPortfolio],
        new_investment_amount: float
    ) -> Dict[AssetClass, float]:
        """
        Adjust new investment allocations to account for existing holdings.
        
        Calculates what new investments should be made to move the combined
        portfolio (existing + new) toward the target allocation.
        
        Args:
            target: Target allocation percentages
            existing: Existing portfolio holdings (can be None)
            new_investment_amount: Amount of new money to invest
            
        Returns:
            Adjusted allocation percentages for new investments (summing to 100%)
        """
        if existing is None or not existing.holdings or new_investment_amount <= 0:
            # No existing portfolio or no new investment, return target allocation
            return target.copy()
        
        # Calculate current allocation
        current = self.calculate_current_allocation(existing)
        
        # Calculate combined portfolio value
        combined_value = existing.total_value + new_investment_amount
        
        # Calculate target dollar amounts for combined portfolio
        target_combined = {
            asset: (pct / 100.0) * combined_value
            for asset, pct in target.items()
        }
        
        # Calculate how much of each asset we need to buy
        new_purchases = {}
        for asset in target:
            current_amount = existing.holdings.get(asset, 0.0)
            target_amount = target_combined[asset]
            needed = target_amount - current_amount
            
            # Can't sell in new investments, so minimum is 0
            new_purchases[asset] = max(0.0, needed)
        
        # Convert to percentages of new investment
        total_new_purchases = sum(new_purchases.values())
        
        if total_new_purchases > 0:
            new_allocation = {
                asset: (amount / total_new_purchases) * 100.0
                for asset, amount in new_purchases.items()
            }
        else:
            # If no purchases needed (portfolio already at or above target), use target allocation
            new_allocation = target.copy()
        
        # Ensure we have at least 4 asset classes for diversification
        if len(new_allocation) < 4:
            # Add missing asset classes from target with small allocations
            missing_assets = [a for a in target.keys() if a not in new_allocation]
            if missing_assets:
                # Take 1% from largest allocations for each missing asset
                sorted_assets = sorted(new_allocation.items(), key=lambda x: x[1], reverse=True)
                for missing_asset in missing_assets[:4 - len(new_allocation)]:
                    new_allocation[missing_asset] = 1.0
                    # Reduce largest allocations proportionally
                    for asset, pct in sorted_assets:
                        if pct > 1.0:
                            new_allocation[asset] = pct - (1.0 / len(sorted_assets))
        
        # Normalize to exactly 100%
        total = sum(new_allocation.values())
        if total > 0:
            new_allocation = {
                asset: (pct / total) * 100.0
                for asset, pct in new_allocation.items()
            }
        
        self.logger.info(f"Adjusted new allocation to account for existing holdings: {new_allocation}")
        return new_allocation
    
    def detect_concentration(
        self,
        existing: ExistingPortfolio,
        threshold: float = 50.0
    ) -> tuple[bool, Optional[AssetClass], Optional[float]]:
        """
        Detect portfolio concentration (>50% in one asset class by default).
        
        Identifies if the portfolio is overly concentrated in a single asset class,
        which increases risk and reduces diversification benefits.
        
        Args:
            existing: Existing portfolio with holdings
            threshold: Concentration threshold percentage (default: 50.0)
            
        Returns:
            Tuple of (is_concentrated, concentrated_asset, concentration_percentage)
            Returns (False, None, None) if no concentration detected
        """
        if not existing.holdings or existing.total_value <= 0:
            return (False, None, None)
        
        # Calculate current allocation
        current = self.calculate_current_allocation(existing)
        
        # Find maximum allocation
        max_asset = max(current.items(), key=lambda x: x[1])
        max_asset_class, max_percentage = max_asset
        
        # Check if it exceeds threshold
        if max_percentage > threshold:
            self.logger.warning(
                f"Portfolio concentration detected: {max_asset_class.value} at {max_percentage:.1f}% "
                f"(threshold: {threshold}%)"
            )
            return (True, max_asset_class, max_percentage)
        
        self.logger.info(f"No concentration detected. Largest holding: {max_asset_class.value} at {max_percentage:.1f}%")
        return (False, None, None)
    
    def analyze_portfolio(
        self,
        existing: ExistingPortfolio,
        target: Dict[AssetClass, float],
        new_investment_amount: float = 0.0
    ) -> Dict[str, Any]:
        """
        Perform comprehensive portfolio analysis.
        
        Orchestrates all analysis methods to provide a complete picture of the
        existing portfolio, including current allocation, deviations, concentration,
        rebalancing recommendations, and adjusted allocations for new investments.
        
        Args:
            existing: Existing portfolio with holdings
            target: Target allocation percentages
            new_investment_amount: Amount of new money to invest (default: 0.0)
            
        Returns:
            Dictionary containing all analysis results
        """
        analysis = {}
        
        # Calculate current allocation
        analysis['current_allocation'] = self.calculate_current_allocation(existing)
        
        # Detect deviations
        analysis['deviations'] = self.detect_allocation_deviation(
            analysis['current_allocation'],
            target
        )
        
        # Check for concentration
        is_concentrated, concentrated_asset, concentration_pct = self.detect_concentration(existing)
        analysis['is_concentrated'] = is_concentrated
        analysis['concentrated_asset'] = concentrated_asset
        analysis['concentration_percentage'] = concentration_pct
        
        # Generate rebalancing recommendations
        analysis['rebalancing_recommendations'] = self.generate_rebalancing_recommendations(
            existing,
            target
        )
        
        # Adjust new allocations if new investment amount provided
        if new_investment_amount > 0:
            analysis['adjusted_new_allocation'] = self.adjust_new_allocations(
                target,
                existing,
                new_investment_amount
            )
        
        self.logger.info("Completed comprehensive portfolio analysis")
        return analysis


class EducationalContentGenerator:
    """
    Generator for educational content explaining investment concepts.
    
    Creates educational content templates for each asset class, explains key
    investment concepts, provides investment type education, explains risk profiles
    with practical examples, explains diversification with market condition scenarios,
    and generates glossaries defining technical terms.
    """
    
    def __init__(self):
        """Initialize the Educational Content Generator."""
        self.logger = logging.getLogger(__name__)
        
        # Educational content templates for each asset class
        self.asset_class_templates = {
            AssetClass.STOCKS: {
                "overview": "Stocks represent ownership shares in companies. When you buy stock, you become a partial owner of that company and can benefit from its growth and profits.",
                "benefits": "Historically highest long-term returns, ownership in growing companies, dividend income potential, and liquidity.",
                "risks": "Market volatility, company-specific risks, economic downturns can cause significant short-term losses.",
                "typical_returns": "Historically 10% annually over long periods, but with significant year-to-year variation.",
                "best_for": "Long-term investors (5+ years) who can tolerate volatility for higher potential returns."
            },
            AssetClass.BONDS: {
                "overview": "Bonds are loans you make to governments or corporations. In return, they pay you regular interest and return your principal at maturity.",
                "benefits": "Regular income, lower volatility than stocks, portfolio stability, and capital preservation.",
                "risks": "Interest rate risk (bond prices fall when rates rise), inflation risk, and credit risk (issuer default).",
                "typical_returns": "Historically 4-6% annually, varying by bond type and credit quality.",
                "best_for": "Conservative investors, those needing income, or investors nearing their financial goals."
            },
            AssetClass.GOLD: {
                "overview": "Gold is a precious metal that has been valued for thousands of years. It can be held physically or through financial instruments like ETFs.",
                "benefits": "Inflation hedge, portfolio diversification, maintains value during economic uncertainty, and globally recognized store of value.",
                "risks": "No income generation, can be volatile short-term, storage costs for physical gold.",
                "typical_returns": "Historically 7-8% annually, but primarily serves as a hedge rather than growth investment.",
                "best_for": "Diversification, inflation protection, and hedging against economic uncertainty."
            },
            AssetClass.REAL_ESTATE: {
                "overview": "Real estate investments include physical properties, REITs (Real Estate Investment Trusts), or real estate crowdfunding platforms.",
                "benefits": "Income generation through rent, inflation protection, tax benefits, and tangible asset ownership.",
                "risks": "Illiquidity, requires active management (for direct ownership), sensitive to interest rates and local economic conditions.",
                "typical_returns": "Historically 8-10% annually including rental income and appreciation.",
                "best_for": "Long-term investors seeking income and diversification beyond stocks and bonds."
            },
            AssetClass.CASH: {
                "overview": "Cash equivalents include savings accounts, money market funds, and short-term Treasury bills that provide liquidity and safety.",
                "benefits": "Immediate access to funds, no market risk, FDIC insurance (for bank accounts), and peace of mind.",
                "risks": "Returns typically don't keep pace with inflation, opportunity cost of missing higher returns elsewhere.",
                "typical_returns": "Currently 2-5% depending on interest rate environment, historically 1-3%.",
                "best_for": "Emergency funds, short-term goals (< 2 years), and portfolio stability."
            },
            AssetClass.CRYPTO: {
                "overview": "Cryptocurrencies are digital assets that use blockchain technology. Bitcoin and Ethereum are the most established.",
                "benefits": "High growth potential, portfolio diversification, decentralized nature, and 24/7 trading.",
                "risks": "Extreme volatility, regulatory uncertainty, security risks, and speculative nature.",
                "typical_returns": "Highly variable, ranging from -80% to +300% in single years. Not suitable for most investors.",
                "best_for": "Aggressive investors with high risk tolerance who can afford to lose their entire investment."
            },
            AssetClass.COMMODITIES: {
                "overview": "Commodities include raw materials like oil, agricultural products, and industrial metals traded on exchanges.",
                "benefits": "Inflation hedge, portfolio diversification, and exposure to global economic growth.",
                "risks": "High volatility, no income generation, and requires specialized knowledge.",
                "typical_returns": "Historically 5-7% annually, but highly cyclical and dependent on supply/demand dynamics.",
                "best_for": "Sophisticated investors seeking diversification and inflation protection."
            }
        }
        
        # Risk profile explanations with practical examples
        self.risk_profile_explanations = {
            RiskProfile.CONSERVATIVE: {
                "description": "Conservative investors prioritize capital preservation and steady income over growth.",
                "characteristics": "Low tolerance for volatility, shorter time horizons, or nearing financial goals.",
                "example_scenario": "A 60-year-old planning to retire in 5 years who needs to preserve their savings.",
                "typical_allocation": "70% bonds, 20% stocks, 10% gold/cash for stability.",
                "expected_volatility": "Portfolio might fluctuate 5-10% in a typical year.",
                "market_behavior": "In a market downturn, a conservative portfolio might decline 10-15%, recovering within 1-2 years."
            },
            RiskProfile.MODERATE: {
                "description": "Moderate investors seek balanced growth and income with manageable volatility.",
                "characteristics": "Comfortable with some market fluctuations, medium time horizons (5-15 years).",
                "example_scenario": "A 45-year-old saving for retirement in 15 years who wants growth but can't afford major losses.",
                "typical_allocation": "50% stocks, 40% bonds, 10% alternative assets for balance.",
                "expected_volatility": "Portfolio might fluctuate 10-15% in a typical year.",
                "market_behavior": "In a market downturn, a moderate portfolio might decline 20-25%, recovering within 2-3 years."
            },
            RiskProfile.AGGRESSIVE: {
                "description": "Aggressive investors prioritize maximum growth and can tolerate significant volatility.",
                "characteristics": "High risk tolerance, long time horizons (15+ years), and ability to weather market storms.",
                "example_scenario": "A 30-year-old with 30+ years until retirement who can ride out market cycles.",
                "typical_allocation": "70% stocks, 15% real estate, 10% bonds, 5% gold for growth.",
                "expected_volatility": "Portfolio might fluctuate 15-25% in a typical year.",
                "market_behavior": "In a market downturn, an aggressive portfolio might decline 30-40%, but historically recovers and exceeds previous highs within 3-5 years."
            }
        }
        
        # Diversification explanations with market scenarios
        self.diversification_scenarios = {
            "bull_market": {
                "description": "During strong economic growth and rising markets",
                "stock_behavior": "Stocks typically lead with strong gains (15-30% annually)",
                "bond_behavior": "Bonds provide modest returns (3-5%) but lag stocks",
                "gold_behavior": "Gold may underperform as investors favor growth assets",
                "real_estate_behavior": "Real estate benefits from economic growth (8-12%)",
                "diversification_benefit": "While stocks lead, bonds provide stability if growth slows unexpectedly"
            },
            "bear_market": {
                "description": "During economic downturns and declining markets",
                "stock_behavior": "Stocks decline significantly (-20% to -40%)",
                "bond_behavior": "High-quality bonds often rise as investors seek safety",
                "gold_behavior": "Gold typically rises as a safe haven (+10-20%)",
                "real_estate_behavior": "Real estate may decline but less than stocks (-10-20%)",
                "diversification_benefit": "Bonds and gold cushion portfolio losses, reducing overall decline to -10-20% instead of -30-40%"
            },
            "high_inflation": {
                "description": "When prices rise rapidly across the economy",
                "stock_behavior": "Stocks struggle with mixed results (-5% to +10%)",
                "bond_behavior": "Bonds typically decline as interest rates rise (-5-10%)",
                "gold_behavior": "Gold shines as an inflation hedge (+15-25%)",
                "real_estate_behavior": "Real estate benefits from rising rents and property values (+10-15%)",
                "diversification_benefit": "Gold and real estate offset losses in stocks and bonds, maintaining purchasing power"
            },
            "recession": {
                "description": "During economic contraction and rising unemployment",
                "stock_behavior": "Stocks decline as corporate profits fall (-15-30%)",
                "bond_behavior": "Government bonds rally as rates are cut (+5-10%)",
                "gold_behavior": "Gold rises on economic uncertainty (+10-20%)",
                "real_estate_behavior": "Real estate weakens but provides ongoing income (-5-15%)",
                "diversification_benefit": "Bonds and gold provide positive returns while stocks recover, reducing overall portfolio stress"
            },
            "stable_growth": {
                "description": "During steady, moderate economic expansion",
                "stock_behavior": "Stocks provide solid returns (8-12%)",
                "bond_behavior": "Bonds deliver consistent income (4-6%)",
                "gold_behavior": "Gold moves sideways with modest gains (2-5%)",
                "real_estate_behavior": "Real estate grows steadily (6-10%)",
                "diversification_benefit": "All assets contribute positively, creating smooth, consistent portfolio growth"
            }
        }
    
    def generate_concept_explanations(self, concepts: List[str]) -> Dict[str, str]:
        """
        Generate explanations for key investment concepts.
        
        Args:
            concepts: List of investment concepts to explain
            
        Returns:
            Dictionary mapping concepts to their explanations
        """
        concept_library = {
            "diversification": "Diversification means spreading investments across different asset classes, sectors, and geographies to reduce risk. The principle is 'don't put all your eggs in one basket.' When one investment declines, others may hold steady or rise, smoothing overall returns.",
            
            "asset_allocation": "Asset allocation is the process of dividing your investment portfolio among different asset classes (stocks, bonds, real estate, etc.). It's the most important factor determining your portfolio's risk and return characteristics.",
            
            "risk_tolerance": "Risk tolerance is your ability and willingness to endure investment losses in pursuit of higher returns. It depends on your financial situation, time horizon, and emotional comfort with volatility.",
            
            "time_horizon": "Time horizon is how long you plan to invest before needing the money. Longer horizons allow you to take more risk because you have time to recover from market downturns.",
            
            "compound_interest": "Compound interest is earning returns on your returns. For example, if you invest $10,000 at 8% annually, after one year you have $10,800. In year two, you earn 8% on $10,800 ($864), not just the original $10,000. Over decades, this creates exponential growth.",
            
            "dollar_cost_averaging": "Dollar-cost averaging means investing fixed amounts at regular intervals regardless of market conditions. This reduces the risk of investing all your money at a market peak and can lower your average cost per share over time.",
            
            "rebalancing": "Rebalancing is periodically adjusting your portfolio back to your target allocation. If stocks surge, you might sell some and buy bonds to maintain your desired risk level. This enforces 'buy low, sell high' discipline.",
            
            "expense_ratio": "Expense ratio is the annual fee charged by mutual funds and ETFs, expressed as a percentage of assets. A 0.10% expense ratio means you pay $10 annually per $10,000 invested. Lower is better—fees compound negatively over time.",
            
            "index_fund": "An index fund passively tracks a market index (like the S&P 500) by holding all or a representative sample of its securities. This provides instant diversification at low cost, typically outperforming actively managed funds over time.",
            
            "etf": "An ETF (Exchange-Traded Fund) is like a mutual fund but trades on stock exchanges like a stock. ETFs typically have lower fees than mutual funds and offer tax advantages, making them popular for long-term investing.",
            
            "volatility": "Volatility measures how much an investment's price fluctuates. High volatility means larger price swings (both up and down). Stocks are more volatile than bonds, but volatility tends to smooth out over longer time periods.",
            
            "liquidity": "Liquidity is how quickly you can convert an investment to cash without significant loss. Stocks and bonds are highly liquid (sell in seconds), while real estate is illiquid (may take months to sell).",
            
            "capital_gains": "Capital gains are profits from selling an investment for more than you paid. Long-term capital gains (held > 1 year) are taxed at lower rates than short-term gains or ordinary income.",
            
            "dividend": "A dividend is a portion of a company's profits paid to shareholders, typically quarterly. Dividend-paying stocks provide income in addition to potential price appreciation.",
            
            "bond_yield": "Bond yield is the annual income (interest) a bond pays divided by its current price. When bond prices fall, yields rise, and vice versa. This inverse relationship is key to understanding bond investing.",
            
            "inflation": "Inflation is the rate at which prices rise over time, eroding purchasing power. If inflation is 3% and your investment returns 2%, you're actually losing 1% in real terms. Stocks, real estate, and gold typically outpace inflation over time.",
            
            "emergency_fund": "An emergency fund is 3-6 months of expenses kept in a liquid, safe account (high-yield savings). This prevents you from selling investments at a loss during emergencies, allowing your portfolio to grow uninterrupted.",
            
            "tax_advantaged_account": "Tax-advantaged accounts like 401(k)s and IRAs offer tax benefits. Traditional accounts provide upfront tax deductions; Roth accounts offer tax-free withdrawals in retirement. These accounts dramatically boost long-term wealth through tax savings.",
            
            "market_timing": "Market timing is attempting to predict market movements to buy low and sell high. Research shows this is extremely difficult even for professionals. Time in the market beats timing the market.",
            
            "bear_market": "A bear market is a decline of 20% or more from recent highs. Bear markets are normal (occurring every 3-5 years on average) and temporary. Staying invested through downturns is crucial for long-term success.",
            
            "bull_market": "A bull market is a sustained period of rising prices, typically 20% or more above recent lows. Bull markets last longer than bear markets historically, which is why long-term investing works."
        }
        
        explanations = {}
        for concept in concepts:
            concept_lower = concept.lower().replace(" ", "_")
            if concept_lower in concept_library:
                explanations[concept] = concept_library[concept_lower]
            else:
                self.logger.warning(f"No explanation available for concept: {concept}")
                explanations[concept] = f"Explanation for '{concept}' is not available in the current library."
        
        return explanations
    
    def generate_investment_type_education(
        self, 
        investment_type: str,
        asset_class: AssetClass
    ) -> str:
        """
        Generate educational content for unfamiliar investment types.
        
        Args:
            investment_type: Specific investment vehicle name
            asset_class: Asset class category
            
        Returns:
            Educational summary explaining the investment
        """
        # Get base template for asset class
        if asset_class in self.asset_class_templates:
            template = self.asset_class_templates[asset_class]
            
            education = f"""
**Understanding {investment_type}**

{template['overview']}

**Key Benefits:**
{template['benefits']}

**Important Risks:**
{template['risks']}

**Historical Performance:**
{template['typical_returns']}

**Best Suited For:**
{template['best_for']}
"""
            return education.strip()
        else:
            return f"Educational content for {investment_type} ({asset_class}) is being developed."
    
    def explain_risk_profiles(self, risk_profile: RiskProfile) -> str:
        """
        Explain risk profiles with practical examples.
        
        Args:
            risk_profile: Risk profile to explain
            
        Returns:
            Detailed explanation with examples
        """
        if risk_profile not in self.risk_profile_explanations:
            return f"Explanation for {risk_profile} risk profile is not available."
        
        explanation = self.risk_profile_explanations[risk_profile]
        
        formatted = f"""
**{risk_profile.value} Risk Profile**

{explanation['description']}

**Typical Characteristics:**
{explanation['characteristics']}

**Example Investor:**
{explanation['example_scenario']}

**Typical Portfolio Allocation:**
{explanation['typical_allocation']}

**Expected Volatility:**
{explanation['expected_volatility']}

**How It Behaves in Market Downturns:**
{explanation['market_behavior']}
"""
        return formatted.strip()
    
    def explain_diversification(self, include_scenarios: bool = True) -> str:
        """
        Explain diversification with market condition scenarios.
        
        Args:
            include_scenarios: Whether to include detailed market scenarios
            
        Returns:
            Explanation of diversification with scenarios
        """
        base_explanation = """
**Why Diversification Matters**

Diversification is the practice of spreading investments across different asset classes, sectors, and geographies. It's often called the only "free lunch" in investing because it reduces risk without necessarily reducing returns.

**The Core Principle:**
Different assets perform differently under various economic conditions. When stocks fall, bonds might rise. When inflation surges, gold and real estate often shine. By holding multiple asset types, you smooth out your portfolio's ups and downs.

**Real-World Impact:**
A 100% stock portfolio might drop 40% in a severe bear market. A diversified portfolio (60% stocks, 30% bonds, 10% gold) might only drop 20% in the same scenario, making it easier to stay invested and recover faster.
"""
        
        if not include_scenarios:
            return base_explanation.strip()
        
        scenarios_text = "\n\n**How Different Assets Perform in Various Market Conditions:**\n"
        
        for scenario_name, scenario in self.diversification_scenarios.items():
            scenarios_text += f"\n**{scenario['description']}:**\n"
            scenarios_text += f"- Stocks: {scenario['stock_behavior']}\n"
            scenarios_text += f"- Bonds: {scenario['bond_behavior']}\n"
            scenarios_text += f"- Gold: {scenario['gold_behavior']}\n"
            scenarios_text += f"- Real Estate: {scenario['real_estate_behavior']}\n"
            scenarios_text += f"- **Diversification Benefit:** {scenario['diversification_benefit']}\n"
        
        return (base_explanation + scenarios_text).strip()
    
    def generate_glossary(self, terms: Optional[List[str]] = None) -> Dict[str, str]:
        """
        Generate glossary defining technical terms.
        
        Args:
            terms: Optional list of specific terms to include. If None, includes all common terms.
            
        Returns:
            Dictionary mapping terms to definitions
        """
        full_glossary = {
            "Asset Class": "A category of investments with similar characteristics and market behavior (e.g., stocks, bonds, real estate).",
            
            "Asset Allocation": "The process of dividing investments among different asset classes to balance risk and return.",
            
            "Bear Market": "A market decline of 20% or more from recent highs, typically lasting several months to years.",
            
            "Bond": "A loan to a government or corporation that pays regular interest and returns principal at maturity.",
            
            "Bull Market": "A sustained period of rising asset prices, typically 20% or more above recent lows.",
            
            "Capital Gains": "Profit from selling an investment for more than the purchase price.",
            
            "Compound Interest": "Earning returns on both your initial investment and previously earned returns, creating exponential growth.",
            
            "Diversification": "Spreading investments across different assets to reduce risk.",
            
            "Dividend": "A portion of company profits paid to shareholders, typically quarterly.",
            
            "Dollar-Cost Averaging": "Investing fixed amounts at regular intervals to reduce timing risk.",
            
            "Emergency Fund": "3-6 months of expenses kept in liquid savings for unexpected costs.",
            
            "Equity": "Ownership in an asset, typically referring to stocks.",
            
            "ETF (Exchange-Traded Fund)": "An investment fund that trades on stock exchanges like individual stocks.",
            
            "Expense Ratio": "Annual fee charged by funds, expressed as a percentage of assets.",
            
            "Index Fund": "A fund that passively tracks a market index like the S&P 500.",
            
            "Inflation": "The rate at which prices rise over time, eroding purchasing power.",
            
            "Liquidity": "How quickly an asset can be converted to cash without significant loss.",
            
            "Market Capitalization": "Total value of a company's outstanding shares (price × shares outstanding).",
            
            "Mutual Fund": "An investment vehicle that pools money from many investors to buy securities.",
            
            "Portfolio": "The collection of all your investments.",
            
            "Rebalancing": "Adjusting portfolio allocations back to target percentages.",
            
            "REIT (Real Estate Investment Trust)": "A company that owns and operates income-producing real estate.",
            
            "Risk Tolerance": "Your ability and willingness to endure investment losses.",
            
            "Stock": "A share of ownership in a company.",
            
            "Time Horizon": "How long you plan to invest before needing the money.",
            
            "Volatility": "The degree of variation in an investment's price over time.",
            
            "Yield": "The income return on an investment, typically expressed as an annual percentage.",
            
            "401(k)": "An employer-sponsored retirement account with tax advantages.",
            
            "IRA (Individual Retirement Account)": "A tax-advantaged retirement savings account.",
            
            "Roth IRA": "A retirement account where contributions are taxed now but withdrawals are tax-free in retirement.",
            
            "Traditional IRA": "A retirement account where contributions may be tax-deductible now but withdrawals are taxed in retirement.",
            
            "Tax-Advantaged Account": "An account offering tax benefits like 401(k)s, IRAs, or HSAs.",
            
            "Sharpe Ratio": "A measure of risk-adjusted return, showing return per unit of risk taken.",
            
            "Standard Deviation": "A statistical measure of volatility, showing how much returns vary from the average.",
            
            "Correlation": "How two investments move in relation to each other (positive = same direction, negative = opposite).",
            
            "Allocation": "The percentage of your portfolio invested in each asset class.",
            
            "Benchmark": "A standard (like the S&P 500) used to measure investment performance.",
            
            "Blue Chip": "Stock of a large, well-established, financially sound company.",
            
            "Bond Rating": "An assessment of a bond issuer's creditworthiness (AAA is highest, D is default).",
            
            "Growth Stock": "Stock of a company expected to grow faster than the overall market.",
            
            "Value Stock": "Stock trading below its intrinsic value, offering potential for price appreciation.",
            
            "Dividend Yield": "Annual dividend per share divided by stock price, expressed as a percentage.",
            
            "P/E Ratio (Price-to-Earnings)": "Stock price divided by earnings per share, indicating how much investors pay per dollar of earnings.",
            
            "Market Order": "An order to buy or sell immediately at the current market price.",
            
            "Limit Order": "An order to buy or sell only at a specified price or better.",
            
            "Brokerage Account": "An account that allows you to buy and sell investments.",
            
            "Custodian": "A financial institution that holds your investments for safekeeping.",
            
            "Fiduciary": "A person or institution legally required to act in your best financial interest.",
            
            "Prospectus": "A legal document describing an investment's objectives, risks, and fees."
        }
        
        if terms is None:
            # Return all terms
            return full_glossary
        else:
            # Return only requested terms
            glossary = {}
            for term in terms:
                # Try exact match first
                if term in full_glossary:
                    glossary[term] = full_glossary[term]
                else:
                    # Try case-insensitive match
                    for key, value in full_glossary.items():
                        if key.lower() == term.lower():
                            glossary[term] = value
                            break
                    else:
                        self.logger.warning(f"Term '{term}' not found in glossary")
                        glossary[term] = f"Definition for '{term}' is not available."
            
            return glossary
    
    def generate_comprehensive_education(
        self,
        profile: InvestmentProfile,
        allocation: PortfolioAllocation
    ) -> Dict[str, Any]:
        """
        Generate comprehensive educational content for a complete investment report.
        
        Includes asset class education, risk profile explanation, diversification
        explanation, key concepts, and glossary.
        
        Args:
            profile: User's investment profile
            allocation: Portfolio allocation
            
        Returns:
            Dictionary containing all educational content sections
        """
        education = {}
        
        # Risk profile explanation
        education["risk_profile"] = self.explain_risk_profiles(profile.risk_tolerance)
        
        # Diversification explanation with scenarios
        education["diversification"] = self.explain_diversification(include_scenarios=True)
        
        # Asset class education for allocated assets
        education["asset_classes"] = {}
        for asset_class in allocation.allocations.keys():
            if asset_class in self.asset_class_templates:
                template = self.asset_class_templates[asset_class]
                education["asset_classes"][asset_class.value] = {
                    "overview": template["overview"],
                    "benefits": template["benefits"],
                    "risks": template["risks"],
                    "typical_returns": template["typical_returns"],
                    "best_for": template["best_for"]
                }
        
        # Key concepts relevant to the user
        key_concepts = [
            "diversification",
            "asset_allocation",
            "risk_tolerance",
            "time_horizon",
            "compound_interest",
            "dollar_cost_averaging",
            "rebalancing",
            "volatility",
            "emergency_fund"
        ]
        
        # Add tax concepts if tax bracket specified
        if profile.tax_bracket:
            key_concepts.extend(["tax_advantaged_account", "capital_gains"])
        
        education["key_concepts"] = self.generate_concept_explanations(key_concepts)
        
        # Generate comprehensive glossary
        education["glossary"] = self.generate_glossary()
        
        self.logger.info("Generated comprehensive educational content")
        return education


class InvestmentAdvisorAgent:
    """
    AI-powered investment advisor that provides personalized investment recommendations.
    
    Integrates with Smart Budget Advisor to leverage spending analysis and budget data
    for comprehensive financial planning.
    """
    
    def __init__(self, state_manager=None, callback_monitor=None, mcp_tool=None):
        """
        Initialize the Investment Advisor Agent.
        
        Args:
            state_manager: Shared state manager for accessing spending analysis
            callback_monitor: Callback monitor for logging agent activities
            mcp_tool: MCP tool for market data retrieval
        """
        self.state_manager = state_manager
        self.callback_monitor = callback_monitor
        self.logger = logging.getLogger(__name__)
        self.savings_calculator = SavingsCapacityCalculator(state_manager)
        self.allocation_engine = PortfolioAllocationEngine()
        self.suggestion_generator = InvestmentSuggestionGenerator()
        self.market_data_retriever = MarketDataRetriever(mcp_tool, callback_monitor)
        self.projection_calculator = ReturnProjectionCalculator(self.market_data_retriever)
        self.risk_assessment_engine = RiskAssessmentEngine(self.market_data_retriever)
        self.action_plan_generator = ActionPlanGenerator()
        self.tax_efficiency_engine = TaxEfficiencyEngine()
        self.educational_content_generator = EducationalContentGenerator()
        self.error_handler = ErrorHandler()
    
    def calculate_savings_capacity(
        self, 
        spending_analysis: Optional[AnalysisReport], 
        income: float,
        current_emergency_fund: float = 0.0
    ) -> SavingsCapacity:
        """
        Calculate savings capacity from spending analysis and income.
        
        Retrieves spending analysis from shared state if not provided,
        then delegates to SavingsCapacityCalculator.
        
        Args:
            spending_analysis: Spending analysis report from Budget Advisor (optional)
            income: Monthly income
            current_emergency_fund: Current emergency fund balance
            
        Returns:
            SavingsCapacity object with calculated values
        """
        # Retrieve spending analysis from shared state if not provided
        if spending_analysis is None and self.state_manager is not None:
            spending_analysis = self.state_manager.get('spending_analysis')
        
        # Calculate savings capacity using the calculator
        savings_capacity = self.savings_calculator.calculate_savings_capacity(
            spending_analysis,
            income,
            current_emergency_fund
        )
        
        # Store in shared state for other agents
        if self.state_manager is not None:
            self.state_manager.set('savings_capacity', savings_capacity.dict())
        
        return savings_capacity
    
    def validate_investment_profile(self, profile: dict) -> InvestmentProfile:
        """
        Validate investment profile against Pydantic schema.
        
        Args:
            profile: Dictionary containing investment profile data
            
        Returns:
            Validated InvestmentProfile object
            
        Raises:
            ValidationError: If profile data is invalid
        """
        return InvestmentProfile(**profile)
    
    def generate_portfolio_allocation(
        self, 
        profile: InvestmentProfile, 
        capacity: SavingsCapacity,
        existing_portfolio: Optional[ExistingPortfolio] = None
    ) -> PortfolioAllocation:
        """
        Generate risk-appropriate portfolio allocation.
        
        Args:
            profile: Validated investment profile
            capacity: Calculated savings capacity
            existing_portfolio: Optional existing portfolio holdings
            
        Returns:
            PortfolioAllocation with asset class distributions
        """
        return self.allocation_engine.generate_portfolio_allocation(
            risk_profile=profile.risk_tolerance,
            investment_horizon=profile.investment_horizon_years,
            total_investment=capacity.investable_amount,
            existing_portfolio=existing_portfolio
        )
    
    def get_market_data(self, asset_classes: List[AssetClass]) -> List[MarketData]:
        """
        Retrieve current market data via MCP tools.
        
        Args:
            asset_classes: List of asset classes to retrieve data for
            
        Returns:
            List of MarketData objects
        """
        market_data_list = []
        
        for asset_class in asset_classes:
            market_data = self.market_data_retriever.get_market_data(asset_class)
            market_data_list.append(market_data)
        
        return market_data_list
    
    def generate_investment_suggestions(
        self, 
        allocation: PortfolioAllocation,
        profile: InvestmentProfile
    ) -> tuple[List[InvestmentSuggestion], str]:
        """
        Generate specific investment suggestions for each asset class.
        
        Applies tax efficiency strategies to optimize recommendations.
        
        Args:
            allocation: Portfolio allocation
            profile: User's investment profile
            
        Returns:
            Tuple of (list of specific investment suggestions, tax professional recommendation)
        """
        # Generate base suggestions
        suggestions = self.suggestion_generator.generate_suggestions(allocation, profile)
        
        # Apply tax efficiency strategies
        suggestions, tax_professional_rec = self.tax_efficiency_engine.apply_tax_efficiency(
            suggestions,
            profile.tax_bracket
        )
        
        return suggestions, tax_professional_rec
    
    def calculate_projections(
        self, 
        allocation: PortfolioAllocation, 
        horizon: int
    ) -> ReturnProjections:
        """
        Calculate return projections for the portfolio.
        
        Args:
            allocation: Portfolio allocation
            horizon: Investment horizon in years
            
        Returns:
            ReturnProjections with three scenarios
        """
        # Placeholder implementation
        raise NotImplementedError("To be implemented in task 6")
    
    def assess_portfolio_risk(
        self, 
        allocation: PortfolioAllocation,
        expected_return: float,
        investment_horizon: int
    ) -> RiskAssessment:
        """
        Assess portfolio risk metrics.
        
        Args:
            allocation: Portfolio allocation
            expected_return: Expected annual return percentage
            investment_horizon: Investment horizon in years
            
        Returns:
            RiskAssessment with volatility and risk metrics
        """
        return self.risk_assessment_engine.assess_portfolio_risk(
            allocation,
            expected_return,
            investment_horizon
        )
    
    def create_action_plan(
        self, 
        suggestions: List[InvestmentSuggestion], 
        capacity: SavingsCapacity,
        investment_horizon: int
    ) -> ActionPlan:
        """
        Create step-by-step action plan for implementation.
        
        Args:
            suggestions: List of investment suggestions
            capacity: Savings capacity
            investment_horizon: Investment horizon in years
            
        Returns:
            ActionPlan with ordered steps
        """
        return self.action_plan_generator.generate_action_plan(
            suggestions,
            capacity,
            investment_horizon
        )
    
    def format_final_report(self, all_data: dict) -> str:
        """
        Format comprehensive investment report in Markdown.
        
        Args:
            all_data: Dictionary containing all report components
            
        Returns:
            Formatted Markdown report
        """
        # Placeholder implementation
        raise NotImplementedError("To be implemented in task 13")
    
    def retrieve_spending_analysis(self) -> Optional[AnalysisReport]:
        """
        Retrieve spending analysis data from shared state.
        
        Integrates with Smart Budget Advisor by retrieving spending analysis
        from the shared state manager.
        
        Returns:
            AnalysisReport if available, None otherwise
        """
        if self.state_manager is None:
            self.logger.warning("State manager not available, cannot retrieve spending analysis")
            return None
        
        try:
            # Retrieve spending analysis from shared state
            spending_data = self.state_manager.get('spending_analysis')
            
            if spending_data is None:
                self.logger.info("No spending analysis found in shared state")
                return None
            
            # If it's already an AnalysisReport object, return it
            if isinstance(spending_data, AnalysisReport):
                self.logger.info("Successfully retrieved spending analysis from shared state")
                return spending_data
            
            # If it's a dict, try to reconstruct the AnalysisReport
            if isinstance(spending_data, dict):
                self.logger.info("Reconstructing AnalysisReport from dict")
                return AnalysisReport(**spending_data)
            
            self.logger.warning(f"Unexpected spending analysis type: {type(spending_data)}")
            return None
            
        except Exception as e:
            self.logger.error(f"Failed to retrieve spending analysis: {str(e)}")
            return None
    
    def adjust_for_anomalies(
        self, 
        savings_capacity: SavingsCapacity, 
        spending_analysis: Optional[AnalysisReport]
    ) -> SavingsCapacity:
        """
        Adjust savings capacity calculation to account for spending anomalies.
        
        When spending anomalies are detected in the budget analysis, adjusts
        the savings capacity to account for irregular expenses that may not
        be representative of normal spending patterns.
        
        Args:
            savings_capacity: Initial savings capacity calculation
            spending_analysis: Spending analysis with potential anomalies
            
        Returns:
            Adjusted SavingsCapacity object
        """
        if spending_analysis is None or not spending_analysis.anomalies:
            # No anomalies to adjust for
            return savings_capacity
        
        # Calculate total anomaly amount
        total_anomaly_amount = sum(
            anomaly.transaction.normalized_amount_usd 
            for anomaly in spending_analysis.anomalies
        )
        
        # Calculate average monthly anomaly impact
        # Assume anomalies are spread over the analysis period
        period_days = (spending_analysis.stats.period_end - spending_analysis.stats.period_start).days
        period_months = max(1, period_days / 30.0)
        monthly_anomaly_impact = total_anomaly_amount / period_months
        
        # Adjust monthly expenses by removing anomaly impact
        adjusted_expenses = savings_capacity.monthly_expenses - monthly_anomaly_impact
        
        # Recalculate disposable income
        adjusted_disposable = savings_capacity.monthly_income - adjusted_expenses
        
        # Recalculate emergency fund allocation
        emergency_fund_target = adjusted_expenses * 6.0
        emergency_allocation = 0.0
        if savings_capacity.current_emergency_fund < emergency_fund_target:
            emergency_allocation = adjusted_disposable * 0.20
        
        # Recalculate investable amount
        adjusted_investable = adjusted_disposable - emergency_allocation
        
        self.logger.info(
            f"Adjusted for anomalies: expenses {savings_capacity.monthly_expenses:.2f} -> {adjusted_expenses:.2f}, "
            f"investable {savings_capacity.investable_amount:.2f} -> {adjusted_investable:.2f}"
        )
        
        # Create adjusted SavingsCapacity
        return SavingsCapacity(
            monthly_income=savings_capacity.monthly_income,
            monthly_expenses=adjusted_expenses,
            disposable_income=adjusted_disposable,
            emergency_fund_target=emergency_fund_target,
            current_emergency_fund=savings_capacity.current_emergency_fund,
            emergency_fund_allocation=emergency_allocation,
            investable_amount=adjusted_investable
        )
    
    def incorporate_budget_savings(
        self, 
        savings_capacity: SavingsCapacity,
        budget_recommendations: Optional[List[Any]] = None
    ) -> SavingsCapacity:
        """
        Incorporate potential budget savings into investable amount projections.
        
        When budget recommendations suggest expense reductions, incorporates
        these potential savings into the investable amount calculation.
        
        Args:
            savings_capacity: Current savings capacity
            budget_recommendations: List of budget recommendations with potential savings
            
        Returns:
            SavingsCapacity with incorporated potential savings
        """
        if budget_recommendations is None or not budget_recommendations:
            # Try to retrieve from shared state
            if self.state_manager is not None:
                budget_recommendations = self.state_manager.get('budget_recommendations', [])
        
        if not budget_recommendations:
            # No budget recommendations to incorporate
            return savings_capacity
        
        # Calculate total potential savings from recommendations
        total_potential_savings = 0.0
        for recommendation in budget_recommendations:
            # Handle both dict and object formats
            if isinstance(recommendation, dict):
                potential_savings = recommendation.get('potential_savings', 0.0)
            else:
                potential_savings = getattr(recommendation, 'potential_savings', 0.0)
            
            total_potential_savings += potential_savings
        
        if total_potential_savings <= 0:
            return savings_capacity
        
        # Adjust expenses by potential savings
        adjusted_expenses = savings_capacity.monthly_expenses - total_potential_savings
        
        # Recalculate disposable income
        adjusted_disposable = savings_capacity.monthly_income - adjusted_expenses
        
        # Recalculate emergency fund allocation
        emergency_fund_target = adjusted_expenses * 6.0
        emergency_allocation = 0.0
        if savings_capacity.current_emergency_fund < emergency_fund_target:
            emergency_allocation = adjusted_disposable * 0.20
        
        # Recalculate investable amount
        adjusted_investable = adjusted_disposable - emergency_allocation
        
        self.logger.info(
            f"Incorporated budget savings: potential savings ${total_potential_savings:.2f}, "
            f"investable {savings_capacity.investable_amount:.2f} -> {adjusted_investable:.2f}"
        )
        
        # Create adjusted SavingsCapacity
        return SavingsCapacity(
            monthly_income=savings_capacity.monthly_income,
            monthly_expenses=adjusted_expenses,
            disposable_income=adjusted_disposable,
            emergency_fund_target=emergency_fund_target,
            current_emergency_fund=savings_capacity.current_emergency_fund,
            emergency_fund_allocation=emergency_allocation,
            investable_amount=adjusted_investable
        )
    
    def reference_budget_categories(
        self, 
        spending_analysis: Optional[AnalysisReport],
        budget_recommendations: Optional[List[Any]] = None
    ) -> Dict[str, str]:
        """
        Generate references to specific budget categories for the final report.
        
        Identifies budget categories where expense reduction could increase
        investment capacity and formats them for inclusion in the report.
        
        Args:
            spending_analysis: Spending analysis with category totals
            budget_recommendations: Budget recommendations with action items
            
        Returns:
            Dictionary mapping category names to recommendation text
        """
        category_references = {}
        
        # If no spending analysis, return empty
        if spending_analysis is None:
            return category_references
        
        # Get budget recommendations from shared state if not provided
        if budget_recommendations is None and self.state_manager is not None:
            budget_recommendations = self.state_manager.get('budget_recommendations', [])
        
        # Process budget recommendations
        if budget_recommendations:
            for recommendation in budget_recommendations:
                # Handle both dict and object formats
                if isinstance(recommendation, dict):
                    category = recommendation.get('category', 'Unknown')
                    potential_savings = recommendation.get('potential_savings', 0.0)
                    action_items = recommendation.get('action_items', [])
                else:
                    category = getattr(recommendation, 'category', 'Unknown')
                    potential_savings = getattr(recommendation, 'potential_savings', 0.0)
                    action_items = getattr(recommendation, 'action_items', [])
                
                if potential_savings > 0:
                    # Format category reference
                    category_name = category.value if hasattr(category, 'value') else str(category)
                    action_text = ", ".join(action_items[:2]) if action_items else "reduce spending"
                    
                    category_references[category_name] = (
                        f"Reducing {category_name} spending by ${potential_savings:.2f}/month "
                        f"({action_text}) could increase your monthly investment capacity."
                    )
        
        # If no recommendations, identify high-spending categories
        if not category_references and spending_analysis.stats.category_totals:
            # Sort categories by spending amount
            sorted_categories = sorted(
                spending_analysis.stats.category_totals.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            # Reference top 3 spending categories (excluding income)
            for category, amount in sorted_categories[:3]:
                if category != TransactionCategory.INCOME and amount > 0:
                    category_name = category.value if hasattr(category, 'value') else str(category)
                    category_references[category_name] = (
                        f"{category_name} is one of your largest expense categories at ${amount:.2f}/month. "
                        f"Reducing this by 10-20% could significantly increase investment capacity."
                    )
        
        return category_references
    
    def communicate_via_a2a(
        self, 
        investment_report: InvestmentReport,
        a2a_handler=None
    ) -> bool:
        """
        Communicate investment recommendations to other agents via A2A protocol.
        
        Sends investment recommendations through the A2A protocol for holistic
        financial planning coordination with other agents.
        
        Args:
            investment_report: Complete investment report to communicate
            a2a_handler: A2A protocol handler (required for communication)
            
        Returns:
            True if communication successful, False otherwise
        """
        if a2a_handler is None:
            self.logger.warning("A2A handler not provided, cannot communicate recommendations")
            return False
        
        try:
            # Import A2A protocol handler if needed
            from src.utils.a2a_protocol import A2AProtocolHandler
            
            # Prepare payload with key investment data
            payload_data = {
                'savings_capacity': investment_report.savings_capacity.dict(),
                'portfolio_allocation': investment_report.portfolio_allocation.dict(),
                'investment_suggestions': [s.dict() for s in investment_report.investment_suggestions],
                'action_plan': investment_report.action_plan.dict(),
                'generated_at': investment_report.generated_at.isoformat()
            }
            
            # Create a simple payload model for A2A communication
            from pydantic import BaseModel
            
            class InvestmentRecommendationPayload(BaseModel):
                savings_capacity: dict
                portfolio_allocation: dict
                investment_suggestions: list
                action_plan: dict
                generated_at: str
            
            payload = InvestmentRecommendationPayload(**payload_data)
            
            # Send message via A2A protocol
            success = a2a_handler.send_message(
                from_agent="InvestmentAdvisor",
                to_agent="BudgetAdvisor",
                payload=payload
            )
            
            if success:
                self.logger.info("Successfully communicated investment recommendations via A2A protocol")
            else:
                self.logger.warning("Failed to communicate investment recommendations via A2A protocol")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error communicating via A2A protocol: {str(e)}")
            return False
    
    def advise(
        self, 
        profile: InvestmentProfile, 
        income: float,
        existing_portfolio: Optional[ExistingPortfolio] = None,
        a2a_handler=None
    ) -> InvestmentReport:
        """
        Main orchestration method for generating investment recommendations.
        
        Orchestrates all components and invokes callbacks at key lifecycle points:
        - Agent start
        - Market data retrieval
        - Recommendation generation
        - Agent completion (or error)
        
        Implements comprehensive error handling at each stage with graceful degradation.
        Integrates with shared state and A2A protocol for holistic financial planning.
        
        Args:
            profile: User investment profile
            income: Monthly income
            existing_portfolio: Optional existing portfolio data
            a2a_handler: Optional A2A protocol handler for agent communication
            
        Returns:
            Complete InvestmentReport
            
        Raises:
            Exception: If critical errors prevent report generation
        """
        import time
        from datetime import datetime
        
        start_time = time.time()
        agent_name = "InvestmentAdvisorAgent"
        completed_sections = []
        
        # Invoke on_agent_start callback
        if self.callback_monitor:
            inputs = {
                'risk_tolerance': profile.risk_tolerance.value,
                'investment_horizon_years': profile.investment_horizon_years,
                'monthly_income': income,
                'investment_goals': [goal.value for goal in profile.investment_goals],
                'has_existing_portfolio': existing_portfolio is not None
            }
            self.callback_monitor.on_agent_start(agent_name, inputs)
        
        self.logger.info(f"Starting Investment Advisor Agent for {profile.risk_tolerance.value} profile")
        
        try:
            # ===== STAGE 1: Retrieve spending analysis and calculate savings capacity =====
            self.logger.info("Stage 1: Retrieving spending analysis and calculating savings capacity")
            try:
                spending_analysis = self.retrieve_spending_analysis()
                
                # Adjust for anomalies if spending analysis is available
                if spending_analysis and spending_analysis.anomalies:
                    self.logger.info(f"Found {len(spending_analysis.anomalies)} spending anomalies, adjusting calculations")
                
                savings_capacity = self.calculate_savings_capacity(
                    spending_analysis,
                    income,
                    profile.current_emergency_fund
                )
                
                # Adjust for anomalies
                if spending_analysis:
                    savings_capacity = self.adjust_for_anomalies(savings_capacity, spending_analysis)
                
                # Incorporate budget savings if available
                savings_capacity = self.incorporate_budget_savings(savings_capacity)
                
                completed_sections.append("savings_capacity")
                self.logger.info(f"Savings capacity calculated: ${savings_capacity.investable_amount:.2f}/month investable")
                
            except Exception as e:
                self.logger.error(f"Error calculating savings capacity: {str(e)}")
                # Don't invoke callback here - let the outer exception handler do it
                raise  # Critical error - cannot proceed without savings capacity
            
            # ===== STAGE 2: Generate portfolio allocation =====
            self.logger.info("Stage 2: Generating portfolio allocation")
            try:
                allocation = self.generate_portfolio_allocation(
                    profile,
                    savings_capacity,
                    existing_portfolio
                )
                completed_sections.append("portfolio_allocation")
                self.logger.info(f"Portfolio allocation generated with {len(allocation.allocations)} asset classes")
                
            except Exception as e:
                self.logger.error(f"Error generating portfolio allocation: {str(e)}")
                # Don't invoke callback here - let the outer exception handler do it
                raise  # Critical error - cannot proceed without allocation
            
            # ===== STAGE 3: Retrieve market data =====
            self.logger.info("Stage 3: Retrieving market data")
            market_data = []
            try:
                asset_classes = list(allocation.allocations.keys())
                market_data = self.get_market_data(asset_classes)
                completed_sections.append("market_data")
                self.logger.info(f"Market data retrieved for {len(market_data)} asset classes")
                
            except Exception as e:
                self.logger.warning(f"Error retrieving market data: {str(e)}, proceeding with historical averages")
                # Non-critical error - continue with empty market data (no callback needed for warnings)
                market_data = []
            
            # ===== STAGE 4: Generate investment suggestions =====
            self.logger.info("Stage 4: Generating investment suggestions")
            try:
                suggestions, tax_rec = self.generate_investment_suggestions(allocation, profile)
                completed_sections.append("suggestions")
                self.logger.info(f"Generated {len(suggestions)} investment suggestions")
                
                # Invoke on_recommendation_generation callback
                if self.callback_monitor:
                    allocations_dict = {
                        asset.value: pct 
                        for asset, pct in allocation.allocations.items()
                    }
                    self.callback_monitor.on_recommendation_generation(
                        agent_name=agent_name,
                        risk_profile=profile.risk_tolerance.value,
                        allocations=allocations_dict,
                        suggestions_count=len(suggestions)
                    )
                
            except Exception as e:
                self.logger.error(f"Error generating investment suggestions: {str(e)}")
                # Don't invoke callback here - let the outer exception handler do it
                raise  # Critical error - cannot proceed without suggestions
            
            # ===== STAGE 5: Calculate return projections =====
            self.logger.info("Stage 5: Calculating return projections")
            try:
                projections = self.projection_calculator.project_portfolio_return(
                    allocation,
                    profile.investment_horizon_years,
                    savings_capacity.investable_amount
                )
                completed_sections.append("projections")
                self.logger.info(f"Return projections calculated for {profile.investment_horizon_years} years")
                
            except Exception as e:
                self.logger.warning(f"Error calculating projections: {str(e)}, using simplified projections")
                # Non-critical error - use simplified projections (no callback needed for warnings)
                projections = ReturnProjections(
                    investment_horizon_years=profile.investment_horizon_years,
                    conservative_scenario={year: savings_capacity.investable_amount * (1.05 ** year) for year in range(1, profile.investment_horizon_years + 1)},
                    expected_scenario={year: savings_capacity.investable_amount * (1.08 ** year) for year in range(1, profile.investment_horizon_years + 1)},
                    optimistic_scenario={year: savings_capacity.investable_amount * (1.12 ** year) for year in range(1, profile.investment_horizon_years + 1)},
                    assumptions=["Simplified projections due to calculation error"],
                    disclaimer="Past performance does not guarantee future results. These are simplified projections."
                )
            
            # ===== STAGE 6: Assess portfolio risk =====
            self.logger.info("Stage 6: Assessing portfolio risk")
            try:
                # Calculate expected return from projections
                expected_return = 8.0  # Default
                if projections and projections.expected_scenario:
                    # Calculate annualized return from first year projection
                    first_year_value = projections.expected_scenario.get(1, savings_capacity.investable_amount * 1.08)
                    expected_return = ((first_year_value / savings_capacity.investable_amount) - 1.0) * 100.0
                
                risk_assessment = self.assess_portfolio_risk(
                    allocation,
                    expected_return,
                    profile.investment_horizon_years
                )
                completed_sections.append("risk_assessment")
                self.logger.info(f"Risk assessment completed: {risk_assessment.risk_level} risk level")
                
            except Exception as e:
                self.logger.warning(f"Error assessing risk: {str(e)}, using simplified risk assessment")
                # Non-critical error - use simplified risk assessment (no callback needed for warnings)
                risk_assessment = RiskAssessment(
                    portfolio_volatility=10.0,
                    sharpe_ratio=1.0,
                    risk_level="Medium",
                    horizon_risk_warning=None if profile.investment_horizon_years >= 3 else "Short investment horizon increases volatility risk",
                    correlation_adjusted_risk=10.0
                )
            
            # ===== STAGE 7: Create action plan =====
            self.logger.info("Stage 7: Creating action plan")
            try:
                action_plan = self.create_action_plan(
                    suggestions,
                    savings_capacity,
                    profile.investment_horizon_years
                )
                completed_sections.append("action_plan")
                self.logger.info(f"Action plan created with {len(action_plan.steps)} steps")
                
            except Exception as e:
                self.logger.error(f"Error creating action plan: {str(e)}")
                # Don't invoke callback here - let the outer exception handler do it
                raise  # Critical error - action plan is essential
            
            # ===== STAGE 8: Generate educational content =====
            self.logger.info("Stage 8: Generating educational content")
            try:
                educational_content_raw = self.educational_content_generator.generate_comprehensive_education(
                    profile,
                    allocation
                )
                
                # Convert educational content to Dict[str, str] format expected by InvestmentReport
                educational_content = {}
                if 'risk_profile' in educational_content_raw:
                    educational_content['risk_profile'] = str(educational_content_raw['risk_profile'])
                if 'diversification' in educational_content_raw:
                    educational_content['diversification'] = str(educational_content_raw['diversification'])
                if 'asset_classes' in educational_content_raw:
                    for asset, content in educational_content_raw['asset_classes'].items():
                        educational_content[f'asset_class_{asset}'] = str(content)
                
                completed_sections.append("educational_content")
                self.logger.info("Educational content generated")
                
            except Exception as e:
                self.logger.warning(f"Error generating educational content: {str(e)}, using minimal content")
                # Non-critical error - use minimal educational content (no callback needed for warnings)
                educational_content = {
                    "note": "Educational content generation encountered an error. Please consult with a financial advisor for detailed explanations."
                }
            
            # ===== STAGE 9: Generate glossary =====
            self.logger.info("Stage 9: Generating glossary")
            try:
                glossary_raw = self.educational_content_generator.generate_glossary()
                glossary = glossary_raw if isinstance(glossary_raw, dict) else {}
                completed_sections.append("glossary")
                self.logger.info(f"Glossary generated with {len(glossary)} terms")
                
            except Exception as e:
                self.logger.warning(f"Error generating glossary: {str(e)}, using minimal glossary")
                # Non-critical error - use minimal glossary (no callback needed for warnings)
                glossary = {
                    "Asset Class": "A category of investments with similar characteristics",
                    "Portfolio": "A collection of investments held by an individual or institution"
                }
            
            # ===== STAGE 10: Create final report =====
            self.logger.info("Stage 10: Creating final investment report")
            try:
                report = InvestmentReport(
                    generated_at=datetime.now(),
                    user_profile=profile,
                    savings_capacity=savings_capacity,
                    portfolio_allocation=allocation,
                    investment_suggestions=suggestions,
                    market_data=market_data,
                    return_projections=projections,
                    risk_assessment=risk_assessment,
                    action_plan=action_plan,
                    educational_content=educational_content,
                    glossary=glossary
                )
                
                self.logger.info("Investment report created successfully")
                
                # Store report in shared state
                if self.state_manager:
                    try:
                        self.state_manager.set('investment_report', report.dict())
                        self.logger.info("Investment report stored in shared state")
                    except Exception as e:
                        self.logger.warning(f"Failed to store report in shared state: {str(e)}")
                
                # Communicate via A2A protocol if handler provided
                if a2a_handler:
                    try:
                        self.communicate_via_a2a(report, a2a_handler)
                        self.logger.info("Investment recommendations communicated via A2A protocol")
                    except Exception as e:
                        self.logger.warning(f"Failed to communicate via A2A protocol: {str(e)}")
                
                # Invoke on_agent_complete callback
                if self.callback_monitor:
                    duration = time.time() - start_time
                    self.callback_monitor.on_agent_complete(agent_name, duration)
                
                self.logger.info(f"Investment Advisor Agent completed successfully in {time.time() - start_time:.2f} seconds")
                
                return report
                
            except Exception as e:
                self.logger.error(f"Error creating final report: {str(e)}")
                # Don't invoke callback here - let the outer exception handler do it
                raise  # Critical error - cannot return without report
            
        except Exception as e:
            # Critical error occurred - log and re-raise
            self.logger.error(f"Critical error in Investment Advisor Agent: {str(e)}")
            
            # Invoke on_agent_error callback
            if self.callback_monitor:
                self.callback_monitor.on_agent_error(agent_name, e)
            
            # Attempt to generate partial report if possible
            try:
                self.logger.info("Attempting to generate partial report")
                partial_report = self.error_handler.generate_partial_report(
                    completed_sections,
                    profile,
                    e
                )
                self.logger.info("Partial report generated")
                # Note: This returns a PartialInvestmentReport, not InvestmentReport
                # The caller should handle this appropriately
                raise  # Still raise the exception, but partial report is logged
            except Exception as partial_error:
                self.logger.error(f"Failed to generate partial report: {str(partial_error)}")
            
            # Re-raise the original exception
            raise


class ReportFormatter:
    """
    Formatter for generating structured Markdown investment reports.
    
    Creates comprehensive, well-formatted investment reports with sections,
    tables, bullet points, and metadata. Saves reports to files and returns
    file paths.
    """
    
    def __init__(self, output_dir: str = "output"):
        """
        Initialize the Report Formatter.
        
        Args:
            output_dir: Directory where reports will be saved
        """
        self.output_dir = output_dir
        self.logger = logging.getLogger(__name__)
        
        # Ensure output directory exists
        import os
        os.makedirs(output_dir, exist_ok=True)
    
    def format_as_markdown(self, report: InvestmentReport) -> str:
        """
        Format complete investment report as Markdown.
        
        Creates a comprehensive Markdown document with all report sections:
        - Header with metadata
        - Executive Summary
        - Investment Profile
        - Savings Capacity Analysis
        - Portfolio Allocation
        - Investment Suggestions (by asset class)
        - Market Data
        - Return Projections
        - Risk Assessment
        - Action Plan
        - Educational Content
        - Glossary
        
        Args:
            report: Complete InvestmentReport object
            
        Returns:
            Formatted Markdown string
        """
        sections = []
        
        # Header with metadata
        sections.append(self._format_header(report))
        
        # Executive Summary
        sections.append(self._format_executive_summary(report))
        
        # Investment Profile
        sections.append(self._format_investment_profile(report.user_profile))
        
        # Savings Capacity Analysis
        sections.append(self._format_savings_capacity(report.savings_capacity))
        
        # Portfolio Allocation
        sections.append(self._format_portfolio_allocation_section(report.portfolio_allocation))
        
        # Investment Suggestions
        sections.append(self._format_investment_suggestions_section(report.investment_suggestions))
        
        # Market Data
        if report.market_data:
            sections.append(self._format_market_data(report.market_data))
        
        # Return Projections
        sections.append(self._format_projections_section(report.return_projections))
        
        # Risk Assessment
        sections.append(self._format_risk_assessment(report.risk_assessment))
        
        # Action Plan
        sections.append(self._format_action_plan(report.action_plan))
        
        # Educational Content
        if report.educational_content:
            sections.append(self._format_educational_content(report.educational_content))
        
        # Glossary
        if report.glossary:
            sections.append(self._format_glossary(report.glossary))
        
        # Footer
        sections.append(self._format_footer())
        
        # Join all sections with double newlines
        return "\n\n".join(sections)
    
    def _format_header(self, report: InvestmentReport) -> str:
        """Format report header with metadata."""
        timestamp = report.generated_at.strftime("%B %d, %Y at %I:%M %p")
        
        return f"""# Personalized Investment Recommendation Report

**Generated:** {timestamp}
**Investment Horizon:** {report.user_profile.investment_horizon_years} years
**Risk Profile:** {report.user_profile.risk_tolerance.value}"""
    
    def _format_executive_summary(self, report: InvestmentReport) -> str:
        """Format executive summary section."""
        summary = ["## Executive Summary", ""]
        
        # Key metrics
        summary.append(f"- **Monthly Investment Capacity:** ${report.savings_capacity.investable_amount:,.2f}")
        summary.append(f"- **Recommended Portfolio Allocation:** {len(report.portfolio_allocation.allocations)} asset classes")
        summary.append(f"- **Diversification Score:** {report.portfolio_allocation.diversification_score:.2f}")
        summary.append(f"- **Total Investment Amount:** ${report.portfolio_allocation.total_investment:,.2f}")
        
        # Emergency fund status
        if report.savings_capacity.current_emergency_fund < report.savings_capacity.emergency_fund_target:
            shortage = report.savings_capacity.emergency_fund_target - report.savings_capacity.current_emergency_fund
            summary.append(f"- **Emergency Fund Status:** ${report.savings_capacity.current_emergency_fund:,.2f} of ${report.savings_capacity.emergency_fund_target:,.2f} target (${shortage:,.2f} short)")
        else:
            summary.append(f"- **Emergency Fund Status:** ✓ Target met (${report.savings_capacity.current_emergency_fund:,.2f})")
        
        return "\n".join(summary)
    
    def _format_investment_profile(self, profile: InvestmentProfile) -> str:
        """Format investment profile section."""
        lines = ["## Your Investment Profile", ""]
        
        lines.append(f"- **Risk Tolerance:** {profile.risk_tolerance.value}")
        lines.append(f"- **Investment Horizon:** {profile.investment_horizon_years} years")
        lines.append(f"- **Monthly Income:** ${profile.monthly_income:,.2f}")
        
        # Investment goals
        goals = ", ".join([goal.value for goal in profile.investment_goals])
        lines.append(f"- **Investment Goals:** {goals}")
        
        if profile.tax_bracket:
            lines.append(f"- **Tax Bracket:** {profile.tax_bracket.capitalize()}")
        
        return "\n".join(lines)
    
    def _format_savings_capacity(self, capacity: SavingsCapacity) -> str:
        """Format savings capacity analysis section."""
        lines = ["## Savings Capacity Analysis", ""]
        
        lines.append("| Metric | Amount |")
        lines.append("|--------|--------|")
        lines.append(f"| Monthly Income | ${capacity.monthly_income:,.2f} |")
        lines.append(f"| Monthly Expenses | ${capacity.monthly_expenses:,.2f} |")
        lines.append(f"| Disposable Income | ${capacity.disposable_income:,.2f} |")
        lines.append(f"| Emergency Fund Target | ${capacity.emergency_fund_target:,.2f} |")
        lines.append(f"| Current Emergency Fund | ${capacity.current_emergency_fund:,.2f} |")
        lines.append(f"| Emergency Fund Allocation | ${capacity.emergency_fund_allocation:,.2f} |")
        lines.append(f"| **Available for Investment** | **${capacity.investable_amount:,.2f}** |")
        
        return "\n".join(lines)
    
    def _format_portfolio_allocation_section(self, allocation: PortfolioAllocation) -> str:
        """Format portfolio allocation section with table."""
        lines = ["## Recommended Portfolio Allocation", ""]
        
        lines.append(self.format_portfolio_allocation_table(allocation))
        
        lines.append("")
        lines.append(f"**Diversification Score:** {allocation.diversification_score:.2f} (0 = concentrated, 1 = highly diversified)")
        
        return "\n".join(lines)
    
    def format_portfolio_allocation_table(self, allocation: PortfolioAllocation) -> str:
        """
        Format portfolio allocation as a table.
        
        Creates a formatted table showing asset class, percentage allocation,
        and dollar amount for each asset in the portfolio.
        
        Args:
            allocation: PortfolioAllocation object
            
        Returns:
            Markdown table string with asset class, %, and $ columns
        """
        lines = []
        
        lines.append("| Asset Class | Allocation % | Dollar Amount |")
        lines.append("|-------------|--------------|---------------|")
        
        # Sort by allocation percentage (descending)
        sorted_allocations = sorted(
            allocation.allocations.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        for asset_class, percentage in sorted_allocations:
            dollar_amount = allocation.dollar_amounts[asset_class]
            lines.append(f"| {asset_class.value} | {percentage:.1f}% | ${dollar_amount:,.2f} |")
        
        # Total row
        lines.append(f"| **Total** | **100.0%** | **${allocation.total_investment:,.2f}** |")
        
        return "\n".join(lines)
    
    def _format_investment_suggestions_section(self, suggestions: List[InvestmentSuggestion]) -> str:
        """Format investment suggestions section organized by asset class."""
        lines = ["## Specific Investment Suggestions", ""]
        
        lines.append(self.format_investment_suggestions(suggestions))
        
        return "\n".join(lines)
    
    def format_investment_suggestions(self, suggestions: List[InvestmentSuggestion]) -> str:
        """
        Format investment suggestions organized by asset class.
        
        Groups suggestions by asset class and formats each with clear headings,
        including vehicle name, allocation, rationale, platforms, and tax considerations.
        
        Args:
            suggestions: List of InvestmentSuggestion objects
            
        Returns:
            Formatted Markdown string with suggestions organized by asset class
        """
        lines = []
        
        # Group suggestions by asset class
        by_asset_class: Dict[AssetClass, List[InvestmentSuggestion]] = {}
        for suggestion in suggestions:
            if suggestion.asset_class not in by_asset_class:
                by_asset_class[suggestion.asset_class] = []
            by_asset_class[suggestion.asset_class].append(suggestion)
        
        # Format each asset class group
        for asset_class in sorted(by_asset_class.keys(), key=lambda x: x.value):
            lines.append(f"### {asset_class.value}")
            lines.append("")
            
            for suggestion in by_asset_class[asset_class]:
                lines.append(f"**{suggestion.specific_vehicle}**")
                lines.append("")
                lines.append(f"- **Allocation:** {suggestion.allocation_percentage:.1f}% (${suggestion.dollar_amount:,.2f})")
                lines.append(f"- **Rationale:** {suggestion.rationale}")
                
                # Platform recommendations
                platforms = ", ".join(suggestion.platform_recommendations)
                lines.append(f"- **Recommended Platforms:** {platforms}")
                
                # Tax considerations
                if suggestion.tax_considerations:
                    lines.append(f"- **Tax Considerations:** {suggestion.tax_considerations}")
                
                # Educational content
                if suggestion.educational_content:
                    lines.append(f"- **Learn More:** {suggestion.educational_content}")
                
                lines.append("")
        
        return "\n".join(lines)
    
    def _format_market_data(self, market_data_list: List[MarketData]) -> str:
        """Format market data section."""
        lines = ["## Current Market Conditions", ""]
        
        for market_data in market_data_list:
            lines.append(f"### {market_data.asset_class.value}")
            lines.append("")
            
            if market_data.current_price:
                lines.append(f"- **Current Price:** ${market_data.current_price:,.2f}")
            
            if market_data.week_52_low and market_data.week_52_high:
                lines.append(f"- **52-Week Range:** ${market_data.week_52_low:,.2f} - ${market_data.week_52_high:,.2f}")
            
            if market_data.ytd_performance is not None:
                lines.append(f"- **YTD Performance:** {market_data.ytd_performance:+.2f}%")
            
            lines.append(f"- **Trend:** {market_data.trend.capitalize()}")
            
            if market_data.volatility:
                lines.append(f"- **Volatility:** {market_data.volatility:.2f}%")
            
            lines.append(f"- **Last Updated:** {market_data.last_updated.strftime('%B %d, %Y at %I:%M %p')}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _format_projections_section(self, projections: ReturnProjections) -> str:
        """Format return projections section with table."""
        lines = ["## Return Projections", ""]
        
        lines.append(self.format_projections_table(projections))
        
        lines.append("")
        lines.append("### Assumptions")
        lines.append("")
        for assumption in projections.assumptions:
            lines.append(f"- {assumption}")
        
        lines.append("")
        lines.append(f"**Disclaimer:** {projections.disclaimer}")
        
        return "\n".join(lines)
    
    def format_projections_table(self, projections: ReturnProjections) -> str:
        """
        Format return projections as a table.
        
        Creates a formatted table showing projected portfolio values over time
        for conservative, expected, and optimistic scenarios.
        
        Args:
            projections: ReturnProjections object
            
        Returns:
            Markdown table string with timeframe and scenario columns
        """
        lines = []
        
        lines.append("| Timeframe | Conservative | Expected | Optimistic |")
        lines.append("|-----------|--------------|----------|------------|")
        
        # Get all years from scenarios (they should all have the same years)
        years = sorted(projections.conservative_scenario.keys())
        
        for year in years:
            conservative = projections.conservative_scenario.get(year, 0)
            expected = projections.expected_scenario.get(year, 0)
            optimistic = projections.optimistic_scenario.get(year, 0)
            
            timeframe = f"Year {year}" if year > 0 else "Initial"
            lines.append(f"| {timeframe} | ${conservative:,.2f} | ${expected:,.2f} | ${optimistic:,.2f} |")
        
        return "\n".join(lines)
    
    def _format_risk_assessment(self, risk: RiskAssessment) -> str:
        """Format risk assessment section."""
        lines = ["## Risk Assessment", ""]
        
        lines.append(f"- **Portfolio Volatility:** {risk.portfolio_volatility:.2f}%")
        lines.append(f"- **Risk Level:** {risk.risk_level}")
        lines.append(f"- **Correlation-Adjusted Risk:** {risk.correlation_adjusted_risk:.2f}%")
        
        if risk.sharpe_ratio is not None:
            lines.append(f"- **Sharpe Ratio:** {risk.sharpe_ratio:.2f} (risk-adjusted return metric)")
        
        if risk.horizon_risk_warning:
            lines.append("")
            lines.append(f"⚠️ **Warning:** {risk.horizon_risk_warning}")
        
        return "\n".join(lines)
    
    def _format_action_plan(self, plan: ActionPlan) -> str:
        """Format action plan section."""
        lines = ["## Implementation Action Plan", ""]
        
        lines.append(f"**Total Timeline:** {plan.total_timeline}")
        lines.append(f"**Rebalancing Frequency:** {plan.rebalancing_frequency}")
        lines.append("")
        
        lines.append("### Steps to Implement Your Investment Strategy")
        lines.append("")
        
        for step in plan.steps:
            lines.append(f"#### Step {step.step_number}: {step.description}")
            lines.append("")
            lines.append(f"- **Priority:** {step.priority}")
            lines.append(f"- **Timeline:** {step.timeline}")
            lines.append(f"- **Estimated Time:** {step.estimated_time}")
            
            if step.resources_needed:
                resources = ", ".join(step.resources_needed)
                lines.append(f"- **Resources Needed:** {resources}")
            
            lines.append("")
        
        if plan.review_reminders:
            lines.append("### Review Reminders")
            lines.append("")
            for reminder in plan.review_reminders:
                lines.append(f"- {reminder}")
        
        return "\n".join(lines)
    
    def _format_educational_content(self, content: Dict[str, str]) -> str:
        """Format educational content section."""
        lines = ["## Educational Content", ""]
        
        for topic, explanation in content.items():
            lines.append(f"### {topic}")
            lines.append("")
            lines.append(explanation)
            lines.append("")
        
        return "\n".join(lines)
    
    def _format_glossary(self, glossary: Dict[str, str]) -> str:
        """Format glossary section."""
        lines = ["## Glossary", ""]
        
        # Sort glossary terms alphabetically
        sorted_terms = sorted(glossary.items())
        
        for term, definition in sorted_terms:
            lines.append(f"**{term}:** {definition}")
            lines.append("")
        
        return "\n".join(lines)
    
    def _format_footer(self) -> str:
        """Format report footer."""
        return """---

*This report is generated automatically based on your financial profile and current market conditions.*
*Please review recommendations carefully and consult with a qualified financial advisor before making investment decisions.*
*Consider your personal circumstances, risk tolerance, and financial goals when implementing these recommendations.*"""
    
    def save_report_to_file(self, report: InvestmentReport, filename: Optional[str] = None) -> str:
        """
        Save investment report to a file.
        
        Formats the report as Markdown and saves it to the output directory
        with a timestamped filename.
        
        Args:
            report: Complete InvestmentReport object
            filename: Optional custom filename (without extension)
            
        Returns:
            Full file path where report was saved
        """
        import os
        
        # Generate filename if not provided
        if filename is None:
            timestamp = report.generated_at.strftime("%Y%m%d_%H%M%S")
            filename = f"investment_report_{timestamp}"
        
        # Ensure .md extension
        if not filename.endswith('.md'):
            filename += '.md'
        
        # Full file path
        filepath = os.path.join(self.output_dir, filename)
        
        # Format report as Markdown
        markdown_content = self.format_as_markdown(report)
        
        # Write to file
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            self.logger.info(f"Investment report saved to: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"Error saving report to file: {str(e)}")
            raise



class ErrorHandler:
    """
    Handler for error management and graceful degradation.
    
    Provides methods for handling various error scenarios including:
    - Market data retrieval failures with fallback to historical averages
    - Manual input prompts when spending data unavailable
    - Validation error formatting with specific field details
    - MCP tool retry logic with exactly one retry
    - Partial report generation for critical errors
    """
    
    def __init__(self):
        """Initialize the Error Handler."""
        self.logger = logging.getLogger(__name__)
        self.retry_count = {}  # Track retry attempts per tool
    
    def handle_market_data_failure(
        self, 
        asset_class: str, 
        error: Exception
    ) -> Dict[str, Any]:
        """
        Handle market data retrieval failure with historical average fallback.
        
        When market data cannot be retrieved, falls back to historical average
        returns and logs the limitation.
        
        Args:
            asset_class: Asset class for which data retrieval failed
            error: The exception that occurred
            
        Returns:
            Dictionary with historical average data
        """
        self.logger.warning(
            f"Market data retrieval failed for {asset_class}: {str(error)}. "
            f"Falling back to historical averages."
        )
        
        # Historical average returns (annualized)
        historical_averages = {
            "stocks": {
                "average_return": 10.0,
                "volatility": 15.0,
                "trend": "sideways",
                "data_source": "historical_average"
            },
            "bonds": {
                "average_return": 5.0,
                "volatility": 5.0,
                "trend": "sideways",
                "data_source": "historical_average"
            },
            "gold": {
                "average_return": 7.0,
                "volatility": 12.0,
                "trend": "sideways",
                "data_source": "historical_average"
            },
            "real_estate": {
                "average_return": 8.0,
                "volatility": 10.0,
                "trend": "sideways",
                "data_source": "historical_average"
            },
            "cash": {
                "average_return": 2.0,
                "volatility": 1.0,
                "trend": "sideways",
                "data_source": "historical_average"
            }
        }
        
        return historical_averages.get(
            asset_class.lower(),
            {
                "average_return": 6.0,
                "volatility": 10.0,
                "trend": "sideways",
                "data_source": "historical_average"
            }
        )
    
    def prompt_manual_input(self, missing_data_type: str) -> Dict[str, Any]:
        """
        Prompt user for manual input when spending data unavailable.
        
        When spending analysis data is not available in shared state,
        prompts the user to manually provide income and expense information.
        
        Args:
            missing_data_type: Type of data that is missing (e.g., "spending_analysis")
            
        Returns:
            Dictionary with instructions for manual input
        """
        self.logger.info(
            f"Spending data unavailable. Prompting user for manual input."
        )
        
        prompt_message = {
            "status": "manual_input_required",
            "missing_data": missing_data_type,
            "instructions": (
                "Spending analysis data is not available. "
                "Please provide the following information manually:\n"
                "1. Monthly income (after taxes)\n"
                "2. Monthly expenses (total across all categories)\n"
                "3. Current emergency fund balance\n\n"
                "This information will be used to calculate your savings capacity "
                "and investment recommendations."
            ),
            "required_fields": [
                "monthly_income",
                "monthly_expenses",
                "current_emergency_fund"
            ]
        }
        
        return prompt_message
    
    def format_validation_errors(self, validation_error: Exception) -> Dict[str, Any]:
        """
        Format validation errors with specific field details.
        
        Parses Pydantic validation errors and formats them with clear
        information about which fields failed and why.
        
        Args:
            validation_error: Pydantic ValidationError exception
            
        Returns:
            Dictionary with formatted error details
        """
        from pydantic import ValidationError
        
        if not isinstance(validation_error, ValidationError):
            # Generic error formatting
            return {
                "error_type": "validation_error",
                "message": str(validation_error),
                "fields": []
            }
        
        # Parse Pydantic validation errors
        formatted_errors = []
        
        for error in validation_error.errors():
            field_path = " -> ".join(str(loc) for loc in error['loc'])
            
            formatted_errors.append({
                "field": field_path,
                "error_type": error['type'],
                "message": error['msg'],
                "input_value": error.get('input', 'N/A')
            })
        
        self.logger.error(
            f"Validation failed for {len(formatted_errors)} field(s): "
            f"{', '.join(e['field'] for e in formatted_errors)}"
        )
        
        return {
            "error_type": "validation_error",
            "total_errors": len(formatted_errors),
            "message": "Input validation failed. Please correct the following fields:",
            "fields": formatted_errors
        }
    
    def retry_mcp_tool(
        self,
        tool_func: callable,
        tool_name: str,
        fallback_value: Any,
        *args,
        **kwargs
    ) -> Any:
        """
        Retry MCP tool with exactly one retry before fallback.
        
        Attempts to call the MCP tool. If it fails, retries exactly once.
        If both attempts fail, returns the fallback value.
        
        Args:
            tool_func: The MCP tool function to call
            tool_name: Name of the tool (for logging)
            fallback_value: Value to return if all attempts fail
            *args: Positional arguments for tool_func
            **kwargs: Keyword arguments for tool_func
            
        Returns:
            Result from tool_func or fallback_value
        """
        max_attempts = 2  # Initial attempt + 1 retry
        
        for attempt in range(1, max_attempts + 1):
            try:
                self.logger.debug(
                    f"Calling MCP tool '{tool_name}' (attempt {attempt}/{max_attempts})"
                )
                
                result = tool_func(*args, **kwargs)
                
                if attempt > 1:
                    self.logger.info(
                        f"MCP tool '{tool_name}' succeeded on retry (attempt {attempt})"
                    )
                
                return result
                
            except Exception as e:
                self.logger.warning(
                    f"MCP tool '{tool_name}' failed on attempt {attempt}/{max_attempts}: {str(e)}"
                )
                
                # If this was the last attempt, fall back
                if attempt == max_attempts:
                    self.logger.error(
                        f"MCP tool '{tool_name}' failed after {max_attempts} attempts. "
                        f"Using fallback value."
                    )
                    return fallback_value
                
                # Otherwise, continue to retry
                continue
    
    def generate_partial_report(
        self,
        error: Exception,
        profile: InvestmentProfile,
        completed_sections: List[str],
        partial_data: Optional[Dict[str, Any]] = None
    ) -> 'PartialInvestmentReport':
        """
        Generate partial report for critical errors.
        
        When a critical error prevents full recommendation generation,
        creates a partial report with available analysis and error details.
        
        Args:
            error: The critical error that occurred
            profile: User's investment profile
            completed_sections: List of sections that were successfully completed
            partial_data: Optional dictionary with any partial data available
            
        Returns:
            PartialInvestmentReport with available information
        """
        from src.models.investment_models import PartialInvestmentReport
        
        self.logger.error(
            f"Critical error occurred: {str(error)}. Generating partial report."
        )
        
        # All possible sections
        all_sections = [
            "savings_capacity",
            "profile_validation",
            "portfolio_allocation",
            "market_data",
            "suggestions",
            "projections",
            "risk_assessment",
            "action_plan"
        ]
        
        # Determine missing sections
        missing_sections = [s for s in all_sections if s not in completed_sections]
        
        # Generate recommendations text based on what was completed
        recommendations = self._generate_partial_recommendations(
            completed_sections,
            profile,
            error
        )
        
        # Create partial report
        partial_report = PartialInvestmentReport(
            status="partial",
            errors=[
                f"Critical error: {str(error)}",
                f"Error type: {type(error).__name__}"
            ],
            available_sections=completed_sections,
            missing_sections=missing_sections,
            partial_data=None,  # Could be populated if we have partial InvestmentReport
            recommendations=recommendations
        )
        
        return partial_report
    
    def _generate_partial_recommendations(
        self,
        completed_sections: List[str],
        profile: InvestmentProfile,
        error: Exception
    ) -> str:
        """
        Generate textual recommendations based on completed sections.
        
        Args:
            completed_sections: Sections that were successfully completed
            profile: User's investment profile
            error: The error that occurred
            
        Returns:
            Textual recommendations string
        """
        lines = [
            "# Partial Investment Analysis",
            "",
            "⚠️ **Note:** This is a partial report due to an error during analysis.",
            "",
            f"**Error:** {str(error)}",
            "",
            "## What We Were Able to Complete",
            ""
        ]
        
        if "savings_capacity" in completed_sections:
            lines.append("✓ Savings capacity calculation")
        
        if "profile_validation" in completed_sections:
            lines.append("✓ Investment profile validation")
        
        if "portfolio_allocation" in completed_sections:
            lines.append("✓ Portfolio allocation strategy")
        
        if "market_data" in completed_sections:
            lines.append("✓ Market data analysis")
        
        if "suggestions" in completed_sections:
            lines.append("✓ Investment suggestions")
        
        lines.extend([
            "",
            "## Recommendations",
            "",
            "Based on the analysis we were able to complete, here are some general recommendations:",
            ""
        ])
        
        # Provide basic recommendations based on risk profile
        if profile.risk_tolerance == RiskProfile.CONSERVATIVE:
            lines.extend([
                "- Focus on capital preservation with bonds and fixed income",
                "- Consider 60-70% allocation to bonds",
                "- Maintain adequate emergency fund before investing",
                "- Prioritize tax-advantaged accounts"
            ])
        elif profile.risk_tolerance == RiskProfile.MODERATE:
            lines.extend([
                "- Balance growth and stability with diversified portfolio",
                "- Consider 40-60% stocks and 40-60% bonds",
                "- Diversify across at least 4 asset classes",
                "- Review portfolio quarterly"
            ])
        else:  # AGGRESSIVE
            lines.extend([
                "- Focus on growth with equity-heavy portfolio",
                "- Consider 70%+ allocation to stocks and growth assets",
                "- Maintain long-term perspective (5+ years)",
                "- Dollar-cost average to manage volatility"
            ])
        
        lines.extend([
            "",
            "## Next Steps",
            "",
            "1. Review the error details above",
            "2. Retry the analysis or provide additional information if needed",
            "3. Consult with a financial advisor for personalized guidance",
            "4. Consider the general recommendations above as a starting point",
            "",
            "---",
            "*Please retry the analysis or contact support if this error persists.*"
        ])
        
        return "\n".join(lines)
    
    def add_data_unavailability_notice(
        self,
        report_sections: List[str],
        missing_data_type: str,
        fallback_strategy: str
    ) -> DataUnavailabilityNotice:
        """
        Create a data unavailability notice for reports.
        
        Generates a notice explaining what data was missing, how it impacts
        recommendations, and what fallback strategy was used.
        
        Args:
            report_sections: Sections affected by missing data
            missing_data_type: Type of data that was unavailable
            fallback_strategy: Strategy used to handle missing data
            
        Returns:
            DataUnavailabilityNotice object
        """
        # Determine impact based on missing data type
        impact_descriptions = {
            "market_data": (
                "Current market prices and trends are not available. "
                "Recommendations are based on historical averages and may not "
                "reflect current market conditions."
            ),
            "spending_analysis": (
                "Spending analysis data is not available. "
                "Savings capacity calculations are based on manually provided "
                "income and expense estimates."
            ),
            "existing_portfolio": (
                "Existing portfolio data is not available. "
                "Recommendations do not account for current holdings and may "
                "result in suboptimal diversification."
            )
        }
        
        impact = impact_descriptions.get(
            missing_data_type,
            f"Data for {missing_data_type} is not available. "
            f"Recommendations may be less accurate."
        )
        
        # Determine confidence level based on missing data
        confidence_levels = {
            "market_data": "Medium",
            "spending_analysis": "Medium",
            "existing_portfolio": "High"
        }
        
        confidence = confidence_levels.get(missing_data_type, "Low")
        
        notice = DataUnavailabilityNotice(
            missing_data_type=missing_data_type,
            impact_on_recommendations=impact,
            fallback_strategy_used=fallback_strategy,
            confidence_level=confidence
        )
        
        self.logger.info(
            f"Created data unavailability notice for {missing_data_type} "
            f"(confidence: {confidence})"
        )
        
        return notice
