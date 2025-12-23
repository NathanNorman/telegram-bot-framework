"""Configuration management."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass
class Config:
    """Bot configuration from environment variables."""

    # Required (lazy-loaded to allow ability imports without full env)
    _telegram_token: str | None = field(default=None, repr=False)
    _anthropic_key: str | None = field(default=None, repr=False)

    @property
    def telegram_token(self) -> str:
        """Get Telegram token, loading from env if needed."""
        if self._telegram_token is None:
            self._telegram_token = os.environ["TELEGRAM_BOT_TOKEN"]
        return self._telegram_token

    @property
    def anthropic_key(self) -> str:
        """Get Anthropic key, loading from env if needed."""
        if self._anthropic_key is None:
            self._anthropic_key = os.environ["ANTHROPIC_API_KEY"]
        return self._anthropic_key

    # Optional - Supabase (for multi-user persistence)
    supabase_url: str = field(default_factory=lambda: os.environ.get("SUPABASE_URL", ""))
    supabase_key: str = field(default_factory=lambda: os.environ.get("SUPABASE_KEY", ""))
    supabase_users_table: str = field(
        default_factory=lambda: os.environ.get("SUPABASE_USERS_TABLE", "users")
    )
    supabase_logs_table: str = field(
        default_factory=lambda: os.environ.get("SUPABASE_LOGS_TABLE", "interaction_logs")
    )

    # Optional - Encryption for stored credentials
    encryption_key: str = field(default_factory=lambda: os.environ.get("ENCRYPTION_KEY", ""))

    # Bot behavior
    bot_name: str = field(default_factory=lambda: os.environ.get("BOT_NAME", "Assistant"))
    bot_description: str = field(
        default_factory=lambda: os.environ.get("BOT_DESCRIPTION", "I can help you with tasks.")
    )
    max_conversation_turns: int = field(
        default_factory=lambda: int(os.environ.get("MAX_CONVERSATION_TURNS", "8"))
    )
    claude_model: str = field(
        default_factory=lambda: os.environ.get("CLAUDE_MODEL", "claude-haiku-4-5")
    )
    max_tokens: int = field(default_factory=lambda: int(os.environ.get("MAX_TOKENS", "300")))

    @property
    def has_supabase(self) -> bool:
        """Check if Supabase is configured."""
        return bool(self.supabase_url and self.supabase_key)

    @property
    def has_encryption(self) -> bool:
        """Check if encryption is configured."""
        return bool(self.encryption_key)


# Global config instance
config = Config()
