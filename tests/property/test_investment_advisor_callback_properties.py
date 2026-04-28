"""Property-based tests for Investment Advisor callback monitoring."""

import tempfile
import json
from pathlib import Path
from datetime import datetime
from hypothesis import given, settings, strategies as st
from src.utils.callback_monitor import CallbackMonitor
from src.models.investment_models import (
    InvestmentProfile,
    RiskProfile,
    InvestmentGoal,
    AssetClass,
)


# Strategies for generating test data
def agent_name_strategy():
    """Generate agent names."""
    return st.sampled_from([
        "InvestmentAdvisorAgent",
        "Investment Advisor",
        "investment_advisor",
    ])


def investment_profile_strategy():
    """Generate investment profiles as input dictionaries."""
    return st.fixed_dictionaries({
        'risk_tolerance': st.sampled_from([r.value for r in RiskProfile]),
        'investment_horizon_years': st.integers(min_value=1, max_value=40),
        'investment_goals': st.lists(
            st.sampled_from([g.value for g in InvestmentGoal]),
            min_size=1,
            max_size=3
        ),
        'monthly_income': st.floats(min_value=1000, max_value=50000),
        'current_emergency_fund': st.floats(min_value=0, max_value=100000),
        'tax_bracket': st.sampled_from(['low', 'medium', 'high', None]),
    })


def duration_strategy():
    """Generate execution durations in seconds."""
    return st.floats(min_value=0.1, max_value=300.0)


def risk_profile_strategy():
    """Generate risk profiles."""
    return st.sampled_from([r.value for r in RiskProfile])


def allocation_strategy():
    """Generate portfolio allocations."""
    # Generate allocations that sum to 100%
    num_assets = st.integers(min_value=4, max_value=7).example()
    percentages = []
    remaining = 100.0
    
    for i in range(num_assets - 1):
        pct = st.floats(min_value=5.0, max_value=remaining - (num_assets - i - 1) * 5.0).example()
        percentages.append(pct)
        remaining -= pct
    
    percentages.append(remaining)
    
    asset_classes = st.lists(
        st.sampled_from([a.value for a in AssetClass]),
        min_size=num_assets,
        max_size=num_assets,
        unique=True
    ).example()
    
    return dict(zip(asset_classes, percentages))


def error_strategy():
    """Generate error information."""
    return st.fixed_dictionaries({
        'error_type': st.sampled_from([
            'ValueError',
            'RuntimeError',
            'KeyError',
            'ValidationError',
            'MCPToolError',
        ]),
        'error_message': st.text(min_size=10, max_size=100),
        'context': st.dictionaries(
            st.text(min_size=1, max_size=20),
            st.text(min_size=1, max_size=50),
            min_size=0,
            max_size=3
        ),
    })


# Property 61: Agent start callback
@given(agent_name_strategy(), investment_profile_strategy())
@settings(max_examples=100)
def test_agent_start_callback_invocation(agent_name, profile_inputs):
    """
    Property 61: Agent start callback
    
    For any Investment Advisor Agent execution, a callback should be invoked
    at start logging agent name, timestamp, and input parameters.
    
    Feature: investment-advisor, Property 61: Agent start callback
    Validates: Requirements 13.1
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent_activities.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke on_agent_start
        monitor.on_agent_start(agent_name, profile_inputs)
        
        # Verify log entry was created
        logs = monitor.get_logs()
        assert len(logs) == 1
        
        log_entry = logs[0]
        assert log_entry['event_type'] == 'agent_start'
        assert log_entry['agent_name'] == agent_name
        assert 'timestamp' in log_entry
        assert log_entry['inputs'] == profile_inputs
        
        # Verify timestamp is valid ISO format
        timestamp = datetime.fromisoformat(log_entry['timestamp'])
        assert isinstance(timestamp, datetime)
        
        # Verify log file was written
        assert log_file.exists()
        with open(log_file, 'r') as f:
            file_content = f.read()
            assert agent_name in file_content
            assert 'agent_start' in file_content


# Property 65: Agent completion callback
@given(agent_name_strategy(), duration_strategy())
@settings(max_examples=100)
def test_agent_complete_callback_invocation(agent_name, duration):
    """
    Property 65: Agent completion callback
    
    For any Investment Advisor Agent completion, a callback should be invoked
    logging completion status and execution duration.
    
    Feature: investment-advisor, Property 65: Agent completion callback
    Validates: Requirements 13.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent_activities.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke on_agent_complete
        monitor.on_agent_complete(agent_name, duration)
        
        # Verify log entry was created
        logs = monitor.get_logs()
        assert len(logs) == 1
        
        log_entry = logs[0]
        assert log_entry['event_type'] == 'agent_complete'
        assert log_entry['agent_name'] == agent_name
        assert 'timestamp' in log_entry
        assert log_entry['duration_seconds'] == duration
        
        # Verify timestamp is valid ISO format
        timestamp = datetime.fromisoformat(log_entry['timestamp'])
        assert isinstance(timestamp, datetime)
        
        # Verify log file was written
        assert log_file.exists()
        with open(log_file, 'r') as f:
            file_content = f.read()
            assert agent_name in file_content
            assert 'agent_complete' in file_content


# Test full agent lifecycle
@given(
    agent_name_strategy(),
    investment_profile_strategy(),
    duration_strategy()
)
@settings(max_examples=100)
def test_full_agent_lifecycle_callbacks(agent_name, profile_inputs, duration):
    """
    Test that both start and complete callbacks work together.
    
    For any agent execution, both start and complete callbacks should be
    invoked and logged in sequence.
    
    Feature: investment-advisor, Property 61 & 65: Agent lifecycle callbacks
    Validates: Requirements 13.1, 13.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent_activities.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Simulate full agent lifecycle
        monitor.on_agent_start(agent_name, profile_inputs)
        monitor.on_agent_complete(agent_name, duration)
        
        # Verify both log entries were created
        logs = monitor.get_logs()
        assert len(logs) == 2
        
        # Verify start log
        start_log = logs[0]
        assert start_log['event_type'] == 'agent_start'
        assert start_log['agent_name'] == agent_name
        assert start_log['inputs'] == profile_inputs
        
        # Verify complete log
        complete_log = logs[1]
        assert complete_log['event_type'] == 'agent_complete'
        assert complete_log['agent_name'] == agent_name
        assert complete_log['duration_seconds'] == duration
        
        # Verify timestamps are in order
        start_time = datetime.fromisoformat(start_log['timestamp'])
        complete_time = datetime.fromisoformat(complete_log['timestamp'])
        assert start_time <= complete_time
        
        # Verify log file contains both entries
        assert log_file.exists()
        with open(log_file, 'r') as f:
            lines = f.readlines()
            assert len(lines) == 2
            
            # Parse and verify each line
            start_entry = json.loads(lines[0])
            assert start_entry['event_type'] == 'agent_start'
            
            complete_entry = json.loads(lines[1])
            assert complete_entry['event_type'] == 'agent_complete'


# Test error callback
@given(agent_name_strategy(), error_strategy())
@settings(max_examples=100)
def test_agent_error_callback_invocation(agent_name, error_info):
    """
    Property 64: Error callback
    
    For any error occurrence, a callback should be invoked logging
    error type, message, and context.
    
    Feature: investment-advisor, Property 64: Error callback
    Validates: Requirements 13.4
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent_activities.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Create an exception - map error types to actual exception classes
        error_type_map = {
            'ValueError': ValueError,
            'RuntimeError': RuntimeError,
            'KeyError': KeyError,
            'ValidationError': ValueError,  # Use ValueError as fallback
            'MCPToolError': RuntimeError,  # Use RuntimeError as fallback
        }
        error_class = error_type_map.get(error_info['error_type'], RuntimeError)
        error = error_class(error_info['error_message'])
        
        # Invoke on_agent_error
        monitor.on_agent_error(agent_name, error)
        
        # Verify log entry was created
        logs = monitor.get_logs()
        assert len(logs) == 1
        
        log_entry = logs[0]
        assert log_entry['event_type'] == 'agent_error'
        assert log_entry['agent_name'] == agent_name
        assert 'timestamp' in log_entry
        # The error_type in the log should match the actual exception class name
        assert log_entry['error_type'] == type(error).__name__
        # The error_message should match str(error) since different exceptions format differently
        assert log_entry['error_message'] == str(error)
        assert 'stack_trace' in log_entry
        
        # Verify log file was written
        assert log_file.exists()
        with open(log_file, 'r') as f:
            file_content = f.read()
            assert agent_name in file_content
            assert 'agent_error' in file_content
