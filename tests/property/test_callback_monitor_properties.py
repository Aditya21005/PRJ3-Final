"""Property-based tests for CallbackMonitor.

Feature: smart-budget-advisor
Validates callback invocation and log persistence properties.
"""

import pytest
from hypothesis import given, strategies as st, settings
from pathlib import Path
import tempfile
import json
import time

from src.utils.callback_monitor import CallbackMonitor


# Custom strategies for generating test data
@st.composite
def agent_name_strategy(draw):
    """Generate valid agent names."""
    return draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='_-'
    )))


@st.composite
def agent_inputs_strategy(draw):
    """Generate agent input dictionaries."""
    num_keys = draw(st.integers(min_value=0, max_value=5))
    inputs = {}
    for _ in range(num_keys):
        key = draw(st.text(min_size=1, max_size=20))
        value = draw(st.one_of(
            st.integers(),
            st.floats(allow_nan=False, allow_infinity=False),
            st.text(max_size=100),
            st.booleans()
        ))
        inputs[key] = value
    return inputs


@st.composite
def agent_output_strategy(draw):
    """Generate agent output data."""
    return draw(st.one_of(
        st.integers(),
        st.floats(allow_nan=False, allow_infinity=False),
        st.text(max_size=200),
        st.booleans(),
        st.lists(st.integers(), max_size=10),
        st.dictionaries(st.text(min_size=1, max_size=10), st.integers(), max_size=5)
    ))


@st.composite
def duration_strategy(draw):
    """Generate execution duration in seconds."""
    return draw(st.floats(min_value=0.001, max_value=3600.0))


@given(agent_name_strategy(), agent_inputs_strategy())
@settings(max_examples=100)
def test_callback_invocation_on_agent_start(agent_name, inputs):
    """
    Property 25: Callback invocation on agent lifecycle events (start)
    
    For any agent execution, when an agent begins execution,
    the on_agent_start callback should be invoked and logged.
    
    Feature: smart-budget-advisor, Property 25: Callback invocation on agent lifecycle events
    Validates: Requirements 7.1, 7.2, 7.3, 7.4
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke on_agent_start
        monitor.on_agent_start(agent_name, inputs)
        
        # Verify log entry was created
        logs = monitor.get_logs()
        assert len(logs) == 1
        
        log_entry = logs[0]
        assert log_entry["event_type"] == "agent_start"
        assert log_entry["agent_name"] == agent_name
        assert log_entry["inputs"] == inputs
        assert "timestamp" in log_entry


@given(agent_name_strategy(), agent_output_strategy())
@settings(max_examples=100)
def test_callback_invocation_on_agent_output(agent_name, output):
    """
    Property 25: Callback invocation on agent lifecycle events (output)
    
    For any agent execution, when an agent produces intermediate output,
    the on_agent_output callback should be invoked and logged.
    
    Feature: smart-budget-advisor, Property 25: Callback invocation on agent lifecycle events
    Validates: Requirements 7.1, 7.2, 7.3, 7.4
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke on_agent_output
        monitor.on_agent_output(agent_name, output)
        
        # Verify log entry was created
        logs = monitor.get_logs()
        assert len(logs) == 1
        
        log_entry = logs[0]
        assert log_entry["event_type"] == "agent_output"
        assert log_entry["agent_name"] == agent_name
        assert "output" in log_entry
        assert "timestamp" in log_entry


@given(agent_name_strategy(), st.text(min_size=1, max_size=200))
@settings(max_examples=100)
def test_callback_invocation_on_agent_error(agent_name, error_message):
    """
    Property 25: Callback invocation on agent lifecycle events (error)
    
    For any agent execution, when an agent encounters an error,
    the on_agent_error callback should be invoked and logged.
    
    Feature: smart-budget-advisor, Property 25: Callback invocation on agent lifecycle events
    Validates: Requirements 7.1, 7.2, 7.3, 7.4
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Create an exception
        error = ValueError(error_message)
        
        # Invoke on_agent_error
        monitor.on_agent_error(agent_name, error)
        
        # Verify log entry was created
        logs = monitor.get_logs()
        assert len(logs) == 1
        
        log_entry = logs[0]
        assert log_entry["event_type"] == "agent_error"
        assert log_entry["agent_name"] == agent_name
        assert log_entry["error_type"] == "ValueError"
        assert log_entry["error_message"] == error_message
        assert "stack_trace" in log_entry
        assert "timestamp" in log_entry


@given(agent_name_strategy(), duration_strategy())
@settings(max_examples=100)
def test_callback_invocation_on_agent_complete(agent_name, duration):
    """
    Property 25: Callback invocation on agent lifecycle events (complete)
    
    For any agent execution, when an agent completes execution,
    the on_agent_complete callback should be invoked and logged.
    
    Feature: smart-budget-advisor, Property 25: Callback invocation on agent lifecycle events
    Validates: Requirements 7.1, 7.2, 7.3, 7.4
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke on_agent_complete
        monitor.on_agent_complete(agent_name, duration)
        
        # Verify log entry was created
        logs = monitor.get_logs()
        assert len(logs) == 1
        
        log_entry = logs[0]
        assert log_entry["event_type"] == "agent_complete"
        assert log_entry["agent_name"] == agent_name
        assert log_entry["duration_seconds"] == duration
        assert "timestamp" in log_entry


@given(
    agent_name_strategy(),
    agent_inputs_strategy(),
    agent_output_strategy(),
    duration_strategy()
)
@settings(max_examples=100)
def test_callback_invocation_full_lifecycle(agent_name, inputs, output, duration):
    """
    Property 25: Callback invocation on agent lifecycle events (full lifecycle)
    
    For any agent execution, all lifecycle callbacks (start, output, complete)
    should be invoked in order and logged correctly.
    
    Feature: smart-budget-advisor, Property 25: Callback invocation on agent lifecycle events
    Validates: Requirements 7.1, 7.2, 7.3, 7.4
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Simulate full agent lifecycle
        monitor.on_agent_start(agent_name, inputs)
        monitor.on_agent_output(agent_name, output)
        monitor.on_agent_complete(agent_name, duration)
        
        # Verify all log entries were created
        logs = monitor.get_logs()
        assert len(logs) == 3
        
        # Verify order and content
        assert logs[0]["event_type"] == "agent_start"
        assert logs[0]["agent_name"] == agent_name
        assert logs[0]["inputs"] == inputs
        
        assert logs[1]["event_type"] == "agent_output"
        assert logs[1]["agent_name"] == agent_name
        
        assert logs[2]["event_type"] == "agent_complete"
        assert logs[2]["agent_name"] == agent_name
        assert logs[2]["duration_seconds"] == duration
        
        # All should have timestamps
        for log in logs:
            assert "timestamp" in log


@given(
    agent_name_strategy(),
    agent_inputs_strategy(),
    st.text(min_size=1, max_size=200)
)
@settings(max_examples=100)
def test_callback_invocation_lifecycle_with_error(agent_name, inputs, error_message):
    """
    Property 25: Callback invocation on agent lifecycle events (with error)
    
    For any agent execution that encounters an error, callbacks for
    start, error should be invoked and logged correctly.
    
    Feature: smart-budget-advisor, Property 25: Callback invocation on agent lifecycle events
    Validates: Requirements 7.1, 7.2, 7.3, 7.4
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Simulate agent lifecycle with error
        monitor.on_agent_start(agent_name, inputs)
        error = RuntimeError(error_message)
        monitor.on_agent_error(agent_name, error)
        
        # Verify log entries were created
        logs = monitor.get_logs()
        assert len(logs) == 2
        
        # Verify order and content
        assert logs[0]["event_type"] == "agent_start"
        assert logs[0]["agent_name"] == agent_name
        
        assert logs[1]["event_type"] == "agent_error"
        assert logs[1]["agent_name"] == agent_name
        assert logs[1]["error_type"] == "RuntimeError"
        assert logs[1]["error_message"] == error_message


@given(st.lists(
    st.tuples(agent_name_strategy(), agent_inputs_strategy()),
    min_size=1,
    max_size=10
))
@settings(max_examples=50)
def test_callback_invocation_multiple_agents(agent_data_list):
    """
    Property 25: Callback invocation on agent lifecycle events (multiple agents)
    
    For any set of agent executions, callbacks should be invoked
    for each agent independently and all should be logged.
    
    Feature: smart-budget-advisor, Property 25: Callback invocation on agent lifecycle events
    Validates: Requirements 7.1, 7.2, 7.3, 7.4
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke callbacks for multiple agents
        for agent_name, inputs in agent_data_list:
            monitor.on_agent_start(agent_name, inputs)
        
        # Verify all log entries were created
        logs = monitor.get_logs()
        assert len(logs) == len(agent_data_list)
        
        # Verify each agent's log entry
        for i, (agent_name, inputs) in enumerate(agent_data_list):
            assert logs[i]["event_type"] == "agent_start"
            assert logs[i]["agent_name"] == agent_name
            assert logs[i]["inputs"] == inputs



@given(agent_name_strategy(), agent_inputs_strategy())
@settings(max_examples=100)
def test_log_persistence_on_agent_start(agent_name, inputs):
    """
    Property 26: Log persistence
    
    For any callback invocation, a corresponding log entry should be
    written to the persistent log file.
    
    Feature: smart-budget-advisor, Property 26: Log persistence
    Validates: Requirements 7.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke callback
        monitor.on_agent_start(agent_name, inputs)
        
        # Verify log file exists
        assert log_file.exists()
        
        # Read log file and verify entry
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        assert len(lines) == 1
        log_entry = json.loads(lines[0])
        
        assert log_entry["event_type"] == "agent_start"
        assert log_entry["agent_name"] == agent_name
        assert log_entry["inputs"] == inputs
        assert "timestamp" in log_entry


@given(agent_name_strategy(), agent_output_strategy())
@settings(max_examples=100)
def test_log_persistence_on_agent_output(agent_name, output):
    """
    Property 26: Log persistence
    
    For any callback invocation, a corresponding log entry should be
    written to the persistent log file.
    
    Feature: smart-budget-advisor, Property 26: Log persistence
    Validates: Requirements 7.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke callback
        monitor.on_agent_output(agent_name, output)
        
        # Verify log file exists
        assert log_file.exists()
        
        # Read log file and verify entry
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        assert len(lines) == 1
        log_entry = json.loads(lines[0])
        
        assert log_entry["event_type"] == "agent_output"
        assert log_entry["agent_name"] == agent_name
        assert "output" in log_entry
        assert "timestamp" in log_entry


@given(agent_name_strategy(), st.text(min_size=1, max_size=200))
@settings(max_examples=100)
def test_log_persistence_on_agent_error(agent_name, error_message):
    """
    Property 26: Log persistence
    
    For any callback invocation, a corresponding log entry should be
    written to the persistent log file.
    
    Feature: smart-budget-advisor, Property 26: Log persistence
    Validates: Requirements 7.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Create and invoke error callback
        error = ValueError(error_message)
        monitor.on_agent_error(agent_name, error)
        
        # Verify log file exists
        assert log_file.exists()
        
        # Read log file and verify entry
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        assert len(lines) == 1
        log_entry = json.loads(lines[0])
        
        assert log_entry["event_type"] == "agent_error"
        assert log_entry["agent_name"] == agent_name
        assert log_entry["error_type"] == "ValueError"
        assert log_entry["error_message"] == error_message
        assert "stack_trace" in log_entry
        assert "timestamp" in log_entry


@given(agent_name_strategy(), duration_strategy())
@settings(max_examples=100)
def test_log_persistence_on_agent_complete(agent_name, duration):
    """
    Property 26: Log persistence
    
    For any callback invocation, a corresponding log entry should be
    written to the persistent log file.
    
    Feature: smart-budget-advisor, Property 26: Log persistence
    Validates: Requirements 7.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke callback
        monitor.on_agent_complete(agent_name, duration)
        
        # Verify log file exists
        assert log_file.exists()
        
        # Read log file and verify entry
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        assert len(lines) == 1
        log_entry = json.loads(lines[0])
        
        assert log_entry["event_type"] == "agent_complete"
        assert log_entry["agent_name"] == agent_name
        assert log_entry["duration_seconds"] == duration
        assert "timestamp" in log_entry


@given(
    agent_name_strategy(),
    agent_inputs_strategy(),
    agent_output_strategy(),
    duration_strategy()
)
@settings(max_examples=100)
def test_log_persistence_full_lifecycle(agent_name, inputs, output, duration):
    """
    Property 26: Log persistence (full lifecycle)
    
    For any sequence of callback invocations, all corresponding log entries
    should be written to the persistent log file in order.
    
    Feature: smart-budget-advisor, Property 26: Log persistence
    Validates: Requirements 7.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Simulate full lifecycle
        monitor.on_agent_start(agent_name, inputs)
        monitor.on_agent_output(agent_name, output)
        monitor.on_agent_complete(agent_name, duration)
        
        # Verify log file exists
        assert log_file.exists()
        
        # Read log file and verify all entries
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        assert len(lines) == 3
        
        # Parse and verify each entry
        log_entries = [json.loads(line) for line in lines]
        
        assert log_entries[0]["event_type"] == "agent_start"
        assert log_entries[0]["agent_name"] == agent_name
        assert log_entries[0]["inputs"] == inputs
        
        assert log_entries[1]["event_type"] == "agent_output"
        assert log_entries[1]["agent_name"] == agent_name
        
        assert log_entries[2]["event_type"] == "agent_complete"
        assert log_entries[2]["agent_name"] == agent_name
        assert log_entries[2]["duration_seconds"] == duration


@given(st.lists(
    st.tuples(agent_name_strategy(), agent_inputs_strategy()),
    min_size=1,
    max_size=20
))
@settings(max_examples=50)
def test_log_persistence_multiple_entries(agent_data_list):
    """
    Property 26: Log persistence (multiple entries)
    
    For any sequence of callback invocations, all corresponding log entries
    should be written to the persistent log file without loss.
    
    Feature: smart-budget-advisor, Property 26: Log persistence
    Validates: Requirements 7.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke callbacks for multiple agents
        for agent_name, inputs in agent_data_list:
            monitor.on_agent_start(agent_name, inputs)
        
        # Verify log file exists
        assert log_file.exists()
        
        # Read log file and verify all entries
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        assert len(lines) == len(agent_data_list)
        
        # Parse and verify each entry
        log_entries = [json.loads(line) for line in lines]
        
        for i, (agent_name, inputs) in enumerate(agent_data_list):
            assert log_entries[i]["event_type"] == "agent_start"
            assert log_entries[i]["agent_name"] == agent_name
            assert log_entries[i]["inputs"] == inputs
            assert "timestamp" in log_entries[i]


@given(agent_name_strategy(), agent_inputs_strategy())
@settings(max_examples=100)
def test_log_persistence_structured_format(agent_name, inputs):
    """
    Property 26: Log persistence (structured format)
    
    For any callback invocation, the log entry should be written in
    structured JSON format that can be parsed.
    
    Feature: smart-budget-advisor, Property 26: Log persistence
    Validates: Requirements 7.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # Invoke callback
        monitor.on_agent_start(agent_name, inputs)
        
        # Read log file
        with open(log_file, 'r', encoding='utf-8') as f:
            line = f.readline()
        
        # Should be valid JSON
        log_entry = json.loads(line)
        
        # Should have required fields
        assert "timestamp" in log_entry
        assert "event_type" in log_entry
        assert "agent_name" in log_entry
        
        # Timestamp should be ISO format
        from datetime import datetime
        datetime.fromisoformat(log_entry["timestamp"])  # Should not raise


@given(
    agent_name_strategy(),
    agent_inputs_strategy(),
    agent_output_strategy()
)
@settings(max_examples=50)
def test_log_persistence_append_mode(agent_name, inputs, output):
    """
    Property 26: Log persistence (append mode)
    
    For any sequence of callback invocations, new log entries should be
    appended to the log file without overwriting previous entries.
    
    Feature: smart-budget-advisor, Property 26: Log persistence
    Validates: Requirements 7.5
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_agent.log"
        monitor = CallbackMonitor(log_file=log_file)
        
        # First callback
        monitor.on_agent_start(agent_name, inputs)
        
        # Verify first entry
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        assert len(lines) == 1
        
        # Second callback
        monitor.on_agent_output(agent_name, output)
        
        # Verify both entries exist
        with open(log_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        assert len(lines) == 2
        
        # First entry should still be intact
        first_entry = json.loads(lines[0])
        assert first_entry["event_type"] == "agent_start"
        assert first_entry["agent_name"] == agent_name
        
        # Second entry should be present
        second_entry = json.loads(lines[1])
        assert second_entry["event_type"] == "agent_output"
        assert second_entry["agent_name"] == agent_name
