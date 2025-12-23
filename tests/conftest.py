"""Shared test fixtures."""

from __future__ import annotations

import os
from typing import Any, Generator
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def mock_env() -> Generator[dict[str, str], None, None]:
    """Set up test environment variables."""
    test_env = {
        "TELEGRAM_BOT_TOKEN": "test-telegram-token",
        "ANTHROPIC_API_KEY": "test-anthropic-key",
        "BOT_NAME": "Test Bot",
        "BOT_DESCRIPTION": "A test bot",
        "MAX_TOKENS": "100",
        "MAX_CONVERSATION_TURNS": "5",
        "CLAUDE_MODEL": "claude-haiku-4-5",
        # No Supabase = in-memory mode
        "SUPABASE_URL": "",
        "SUPABASE_KEY": "",
        "ENCRYPTION_KEY": "",
    }
    with patch.dict(os.environ, test_env, clear=False):
        yield test_env


@pytest.fixture
def mock_anthropic() -> Generator[MagicMock, None, None]:
    """Mock the Anthropic client."""
    with patch("anthropic.Anthropic") as mock_cls:
        mock_client = MagicMock()
        mock_cls.return_value = mock_client
        yield mock_client


@pytest.fixture
def mock_telegram_update() -> MagicMock:
    """Create a mock Telegram Update object."""
    update = MagicMock()
    update.effective_user.id = 12345
    update.effective_user.username = "testuser"
    update.message.text = "Hello bot"
    update.message.reply_text = MagicMock()
    return update


@pytest.fixture
def mock_telegram_context() -> MagicMock:
    """Create a mock Telegram Context object."""
    return MagicMock()


@pytest.fixture
def sample_tools() -> list[dict[str, Any]]:
    """Sample tool definitions for testing."""
    return [
        {
            "name": "test_tool",
            "description": "A test tool",
            "input_schema": {
                "type": "object",
                "properties": {
                    "arg1": {"type": "string", "description": "First argument"},
                },
                "required": ["arg1"],
            },
        },
        {
            "name": "math_tool",
            "description": "Do math",
            "input_schema": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                },
                "required": ["a", "b"],
            },
        },
    ]


@pytest.fixture
def sample_execute_tool():
    """Sample tool executor for testing."""

    def execute(name: str, args: dict[str, Any], context: dict[str, Any]) -> str:
        if name == "test_tool":
            return f"Executed with arg1={args.get('arg1')}"
        if name == "math_tool":
            return str(args.get("a", 0) + args.get("b", 0))
        return f"Unknown tool: {name}"

    return execute


@pytest.fixture
def fresh_db():
    """Get a fresh database instance with cleared state."""
    # Clear in-memory stores
    from bot import db as db_module

    db_module._memory_store.clear()
    db_module._conversations.clear()

    # Return fresh instance
    from bot.db import Database

    return Database()
