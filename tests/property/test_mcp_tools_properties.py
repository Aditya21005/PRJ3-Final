"""Property-based tests for MCP tools.

Feature: smart-budget-advisor
Validates MCP tool error handling and input/output validation properties.
"""

import pytest
from hypothesis import given, strategies as st, settings
from unittest.mock import Mock, patch
from datetime import datetime

from src.tools import (
    NLPCategorizationTool,
    VisualizationTool,
    CalculatorTool,
    MCPToolError,
    MCPToolValidationError,
    MCPToolExecutionError,
)
from src.models import TransactionCategory


# Custom strategies for generating test data

@st.composite
def valid_description(draw):
    """Generate valid transaction descriptions."""
    return draw(st.text(min_size=1, max_size=200).filter(lambda x: x.strip()))


@st.composite
def valid_chart_data(draw):
    """Generate valid chart data."""
    num_items = draw(st.integers(min_value=1, max_value=10))
    data = {}
    for i in range(num_items):
        key = draw(st.text(min_size=1, max_size=20))
        value = draw(st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False))
        data[key] = value
    return data


@st.composite
def valid_calculator_values(draw):
    """Generate valid calculator value lists."""
    num_values = draw(st.integers(min_value=1, max_value=10))
    return [draw(st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False)) 
            for _ in range(num_values)]



@given(valid_description())
@settings(max_examples=100)
def test_nlp_tool_error_handling_with_retry(description):
    """
    Property 30: MCP tool error handling
    
    For any MCP tool failure, the system should log the error, retry once,
    and either succeed or fall back to default behavior.
    
    Feature: smart-budget-advisor, Property 30: MCP tool error handling
    Validates: Requirements 10.4, 13.3
    """
    tool = NLPCategorizationTool(max_retries=1, retry_delay=0.01)
    
    # Mock the _execute method to fail once then succeed
    original_execute = tool._execute
    call_count = [0]
    
    def mock_execute_fail_once(**kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            raise MCPToolExecutionError("Simulated failure")
        return original_execute(**kwargs)
    
    tool._execute = mock_execute_fail_once
    
    # Should succeed after retry
    result = tool.execute(description=description)
    
    # Verify retry occurred (2 calls total)
    assert call_count[0] == 2
    
    # Verify valid output
    assert 'category' in result
    assert 'confidence_score' in result
    assert isinstance(result['category'], TransactionCategory)
    assert 0.0 <= result['confidence_score'] <= 1.0


@given(valid_description())
@settings(max_examples=100)
def test_nlp_tool_error_handling_exhausted_retries(description):
    """
    Property 30: MCP tool error handling (exhausted retries)
    
    For any MCP tool that fails after all retries, the system should
    raise an appropriate error with details.
    
    Feature: smart-budget-advisor, Property 30: MCP tool error handling
    Validates: Requirements 10.4, 13.3
    """
    tool = NLPCategorizationTool(max_retries=1, retry_delay=0.01)
    
    # Mock the _execute method to always fail
    def mock_execute_always_fail(**kwargs):
        raise MCPToolExecutionError("Persistent failure")
    
    tool._execute = mock_execute_always_fail
    
    # Should raise error after exhausting retries
    with pytest.raises(MCPToolExecutionError) as exc_info:
        tool.execute(description=description)
    
    # Error message should indicate retry exhaustion
    assert "after" in str(exc_info.value).lower() and "attempts" in str(exc_info.value).lower()



@given(valid_chart_data(), st.sampled_from(['bar', 'pie', 'line', 'scatter']))
@settings(max_examples=100)
def test_visualization_tool_error_handling_with_retry(data, chart_type):
    """
    Property 30: MCP tool error handling (visualization tool)
    
    For any visualization tool failure, the system should retry once
    before raising an error.
    
    Feature: smart-budget-advisor, Property 30: MCP tool error handling
    Validates: Requirements 10.4, 13.3
    """
    tool = VisualizationTool(max_retries=1, retry_delay=0.01)
    
    # Mock the _execute method to fail once then succeed
    original_execute = tool._execute
    call_count = [0]
    
    def mock_execute_fail_once(**kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            raise MCPToolExecutionError("Simulated failure")
        return original_execute(**kwargs)
    
    tool._execute = mock_execute_fail_once
    
    # Should succeed after retry
    result = tool.execute(data=data, chart_type=chart_type)
    
    # Verify retry occurred
    assert call_count[0] == 2
    
    # Verify valid output
    assert 'chart_data' in result
    assert 'chart_type' in result
    assert result['chart_type'] == chart_type


@given(valid_calculator_values(), st.sampled_from(['sum', 'average', 'projection']))
@settings(max_examples=100)
def test_calculator_tool_error_handling_with_retry(values, operation):
    """
    Property 30: MCP tool error handling (calculator tool)
    
    For any calculator tool failure, the system should retry once
    before raising an error.
    
    Feature: smart-budget-advisor, Property 30: MCP tool error handling
    Validates: Requirements 10.4, 13.3
    """
    tool = CalculatorTool(max_retries=1, retry_delay=0.01)
    
    # Mock the _execute method to fail once then succeed
    original_execute = tool._execute
    call_count = [0]
    
    def mock_execute_fail_once(**kwargs):
        call_count[0] += 1
        if call_count[0] == 1:
            raise MCPToolExecutionError("Simulated failure")
        return original_execute(**kwargs)
    
    tool._execute = mock_execute_fail_once
    
    # Should succeed after retry
    result = tool.execute(operation=operation, values=values)
    
    # Verify retry occurred
    assert call_count[0] == 2
    
    # Verify valid output
    assert 'result' in result
    assert 'operation' in result
    assert result['operation'] == operation
    assert isinstance(result['result'], float)



@given(st.sampled_from(['bar', 'pie', 'line', 'scatter']))
@settings(max_examples=50)
def test_tool_error_handling_no_retry_on_validation_error(chart_type):
    """
    Property 30: MCP tool error handling (no retry on validation errors)
    
    For any validation error, the system should NOT retry and should
    immediately raise the validation error.
    
    Feature: smart-budget-advisor, Property 30: MCP tool error handling
    Validates: Requirements 10.4, 13.3
    """
    tool = VisualizationTool(max_retries=2, retry_delay=0.01)
    
    # Track execution attempts
    call_count = [0]
    original_execute = tool._execute
    
    def track_execute(**kwargs):
        call_count[0] += 1
        return original_execute(**kwargs)
    
    tool._execute = track_execute
    
    # Invalid input (empty data) should cause validation error
    with pytest.raises(MCPToolValidationError):
        tool.execute(data={}, chart_type=chart_type)
    
    # Should NOT have retried (0 execute calls since validation failed before execution)
    assert call_count[0] == 0


@given(valid_description())
@settings(max_examples=50)
def test_tool_logs_errors_on_failure(description):
    """
    Property 30: MCP tool error handling (error logging)
    
    For any MCP tool failure, the system should log appropriate error messages.
    
    Feature: smart-budget-advisor, Property 30: MCP tool error handling
    Validates: Requirements 10.4, 13.3
    """
    tool = NLPCategorizationTool(max_retries=0, retry_delay=0.01)
    
    # Mock the _execute method to always fail
    def mock_execute_fail(**kwargs):
        raise MCPToolExecutionError("Test failure")
    
    tool._execute = mock_execute_fail
    
    # Capture log output
    with patch('src.tools.mcp_tools.logger') as mock_logger:
        with pytest.raises(MCPToolExecutionError):
            tool.execute(description=description)
        
        # Verify error was logged
        assert mock_logger.error.called
        error_calls = [call for call in mock_logger.error.call_args_list]
        assert len(error_calls) > 0



# Property 31: MCP tool input/output validation tests

@given(valid_description())
@settings(max_examples=100)
def test_nlp_tool_input_validation_valid(description):
    """
    Property 31: MCP tool input/output validation
    
    For any MCP tool invocation, both inputs and outputs should be
    validated against expected schemas.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = NLPCategorizationTool()
    
    # Valid input should pass validation and execute successfully
    result = tool.execute(description=description)
    
    # Output should be validated and contain required fields
    assert 'category' in result
    assert 'confidence_score' in result
    assert isinstance(result['category'], TransactionCategory)
    assert 0.0 <= result['confidence_score'] <= 1.0


@given(st.one_of(st.none(), st.just(""), st.just("   ")))
@settings(max_examples=50)
def test_nlp_tool_input_validation_invalid(invalid_description):
    """
    Property 31: MCP tool input/output validation (invalid input)
    
    For any invalid input, the tool should raise a validation error
    before attempting execution.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = NLPCategorizationTool()
    
    # Invalid input should raise validation error
    with pytest.raises(MCPToolValidationError):
        tool.execute(description=invalid_description)


@given(valid_chart_data(), st.sampled_from(['bar', 'pie', 'line', 'scatter']))
@settings(max_examples=100)
def test_visualization_tool_input_validation_valid(data, chart_type):
    """
    Property 31: MCP tool input/output validation (visualization)
    
    For any valid visualization input, the tool should validate and
    execute successfully.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = VisualizationTool()
    
    # Valid input should pass validation
    result = tool.execute(data=data, chart_type=chart_type)
    
    # Output should be validated
    assert 'chart_data' in result
    assert 'chart_type' in result
    assert 'generated_at' in result
    assert isinstance(result['chart_data'], str)
    assert result['chart_type'] == chart_type
    assert isinstance(result['generated_at'], datetime)



@given(st.sampled_from(['bar', 'pie', 'line', 'scatter']))
@settings(max_examples=50)
def test_visualization_tool_input_validation_invalid_data(chart_type):
    """
    Property 31: MCP tool input/output validation (invalid data)
    
    For any invalid visualization data (empty dict), the tool should
    raise a validation error.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = VisualizationTool()
    
    # Empty data should raise validation error
    with pytest.raises(MCPToolValidationError):
        tool.execute(data={}, chart_type=chart_type)


@given(valid_chart_data())
@settings(max_examples=50)
def test_visualization_tool_input_validation_invalid_chart_type(data):
    """
    Property 31: MCP tool input/output validation (invalid chart type)
    
    For any invalid chart type, the tool should raise a validation error.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = VisualizationTool()
    
    # Invalid chart type should raise validation error
    with pytest.raises(MCPToolValidationError):
        tool.execute(data=data, chart_type='invalid_type')


@given(st.data())
@settings(max_examples=100)
def test_calculator_tool_input_validation_valid(data):
    """
    Property 31: MCP tool input/output validation (calculator)
    
    For any valid calculator input, the tool should validate and
    execute successfully.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = CalculatorTool()
    
    # Choose operation first
    operation = data.draw(st.sampled_from(['sum', 'average', 'percentage', 'savings', 'projection']))
    
    # Generate appropriate number of values based on operation
    if operation in ['percentage', 'savings']:
        # These operations require at least 2 values
        values = data.draw(st.lists(
            st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False),
            min_size=2, max_size=10
        ))
    else:
        # Other operations work with any number of values
        values = data.draw(valid_calculator_values())
    
    # Valid input should pass validation
    result = tool.execute(operation=operation, values=values)
    
    # Output should be validated
    assert 'result' in result
    assert 'operation' in result
    assert 'inputs' in result
    assert isinstance(result['result'], float)
    assert result['operation'] == operation
    assert result['inputs'] == values


@given(st.sampled_from(['sum', 'average', 'projection']))
@settings(max_examples=50)
def test_calculator_tool_input_validation_invalid_values(operation):
    """
    Property 31: MCP tool input/output validation (invalid values)
    
    For any invalid calculator values (empty list), the tool should
    raise a validation error.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = CalculatorTool()
    
    # Empty values should raise validation error
    with pytest.raises(MCPToolValidationError):
        tool.execute(operation=operation, values=[])



@given(valid_calculator_values())
@settings(max_examples=50)
def test_calculator_tool_input_validation_invalid_operation(values):
    """
    Property 31: MCP tool input/output validation (invalid operation)
    
    For any invalid calculator operation, the tool should raise a
    validation error.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = CalculatorTool()
    
    # Invalid operation should raise validation error
    with pytest.raises(MCPToolValidationError):
        tool.execute(operation='invalid_op', values=values)


@given(valid_description())
@settings(max_examples=100)
def test_tool_output_validation_enforced(description):
    """
    Property 31: MCP tool input/output validation (output validation)
    
    For any tool execution, the output should be validated before
    being returned to the caller.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = NLPCategorizationTool()
    
    # Mock _execute to return invalid output
    def mock_invalid_output(**kwargs):
        return {
            'category': 'InvalidCategory',  # Not a valid TransactionCategory
            'confidence_score': 1.5  # Out of range
        }
    
    tool._execute = mock_invalid_output
    
    # Should raise validation error for invalid output
    with pytest.raises(MCPToolValidationError) as exc_info:
        tool.execute(description=description)
    
    # Error should indicate output validation failure
    assert 'output' in str(exc_info.value).lower()


@given(valid_chart_data(), st.sampled_from(['bar', 'pie', 'line', 'scatter']))
@settings(max_examples=50)
def test_tool_output_structure_validated(data, chart_type):
    """
    Property 31: MCP tool input/output validation (output structure)
    
    For any tool output, all required fields should be present and
    properly typed.
    
    Feature: smart-budget-advisor, Property 31: MCP tool input/output validation
    Validates: Requirements 10.5
    """
    tool = VisualizationTool()
    
    # Mock _execute to return incomplete output
    def mock_incomplete_output(**kwargs):
        return {
            'chart_data': 'some data',
            # Missing 'chart_type' and 'generated_at'
        }
    
    tool._execute = mock_incomplete_output
    
    # Should raise validation error for incomplete output
    with pytest.raises(MCPToolValidationError):
        tool.execute(data=data, chart_type=chart_type)
