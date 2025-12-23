"""Tests for Claude client."""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest


class TestClaudeClient:
    """Tests for ClaudeClient class."""

    def test_client_initializes_with_api_key(self, mock_env) -> None:
        """Client initializes with API key from config."""
        with patch("bot.claude.anthropic.Anthropic") as mock_cls:
            from bot.claude import ClaudeClient

            # Force fresh import
            client = ClaudeClient()
            mock_cls.assert_called_once_with(api_key="test-anthropic-key")

    def test_chat_calls_messages_create(self, mock_env, mock_anthropic) -> None:
        """chat() calls the Anthropic messages.create endpoint."""
        from bot.claude import ClaudeClient

        mock_response = MagicMock()
        mock_anthropic.messages.create.return_value = mock_response

        client = ClaudeClient()
        result = client.chat(
            messages=[{"role": "user", "content": "hello"}],
            tools=[],
            system_prompt="You are helpful",
        )

        mock_anthropic.messages.create.assert_called_once()
        call_kwargs = mock_anthropic.messages.create.call_args.kwargs
        assert call_kwargs["system"] == "You are helpful"
        assert call_kwargs["messages"] == [{"role": "user", "content": "hello"}]

    def test_chat_uses_config_defaults(self, mock_env) -> None:
        """chat() uses model and max_tokens from config."""
        with patch("bot.claude.anthropic.Anthropic") as mock_cls:
            mock_client = MagicMock()
            mock_cls.return_value = mock_client
            mock_client.messages.create.return_value = MagicMock()

            from bot.claude import ClaudeClient
            from bot.config import config

            client = ClaudeClient()
            client.chat(
                messages=[{"role": "user", "content": "hello"}],
                tools=[],
                system_prompt="test",
            )

            call_kwargs = mock_client.messages.create.call_args.kwargs
            # Should use values from config (which may be defaults if env not set at import time)
            assert call_kwargs["model"] == config.claude_model
            assert call_kwargs["max_tokens"] == config.max_tokens

    def test_chat_can_override_model(self, mock_env, mock_anthropic) -> None:
        """chat() can override the model."""
        from bot.claude import ClaudeClient

        mock_anthropic.messages.create.return_value = MagicMock()

        client = ClaudeClient()
        client.chat(
            messages=[{"role": "user", "content": "hello"}],
            tools=[],
            system_prompt="test",
            model="claude-sonnet-4-20250514",
        )

        call_kwargs = mock_anthropic.messages.create.call_args.kwargs
        assert call_kwargs["model"] == "claude-sonnet-4-20250514"


class TestChatWithTools:
    """Tests for chat_with_tools method."""

    def test_returns_text_when_no_tool_use(self, mock_env, mock_anthropic) -> None:
        """Returns text response when Claude doesn't use tools."""
        from bot.claude import ClaudeClient

        # Mock response with text content
        text_block = MagicMock()
        text_block.type = "text"
        text_block.text = "Hello! How can I help?"

        mock_response = MagicMock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [text_block]
        mock_anthropic.messages.create.return_value = mock_response

        client = ClaudeClient()
        result = client.chat_with_tools(
            messages=[{"role": "user", "content": "hello"}],
            tools=[],
            execute_tool=lambda n, a: "",
            system_prompt="test",
        )

        assert result == "Hello! How can I help?"

    def test_executes_tool_when_tool_use(self, mock_env, mock_anthropic) -> None:
        """Executes tool and continues conversation when Claude uses a tool."""
        from bot.claude import ClaudeClient

        # First response: tool use
        tool_block = MagicMock()
        tool_block.type = "tool_use"
        tool_block.name = "test_tool"
        tool_block.id = "tool_123"
        tool_block.input = {"arg1": "value1"}

        tool_response = MagicMock()
        tool_response.stop_reason = "tool_use"
        tool_response.content = [tool_block]

        # Second response: text
        text_block = MagicMock()
        text_block.type = "text"
        text_block.text = "The tool returned: result"

        text_response = MagicMock()
        text_response.stop_reason = "end_turn"
        text_response.content = [text_block]

        mock_anthropic.messages.create.side_effect = [tool_response, text_response]

        # Track tool execution
        executed_tools = []

        def execute(name: str, args: dict) -> str:
            executed_tools.append((name, args))
            return "result"

        client = ClaudeClient()
        result = client.chat_with_tools(
            messages=[{"role": "user", "content": "use a tool"}],
            tools=[{"name": "test_tool", "description": "test", "input_schema": {}}],
            execute_tool=execute,
            system_prompt="test",
        )

        # Verify tool was executed
        assert len(executed_tools) == 1
        assert executed_tools[0] == ("test_tool", {"arg1": "value1"})

        # Verify final response
        assert result == "The tool returned: result"

    def test_handles_tool_execution_error(self, mock_env, mock_anthropic) -> None:
        """Handles errors during tool execution gracefully."""
        from bot.claude import ClaudeClient

        # First response: tool use
        tool_block = MagicMock()
        tool_block.type = "tool_use"
        tool_block.name = "failing_tool"
        tool_block.id = "tool_456"
        tool_block.input = {}

        tool_response = MagicMock()
        tool_response.stop_reason = "tool_use"
        tool_response.content = [tool_block]

        # Second response: text after error
        text_block = MagicMock()
        text_block.type = "text"
        text_block.text = "I encountered an error"

        text_response = MagicMock()
        text_response.stop_reason = "end_turn"
        text_response.content = [text_block]

        mock_anthropic.messages.create.side_effect = [tool_response, text_response]

        def execute(name: str, args: dict) -> str:
            raise ValueError("Tool failed!")

        client = ClaudeClient()
        result = client.chat_with_tools(
            messages=[{"role": "user", "content": "use a tool"}],
            tools=[{"name": "failing_tool", "description": "test", "input_schema": {}}],
            execute_tool=execute,
            system_prompt="test",
        )

        # Should still return a response (Claude handles the error)
        assert result == "I encountered an error"


class TestGetClaude:
    """Tests for get_claude singleton function."""

    def test_returns_same_instance(self, mock_env, mock_anthropic) -> None:
        """get_claude returns the same instance on multiple calls."""
        # Reset the global client
        import bot.claude

        bot.claude._client = None

        from bot.claude import get_claude

        client1 = get_claude()
        client2 = get_claude()

        assert client1 is client2

    def test_creates_instance_on_first_call(self, mock_env, mock_anthropic) -> None:
        """get_claude creates a new instance on first call."""
        # Reset the global client
        import bot.claude

        bot.claude._client = None

        from bot.claude import get_claude

        client = get_claude()

        assert client is not None
        assert bot.claude._client is client
