"""Callback monitoring system for tracking agent lifecycle events."""

import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional
from config.logging_config import AGENT_LOG_FILE


class CallbackMonitor:
    """
    Monitors and logs agent lifecycle events.
    
    Provides callbacks for agent start, output, error, and completion events.
    All events are logged to a persistent log file with structured formatting.
    """
    
    def __init__(self, log_file: Optional[Path] = None):
        """
        Initialize the CallbackMonitor.
        
        Args:
            log_file: Path to the log file. Defaults to AGENT_LOG_FILE from config.
        """
        self.log_file = log_file or AGENT_LOG_FILE
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._logs = []
    
    def _format_log_entry(
        self,
        event_type: str,
        agent_name: str,
        data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Format a log entry with timestamp and structured data.
        
        Args:
            event_type: Type of event (start, output, error, complete)
            agent_name: Name of the agent
            data: Additional event data
            
        Returns:
            Formatted log entry as dictionary
        """
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "agent_name": agent_name,
            **data
        }
    
    def _write_log(self, log_entry: Dict[str, Any]) -> None:
        """
        Write a log entry to the persistent log file.
        
        Args:
            log_entry: Formatted log entry to write
        """
        with self._lock:
            self._logs.append(log_entry)
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(log_entry) + '\n')
    
    def on_agent_start(self, agent_name: str, inputs: Dict[str, Any]) -> None:
        """
        Callback invoked when an agent begins execution.
        
        Args:
            agent_name: Name of the agent starting
            inputs: Input parameters provided to the agent
        """
        log_entry = self._format_log_entry(
            event_type="agent_start",
            agent_name=agent_name,
            data={"inputs": inputs}
        )
        self._write_log(log_entry)
    
    def on_agent_output(self, agent_name: str, output: Any) -> None:
        """
        Callback invoked when an agent produces intermediate output.
        
        Args:
            agent_name: Name of the agent producing output
            output: Output data produced by the agent
        """
        # Convert output to serializable format
        if hasattr(output, 'dict'):
            output_data = output.dict()
        elif hasattr(output, '__dict__'):
            output_data = str(output)
        else:
            output_data = output
        
        log_entry = self._format_log_entry(
            event_type="agent_output",
            agent_name=agent_name,
            data={"output": output_data}
        )
        self._write_log(log_entry)
    
    def on_agent_error(self, agent_name: str, error: Exception) -> None:
        """
        Callback invoked when an agent encounters an error.
        
        Args:
            agent_name: Name of the agent that encountered the error
            error: Exception that was raised
        """
        import traceback
        
        log_entry = self._format_log_entry(
            event_type="agent_error",
            agent_name=agent_name,
            data={
                "error_type": type(error).__name__,
                "error_message": str(error),
                "stack_trace": traceback.format_exc()
            }
        )
        self._write_log(log_entry)
    
    def on_agent_complete(self, agent_name: str, duration: float) -> None:
        """
        Callback invoked when an agent completes execution.
        
        Args:
            agent_name: Name of the agent that completed
            duration: Execution duration in seconds
        """
        log_entry = self._format_log_entry(
            event_type="agent_complete",
            agent_name=agent_name,
            data={"duration_seconds": duration}
        )
        self._write_log(log_entry)
    
    def get_logs(self) -> list:
        """
        Retrieve all logged entries.
        
        Returns:
            List of all log entries
        """
        with self._lock:
            return self._logs.copy()
    
    def on_market_data_retrieval(
        self,
        agent_name: str,
        asset_class: str,
        symbol: str,
        status: str,
        data_source: str = "MCP Tool"
    ) -> None:
        """
        Callback invoked when market data is retrieved.
        
        Args:
            agent_name: Name of the agent retrieving data
            asset_class: Asset class being queried
            symbol: Symbol or identifier being queried
            status: Status of the retrieval ('success', 'partial', 'failed')
            data_source: Source of the market data
        """
        log_entry = self._format_log_entry(
            event_type="market_data_retrieval",
            agent_name=agent_name,
            data={
                "asset_class": asset_class,
                "symbol": symbol,
                "status": status,
                "data_source": data_source
            }
        )
        self._write_log(log_entry)
    
    def on_recommendation_generation(
        self,
        agent_name: str,
        risk_profile: str,
        allocations: Dict[str, float],
        suggestions_count: int
    ) -> None:
        """
        Callback invoked when investment recommendations are generated.
        
        Args:
            agent_name: Name of the agent generating recommendations
            risk_profile: User's risk profile
            allocations: Portfolio allocation percentages by asset class
            suggestions_count: Number of specific investment suggestions generated
        """
        log_entry = self._format_log_entry(
            event_type="recommendation_generation",
            agent_name=agent_name,
            data={
                "risk_profile": risk_profile,
                "allocations": allocations,
                "suggestions_count": suggestions_count
            }
        )
        self._write_log(log_entry)