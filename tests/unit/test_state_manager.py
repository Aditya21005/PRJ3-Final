"""Unit tests for StateManager.

Tests specific examples, edge cases, and error conditions.
Requirements: 1.4, 12.1, 12.2, 12.3, 12.4, 12.5
"""

import pytest
from datetime import datetime

from src.utils import StateManager, StateValidationError


class TestStateManagerBasicOperations:
    """Test basic StateManager operations."""
    
    def test_set_and_get_simple_value(self):
        """Test storing and retrieving a simple value."""
        state = StateManager()
        state.set("count", 42)
        
        assert state.get("count") == 42
    
    def test_get_nonexistent_key_returns_default(self):
        """Test that getting a non-existent key returns default value."""
        state = StateManager()
        
        assert state.get("missing") is None
        assert state.get("missing", "default") == "default"
    
    def test_set_overwrites_existing_value(self):
        """Test that set overwrites an existing value."""
        state = StateManager()
        state.set("key", "first")
        state.set("key", "second")
        
        assert state.get("key") == "second"
    
    def test_update_existing_key(self):
        """Test updating an existing key."""
        state = StateManager()
        state.set("value", 10)
        state.update("value", 20)
        
        assert state.get("value") == 20
    
    def test_update_nonexistent_key_raises_error(self):
        """Test that updating a non-existent key raises an error."""
        state = StateManager()
        
        with pytest.raises(StateValidationError) as exc_info:
            state.update("missing", 100)
        
        assert "does not exist" in str(exc_info.value)
    
    def test_clear_removes_all_state(self):
        """Test that clear removes all stored state."""
        state = StateManager()
        state.set("key1", "value1")
        state.set("key2", "value2")
        state.set("key3", "value3")
        
        state.clear()
        
        assert state.get("key1") is None
        assert state.get("key2") is None
        assert state.get("key3") is None
        assert len(state) == 0
    
    def test_has_key_returns_correct_value(self):
        """Test has_key method."""
        state = StateManager()
        state.set("exists", True)
        
        assert state.has_key("exists") is True
        assert state.has_key("missing") is False
    
    def test_contains_operator(self):
        """Test 'in' operator for key existence."""
        state = StateManager()
        state.set("present", 123)
        
        assert "present" in state
        assert "absent" not in state
    
    def test_keys_returns_all_keys(self):
        """Test keys method returns all stored keys."""
        state = StateManager()
        state.set("a", 1)
        state.set("b", 2)
        state.set("c", 3)
        
        keys = state.keys()
        assert set(keys) == {"a", "b", "c"}
    
    def test_len_returns_correct_count(self):
        """Test __len__ returns correct number of items."""
        state = StateManager()
        assert len(state) == 0
        
        state.set("key1", 1)
        assert len(state) == 1
        
        state.set("key2", 2)
        assert len(state) == 2
        
        state.clear()
        assert len(state) == 0


class TestStateManagerValidation:
    """Test StateManager validation logic."""
    
    def test_empty_key_raises_error(self):
        """Test that empty string key raises validation error."""
        state = StateManager()
        
        with pytest.raises(StateValidationError) as exc_info:
            state.set("", "value")
        
        assert "non-empty string" in str(exc_info.value)
    
    def test_non_string_key_raises_error(self):
        """Test that non-string key raises validation error."""
        state = StateManager()
        
        with pytest.raises(StateValidationError):
            state.set(123, "value")
    
    def test_serializable_values_accepted(self):
        """Test that various serializable values are accepted."""
        state = StateManager()
        
        # Test different types
        state.set("int", 42)
        state.set("float", 3.14)
        state.set("string", "hello")
        state.set("bool", True)
        state.set("list", [1, 2, 3])
        state.set("dict", {"a": 1, "b": 2})
        state.set("none", None)
        
        assert state.get("int") == 42
        assert state.get("float") == 3.14
        assert state.get("string") == "hello"
        assert state.get("bool") is True
        assert state.get("list") == [1, 2, 3]
        assert state.get("dict") == {"a": 1, "b": 2}
        assert state.get("none") is None


class TestStateManagerIsolation:
    """Test that StateManager properly isolates stored data."""
    
    def test_stored_list_is_isolated(self):
        """Test that modifying original list doesn't affect stored value."""
        state = StateManager()
        original_list = [1, 2, 3]
        
        state.set("list", original_list)
        original_list.append(4)
        
        retrieved = state.get("list")
        assert retrieved == [1, 2, 3]
        assert 4 not in retrieved
    
    def test_retrieved_list_is_isolated(self):
        """Test that modifying retrieved list doesn't affect stored value."""
        state = StateManager()
        state.set("list", [1, 2, 3])
        
        retrieved = state.get("list")
        retrieved.append(4)
        
        second_retrieval = state.get("list")
        assert second_retrieval == [1, 2, 3]
        assert 4 not in second_retrieval
    
    def test_stored_dict_is_isolated(self):
        """Test that modifying original dict doesn't affect stored value."""
        state = StateManager()
        original_dict = {"a": 1, "b": 2}
        
        state.set("dict", original_dict)
        original_dict["c"] = 3
        
        retrieved = state.get("dict")
        assert retrieved == {"a": 1, "b": 2}
        assert "c" not in retrieved
    
    def test_retrieved_dict_is_isolated(self):
        """Test that modifying retrieved dict doesn't affect stored value."""
        state = StateManager()
        state.set("dict", {"a": 1, "b": 2})
        
        retrieved = state.get("dict")
        retrieved["c"] = 3
        
        second_retrieval = state.get("dict")
        assert second_retrieval == {"a": 1, "b": 2}
        assert "c" not in second_retrieval


class TestStateManagerBackupRecovery:
    """Test StateManager backup and recovery mechanisms."""
    
    def test_backup_created_on_set(self):
        """Test that backup is created when setting values."""
        state = StateManager()
        state.set("key", "value")
        
        backup_info = state.get_backup_info()
        assert backup_info["has_backup"] is True
        assert backup_info["last_backup_time"] is not None
    
    def test_backup_created_on_update(self):
        """Test that backup is created when updating values."""
        state = StateManager()
        state.set("key", "initial")
        
        # Get initial backup time
        first_backup = state.get_backup_info()["last_backup_time"]
        
        # Update should create new backup
        state.update("key", "updated")
        
        second_backup = state.get_backup_info()["last_backup_time"]
        assert second_backup >= first_backup
    
    def test_backup_created_on_clear(self):
        """Test that backup is created before clearing."""
        state = StateManager()
        state.set("key1", "value1")
        state.set("key2", "value2")
        
        state.clear()
        
        backup_info = state.get_backup_info()
        assert backup_info["has_backup"] is True
        # Backup should contain the keys that were cleared
        assert set(backup_info["backup_keys"]) == {"key1", "key2"}
    
    def test_get_backup_info_structure(self):
        """Test that backup info has correct structure."""
        state = StateManager()
        state.set("test", 123)
        
        backup_info = state.get_backup_info()
        
        assert "has_backup" in backup_info
        assert "last_backup_time" in backup_info
        assert "backup_keys" in backup_info
        assert isinstance(backup_info["has_backup"], bool)
        assert isinstance(backup_info["backup_keys"], list)


class TestStateManagerComplexData:
    """Test StateManager with complex data structures."""
    
    def test_nested_dict_storage(self):
        """Test storing and retrieving nested dictionaries."""
        state = StateManager()
        nested = {
            "level1": {
                "level2": {
                    "level3": "deep value"
                }
            }
        }
        
        state.set("nested", nested)
        retrieved = state.get("nested")
        
        assert retrieved["level1"]["level2"]["level3"] == "deep value"
    
    def test_list_of_dicts_storage(self):
        """Test storing and retrieving list of dictionaries."""
        state = StateManager()
        data = [
            {"id": 1, "name": "Alice"},
            {"id": 2, "name": "Bob"},
            {"id": 3, "name": "Charlie"}
        ]
        
        state.set("users", data)
        retrieved = state.get("users")
        
        assert len(retrieved) == 3
        assert retrieved[0]["name"] == "Alice"
        assert retrieved[2]["id"] == 3
    
    def test_mixed_type_list_storage(self):
        """Test storing and retrieving list with mixed types."""
        state = StateManager()
        mixed = [1, "two", 3.0, True, None, [5, 6], {"seven": 7}]
        
        state.set("mixed", mixed)
        retrieved = state.get("mixed")
        
        assert retrieved == mixed
        assert len(retrieved) == 7


class TestStateManagerEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_empty_state_operations(self):
        """Test operations on empty state."""
        state = StateManager()
        
        assert len(state) == 0
        assert state.keys() == []
        assert state.get("anything") is None
        assert "anything" not in state
    
    def test_single_item_state(self):
        """Test state with single item."""
        state = StateManager()
        state.set("only", "one")
        
        assert len(state) == 1
        assert state.keys() == ["only"]
        assert state.get("only") == "one"
    
    def test_large_value_storage(self):
        """Test storing large data structures."""
        state = StateManager()
        large_list = list(range(10000))
        
        state.set("large", large_list)
        retrieved = state.get("large")
        
        assert len(retrieved) == 10000
        assert retrieved[0] == 0
        assert retrieved[-1] == 9999
    
    def test_unicode_string_storage(self):
        """Test storing unicode strings."""
        state = StateManager()
        unicode_text = "Hello 世界 🌍 Привет"
        
        state.set("unicode", unicode_text)
        retrieved = state.get("unicode")
        
        assert retrieved == unicode_text
    
    def test_datetime_storage(self):
        """Test storing datetime objects (as strings)."""
        state = StateManager()
        now = datetime.now()
        
        # Store as ISO format string
        state.set("timestamp", now.isoformat())
        retrieved = state.get("timestamp")
        
        assert retrieved == now.isoformat()
