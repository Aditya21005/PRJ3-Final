"""Thread-safe state manager for sharing context between agents.

This module provides a StateManager class that enables safe data sharing
between multiple agents with backup and recovery capabilities.

Requirements: 1.4, 12.1, 12.2, 12.3, 12.4, 12.5
"""

import threading
import copy
from typing import Any, Optional, Dict
from datetime import datetime
import json


class StateValidationError(Exception):
    """Raised when state validation fails."""
    pass


class StateManager:
    """Thread-safe state manager for agent context sharing.
    
    Provides thread-safe operations for storing and retrieving shared state
    between agents, with validation and backup/recovery mechanisms.
    
    Attributes:
        _state: Internal dictionary storing state data
        _lock: Threading lock for thread-safe operations
        _backup: Backup copy of state for recovery
        _last_backup_time: Timestamp of last backup
    """
    
    def __init__(self):
        """Initialize the StateManager with empty state and thread lock."""
        self._state: Dict[str, Any] = {}
        self._lock = threading.RLock()  # Reentrant lock for nested calls
        self._backup: Dict[str, Any] = {}
        self._last_backup_time: Optional[datetime] = None
    
    def set(self, key: str, value: Any) -> None:
        """Set a value in the shared state.
        
        Thread-safe operation that stores a value with the given key.
        Creates a backup before modification.
        
        Args:
            key: The key to store the value under
            value: The value to store (must be serializable)
            
        Raises:
            StateValidationError: If key is invalid or value cannot be stored
        """
        if not isinstance(key, str) or not key:
            raise StateValidationError("Key must be a non-empty string")
        
        with self._lock:
            # Create backup before modification
            self._create_backup()
            
            try:
                # Validate that value is serializable
                self._validate_value(value)
                
                # Store the value
                self._state[key] = copy.deepcopy(value)
            except Exception as e:
                # Restore from backup on failure
                self._restore_from_backup()
                raise StateValidationError(f"Failed to set state for key '{key}': {str(e)}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from the shared state.
        
        Thread-safe operation that retrieves a value by key.
        
        Args:
            key: The key to retrieve
            default: Default value to return if key doesn't exist
            
        Returns:
            The value associated with the key, or default if not found
        """
        with self._lock:
            if key in self._state:
                # Return a deep copy to prevent external modifications
                return copy.deepcopy(self._state[key])
            return default
    
    def update(self, key: str, value: Any) -> None:
        """Update an existing value in the shared state.
        
        Thread-safe operation that updates a value. Creates a backup before
        modification and validates the new value.
        
        Args:
            key: The key to update
            value: The new value
            
        Raises:
            StateValidationError: If key doesn't exist or value is invalid
        """
        with self._lock:
            if key not in self._state:
                raise StateValidationError(f"Key '{key}' does not exist in state")
            
            # Create backup before modification
            self._create_backup()
            
            try:
                # Validate that value is serializable
                self._validate_value(value)
                
                # Update the value
                self._state[key] = copy.deepcopy(value)
            except Exception as e:
                # Restore from backup on failure
                self._restore_from_backup()
                raise StateValidationError(f"Failed to update state for key '{key}': {str(e)}")
    
    def clear(self) -> None:
        """Clear all state data.
        
        Thread-safe operation that removes all stored state.
        Creates a backup before clearing.
        """
        with self._lock:
            # Create backup before clearing
            self._create_backup()
            self._state.clear()
    
    def has_key(self, key: str) -> bool:
        """Check if a key exists in the state.
        
        Args:
            key: The key to check
            
        Returns:
            True if the key exists, False otherwise
        """
        with self._lock:
            return key in self._state
    
    def keys(self) -> list:
        """Get all keys in the state.
        
        Returns:
            List of all keys currently in state
        """
        with self._lock:
            return list(self._state.keys())
    
    def _validate_value(self, value: Any) -> None:
        """Validate that a value can be stored in state.
        
        Ensures the value is JSON-serializable for state integrity.
        
        Args:
            value: The value to validate
            
        Raises:
            StateValidationError: If value cannot be serialized
        """
        try:
            # Attempt to serialize to JSON to ensure serializability
            json.dumps(value, default=str)
        except (TypeError, ValueError) as e:
            raise StateValidationError(f"Value is not serializable: {str(e)}")
    
    def _create_backup(self) -> None:
        """Create a backup of the current state.
        
        Internal method that creates a deep copy of the current state
        for recovery purposes. Should be called within a locked context.
        """
        self._backup = copy.deepcopy(self._state)
        self._last_backup_time = datetime.now()
    
    def _restore_from_backup(self) -> None:
        """Restore state from the most recent backup.
        
        Internal method that restores state from backup after a failed
        operation. Should be called within a locked context.
        """
        if self._backup is not None:
            self._state = copy.deepcopy(self._backup)
    
    def get_backup_info(self) -> Dict[str, Any]:
        """Get information about the current backup.
        
        Returns:
            Dictionary containing backup metadata
        """
        with self._lock:
            return {
                "has_backup": self._last_backup_time is not None,
                "last_backup_time": self._last_backup_time,
                "backup_keys": list(self._backup.keys()) if self._backup is not None else []
            }
    
    def __len__(self) -> int:
        """Get the number of items in state.
        
        Returns:
            Number of key-value pairs in state
        """
        with self._lock:
            return len(self._state)
    
    def __contains__(self, key: str) -> bool:
        """Check if a key exists in state using 'in' operator.
        
        Args:
            key: The key to check
            
        Returns:
            True if key exists, False otherwise
        """
        return self.has_key(key)
    
    def set_investment_data(self, key: str, value: Any) -> None:
        """Set investment-related data in the shared state.
        
        Convenience method for storing investment advisor data with
        validation and backup.
        
        Args:
            key: The key to store the value under (e.g., 'savings_capacity', 'portfolio_allocation')
            value: The value to store (Pydantic model or dict)
            
        Raises:
            StateValidationError: If key is invalid or value cannot be stored
        """
        # Convert Pydantic models to dict if needed
        if hasattr(value, 'dict'):
            value = value.dict()
        elif hasattr(value, 'model_dump'):
            value = value.model_dump()
        
        # Use standard set method
        self.set(key, value)
    
    def get_investment_data(self, key: str, default: Any = None) -> Any:
        """Get investment-related data from the shared state.
        
        Convenience method for retrieving investment advisor data.
        
        Args:
            key: The key to retrieve
            default: Default value to return if key doesn't exist
            
        Returns:
            The value associated with the key, or default if not found
        """
        return self.get(key, default)
