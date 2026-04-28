"""Unit tests for MCP tools.

Tests specific examples and edge cases for NLP categorization,
visualization, and calculator tools.

Requirements: 10.4
"""

import pytest
from datetime import datetime

from src.tools import (
    NLPCategorizationTool,
    VisualizationTool,
    CalculatorTool,
    MCPToolValidationError,
    MCPToolExecutionError,
)
from src.models import TransactionCategory


class TestNLPCategorizationTool:
    """Unit tests for NLP categorization tool."""
    
    def test_categorize_grocery_transaction(self):
        """Test categorization of a grocery transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="Walmart Supercenter - Groceries")
        
        assert result['category'] == TransactionCategory.GROCERIES
        assert 0.0 <= result['confidence_score'] <= 1.0
    
    def test_categorize_dining_transaction(self):
        """Test categorization of a dining transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="Starbucks Coffee Shop")
        
        assert result['category'] == TransactionCategory.DINING
        assert 0.0 <= result['confidence_score'] <= 1.0
    
    def test_categorize_transportation_transaction(self):
        """Test categorization of a transportation transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="Uber ride to airport")
        
        assert result['category'] == TransactionCategory.TRANSPORTATION
        assert 0.0 <= result['confidence_score'] <= 1.0
    
    def test_categorize_utilities_transaction(self):
        """Test categorization of a utilities transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="Comcast Internet Service")
        
        assert result['category'] == TransactionCategory.UTILITIES
        assert 0.0 <= result['confidence_score'] <= 1.0

    
    def test_categorize_entertainment_transaction(self):
        """Test categorization of an entertainment transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="Netflix Streaming Subscription")
        
        assert result['category'] == TransactionCategory.ENTERTAINMENT
        assert 0.0 <= result['confidence_score'] <= 1.0
    
    def test_categorize_healthcare_transaction(self):
        """Test categorization of a healthcare transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="CVS Pharmacy Prescription")
        
        assert result['category'] == TransactionCategory.HEALTHCARE
        assert 0.0 <= result['confidence_score'] <= 1.0
    
    def test_categorize_shopping_transaction(self):
        """Test categorization of a shopping transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="Amazon.com Purchase")
        
        assert result['category'] == TransactionCategory.SHOPPING
        assert 0.0 <= result['confidence_score'] <= 1.0
    
    def test_categorize_housing_transaction(self):
        """Test categorization of a housing transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="Monthly Rent Payment")
        
        assert result['category'] == TransactionCategory.HOUSING
        assert 0.0 <= result['confidence_score'] <= 1.0
    
    def test_categorize_income_transaction(self):
        """Test categorization of an income transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="Salary Deposit - Paycheck")
        
        assert result['category'] == TransactionCategory.INCOME
        assert 0.0 <= result['confidence_score'] <= 1.0
    
    def test_categorize_uncategorized_transaction(self):
        """Test categorization of a truly unknown transaction."""
        tool = NLPCategorizationTool()
        result = tool.execute(description="QWERTY9988 nebulax vendor")

        assert result['category'] == TransactionCategory.UNCATEGORIZED
        assert 0.0 <= result['confidence_score'] <= 1.0

    def test_categorize_travel_keyword_transaction(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="Travel ride with Shell")

        assert result['category'] == TransactionCategory.TRANSPORTATION
        assert result['confidence_score'] > 0.0

    def test_categorize_food_keyword_transaction(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="Food order from KFC")

        assert result['category'] == TransactionCategory.DINING
        assert result['confidence_score'] > 0.0

    def test_categorize_grocery_keyword_transaction(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="Weekly groceries from Target")

        assert result['category'] == TransactionCategory.GROCERIES
        assert result['confidence_score'] > 0.0

    def test_categorize_shopping_keyword_transaction(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="Clothing purchase at H&M")

        assert result['category'] == TransactionCategory.SHOPPING
        assert result['confidence_score'] > 0.0

    def test_categorize_entertainment_keyword_transaction(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="Movie night at Cineplex")

        assert result['category'] == TransactionCategory.ENTERTAINMENT
        assert result['confidence_score'] > 0.0

    def test_categorize_7_eleven_food_transaction(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="Snack at 7-Eleven")

        assert result['category'] == TransactionCategory.DINING
        assert result['confidence_score'] > 0.0

    def test_categorize_transport_alias_transaction(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="Daily transport via Uber")

        assert result['category'] == TransactionCategory.TRANSPORTATION
        assert result['confidence_score'] > 0.0

    def test_categorize_food_alias_transaction(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="Food at Starbucks")

        assert result['category'] == TransactionCategory.DINING
        assert result['confidence_score'] > 0.0

    def test_categorize_truly_unknown_transaction_still_falls_back(self):
        tool = NLPCategorizationTool()
        result = tool.execute(description="zzzzqv random vendor 12345")

        assert result['category'] == TransactionCategory.UNCATEGORIZED
        assert result['confidence_score'] > 0.0

    def test_tool_fallback_behavior_for_uncategorized(self):
        """Test fallback to UNCATEGORIZED for unknown descriptions."""
        tool = NLPCategorizationTool()

        result = tool.execute(description="ZZZZ Unknown Merchant 12345")

        assert result['category'] == TransactionCategory.UNCATEGORIZED
        assert result['confidence_score'] > 0.0  # Should have some confidence
    
    def test_empty_description_raises_error(self):
        """Test that empty description raises validation error."""
        tool = NLPCategorizationTool()
        
        with pytest.raises(MCPToolValidationError):
            tool.execute(description="")
    
    def test_whitespace_description_raises_error(self):
        """Test that whitespace-only description raises validation error."""
        tool = NLPCategorizationTool()
        
        with pytest.raises(MCPToolValidationError):
            tool.execute(description="   ")



class TestVisualizationTool:
    """Unit tests for visualization tool."""
    
    def test_generate_bar_chart(self):
        """Test generation of a bar chart."""
        tool = VisualizationTool()
        data = {
            'Groceries': 500.0,
            'Dining': 300.0,
            'Transportation': 200.0
        }
        
        result = tool.execute(data=data, chart_type='bar', title='Spending by Category')
        
        assert 'chart_data' in result
        assert 'chart_type' in result
        assert 'generated_at' in result
        assert result['chart_type'] == 'bar'
        assert isinstance(result['chart_data'], str)
        assert 'Groceries' in result['chart_data']
        assert 'Dining' in result['chart_data']
        assert isinstance(result['generated_at'], datetime)
    
    def test_generate_pie_chart(self):
        """Test generation of a pie chart."""
        tool = VisualizationTool()
        data = {
            'Groceries': 500.0,
            'Dining': 300.0,
            'Transportation': 200.0
        }
        
        result = tool.execute(data=data, chart_type='pie')
        
        assert result['chart_type'] == 'pie'
        assert '%' in result['chart_data']  # Pie charts show percentages
    
    def test_generate_line_chart(self):
        """Test generation of a line chart."""
        tool = VisualizationTool()
        data = {
            'Jan': 1000.0,
            'Feb': 1200.0,
            'Mar': 900.0
        }
        
        result = tool.execute(data=data, chart_type='line')
        
        assert result['chart_type'] == 'line'
        assert 'Jan' in result['chart_data']
    
    def test_generate_scatter_chart(self):
        """Test generation of a scatter chart."""
        tool = VisualizationTool()
        data = {
            'Point1': 100.0,
            'Point2': 200.0,
            'Point3': 150.0
        }
        
        result = tool.execute(data=data, chart_type='scatter')
        
        assert result['chart_type'] == 'scatter'
    
    def test_empty_data_raises_error(self):
        """Test that empty data raises validation error."""
        tool = VisualizationTool()
        
        with pytest.raises(MCPToolValidationError):
            tool.execute(data={}, chart_type='bar')
    
    def test_invalid_chart_type_raises_error(self):
        """Test that invalid chart type raises validation error."""
        tool = VisualizationTool()
        data = {'Category': 100.0}
        
        with pytest.raises(MCPToolValidationError):
            tool.execute(data=data, chart_type='invalid')



class TestCalculatorTool:
    """Unit tests for calculator tool."""
    
    def test_sum_calculation(self):
        """Test sum calculation."""
        tool = CalculatorTool()
        result = tool.execute(operation='sum', values=[100.0, 200.0, 300.0])
        
        assert result['result'] == 600.0
        assert result['operation'] == 'sum'
        assert result['inputs'] == [100.0, 200.0, 300.0]
    
    def test_average_calculation(self):
        """Test average calculation."""
        tool = CalculatorTool()
        result = tool.execute(operation='average', values=[100.0, 200.0, 300.0])
        
        assert result['result'] == 200.0
        assert result['operation'] == 'average'
    
    def test_percentage_calculation(self):
        """Test percentage calculation."""
        tool = CalculatorTool()
        result = tool.execute(operation='percentage', values=[50.0, 200.0])
        
        assert result['result'] == 25.0  # 50 is 25% of 200
        assert result['operation'] == 'percentage'
    
    def test_percentage_with_zero_whole(self):
        """Test percentage calculation with zero denominator."""
        tool = CalculatorTool()
        result = tool.execute(operation='percentage', values=[50.0, 0.0])
        
        assert result['result'] == 0.0  # Handles division by zero gracefully
    
    def test_savings_calculation(self):
        """Test savings calculation."""
        tool = CalculatorTool()
        result = tool.execute(operation='savings', values=[1000.0, 800.0])
        
        assert result['result'] == 200.0  # Current - Target = Savings
        assert result['operation'] == 'savings'
    
    def test_projection_calculation(self):
        """Test projection calculation."""
        tool = CalculatorTool()
        result = tool.execute(operation='projection', values=[100.0, 150.0, 200.0])
        
        assert result['result'] == 150.0  # Average of values
        assert result['operation'] == 'projection'
    
    def test_empty_values_raises_error(self):
        """Test that empty values list raises validation error."""
        tool = CalculatorTool()
        
        with pytest.raises(MCPToolValidationError):
            tool.execute(operation='sum', values=[])
    
    def test_invalid_operation_raises_error(self):
        """Test that invalid operation raises validation error."""
        tool = CalculatorTool()
        
        with pytest.raises(MCPToolValidationError):
            tool.execute(operation='invalid', values=[100.0])
    
    def test_percentage_with_insufficient_values_raises_error(self):
        """Test that percentage with < 2 values raises execution error."""
        tool = CalculatorTool()
        
        with pytest.raises(MCPToolExecutionError):
            tool.execute(operation='percentage', values=[100.0])
    
    def test_savings_with_insufficient_values_raises_error(self):
        """Test that savings with < 2 values raises execution error."""
        tool = CalculatorTool()
        
        with pytest.raises(MCPToolExecutionError):
            tool.execute(operation='savings', values=[100.0])



class TestToolFailureAndFallback:
    """Unit tests for tool failure and fallback behavior."""
    
    def test_tool_retry_on_transient_failure(self):
        """Test that tool retries on transient failures."""
        tool = NLPCategorizationTool(max_retries=2, retry_delay=0.01)
        
        # Mock _execute to fail twice then succeed
        original_execute = tool._execute
        call_count = [0]
        
        def mock_execute(**kwargs):
            call_count[0] += 1
            if call_count[0] <= 2:
                raise MCPToolExecutionError("Transient failure")
            return original_execute(**kwargs)
        
        tool._execute = mock_execute
        
        # Should succeed after retries
        result = tool.execute(description="Test transaction")
        assert result is not None
        assert call_count[0] == 3  # Failed twice, succeeded on third attempt
    
    def test_tool_fails_after_max_retries(self):
        """Test that tool fails after exhausting max retries."""
        tool = CalculatorTool(max_retries=1, retry_delay=0.01)
        
        # Mock _execute to always fail
        def mock_execute(**kwargs):
            raise MCPToolExecutionError("Persistent failure")
        
        tool._execute = mock_execute
        
        # Should raise error after exhausting retries
        with pytest.raises(MCPToolExecutionError) as exc_info:
            tool.execute(operation='sum', values=[100.0])
        
        assert "after" in str(exc_info.value).lower()
    
    def test_tool_does_not_retry_validation_errors(self):
        """Test that validation errors are not retried."""
        tool = VisualizationTool(max_retries=2, retry_delay=0.01)
        
        # Track execution attempts
        call_count = [0]
        original_execute = tool._execute
        
        def track_execute(**kwargs):
            call_count[0] += 1
            return original_execute(**kwargs)
        
        tool._execute = track_execute
        
        # Validation error should not trigger retries
        with pytest.raises(MCPToolValidationError):
            tool.execute(data={}, chart_type='bar')
        
        # Should not have executed at all (validation failed first)
        assert call_count[0] == 0
    
