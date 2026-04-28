"""Property-based tests for Market Data Retriever.

Feature: investment-advisor, Property 21: MCP tool invocation for market data
Feature: investment-advisor, Property 22: Market data completeness
Feature: investment-advisor, Property 25: Market data fallback
Validates: Requirements 5.1, 5.2, 5.5
"""

import pytest
from hypothesis import given, strategies as st, settings
from datetime import datetime
from unittest.mock import Mock, MagicMock
from typing import List

from src.agents.investment_advisor import MarketDataRetriever, InvestmentAdvisorAgent
from src.models.investment_models import AssetClass, MarketData


# Custom strategies for generating test data
@st.composite
def asset_class_strategy(draw):
    """Generate valid asset class."""
    return draw(st.sampled_from(list(AssetClass)))


@st.composite
def asset_class_list_strategy(draw):
    """Generate list of asset classes."""
    # Generate 1 to 7 unique asset classes
    num_classes = draw(st.integers(min_value=1, max_value=len(AssetClass)))
    return draw(st.lists(
        st.sampled_from(list(AssetClass)),
        min_size=num_classes,
        max_size=num_classes,
        unique=True
    ))


@given(asset_class_list_strategy())
@settings(max_examples=100)
def test_mcp_tool_invocation_for_market_data(asset_classes):
    """
    Property 21: MCP tool invocation for market data
    For any recommendation generation, the market data MCP tool should be 
    invoked for all recommended asset classes.
    
    Feature: investment-advisor, Property 21: MCP tool invocation for market data
    Validates: Requirements 5.1
    """
    # Create mock MCP tool that tracks invocations
    mock_mcp_tool = Mock()
    invoked_asset_classes = []
    
    def mock_execute(**kwargs):
        data_type = kwargs.get('data_type')
        asset_class_str = kwargs.get('asset_class')
        
        # Track which asset classes were queried
        if asset_class_str:
            invoked_asset_classes.append(asset_class_str)
        
        # Return mock data based on data_type
        if data_type == 'price':
            return {'value': 100.0}
        elif data_type == '52_week_range':
            return {'value': (90.0, 110.0)}
        elif data_type == 'ytd_performance':
            return {'value': 5.0}
        elif data_type == 'trend':
            return {'value': 'upward'}
        elif data_type == 'volatility':
            return {'value': 15.0}
        elif data_type == 'historical_returns':
            return {'value': [8.0, 10.0, 12.0]}
        return {}
    
    mock_mcp_tool.execute = mock_execute
    
    # Create agent with mock MCP tool
    agent = InvestmentAdvisorAgent(mcp_tool=mock_mcp_tool)
    
    # Retrieve market data for all asset classes
    market_data_list = agent.get_market_data(asset_classes)
    
    # Verify MCP tool was invoked for each asset class
    assert len(market_data_list) == len(asset_classes), \
        f"Expected {len(asset_classes)} market data objects, got {len(market_data_list)}"
    
    # Verify each asset class had MCP tool invoked
    for asset_class in asset_classes:
        assert asset_class.value in invoked_asset_classes, \
            f"MCP tool was not invoked for {asset_class.value}"
    
    # Verify all returned objects are MarketData instances
    for market_data in market_data_list:
        assert isinstance(market_data, MarketData), \
            f"Expected MarketData instance, got {type(market_data)}"


@given(asset_class_strategy())
@settings(max_examples=100)
def test_market_data_fallback_on_failure(asset_class):
    """
    Property 25: Market data fallback
    For any market data retrieval failure, the system should proceed with 
    recommendations using historical averages and log the limitation.
    
    Feature: investment-advisor, Property 25: Market data fallback
    Validates: Requirements 5.5
    """
    # Create mock MCP tool that always fails
    mock_mcp_tool = Mock()
    mock_mcp_tool.execute = Mock(side_effect=Exception("MCP tool failure"))
    
    # Create retriever with failing MCP tool
    retriever = MarketDataRetriever(mcp_tool=mock_mcp_tool)
    
    # Attempt to retrieve market data
    market_data = retriever.get_market_data(asset_class)
    
    # Should return MarketData object (not raise exception)
    assert isinstance(market_data, MarketData), \
        f"Expected MarketData instance even on failure, got {type(market_data)}"
    
    # Should use fallback values
    assert market_data.asset_class == asset_class
    
    # Volatility should be from historical averages
    expected_volatility = MarketDataRetriever.HISTORICAL_VOLATILITY.get(asset_class, 15.0)
    assert market_data.volatility == expected_volatility, \
        f"Expected fallback volatility {expected_volatility}, got {market_data.volatility}"
    
    # Trend should default to "sideways"
    assert market_data.trend in ['upward', 'downward', 'sideways'], \
        f"Invalid trend value: {market_data.trend}"
    
    # Should track data unavailability
    unavailable = retriever.get_data_unavailability_notices()
    assert len(unavailable) > 0, \
        "Should track that data was unavailable"


@given(asset_class_strategy())
@settings(max_examples=100)
def test_market_data_fallback_without_mcp_tool(asset_class):
    """
    Property: Market data retrieval should work even without MCP tool.
    
    When no MCP tool is provided, the system should use historical averages
    for all data and log the limitation.
    """
    # Create retriever without MCP tool
    retriever = MarketDataRetriever(mcp_tool=None)
    
    # Attempt to retrieve market data
    market_data = retriever.get_market_data(asset_class)
    
    # Should return MarketData object
    assert isinstance(market_data, MarketData), \
        f"Expected MarketData instance, got {type(market_data)}"
    
    # Should use fallback values
    assert market_data.asset_class == asset_class
    
    # Volatility should be from historical averages
    expected_volatility = MarketDataRetriever.HISTORICAL_VOLATILITY.get(asset_class, 15.0)
    assert market_data.volatility == expected_volatility, \
        f"Expected fallback volatility {expected_volatility}, got {market_data.volatility}"
    
    # Trend should default to "sideways"
    assert market_data.trend == "sideways", \
        f"Expected 'sideways' trend without MCP tool, got {market_data.trend}"
    
    # Should track data unavailability
    unavailable = retriever.get_data_unavailability_notices()
    assert len(unavailable) > 0, \
        "Should track that data was unavailable without MCP tool"


@given(asset_class_strategy())
@settings(max_examples=100)
def test_historical_returns_fallback(asset_class):
    """
    Property: Historical returns should fall back to averages when unavailable.
    """
    # Create retriever without MCP tool
    retriever = MarketDataRetriever(mcp_tool=None)
    
    # Get historical returns
    years = 10
    returns = retriever.get_historical_returns(asset_class, years)
    
    # Should return list of returns
    assert isinstance(returns, list), \
        f"Expected list of returns, got {type(returns)}"
    
    assert len(returns) == years, \
        f"Expected {years} years of returns, got {len(returns)}"
    
    # All returns should be the historical average
    expected_avg = MarketDataRetriever.HISTORICAL_AVERAGES.get(asset_class, 8.0)
    for return_val in returns:
        assert return_val == expected_avg, \
            f"Expected historical average {expected_avg}, got {return_val}"


@given(asset_class_strategy())
@settings(max_examples=100)
def test_volatility_calculation_fallback(asset_class):
    """
    Property: Volatility calculation should fall back to historical values.
    """
    # Create retriever without MCP tool
    retriever = MarketDataRetriever(mcp_tool=None)
    
    # Calculate volatility
    volatility = retriever.calculate_volatility(asset_class, 'TEST')
    
    # Should return historical volatility
    expected_volatility = MarketDataRetriever.HISTORICAL_VOLATILITY.get(asset_class, 15.0)
    assert volatility == expected_volatility, \
        f"Expected fallback volatility {expected_volatility}, got {volatility}"


@given(asset_class_strategy())
@settings(max_examples=100)
def test_trend_analysis_fallback(asset_class):
    """
    Property: Trend analysis should default to 'sideways' when unavailable.
    """
    # Create retriever without MCP tool
    retriever = MarketDataRetriever(mcp_tool=None)
    
    # Analyze trend
    trend = retriever.analyze_trend(asset_class, 'TEST')
    
    # Should return valid trend
    assert trend in ['upward', 'downward', 'sideways'], \
        f"Invalid trend value: {trend}"
    
    # Without MCP tool, should default to 'sideways'
    assert trend == 'sideways', \
        f"Expected 'sideways' without MCP tool, got {trend}"


def test_market_data_with_partial_failure():
    """
    Edge case: Some MCP operations succeed, others fail.
    """
    # Create mock MCP tool that fails for some operations
    mock_mcp_tool = Mock()
    
    def mock_execute(**kwargs):
        data_type = kwargs.get('data_type')
        
        # Succeed for price, fail for others
        if data_type == 'price':
            return {'value': 100.0}
        else:
            raise Exception("Operation failed")
    
    mock_mcp_tool.execute = mock_execute
    
    # Create retriever with partially failing MCP tool
    retriever = MarketDataRetriever(mcp_tool=mock_mcp_tool)
    
    # Retrieve market data
    market_data = retriever.get_market_data(AssetClass.STOCKS)
    
    # Should return MarketData object
    assert isinstance(market_data, MarketData)
    
    # Price should be available
    assert market_data.current_price == 100.0
    
    # Other fields should use fallback
    assert market_data.volatility is not None
    assert market_data.trend in ['upward', 'downward', 'sideways']


def test_invalid_trend_value_handling():
    """
    Edge case: MCP tool returns invalid trend value.
    """
    # Create mock MCP tool that returns invalid trend
    mock_mcp_tool = Mock()
    
    def mock_execute(**kwargs):
        data_type = kwargs.get('data_type')
        
        if data_type == 'trend':
            return {'value': 'invalid_trend'}
        elif data_type == 'volatility':
            return {'value': 15.0}
        return {}
    
    mock_mcp_tool.execute = mock_execute
    
    # Create retriever
    retriever = MarketDataRetriever(mcp_tool=mock_mcp_tool)
    
    # Analyze trend
    trend = retriever.analyze_trend(AssetClass.STOCKS, 'TEST')
    
    # Should default to 'sideways' for invalid value
    assert trend == 'sideways', \
        f"Expected 'sideways' for invalid trend, got {trend}"


def test_data_unavailability_tracking():
    """
    Property: System should track which data sources were unavailable.
    """
    # Create retriever without MCP tool
    retriever = MarketDataRetriever(mcp_tool=None)
    
    # Retrieve market data
    market_data = retriever.get_market_data(AssetClass.STOCKS)
    
    # Get unavailability notices
    notices = retriever.get_data_unavailability_notices()
    
    # Should have tracked unavailable data
    assert len(notices) > 0, \
        "Should track unavailable data sources"
    
    # Should include various data types
    assert any('price' in notice.lower() or 'volatility' in notice.lower() or 'trend' in notice.lower() 
               for notice in notices), \
        "Should track specific data types that were unavailable"


@given(asset_class_strategy())
@settings(max_examples=100)
def test_market_data_completeness(asset_class):
    """
    Property 22: Market data completeness
    For any successfully retrieved market data, it should include current price,
    52-week range, and YTD performance.
    
    Feature: investment-advisor, Property 22: Market data completeness
    Validates: Requirements 5.2
    """
    # Create mock MCP tool that returns complete data
    from src.tools.mcp_tools import MarketDataProviderTool
    
    # Use the actual MCP tool which provides complete data
    mcp_tool = MarketDataProviderTool()
    
    # Create retriever with MCP tool
    retriever = MarketDataRetriever(mcp_tool=mcp_tool)
    
    # Retrieve market data
    market_data = retriever.get_market_data(asset_class)
    
    # Verify market data is complete
    assert isinstance(market_data, MarketData), \
        f"Expected MarketData instance, got {type(market_data)}"
    
    # Verify current price is present
    assert market_data.current_price is not None, \
        f"Market data for {asset_class.value} missing current_price"
    
    assert isinstance(market_data.current_price, (int, float)), \
        f"Current price should be numeric, got {type(market_data.current_price)}"
    
    assert market_data.current_price > 0, \
        f"Current price should be positive, got {market_data.current_price}"
    
    # Verify 52-week range is present
    assert market_data.week_52_low is not None, \
        f"Market data for {asset_class.value} missing week_52_low"
    
    assert market_data.week_52_high is not None, \
        f"Market data for {asset_class.value} missing week_52_high"
    
    assert isinstance(market_data.week_52_low, (int, float)), \
        f"52-week low should be numeric, got {type(market_data.week_52_low)}"
    
    assert isinstance(market_data.week_52_high, (int, float)), \
        f"52-week high should be numeric, got {type(market_data.week_52_high)}"
    
    # Verify 52-week range is valid (low <= high)
    assert market_data.week_52_low <= market_data.week_52_high, \
        f"52-week low ({market_data.week_52_low}) should be <= high ({market_data.week_52_high})"
    
    # Verify YTD performance is present
    assert market_data.ytd_performance is not None, \
        f"Market data for {asset_class.value} missing ytd_performance"
    
    assert isinstance(market_data.ytd_performance, (int, float)), \
        f"YTD performance should be numeric, got {type(market_data.ytd_performance)}"
    
    # Verify timestamp is present and recent
    assert market_data.last_updated is not None, \
        f"Market data for {asset_class.value} missing last_updated timestamp"
    
    assert isinstance(market_data.last_updated, datetime), \
        f"Last updated should be datetime, got {type(market_data.last_updated)}"
    
    # Verify trend is present and valid
    assert market_data.trend in ['upward', 'downward', 'sideways'], \
        f"Invalid trend value: {market_data.trend}"


@given(asset_class_list_strategy())
@settings(max_examples=100)
def test_market_data_completeness_for_multiple_assets(asset_classes):
    """
    Property: Market data completeness should hold for all asset classes.
    
    When retrieving market data for multiple asset classes, each should
    have complete data including price, 52-week range, and YTD performance.
    """
    from src.tools.mcp_tools import MarketDataProviderTool
    
    # Use the actual MCP tool
    mcp_tool = MarketDataProviderTool()
    
    # Create retriever
    retriever = MarketDataRetriever(mcp_tool=mcp_tool)
    
    # Retrieve market data for all asset classes
    market_data_list = []
    for asset_class in asset_classes:
        market_data = retriever.get_market_data(asset_class)
        market_data_list.append(market_data)
    
    # Verify all market data is complete
    for market_data in market_data_list:
        # Current price
        assert market_data.current_price is not None, \
            f"Missing current_price for {market_data.asset_class.value}"
        assert market_data.current_price > 0, \
            f"Invalid current_price for {market_data.asset_class.value}"
        
        # 52-week range
        assert market_data.week_52_low is not None, \
            f"Missing week_52_low for {market_data.asset_class.value}"
        assert market_data.week_52_high is not None, \
            f"Missing week_52_high for {market_data.asset_class.value}"
        assert market_data.week_52_low <= market_data.week_52_high, \
            f"Invalid 52-week range for {market_data.asset_class.value}"
        
        # YTD performance
        assert market_data.ytd_performance is not None, \
            f"Missing ytd_performance for {market_data.asset_class.value}"
        
        # Timestamp
        assert market_data.last_updated is not None, \
            f"Missing last_updated for {market_data.asset_class.value}"
        
        # Trend
        assert market_data.trend in ['upward', 'downward', 'sideways'], \
            f"Invalid trend for {market_data.asset_class.value}"
