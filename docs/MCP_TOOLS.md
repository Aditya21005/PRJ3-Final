# MCP Tools Configuration Guide

## Overview

The Smart Budget Advisor uses Model Context Protocol (MCP) tools to extend agent capabilities with external services. MCP tools provide standardized interfaces for natural language processing, data visualization, and financial calculations.

## Available MCP Tools

### 1. NLP Categorization Tool

**Purpose**: Analyzes transaction descriptions using natural language processing to automatically categorize expenses.

**Configuration**:
```python
{
    "tool_name": "nlp_categorization",
    "endpoint": "http://localhost:8001/categorize",
    "timeout": 5000,  # milliseconds
    "retry_attempts": 1,
    "fallback_category": "Uncategorized"
}
```

**Input Schema**:
```json
{
    "description": "string",
    "merchant": "string (optional)",
    "amount": "float (optional)"
}
```

**Output Schema**:
```json
{
    "category": "TransactionCategory",
    "confidence_score": "float (0.0-1.0)",
    "reasoning": "string (optional)"
}
```

**Usage Example**:
```python
from src.tools.mcp_tools import NLPCategorizationTool

tool = NLPCategorizationTool()
result = tool.invoke({
    "description": "Starbucks Coffee - Morning Latte",
    "merchant": "Starbucks",
    "amount": 5.75
})
# Returns: {"category": "Dining", "confidence_score": 0.95}
```

**Supported Categories**:
- Groceries
- Dining
- Transportation
- Utilities
- Entertainment
- Healthcare
- Shopping
- Housing
- Income
- Uncategorized

**Error Handling**:
- On timeout: Retries once, then falls back to "Uncategorized" with confidence 0.0
- On invalid response: Logs error and returns "Uncategorized"
- On connection failure: Attempts fallback to rule-based categorization

---

### 2. Visualization Tool

**Purpose**: Generates charts and visualizations for spending trends, category breakdowns, and anomaly detection.

**Configuration**:
```python
{
    "tool_name": "visualization",
    "endpoint": "http://localhost:8002/visualize",
    "timeout": 10000,  # milliseconds
    "retry_attempts": 1,
    "output_format": "png"  # or "svg", "html"
}
```

**Input Schema**:
```json
{
    "chart_type": "bar|pie|line|scatter",
    "data": {
        "labels": ["string"],
        "values": ["float"],
        "colors": ["string (optional)"]
    },
    "title": "string",
    "x_label": "string (optional)",
    "y_label": "string (optional)"
}
```

**Output Schema**:
```json
{
    "chart_url": "string",
    "chart_data": "base64_encoded_image",
    "format": "png|svg|html"
}
```

**Usage Example**:
```python
from src.tools.mcp_tools import VisualizationTool

tool = VisualizationTool()
result = tool.invoke({
    "chart_type": "pie",
    "data": {
        "labels": ["Groceries", "Dining", "Transportation"],
        "values": [450.50, 235.80, 150.00]
    },
    "title": "Spending by Category - March 2024"
})
# Returns: {"chart_url": "...", "format": "png"}
```

**Supported Chart Types**:
- **Bar Chart**: Category comparisons, monthly trends
- **Pie Chart**: Category distribution, percentage breakdowns
- **Line Chart**: Time series, spending trends over time
- **Scatter Plot**: Anomaly detection visualization

**Error Handling**:
- On timeout: Retries once, then returns None
- On invalid data: Validates input and returns error details
- On generation failure: Logs error and continues without visualization

---

### 3. Calculator Tool

**Purpose**: Performs complex financial calculations including savings projections, budget limits, and forecasting.

**Configuration**:
```python
{
    "tool_name": "calculator",
    "endpoint": "http://localhost:8003/calculate",
    "timeout": 3000,  # milliseconds
    "retry_attempts": 1,
    "precision": 2  # decimal places
}
```

**Input Schema**:
```json
{
    "operation": "savings|budget_limit|forecast|average|percentage",
    "parameters": {
        "current_spending": "float",
        "target_reduction": "float (optional)",
        "historical_data": ["float (optional)"],
        "months": "int (optional)"
    }
}
```

**Output Schema**:
```json
{
    "result": "float",
    "breakdown": {
        "key": "value"
    },
    "confidence": "float (0.0-1.0)"
}
```

**Usage Example**:
```python
from src.tools.mcp_tools import CalculatorTool

tool = CalculatorTool()
result = tool.invoke({
    "operation": "savings",
    "parameters": {
        "current_spending": 500.00,
        "target_reduction": 0.15  # 15% reduction
    }
})
# Returns: {"result": 75.00, "breakdown": {...}}
```

**Supported Operations**:
- **savings**: Calculate potential savings from spending reduction
- **budget_limit**: Recommend budget limits based on historical data
- **forecast**: Project future expenses using trend analysis
- **average**: Calculate moving averages for smoothing
- **percentage**: Calculate percentage changes and deviations

**Error Handling**:
- On timeout: Retries once, then uses fallback calculation
- On invalid parameters: Returns error with parameter requirements
- On calculation error: Logs error and returns None

---

## MCP Tool Setup

### Local Development

For local development, you can run mock MCP servers:

```bash
# Start all MCP tool servers
python scripts/start_mcp_servers.py

# Or start individually
python scripts/mock_nlp_server.py --port 8001
python scripts/mock_viz_server.py --port 8002
python scripts/mock_calc_server.py --port 8003
```

### Production Configuration

Update `config/config.py` with production endpoints:

```python
MCP_TOOLS = {
    "nlp_categorization": {
        "endpoint": "https://api.example.com/nlp/categorize",
        "api_key": os.getenv("NLP_API_KEY"),
        "timeout": 5000
    },
    "visualization": {
        "endpoint": "https://api.example.com/viz/generate",
        "api_key": os.getenv("VIZ_API_KEY"),
        "timeout": 10000
    },
    "calculator": {
        "endpoint": "https://api.example.com/calc/compute",
        "api_key": os.getenv("CALC_API_KEY"),
        "timeout": 3000
    }
}
```

### Environment Variables

Set the following environment variables:

```bash
# API Keys
export NLP_API_KEY="your_nlp_api_key"
export VIZ_API_KEY="your_viz_api_key"
export CALC_API_KEY="your_calc_api_key"

# Endpoints (optional, defaults to localhost)
export NLP_ENDPOINT="http://localhost:8001"
export VIZ_ENDPOINT="http://localhost:8002"
export CALC_ENDPOINT="http://localhost:8003"
```

---

## Testing MCP Tools

### Unit Tests

Test individual MCP tools:

```bash
pytest tests/unit/test_mcp_tools.py -v
```

### Integration Tests

Test MCP tools with agents:

```bash
pytest tests/integration/test_mcp_integration.py -v
```

### Manual Testing

Use the MCP tool CLI:

```bash
# Test NLP categorization
python -m src.tools.mcp_tools categorize "Starbucks Coffee"

# Test visualization
python -m src.tools.mcp_tools visualize --type pie --data data.json

# Test calculator
python -m src.tools.mcp_tools calculate --operation savings --spending 500
```

---

## Troubleshooting

### Common Issues

**1. Connection Timeout**
- Check if MCP server is running
- Verify endpoint URL in configuration
- Increase timeout value if needed

**2. Invalid Response**
- Validate input schema matches expected format
- Check server logs for errors
- Verify API version compatibility

**3. Authentication Errors**
- Ensure API keys are set correctly
- Check key permissions and quotas
- Verify endpoint requires authentication

**4. Rate Limiting**
- Implement exponential backoff
- Cache results when possible
- Consider upgrading API tier

### Debug Mode

Enable debug logging for MCP tools:

```python
import logging
logging.getLogger('src.tools.mcp_tools').setLevel(logging.DEBUG)
```

Or via CLI:

```bash
smart-budget-advisor data.csv --verbose --debug-mcp
```

---

## Best Practices

1. **Always validate input** before sending to MCP tools
2. **Implement retry logic** for transient failures
3. **Use fallback strategies** when tools are unavailable
4. **Cache results** to reduce API calls
5. **Monitor tool performance** and set appropriate timeouts
6. **Log all tool invocations** for debugging and auditing
7. **Test with mock servers** before using production endpoints
8. **Handle errors gracefully** without breaking the workflow

---

## Future Enhancements

Planned MCP tool additions:
- **Currency Conversion Tool**: Real-time exchange rates
- **Merchant Enrichment Tool**: Additional merchant metadata
- **Fraud Detection Tool**: Advanced anomaly detection
- **Budget Optimization Tool**: AI-powered budget recommendations
- **Report Generation Tool**: Custom report templates
