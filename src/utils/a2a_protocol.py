"""Agent-to-Agent (A2A) protocol handler for cross-framework communication.

This module provides the A2AProtocolHandler class that enables seamless
communication between agents built with different frameworks (ADK and CrewAI).

Requirements: 2.5, 8.1, 8.2, 8.3, 8.4, 8.5, 13.4
"""

import json
import time
import threading
from typing import Optional, Any, Dict, List
from datetime import datetime
from pydantic import BaseModel, ValidationError
import uuid

from src.models.financial_models import (
    A2AMessage,
    TransactionMessage,
    AnalysisMessage,
    CategorizedTransaction,
    AnalysisReport,
)


class CommunicationError(Exception):
    """Raised when A2A communication fails after all retries."""
    pass


class A2AProtocolHandler:
    """
    Handler for Agent-to-Agent protocol communication.
    
    Provides message serialization, deserialization, validation, and retry logic
    for cross-framework agent communication (ADK ↔ CrewAI).
    
    Attributes:
        _message_queue: Dictionary storing messages by recipient agent
        _lock: Threading lock for thread-safe operations
        _max_retries: Maximum number of retry attempts (default: 3)
        _base_backoff: Base delay for exponential backoff in seconds
    """
    
    def __init__(self, max_retries: int = 3, base_backoff: float = 0.1):
        """
        Initialize the A2AProtocolHandler.
        
        Args:
            max_retries: Maximum number of retry attempts (default: 3)
            base_backoff: Base delay for exponential backoff in seconds
        """
        self._message_queue: Dict[str, List[A2AMessage]] = {}
        self._lock = threading.RLock()
        self._max_retries = max_retries
        self._base_backoff = base_backoff
    
    def send_message(
        self,
        from_agent: str,
        to_agent: str,
        payload: BaseModel
    ) -> bool:
        """
        Send a message from one agent to another.
        
        Serializes the payload, validates the message schema, and stores it
        in the recipient's message queue. Implements retry logic with
        exponential backoff for failures.
        
        Args:
            from_agent: Name of the sending agent
            to_agent: Name of the receiving agent
            payload: Pydantic model containing the message payload
            
        Returns:
            True if message was sent successfully, False otherwise
            
        Raises:
            CommunicationError: If all retry attempts fail
        """
        # Create message with unique ID
        message_id = str(uuid.uuid4())
        timestamp = datetime.utcnow()
        
        # Determine payload type
        payload_type = type(payload).__name__
        
        # Serialize payload to dict
        try:
            payload_dict = payload.dict() if hasattr(payload, 'dict') else payload.model_dump()
        except Exception as e:
            raise CommunicationError(f"Failed to serialize payload: {str(e)}")
        
        # Create A2A message
        message_data = {
            "message_id": message_id,
            "from_agent": from_agent,
            "to_agent": to_agent,
            "timestamp": timestamp,
            "payload_type": payload_type,
            "payload": payload_dict
        }
        
        # Validate message schema
        try:
            message = A2AMessage(**message_data)
        except ValidationError as e:
            raise CommunicationError(f"Message validation failed: {str(e)}")
        
        # Attempt to send with retry logic
        return self._send_with_retry(message)
    
    def _send_with_retry(self, message: A2AMessage) -> bool:
        """
        Send a message with exponential backoff retry logic.
        
        Args:
            message: The A2AMessage to send
            
        Returns:
            True if message was sent successfully
            
        Raises:
            CommunicationError: If all retry attempts fail
        """
        last_error = None
        
        for attempt in range(self._max_retries):
            try:
                # Attempt to deliver message
                with self._lock:
                    if message.to_agent not in self._message_queue:
                        self._message_queue[message.to_agent] = []
                    
                    self._message_queue[message.to_agent].append(message)
                
                # Success
                return True
                
            except Exception as e:
                last_error = e
                
                # If not the last attempt, wait with exponential backoff
                if attempt < self._max_retries - 1:
                    backoff_time = self._base_backoff * (2 ** attempt)
                    time.sleep(backoff_time)
        
        # All retries failed
        raise CommunicationError(
            f"Failed to send message after {self._max_retries} attempts: {str(last_error)}"
        )
    
    def receive_message(self, agent: str) -> Optional[A2AMessage]:
        """
        Receive the next message for a specific agent.
        
        Retrieves and removes the oldest message from the agent's queue.
        
        Args:
            agent: Name of the receiving agent
            
        Returns:
            The next A2AMessage for the agent, or None if queue is empty
        """
        with self._lock:
            if agent not in self._message_queue or not self._message_queue[agent]:
                return None
            
            # Get and remove the first message (FIFO)
            return self._message_queue[agent].pop(0)
    
    def peek_message(self, agent: str) -> Optional[A2AMessage]:
        """
        Peek at the next message for a specific agent without removing it.
        
        Args:
            agent: Name of the receiving agent
            
        Returns:
            The next A2AMessage for the agent, or None if queue is empty
        """
        with self._lock:
            if agent not in self._message_queue or not self._message_queue[agent]:
                return None
            
            return self._message_queue[agent][0]
    
    def has_messages(self, agent: str) -> bool:
        """
        Check if an agent has pending messages.
        
        Args:
            agent: Name of the agent to check
            
        Returns:
            True if the agent has pending messages, False otherwise
        """
        with self._lock:
            return agent in self._message_queue and len(self._message_queue[agent]) > 0
    
    def get_message_count(self, agent: str) -> int:
        """
        Get the number of pending messages for an agent.
        
        Args:
            agent: Name of the agent
            
        Returns:
            Number of pending messages
        """
        with self._lock:
            if agent not in self._message_queue:
                return 0
            return len(self._message_queue[agent])
    
    def validate_message(self, message_dict: dict) -> bool:
        """
        Validate a message dictionary against the A2AMessage schema.
        
        Args:
            message_dict: Dictionary containing message data
            
        Returns:
            True if message is valid, False otherwise
        """
        try:
            A2AMessage(**message_dict)
            return True
        except ValidationError:
            return False
    
    def clear_queue(self, agent: str) -> None:
        """
        Clear all pending messages for an agent.
        
        Args:
            agent: Name of the agent whose queue should be cleared
        """
        with self._lock:
            if agent in self._message_queue:
                self._message_queue[agent].clear()
    
    def get_all_agents(self) -> List[str]:
        """
        Get a list of all agents with message queues.
        
        Returns:
            List of agent names
        """
        with self._lock:
            return list(self._message_queue.keys())
