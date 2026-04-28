"""MCP (Model Context Protocol) tool interfaces for external integrations.

This module provides abstract base class and concrete implementations for
MCP tools used by agents for categorization, visualization, and calculations.

Requirements: 2.2, 3.4, 5.4, 10.1, 10.2, 10.3, 10.4, 10.5, 13.3
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional, List
from pydantic import BaseModel, ValidationError, validator
import time
import logging
from datetime import datetime

from src.models.financial_models import TransactionCategory


logger = logging.getLogger(__name__)


class MCPToolError(Exception):
    """Base exception for MCP tool errors."""
    pass


class MCPToolValidationError(MCPToolError):
    """Raised when tool input/output validation fails."""
    pass


class MCPToolExecutionError(MCPToolError):
    """Raised when tool execution fails."""
    pass


class ToolInput(BaseModel):
    """Base class for tool input validation."""
    pass


class ToolOutput(BaseModel):
    """Base class for tool output validation."""
    pass


class MCPTool(ABC):
    """Abstract base class for MCP tools.
    
    Provides common functionality for error handling, retry logic,
    and input/output validation for all MCP tools.
    
    Attributes:
        name: Tool name for logging and identification
        max_retries: Maximum number of retry attempts on failure
        retry_delay: Delay in seconds between retry attempts
    """
    
    def __init__(self, name: str, max_retries: int = 1, retry_delay: float = 0.5):
        """Initialize the MCP tool.
        
        Args:
            name: Tool name
            max_retries: Maximum retry attempts (default: 1)
            retry_delay: Delay between retries in seconds (default: 0.5)
        """
        self.name = name
        self.max_retries = max_retries
        self.retry_delay = retry_delay
    
    @abstractmethod
    def _execute(self, **kwargs) -> Any:
        """Execute the tool's core functionality.
        
        This method must be implemented by subclasses.
        
        Args:
            **kwargs: Tool-specific input parameters
            
        Returns:
            Tool-specific output
            
        Raises:
            MCPToolExecutionError: If execution fails
        """
        pass
    
    @abstractmethod
    def _validate_input(self, **kwargs) -> None:
        """Validate tool input parameters.
        
        This method must be implemented by subclasses.
        
        Args:
            **kwargs: Input parameters to validate
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        pass

    
    @abstractmethod
    def _validate_output(self, output: Any) -> None:
        """Validate tool output.
        
        This method must be implemented by subclasses.
        
        Args:
            output: Output to validate
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        pass
    
    def execute(self, **kwargs) -> Any:
        """Execute the tool with retry logic and validation.
        
        Validates input, executes the tool with retry logic on failure,
        and validates output before returning.
        
        Args:
            **kwargs: Tool-specific input parameters
            
        Returns:
            Validated tool output
            
        Raises:
            MCPToolValidationError: If input/output validation fails
            MCPToolExecutionError: If execution fails after all retries
        """
        # Validate input
        try:
            self._validate_input(**kwargs)
        except Exception as e:
            logger.error(f"{self.name}: Input validation failed: {str(e)}")
            raise MCPToolValidationError(f"Input validation failed: {str(e)}")
        
        # Execute with retry logic
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                logger.info(f"{self.name}: Executing (attempt {attempt + 1}/{self.max_retries + 1})")
                output = self._execute(**kwargs)
                
                # Validate output
                try:
                    self._validate_output(output)
                except Exception as e:
                    logger.error(f"{self.name}: Output validation failed: {str(e)}")
                    raise MCPToolValidationError(f"Output validation failed: {str(e)}")
                
                logger.info(f"{self.name}: Execution successful")
                return output
                
            except MCPToolValidationError:
                # Don't retry validation errors
                raise
            except Exception as e:
                last_error = e
                logger.warning(f"{self.name}: Execution failed (attempt {attempt + 1}): {str(e)}")
                
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay)
                    logger.info(f"{self.name}: Retrying after {self.retry_delay}s delay")
        
        # All retries exhausted
        error_msg = f"Execution failed after {self.max_retries + 1} attempts: {str(last_error)}"
        logger.error(f"{self.name}: {error_msg}")
        raise MCPToolExecutionError(error_msg)



# NLP Categorization Tool Models

class CategorizationInput(ToolInput):
    """Input model for NLP categorization tool."""
    description: str
    
    @validator('description')
    def description_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Description must not be empty')
        return v.strip()


class CategorizationOutput(ToolOutput):
    """Output model for NLP categorization tool."""
    category: TransactionCategory
    confidence_score: float

    @validator('confidence_score')
    def confidence_in_range(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('Confidence score must be between 0.0 and 1.0')
        return v


class CategoryDetectionModel:
    """Naive Bayes model for transaction category detection."""

    def __init__(self, training_data_path: Optional[Path] = None):
        self.training_data_path = training_data_path or Path(__file__).resolve().parents[2] / "data" / "category_training_data.csv"
        self.pipeline = None
        self.categories: List[TransactionCategory] = []
        self.is_trained = False
        self._train()

    def _train(self) -> None:
        try:
            import pandas as pd
            from sklearn.feature_extraction.text import TfidfVectorizer
            from sklearn.naive_bayes import MultinomialNB
            from sklearn.pipeline import Pipeline
        except ImportError as e:
            logger.warning(f"Category detection ML dependencies unavailable: {str(e)}")
            return

        if not self.training_data_path.exists():
            logger.warning(f"Category training data not found: {self.training_data_path}")
            return

        try:
            data = pd.read_csv(self.training_data_path)
            data = data.dropna(subset=["description", "category"])
            descriptions = data["description"].astype(str).str.strip()
            categories = [TransactionCategory(category).value for category in data["category"].astype(str).str.strip()]

            if descriptions.empty or len(set(categories)) < 2:
                logger.warning("Category training data needs descriptions across at least two categories")
                return

            self.pipeline = Pipeline([
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2), lowercase=True)),
                ("classifier", MultinomialNB()),
            ])
            self.pipeline.fit(descriptions, categories)
            self.categories = [TransactionCategory(category) for category in self.pipeline.classes_]
            self.is_trained = True
        except Exception as e:
            logger.warning(f"Category detection model training failed: {str(e)}")
            self.pipeline = None
            self.categories = []
            self.is_trained = False

    def predict(self, description: str) -> Optional[Dict[str, Any]]:
        if not self.is_trained or self.pipeline is None:
            return None

        vectorizer = self.pipeline.named_steps["tfidf"]
        classifier = self.pipeline.named_steps["classifier"]
        features = vectorizer.transform([description])
        if features.nnz == 0:
            return None

        probabilities = classifier.predict_proba(features)[0]
        best_index = int(probabilities.argmax())
        category = self.categories[best_index]
        confidence = float(probabilities[best_index])

        return {
            'category': category,
            'confidence_score': round(min(0.95, max(0.0, confidence)), 2)
        }


class NLPCategorizationTool(MCPTool):
    """MCP tool for transaction categorization using NLP.
    
    Analyzes transaction descriptions and assigns appropriate categories
    with confidence scores.
    
    Requirements: 2.2, 10.1, 10.2, 10.4, 10.5
    """
    
    def __init__(self, max_retries: int = 1, retry_delay: float = 0.5):
        """Initialize the NLP categorization tool.
        
        Args:
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries in seconds
        """
        super().__init__("NLPCategorizationTool", max_retries, retry_delay)
        self._keyword_map = self._build_keyword_map()
        self._category_model = CategoryDetectionModel()
    
    def _build_keyword_map(self) -> Dict[TransactionCategory, List[str]]:
        """Build keyword mapping for categorization.
        
        Returns:
            Dictionary mapping categories to keyword lists
        """
        return {
            TransactionCategory.GROCERIES: [
                'grocery', 'groceries', 'supermarket', 'market', 'walmart', 'target',
                'costco', 'whole foods', 'trader joe', 'safeway', 'kroger'
            ],
            TransactionCategory.DINING: [
                'restaurant', 'cafe', 'coffee', 'starbucks', 'mcdonald', 'burger',
                'pizza', 'dining', 'bar', 'pub', 'bistro', 'grill', 'kitchen',
                'food', 'kfc', 'chipotle', 'subway', '7-eleven'
            ],
            TransactionCategory.TRANSPORTATION: [
                'uber', 'lyft', 'taxi', 'gas', 'fuel', 'parking', 'metro', 'transit',
                'bus', 'train', 'airline', 'flight', 'car rental', 'toll', 'travel', 'shell'
            ],
            TransactionCategory.UTILITIES: [
                'electric', 'water', 'gas bill', 'internet', 'phone', 'utility',
                'power', 'energy', 'telecom', 'verizon', 'at&t', 'comcast'
            ],
            TransactionCategory.ENTERTAINMENT: [
                'movie', 'theater', 'cinema', 'netflix', 'spotify', 'hulu', 'disney',
                'game', 'concert', 'ticket', 'entertainment', 'streaming'
            ],
            TransactionCategory.HEALTHCARE: [
                'pharmacy', 'doctor', 'hospital', 'medical', 'health', 'clinic',
                'dental', 'cvs', 'walgreens', 'prescription', 'insurance'
            ],
            TransactionCategory.SHOPPING: [
                'amazon', 'ebay', 'store', 'shop', 'retail', 'mall', 'clothing',
                'electronics', 'best buy', 'apple store', 'nike', 'zara'
            ],
            TransactionCategory.HOUSING: [
                'rent', 'mortgage', 'lease', 'property', 'hoa', 'maintenance',
                'repair', 'landlord', 'apartment', 'home depot', 'lowes'
            ],
            TransactionCategory.INCOME: [
                'salary', 'paycheck', 'deposit', 'income', 'payment received',
                'transfer in', 'refund', 'reimbursement'
            ],
        }

    
    def _validate_input(self, **kwargs) -> None:
        """Validate categorization input.
        
        Args:
            **kwargs: Must contain 'description' key
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            CategorizationInput(**kwargs)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid input: {str(e)}")
    
    def _validate_output(self, output: Any) -> None:
        """Validate categorization output.
        
        Args:
            output: Output dictionary to validate
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            CategorizationOutput(**output)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid output: {str(e)}")
    
    def _execute(self, **kwargs) -> Dict[str, Any]:
        """Execute NLP categorization.

        Uses a trained Naive Bayes model first, then keyword fallback.

        Args:
            description: Transaction description string

        Returns:
            Dictionary with 'category' and 'confidence_score'

        Raises:
            MCPToolExecutionError: If execution fails
        """
        raw_description = kwargs.get('description', '')
        description = raw_description.lower()

        if not description:
            raise MCPToolExecutionError("Description is empty")

        ml_result = self._category_model.predict(raw_description)
        if ml_result:
            return ml_result

        return self._keyword_categorize(description)

    def _keyword_categorize(self, description: str) -> Dict[str, Any]:
        category_scores = {}
        for category, keywords in self._keyword_map.items():
            score = sum(1 for keyword in keywords if keyword in description)
            if score > 0:
                category_scores[category] = score

        if category_scores:
            best_category = max(category_scores, key=category_scores.get)
            max_score = category_scores[best_category]
            confidence = min(0.95, max_score / 5.0)
        else:
            best_category = TransactionCategory.UNCATEGORIZED
            confidence = 0.3

        return {
            'category': best_category,
            'confidence_score': confidence
        }



# Visualization Tool Models

class VisualizationInput(ToolInput):
    """Input model for visualization tool."""
    data: Dict[str, float]
    chart_type: str
    title: Optional[str] = "Chart"
    
    @validator('data')
    def data_not_empty(cls, v):
        if not v:
            raise ValueError('Data must not be empty')
        return v
    
    @validator('chart_type')
    def valid_chart_type(cls, v):
        valid_types = ['bar', 'pie', 'line', 'scatter']
        if v not in valid_types:
            raise ValueError(f'Chart type must be one of {valid_types}')
        return v


class VisualizationOutput(ToolOutput):
    """Output model for visualization tool."""
    chart_data: str
    chart_type: str
    generated_at: datetime


class VisualizationTool(MCPTool):
    """MCP tool for generating data visualizations.
    
    Creates charts and graphs for spending analysis visualization.
    
    Requirements: 3.4, 10.2, 10.4, 10.5
    """
    
    def __init__(self, max_retries: int = 1, retry_delay: float = 0.5):
        """Initialize the visualization tool.
        
        Args:
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries in seconds
        """
        super().__init__("VisualizationTool", max_retries, retry_delay)
    
    def _validate_input(self, **kwargs) -> None:
        """Validate visualization input.
        
        Args:
            **kwargs: Must contain 'data' and 'chart_type' keys
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            VisualizationInput(**kwargs)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid input: {str(e)}")
    
    def _validate_output(self, output: Any) -> None:
        """Validate visualization output.
        
        Args:
            output: Output dictionary to validate
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            VisualizationOutput(**output)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid output: {str(e)}")

    
    def _execute(self, **kwargs) -> Dict[str, Any]:
        """Execute visualization generation.
        
        Generates a text-based representation of the chart.
        In a real implementation, this would generate actual chart images.
        
        Args:
            data: Dictionary mapping labels to values
            chart_type: Type of chart ('bar', 'pie', 'line', 'scatter')
            title: Optional chart title
            
        Returns:
            Dictionary with chart data and metadata
            
        Raises:
            MCPToolExecutionError: If execution fails
        """
        data = kwargs.get('data', {})
        chart_type = kwargs.get('chart_type', 'bar')
        title = kwargs.get('title', 'Chart')
        
        if not data:
            raise MCPToolExecutionError("Data is empty")
        
        # Generate text-based chart representation
        chart_lines = [f"=== {title} ({chart_type.upper()}) ==="]
        
        if chart_type == 'bar':
            max_value = max(data.values()) if data else 1
            for label, value in sorted(data.items(), key=lambda x: x[1], reverse=True):
                bar_length = int((value / max_value) * 40) if max_value > 0 else 0
                bar = '█' * bar_length
                chart_lines.append(f"{label:20s} | {bar} ${value:,.2f}")
        
        elif chart_type == 'pie':
            total = sum(data.values())
            for label, value in sorted(data.items(), key=lambda x: x[1], reverse=True):
                percentage = (value / total * 100) if total > 0 else 0
                chart_lines.append(f"{label:20s} | {percentage:5.1f}% (${value:,.2f})")
        
        elif chart_type in ['line', 'scatter']:
            for label, value in data.items():
                chart_lines.append(f"{label:20s} | ${value:,.2f}")
        
        chart_data = '\n'.join(chart_lines)
        
        return {
            'chart_data': chart_data,
            'chart_type': chart_type,
            'generated_at': datetime.now()
        }



# Calculator Tool Models

class CalculatorInput(ToolInput):
    """Input model for calculator tool."""
    operation: str
    values: List[float]
    
    @validator('operation')
    def valid_operation(cls, v):
        valid_ops = ['sum', 'average', 'percentage', 'savings', 'projection']
        if v not in valid_ops:
            raise ValueError(f'Operation must be one of {valid_ops}')
        return v
    
    @validator('values')
    def values_not_empty(cls, v):
        if not v:
            raise ValueError('Values must not be empty')
        return v


class CalculatorOutput(ToolOutput):
    """Output model for calculator tool."""
    result: float
    operation: str
    inputs: List[float]


class CalculatorTool(MCPTool):
    """MCP tool for financial calculations.
    
    Performs various financial calculations for budget recommendations.
    
    Requirements: 5.4, 10.3, 10.4, 10.5
    """
    
    def __init__(self, max_retries: int = 1, retry_delay: float = 0.5):
        """Initialize the calculator tool.
        
        Args:
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries in seconds
        """
        super().__init__("CalculatorTool", max_retries, retry_delay)
    
    def _validate_input(self, **kwargs) -> None:
        """Validate calculator input.
        
        Args:
            **kwargs: Must contain 'operation' and 'values' keys
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            CalculatorInput(**kwargs)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid input: {str(e)}")
    
    def _validate_output(self, output: Any) -> None:
        """Validate calculator output.
        
        Args:
            output: Output dictionary to validate
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            CalculatorOutput(**output)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid output: {str(e)}")

    
    def _execute(self, **kwargs) -> Dict[str, Any]:
        """Execute financial calculation.
        
        Performs the requested calculation on the provided values.
        
        Args:
            operation: Type of calculation ('sum', 'average', 'percentage', 'savings', 'projection')
            values: List of numeric values to calculate with
            
        Returns:
            Dictionary with calculation result and metadata
            
        Raises:
            MCPToolExecutionError: If execution fails
        """
        operation = kwargs.get('operation')
        values = kwargs.get('values', [])
        
        if not values:
            raise MCPToolExecutionError("Values list is empty")
        
        try:
            if operation == 'sum':
                result = sum(values)
            
            elif operation == 'average':
                result = sum(values) / len(values)
            
            elif operation == 'percentage':
                # Calculate percentage: values[0] is part, values[1] is whole
                if len(values) < 2:
                    raise MCPToolExecutionError("Percentage requires at least 2 values")
                if values[1] == 0:
                    result = 0.0
                else:
                    result = (values[0] / values[1]) * 100
            
            elif operation == 'savings':
                # Calculate savings: values[0] is current, values[1] is target
                if len(values) < 2:
                    raise MCPToolExecutionError("Savings requires at least 2 values")
                result = values[0] - values[1]
            
            elif operation == 'projection':
                # Simple projection: average of values
                result = sum(values) / len(values)
            
            else:
                raise MCPToolExecutionError(f"Unknown operation: {operation}")
            
            return {
                'result': result,
                'operation': operation,
                'inputs': values
            }
        
        except ZeroDivisionError:
            raise MCPToolExecutionError("Division by zero")
        except Exception as e:
            raise MCPToolExecutionError(f"Calculation failed: {str(e)}")


# Market Data Provider Tool Models

class MarketDataInput(ToolInput):
    """Input model for market data provider tool."""
    asset_class: str
    data_type: str  # 'price', 'yield', 'historical_returns', 'volatility'
    symbol: Optional[str] = None
    period_years: Optional[int] = None
    
    @validator('data_type')
    def valid_data_type(cls, v):
        valid_types = ['price', 'yield', 'historical_returns', 'volatility', '52_week_range', 'ytd_performance', 'trend']
        if v not in valid_types:
            raise ValueError(f'Data type must be one of {valid_types}')
        return v
    
    @validator('asset_class')
    def asset_class_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Asset class must not be empty')
        return v.strip()


class MarketDataOutput(ToolOutput):
    """Output model for market data provider tool."""
    asset_class: str
    data_type: str
    value: Any  # Can be float, dict, or tuple depending on data_type
    timestamp: datetime


class MarketDataProviderTool(MCPTool):
    """MCP tool for retrieving market data for investment recommendations.
    
    Provides current prices, historical returns, volatility, and other
    market metrics for various asset classes.
    
    Requirements: 5.1, 5.2, 5.3, 6.1, 10.4, 14.4
    """
    
    def __init__(self, max_retries: int = 1, retry_delay: float = 0.5):
        """Initialize the market data provider tool.
        
        Args:
            max_retries: Maximum retry attempts (default: 1 per requirement 14.4)
            retry_delay: Delay between retries in seconds
        """
        super().__init__("MarketDataProviderTool", max_retries, retry_delay)
        self._historical_averages = self._build_historical_averages()
        self._volatility_data = self._build_volatility_data()
    
    def _build_historical_averages(self) -> Dict[str, Dict[str, float]]:
        """Build historical average returns for asset classes.
        
        Returns:
            Dictionary mapping asset classes to historical data
        """
        return {
            'Stocks': {
                'annual_return': 10.0,
                'current_price': 450.0,
                'ytd_performance': 12.5,
                'week_52_low': 380.0,
                'week_52_high': 480.0,
            },
            'Bonds': {
                'annual_return': 4.5,
                'current_yield': 4.2,
                'ytd_performance': 3.8,
                'week_52_low': 95.0,
                'week_52_high': 102.0,
            },
            'Gold': {
                'annual_return': 7.5,
                'current_price': 2050.0,
                'ytd_performance': 8.2,
                'week_52_low': 1850.0,
                'week_52_high': 2150.0,
            },
            'Real Estate': {
                'annual_return': 8.5,
                'current_price': 95.0,
                'ytd_performance': 6.5,
                'week_52_low': 85.0,
                'week_52_high': 100.0,
            },
            'Cash': {
                'annual_return': 2.0,
                'current_yield': 4.5,
                'ytd_performance': 4.5,
                'week_52_low': 100.0,
                'week_52_high': 100.0,
            },
            'Cryptocurrency': {
                'annual_return': 15.0,
                'current_price': 45000.0,
                'ytd_performance': 25.0,
                'week_52_low': 30000.0,
                'week_52_high': 50000.0,
            },
            'Commodities': {
                'annual_return': 6.0,
                'current_price': 75.0,
                'ytd_performance': 5.5,
                'week_52_low': 65.0,
                'week_52_high': 80.0,
            },
        }
    
    def _build_volatility_data(self) -> Dict[str, float]:
        """Build volatility data for asset classes.
        
        Returns:
            Dictionary mapping asset classes to volatility (standard deviation)
        """
        return {
            'Stocks': 18.0,
            'Bonds': 6.0,
            'Gold': 15.0,
            'Real Estate': 12.0,
            'Cash': 0.5,
            'Cryptocurrency': 60.0,
            'Commodities': 20.0,
        }
    
    def _validate_input(self, **kwargs) -> None:
        """Validate market data input.
        
        Args:
            **kwargs: Must contain 'asset_class' and 'data_type' keys
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            MarketDataInput(**kwargs)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid input: {str(e)}")
    
    def _validate_output(self, output: Any) -> None:
        """Validate market data output.
        
        Args:
            output: Output dictionary to validate
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            MarketDataOutput(**output)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid output: {str(e)}")
    
    def get_stock_price(self, symbol: str = "SPY") -> float:
        """Get current stock price.
        
        Args:
            symbol: Stock symbol (default: SPY for S&P 500)
            
        Returns:
            Current stock price
        """
        return self.execute(asset_class='Stocks', data_type='price', symbol=symbol)['value']
    
    def get_bond_yield(self, symbol: str = "AGG") -> float:
        """Get current bond yield.
        
        Args:
            symbol: Bond symbol (default: AGG for aggregate bonds)
            
        Returns:
            Current bond yield
        """
        return self.execute(asset_class='Bonds', data_type='yield', symbol=symbol)['value']
    
    def get_gold_price(self, symbol: str = "GLD") -> float:
        """Get current gold price.
        
        Args:
            symbol: Gold symbol (default: GLD for gold ETF)
            
        Returns:
            Current gold price
        """
        return self.execute(asset_class='Gold', data_type='price', symbol=symbol)['value']
    
    def get_historical_returns(self, asset_class: str, years: int = 10) -> List[float]:
        """Get historical returns for projection calculations.
        
        Args:
            asset_class: Asset class name
            years: Number of years of historical data
            
        Returns:
            List of annual returns
        """
        return self.execute(
            asset_class=asset_class,
            data_type='historical_returns',
            period_years=years
        )['value']
    
    def calculate_volatility(self, asset_class: str, period_years: int = 10) -> float:
        """Calculate volatility for risk assessment.
        
        Args:
            asset_class: Asset class name
            period_years: Period for volatility calculation
            
        Returns:
            Volatility (standard deviation)
        """
        return self.execute(
            asset_class=asset_class,
            data_type='volatility',
            period_years=period_years
        )['value']
    
    def _execute(self, **kwargs) -> Dict[str, Any]:
        """Execute market data retrieval.
        
        Retrieves market data based on asset class and data type.
        Uses historical averages as fallback data.
        
        Args:
            asset_class: Asset class name
            data_type: Type of data to retrieve
            symbol: Optional symbol for specific securities
            period_years: Optional period for historical data
            
        Returns:
            Dictionary with market data and metadata
            
        Raises:
            MCPToolExecutionError: If execution fails
        """
        asset_class = kwargs.get('asset_class', '').strip()
        data_type = kwargs.get('data_type', '')
        symbol = kwargs.get('symbol')
        period_years = kwargs.get('period_years', 10)
        
        if not asset_class:
            raise MCPToolExecutionError("Asset class is empty")
        
        # Get historical data for this asset class
        if asset_class not in self._historical_averages:
            raise MCPToolExecutionError(f"Unknown asset class: {asset_class}")
        
        historical_data = self._historical_averages[asset_class]
        
        try:
            # Retrieve requested data type
            if data_type == 'price':
                value = historical_data.get('current_price', 100.0)
            
            elif data_type == 'yield':
                value = historical_data.get('current_yield', historical_data.get('annual_return', 4.0))
            
            elif data_type == 'historical_returns':
                # Generate synthetic historical returns based on average
                avg_return = historical_data.get('annual_return', 7.0)
                volatility = self._volatility_data.get(asset_class, 10.0)
                # Generate returns with some variation
                import random
                random.seed(42)  # For reproducibility
                value = [
                    avg_return + random.uniform(-volatility/2, volatility/2)
                    for _ in range(period_years)
                ]
            
            elif data_type == 'volatility':
                value = self._volatility_data.get(asset_class, 10.0)
            
            elif data_type == '52_week_range':
                value = (
                    historical_data.get('week_52_low', 90.0),
                    historical_data.get('week_52_high', 110.0)
                )
            
            elif data_type == 'ytd_performance':
                value = historical_data.get('ytd_performance', 5.0)
            
            elif data_type == 'trend':
                # Determine trend based on YTD performance
                ytd = historical_data.get('ytd_performance', 0.0)
                if ytd > 5.0:
                    value = 'upward'
                elif ytd < -5.0:
                    value = 'downward'
                else:
                    value = 'sideways'
            
            else:
                raise MCPToolExecutionError(f"Unknown data type: {data_type}")
            
            return {
                'asset_class': asset_class,
                'data_type': data_type,
                'value': value,
                'timestamp': datetime.now()
            }
        
        except Exception as e:
            raise MCPToolExecutionError(f"Failed to retrieve market data: {str(e)}")


# Financial Calculator Tool Models

class FinancialCalculatorInput(ToolInput):
    """Input model for financial calculator tool."""
    calculation_type: str
    parameters: Dict[str, Any]  # Changed from Dict[str, float] to support nested dicts
    
    @validator('calculation_type')
    def valid_calculation_type(cls, v):
        valid_types = [
            'compound_interest',
            'future_value',
            'present_value',
            'annuity',
            'portfolio_return',
            'sharpe_ratio',
            'correlation'
        ]
        if v not in valid_types:
            raise ValueError(f'Calculation type must be one of {valid_types}')
        return v
    
    @validator('parameters')
    def parameters_not_empty(cls, v):
        if not v:
            raise ValueError('Parameters must not be empty')
        return v


class FinancialCalculatorOutput(ToolOutput):
    """Output model for financial calculator tool."""
    calculation_type: str
    result: Any  # Can be float or dict depending on calculation
    parameters_used: Dict[str, Any]  # Changed from Dict[str, float] to support nested dicts


class FinancialCalculatorTool(MCPTool):
    """MCP tool for complex financial calculations.
    
    Performs advanced financial calculations for investment analysis
    including compound interest, portfolio returns, and risk metrics.
    
    Requirements: 6.1, 10.4, 14.4
    """
    
    def __init__(self, max_retries: int = 1, retry_delay: float = 0.5):
        """Initialize the financial calculator tool.
        
        Args:
            max_retries: Maximum retry attempts
            retry_delay: Delay between retries in seconds
        """
        super().__init__("FinancialCalculatorTool", max_retries, retry_delay)
    
    def _validate_input(self, **kwargs) -> None:
        """Validate financial calculator input.
        
        Args:
            **kwargs: Must contain 'calculation_type' and 'parameters' keys
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            FinancialCalculatorInput(**kwargs)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid input: {str(e)}")
    
    def _validate_output(self, output: Any) -> None:
        """Validate financial calculator output.
        
        Args:
            output: Output dictionary to validate
            
        Raises:
            MCPToolValidationError: If validation fails
        """
        try:
            FinancialCalculatorOutput(**output)
        except ValidationError as e:
            raise MCPToolValidationError(f"Invalid output: {str(e)}")
    
    def _execute(self, **kwargs) -> Dict[str, Any]:
        """Execute financial calculation.
        
        Performs complex financial calculations based on type and parameters.
        
        Args:
            calculation_type: Type of calculation to perform
            parameters: Dictionary of calculation parameters
            
        Returns:
            Dictionary with calculation result and metadata
            
        Raises:
            MCPToolExecutionError: If execution fails
        """
        calc_type = kwargs.get('calculation_type')
        params = kwargs.get('parameters', {})
        
        if not params:
            raise MCPToolExecutionError("Parameters dictionary is empty")
        
        try:
            if calc_type == 'compound_interest':
                # FV = PV * (1 + r)^n
                principal = params.get('principal', 0)
                rate = params.get('rate', 0) / 100  # Convert percentage to decimal
                years = params.get('years', 0)
                result = principal * ((1 + rate) ** years)
            
            elif calc_type == 'future_value':
                # FV = PV * (1 + r)^n + PMT * [((1 + r)^n - 1) / r]
                present_value = params.get('present_value', 0)
                rate = params.get('rate', 0) / 100
                years = params.get('years', 0)
                payment = params.get('payment', 0)
                
                if rate == 0:
                    result = present_value + (payment * years)
                else:
                    result = present_value * ((1 + rate) ** years) + \
                            payment * (((1 + rate) ** years - 1) / rate)
            
            elif calc_type == 'present_value':
                # PV = FV / (1 + r)^n
                future_value = params.get('future_value', 0)
                rate = params.get('rate', 0) / 100
                years = params.get('years', 0)
                result = future_value / ((1 + rate) ** years)
            
            elif calc_type == 'annuity':
                # PMT = PV * [r * (1 + r)^n] / [(1 + r)^n - 1]
                present_value = params.get('present_value', 0)
                rate = params.get('rate', 0) / 100
                years = params.get('years', 0)
                
                if rate == 0:
                    result = present_value / years
                else:
                    result = present_value * (rate * ((1 + rate) ** years)) / \
                            (((1 + rate) ** years) - 1)
            
            elif calc_type == 'portfolio_return':
                # Weighted average return
                allocations = params.get('allocations', {})  # Dict of asset: percentage
                returns = params.get('returns', {})  # Dict of asset: return
                
                result = sum(
                    allocations.get(asset, 0) * returns.get(asset, 0) / 100
                    for asset in allocations.keys()
                )
            
            elif calc_type == 'sharpe_ratio':
                # (Return - Risk-free rate) / Volatility
                portfolio_return = params.get('portfolio_return', 0)
                risk_free_rate = params.get('risk_free_rate', 2.0)
                volatility = params.get('volatility', 1)
                
                if volatility == 0:
                    result = 0.0
                else:
                    result = (portfolio_return - risk_free_rate) / volatility
            
            elif calc_type == 'correlation':
                # Simplified correlation calculation
                # In real implementation, would use actual price data
                asset1_volatility = params.get('asset1_volatility', 10)
                asset2_volatility = params.get('asset2_volatility', 10)
                # Simplified: assume moderate correlation
                result = 0.5
            
            else:
                raise MCPToolExecutionError(f"Unknown calculation type: {calc_type}")
            
            return {
                'calculation_type': calc_type,
                'result': result,
                'parameters_used': params
            }
        
        except ZeroDivisionError:
            raise MCPToolExecutionError("Division by zero in calculation")
        except KeyError as e:
            raise MCPToolExecutionError(f"Missing required parameter: {str(e)}")
        except Exception as e:
            raise MCPToolExecutionError(f"Calculation failed: {str(e)}")
