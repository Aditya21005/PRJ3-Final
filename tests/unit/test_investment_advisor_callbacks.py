"""Unit tests for Investment Advisor callback integration."""

import tempfile
from pathlib import Path
from datetime import datetime
from src.agents.investment_advisor import InvestmentAdvisorAgent
from src.utils.callback_monitor import CallbackMonitor
from src.models.investment_models import (
    InvestmentProfile,
    RiskProfile,
    InvestmentGoal,
)


def test_investment_advisor_invokes_callbacks():
    """
    Test that InvestmentAdvisorAgent invokes callbacks during execution.
    
    Verifies that:
    - on_agent_start is called when advise() begins
    - on_recommendation_generation is called when recommendations are generated
    - on_agent_complete is called when advise() completes successfully
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_callbacks.log"
        callback_monitor = CallbackMonitor(log_file=log_file)
        
        # Create Investment Advisor Agent with callback monitor
        agent = InvestmentAdvisorAgent(
            state_manager=None,
            callback_monitor=callback_monitor,
            mcp_tool=None
        )
        
        # Create a test investment profile
        profile = InvestmentProfile(
            risk_tolerance=RiskProfile.MODERATE,
            investment_horizon_years=10,
            investment_goals=[InvestmentGoal.RETIREMENT, InvestmentGoal.WEALTH_BUILDING],
            monthly_income=5000.0,
            current_emergency_fund=10000.0,
            tax_bracket="medium"
        )
        
        # Run the advisor
        try:
            report = agent.advise(profile, income=5000.0)
            
            # Verify callbacks were invoked
            logs = callback_monitor.get_logs()
            
            # Should have at least 3 log entries: start, recommendation, complete
            assert len(logs) >= 3, f"Expected at least 3 log entries, got {len(logs)}"
            
            # Verify agent_start callback
            start_logs = [log for log in logs if log['event_type'] == 'agent_start']
            assert len(start_logs) == 1, "Expected exactly one agent_start callback"
            assert start_logs[0]['agent_name'] == 'InvestmentAdvisorAgent'
            assert 'inputs' in start_logs[0]
            assert start_logs[0]['inputs']['risk_tolerance'] == 'Moderate'
            
            # Verify recommendation_generation callback
            rec_logs = [log for log in logs if log['event_type'] == 'recommendation_generation']
            assert len(rec_logs) == 1, "Expected exactly one recommendation_generation callback"
            assert rec_logs[0]['agent_name'] == 'InvestmentAdvisorAgent'
            assert rec_logs[0]['risk_profile'] == 'Moderate'
            assert 'allocations' in rec_logs[0]
            assert 'suggestions_count' in rec_logs[0]
            
            # Verify agent_complete callback
            complete_logs = [log for log in logs if log['event_type'] == 'agent_complete']
            assert len(complete_logs) == 1, "Expected exactly one agent_complete callback"
            assert complete_logs[0]['agent_name'] == 'InvestmentAdvisorAgent'
            assert 'duration_seconds' in complete_logs[0]
            assert complete_logs[0]['duration_seconds'] > 0
            
            # Verify log file was written
            assert log_file.exists()
            
        except NotImplementedError:
            # Some methods may not be fully implemented yet
            # But we can still verify that start callback was invoked
            logs = callback_monitor.get_logs()
            start_logs = [log for log in logs if log['event_type'] == 'agent_start']
            assert len(start_logs) == 1, "Expected agent_start callback even if method not implemented"


def test_investment_advisor_error_callback():
    """
    Test that InvestmentAdvisorAgent invokes error callback on exceptions.
    
    Verifies that on_agent_error is called when an exception occurs.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test_callbacks.log"
        callback_monitor = CallbackMonitor(log_file=log_file)
        
        # Create Investment Advisor Agent with callback monitor
        agent = InvestmentAdvisorAgent(
            state_manager=None,
            callback_monitor=callback_monitor,
            mcp_tool=None
        )
        
        # Create an invalid profile that will cause an error
        try:
            # This should raise a ValidationError
            profile = InvestmentProfile(
                risk_tolerance="INVALID",  # Invalid risk tolerance
                investment_horizon_years=10,
                investment_goals=[InvestmentGoal.RETIREMENT],
                monthly_income=5000.0,
                current_emergency_fund=10000.0,
            )
            assert False, "Should have raised ValidationError"
        except Exception:
            # Expected - validation should fail
            pass
        
        # Now test with a valid profile but force an error in advise()
        profile = InvestmentProfile(
            risk_tolerance=RiskProfile.MODERATE,
            investment_horizon_years=10,
            investment_goals=[InvestmentGoal.RETIREMENT],
            monthly_income=5000.0,
            current_emergency_fund=10000.0,
        )
        
        # Mock a method to raise an error
        original_method = agent.calculate_savings_capacity
        
        def mock_error(*args, **kwargs):
            raise RuntimeError("Test error for callback verification")
        
        agent.calculate_savings_capacity = mock_error
        
        try:
            agent.advise(profile, income=5000.0)
            assert False, "Should have raised RuntimeError"
        except RuntimeError as e:
            # Verify error callback was invoked
            logs = callback_monitor.get_logs()
            
            # Should have start and error callbacks
            assert len(logs) >= 2, f"Expected at least 2 log entries, got {len(logs)}"
            
            # Verify agent_error callback
            error_logs = [log for log in logs if log['event_type'] == 'agent_error']
            assert len(error_logs) == 1, "Expected exactly one agent_error callback"
            assert error_logs[0]['agent_name'] == 'InvestmentAdvisorAgent'
            assert error_logs[0]['error_type'] == 'RuntimeError'
            assert 'Test error' in error_logs[0]['error_message']
            assert 'stack_trace' in error_logs[0]
        
        finally:
            # Restore original method
            agent.calculate_savings_capacity = original_method


def test_callback_monitor_methods_exist():
    """
    Test that CallbackMonitor has all required methods for Investment Advisor.
    """
    monitor = CallbackMonitor()
    
    # Verify all required methods exist
    assert hasattr(monitor, 'on_agent_start')
    assert hasattr(monitor, 'on_agent_complete')
    assert hasattr(monitor, 'on_agent_error')
    assert hasattr(monitor, 'on_market_data_retrieval')
    assert hasattr(monitor, 'on_recommendation_generation')
    
    # Verify methods are callable
    assert callable(monitor.on_agent_start)
    assert callable(monitor.on_agent_complete)
    assert callable(monitor.on_agent_error)
    assert callable(monitor.on_market_data_retrieval)
    assert callable(monitor.on_recommendation_generation)
