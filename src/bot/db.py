"""Database operations using Supabase."""

from __future__ import annotations

import base64
import logging
import pickle
from datetime import UTC, datetime
from typing import Any

from bot.config import config
from bot.security import decrypt, encrypt

logger = logging.getLogger(__name__)

# In-memory fallback when Supabase not configured
_memory_store: dict[str, dict] = {}
_conversations: dict[str, list] = {}


def _get_supabase():
    """Get Supabase client (lazy load)."""
    if not config.has_supabase:
        return None
    from supabase import create_client
    return create_client(config.supabase_url, config.supabase_key)


class Database:
    """Database operations for user and conversation management."""

    def __init__(self):
        self._supabase = _get_supabase()

    # ─────────────────────────────────────────────────────────────
    # User Management
    # ─────────────────────────────────────────────────────────────

    def get_user(self, telegram_id: str) -> dict | None:
        """Get user by Telegram ID."""
        if self._supabase:
            result = (
                self._supabase.table(config.supabase_users_table)
                .select("*")
                .eq("telegram_id", telegram_id)
                .execute()
            )
            return result.data[0] if result.data else None
        return _memory_store.get(telegram_id)

    def save_user(
        self,
        telegram_id: str,
        telegram_username: str | None = None,
        **extra_fields,
    ) -> None:
        """Save or update user."""
        data = {
            "telegram_id": telegram_id,
            "telegram_username": telegram_username,
            "updated_at": datetime.now(UTC).isoformat(),
            **extra_fields,
        }

        # Encrypt sensitive fields
        for key in ["password", "credentials", "api_key"]:
            if key in data and data[key] and config.has_encryption:
                data[key] = encrypt(data[key])

        if self._supabase:
            self._supabase.table(config.supabase_users_table).upsert(data).execute()
        else:
            _memory_store[telegram_id] = data

    def delete_user(self, telegram_id: str) -> None:
        """Delete user."""
        if self._supabase:
            self._supabase.table(config.supabase_users_table).delete().eq(
                "telegram_id", telegram_id
            ).execute()
        else:
            _memory_store.pop(telegram_id, None)
        self.clear_conversation(telegram_id)

    def get_decrypted_field(self, telegram_id: str, field: str) -> str | None:
        """Get and decrypt a sensitive field."""
        user = self.get_user(telegram_id)
        if not user or field not in user:
            return None
        value = user[field]
        if config.has_encryption and value:
            return decrypt(value)
        return str(value) if value else None

    # ─────────────────────────────────────────────────────────────
    # Session Management (for external API sessions)
    # ─────────────────────────────────────────────────────────────

    def update_session(self, telegram_id: str, session_data: Any) -> None:
        """Store serialized session data."""
        encoded = base64.b64encode(pickle.dumps(session_data)).decode("utf-8")
        if self._supabase:
            self._supabase.table(config.supabase_users_table).update(
                {"session_data": encoded, "updated_at": datetime.now(UTC).isoformat()}
            ).eq("telegram_id", telegram_id).execute()
        elif telegram_id in _memory_store:
            _memory_store[telegram_id]["session_data"] = encoded

    def get_session(self, telegram_id: str) -> Any | None:
        """Retrieve and deserialize session data."""
        user = self.get_user(telegram_id)
        if not user or not user.get("session_data"):
            return None
        try:
            return pickle.loads(base64.b64decode(user["session_data"]))
        except Exception as e:
            logger.warning(f"Failed to deserialize session: {e}")
            return None

    # ─────────────────────────────────────────────────────────────
    # Conversation History
    # ─────────────────────────────────────────────────────────────

    def get_conversation(self, telegram_id: str) -> list[dict]:
        """Get conversation history for a user."""
        if self._supabase:
            user = self.get_user(telegram_id)
            return user.get("conversation", []) if user else []
        return _conversations.get(telegram_id, [])

    def add_to_conversation(self, telegram_id: str, role: str, content: str) -> None:
        """Add a message to conversation history."""
        conversation = self.get_conversation(telegram_id)
        conversation.append({"role": role, "content": content})

        # Trim to max turns (user + assistant pairs)
        max_messages = config.max_conversation_turns * 2
        if len(conversation) > max_messages:
            conversation = conversation[-max_messages:]

        if self._supabase:
            self._supabase.table(config.supabase_users_table).update(
                {"conversation": conversation, "updated_at": datetime.now(UTC).isoformat()}
            ).eq("telegram_id", telegram_id).execute()
        else:
            _conversations[telegram_id] = conversation

    def clear_conversation(self, telegram_id: str) -> None:
        """Clear conversation history."""
        if self._supabase:
            self._supabase.table(config.supabase_users_table).update(
                {"conversation": [], "updated_at": datetime.now(UTC).isoformat()}
            ).eq("telegram_id", telegram_id).execute()
        else:
            _conversations[telegram_id] = []

    def get_message_count(self, telegram_id: str) -> int:
        """Get number of user messages in current conversation."""
        conversation = self.get_conversation(telegram_id)
        return len([m for m in conversation if m["role"] == "user"])

    def is_session_expired(self, telegram_id: str) -> bool:
        """Check if conversation has reached max turns."""
        return self.get_message_count(telegram_id) >= config.max_conversation_turns

    # ─────────────────────────────────────────────────────────────
    # Logging (optional - for analytics)
    # ─────────────────────────────────────────────────────────────

    def log_interaction(
        self,
        telegram_id: str,
        user_message: str,
        bot_response: str,
        **extra,
    ) -> None:
        """Log an interaction (if logging table exists)."""
        if not self._supabase:
            return
        try:
            self._supabase.table(config.supabase_logs_table).insert({
                "telegram_id": telegram_id,
                "user_message": user_message,
                "bot_response": bot_response,
                "created_at": datetime.now(UTC).isoformat(),
                **extra,
            }).execute()
        except Exception as e:
            logger.debug(f"Logging failed (table may not exist): {e}")


# Global database instance
db = Database()
