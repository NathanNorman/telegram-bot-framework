"""Tests for configuration loading."""

from __future__ import annotations

import os
from unittest.mock import patch

import pytest

from bot.config import Config


class TestConfig:
    """Tests for Config class."""

    def test_loads_bot_name_from_env(self, mock_env: dict[str, str]) -> None:
        """Config loads BOT_NAME from environment."""
        config = Config()
        assert config.bot_name == "Test Bot"

    def test_loads_bot_description_from_env(self, mock_env: dict[str, str]) -> None:
        """Config loads BOT_DESCRIPTION from environment."""
        config = Config()
        assert config.bot_description == "A test bot"

    def test_loads_max_tokens_as_int(self, mock_env: dict[str, str]) -> None:
        """Config converts MAX_TOKENS to integer."""
        config = Config()
        assert config.max_tokens == 100
        assert isinstance(config.max_tokens, int)

    def test_loads_max_conversation_turns_as_int(self, mock_env: dict[str, str]) -> None:
        """Config converts MAX_CONVERSATION_TURNS to integer."""
        config = Config()
        assert config.max_conversation_turns == 5
        assert isinstance(config.max_conversation_turns, int)

    def test_telegram_token_lazy_loads(self, mock_env: dict[str, str]) -> None:
        """Telegram token is lazy-loaded from environment."""
        config = Config()
        assert config.telegram_token == "test-telegram-token"

    def test_anthropic_key_lazy_loads(self, mock_env: dict[str, str]) -> None:
        """Anthropic key is lazy-loaded from environment."""
        config = Config()
        assert config.anthropic_key == "test-anthropic-key"

    def test_has_supabase_false_when_not_configured(self, mock_env: dict[str, str]) -> None:
        """has_supabase returns False when URL/key not set."""
        config = Config()
        assert config.has_supabase is False

    def test_has_supabase_true_when_configured(self) -> None:
        """has_supabase returns True when URL and key are set."""
        with patch.dict(
            os.environ,
            {"SUPABASE_URL": "https://test.supabase.co", "SUPABASE_KEY": "test-key"},
        ):
            config = Config()
            assert config.has_supabase is True

    def test_has_encryption_false_when_not_configured(self, mock_env: dict[str, str]) -> None:
        """has_encryption returns False when key not set."""
        config = Config()
        assert config.has_encryption is False

    def test_has_encryption_true_when_configured(self) -> None:
        """has_encryption returns True when key is set."""
        with patch.dict(os.environ, {"ENCRYPTION_KEY": "test-encryption-key"}):
            config = Config()
            assert config.has_encryption is True

    def test_default_claude_model(self, mock_env: dict[str, str]) -> None:
        """Default Claude model is set correctly."""
        config = Config()
        assert config.claude_model == "claude-haiku-4-5"

    def test_missing_telegram_token_raises(self) -> None:
        """Missing TELEGRAM_BOT_TOKEN raises KeyError."""
        with patch.dict(os.environ, {}, clear=True):
            config = Config()
            with pytest.raises(KeyError):
                _ = config.telegram_token

    def test_missing_anthropic_key_raises(self) -> None:
        """Missing ANTHROPIC_API_KEY raises KeyError."""
        with patch.dict(os.environ, {}, clear=True):
            config = Config()
            with pytest.raises(KeyError):
                _ = config.anthropic_key
