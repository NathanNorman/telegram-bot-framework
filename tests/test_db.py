"""Tests for database operations."""

from __future__ import annotations

import pytest


class TestDatabaseUserManagement:
    """Tests for user management operations."""

    def test_get_user_returns_none_for_new_user(self, fresh_db) -> None:
        """get_user returns None for non-existent user."""
        result = fresh_db.get_user("nonexistent")
        assert result is None

    def test_save_user_creates_new_user(self, fresh_db) -> None:
        """save_user creates a new user record."""
        fresh_db.save_user(telegram_id="123", telegram_username="testuser")
        user = fresh_db.get_user("123")
        assert user is not None
        assert user["telegram_id"] == "123"
        assert user["telegram_username"] == "testuser"

    def test_save_user_updates_existing_user(self, fresh_db) -> None:
        """save_user updates an existing user."""
        fresh_db.save_user(telegram_id="123", telegram_username="user1")
        fresh_db.save_user(telegram_id="123", telegram_username="user2")
        user = fresh_db.get_user("123")
        assert user["telegram_username"] == "user2"

    def test_save_user_with_extra_fields(self, fresh_db) -> None:
        """save_user stores extra fields."""
        fresh_db.save_user(telegram_id="123", custom_field="custom_value")
        user = fresh_db.get_user("123")
        assert user["custom_field"] == "custom_value"

    def test_delete_user_removes_user(self, fresh_db) -> None:
        """delete_user removes the user record."""
        fresh_db.save_user(telegram_id="123", telegram_username="testuser")
        fresh_db.delete_user("123")
        assert fresh_db.get_user("123") is None

    def test_delete_user_clears_conversation(self, fresh_db) -> None:
        """delete_user also clears conversation history."""
        fresh_db.save_user(telegram_id="123")
        fresh_db.add_to_conversation("123", "user", "hello")
        fresh_db.delete_user("123")
        assert fresh_db.get_conversation("123") == []


class TestDatabaseConversation:
    """Tests for conversation history management."""

    def test_get_conversation_returns_empty_for_new_user(self, fresh_db) -> None:
        """get_conversation returns empty list for new user."""
        result = fresh_db.get_conversation("123")
        assert result == []

    def test_add_to_conversation_stores_message(self, fresh_db) -> None:
        """add_to_conversation stores a message."""
        fresh_db.add_to_conversation("123", "user", "hello")
        conversation = fresh_db.get_conversation("123")
        assert len(conversation) == 1
        assert conversation[0]["role"] == "user"
        assert conversation[0]["content"] == "hello"

    def test_add_to_conversation_preserves_order(self, fresh_db) -> None:
        """Messages are stored in order."""
        fresh_db.add_to_conversation("123", "user", "hello")
        fresh_db.add_to_conversation("123", "assistant", "hi there")
        fresh_db.add_to_conversation("123", "user", "how are you?")
        conversation = fresh_db.get_conversation("123")
        assert len(conversation) == 3
        assert conversation[0]["content"] == "hello"
        assert conversation[1]["content"] == "hi there"
        assert conversation[2]["content"] == "how are you?"

    def test_conversation_trims_to_max_turns(self, fresh_db) -> None:
        """Conversation is trimmed to max turns based on config."""
        from bot.config import config

        max_messages = config.max_conversation_turns * 2

        # Add more messages than the limit
        for i in range(config.max_conversation_turns + 2):
            fresh_db.add_to_conversation("123", "user", f"msg {i}")
            fresh_db.add_to_conversation("123", "assistant", f"reply {i}")

        conversation = fresh_db.get_conversation("123")
        # Should be trimmed to max_messages
        assert len(conversation) == max_messages

    def test_clear_conversation_removes_all_messages(self, fresh_db) -> None:
        """clear_conversation removes all messages."""
        fresh_db.add_to_conversation("123", "user", "hello")
        fresh_db.add_to_conversation("123", "assistant", "hi")
        fresh_db.clear_conversation("123")
        assert fresh_db.get_conversation("123") == []

    def test_get_message_count_counts_user_messages_only(self, fresh_db) -> None:
        """get_message_count only counts user messages."""
        fresh_db.add_to_conversation("123", "user", "hello")
        fresh_db.add_to_conversation("123", "assistant", "hi")
        fresh_db.add_to_conversation("123", "user", "how are you?")
        assert fresh_db.get_message_count("123") == 2

    def test_is_session_expired_false_when_under_limit(self, fresh_db) -> None:
        """is_session_expired returns False when under limit."""
        fresh_db.add_to_conversation("123", "user", "msg1")
        fresh_db.add_to_conversation("123", "user", "msg2")
        assert fresh_db.is_session_expired("123") is False

    def test_is_session_expired_true_when_at_limit(self, fresh_db) -> None:
        """is_session_expired returns True when at limit."""
        from bot.config import config

        for i in range(config.max_conversation_turns):
            fresh_db.add_to_conversation("123", "user", f"msg {i}")
        assert fresh_db.is_session_expired("123") is True


class TestDatabaseSession:
    """Tests for session data management."""

    def test_get_session_returns_none_for_new_user(self, fresh_db) -> None:
        """get_session returns None for user without session."""
        fresh_db.save_user(telegram_id="123")
        result = fresh_db.get_session("123")
        assert result is None

    def test_update_session_stores_dict(self, fresh_db) -> None:
        """update_session stores and retrieves a dict."""
        fresh_db.save_user(telegram_id="123")
        session_data = {"preference": "dark", "count": 42}
        fresh_db.update_session("123", session_data)
        result = fresh_db.get_session("123")
        assert result == {"preference": "dark", "count": 42}

    def test_update_session_overwrites_previous(self, fresh_db) -> None:
        """update_session overwrites previous session data."""
        fresh_db.save_user(telegram_id="123")
        fresh_db.update_session("123", {"old": "data"})
        fresh_db.update_session("123", {"new": "data"})
        result = fresh_db.get_session("123")
        assert result == {"new": "data"}

    def test_get_session_handles_complex_types(self, fresh_db) -> None:
        """Session data can include lists and nested dicts."""
        fresh_db.save_user(telegram_id="123")
        session_data = {
            "items": [1, 2, 3],
            "nested": {"a": {"b": "c"}},
        }
        fresh_db.update_session("123", session_data)
        result = fresh_db.get_session("123")
        assert result["items"] == [1, 2, 3]
        assert result["nested"]["a"]["b"] == "c"
