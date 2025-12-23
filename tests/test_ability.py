"""Tests for ability loading and execution."""

from __future__ import annotations

import importlib
from typing import Any
from unittest.mock import MagicMock, patch

import pytest


class TestAbilityLoading:
    """Tests for ability module loading."""

    def test_example_ability_exports_tools(self) -> None:
        """Example ability exports TOOLS list."""
        from bot._example import tools

        assert hasattr(tools, "TOOLS")
        assert isinstance(tools.TOOLS, list)
        assert len(tools.TOOLS) >= 1

    def test_example_ability_exports_execute_tool(self) -> None:
        """Example ability exports execute_tool function."""
        from bot._example import tools

        assert hasattr(tools, "execute_tool")
        assert callable(tools.execute_tool)

    def test_example_ability_exports_system_prompt(self) -> None:
        """Example ability exports SYSTEM_PROMPT_ADDITION."""
        from bot._example import tools

        assert hasattr(tools, "SYSTEM_PROMPT_ADDITION")
        assert isinstance(tools.SYSTEM_PROMPT_ADDITION, str)

    def test_example_ability_exports_help_text(self) -> None:
        """Example ability exports HELP_TEXT."""
        from bot._example import tools

        assert hasattr(tools, "HELP_TEXT")
        assert isinstance(tools.HELP_TEXT, str)

    def test_tools_have_required_fields(self) -> None:
        """Each tool has name, description, and input_schema."""
        from bot._example import tools

        for tool in tools.TOOLS:
            assert "name" in tool, f"Tool missing 'name': {tool}"
            assert "description" in tool, f"Tool missing 'description': {tool}"
            assert "input_schema" in tool, f"Tool missing 'input_schema': {tool}"

    def test_tool_input_schema_is_valid(self) -> None:
        """Tool input schemas have required structure."""
        from bot._example import tools

        for tool in tools.TOOLS:
            schema = tool["input_schema"]
            assert schema.get("type") == "object"
            assert "properties" in schema


class TestExampleAbilityTools:
    """Tests for the example ability tool execution."""

    def test_example_greet_returns_greeting(self) -> None:
        """example_greet tool returns personalized greeting."""
        from bot._example.tools import execute_tool

        result = execute_tool("example_greet", {"name": "Alice"}, {})
        assert "Alice" in result
        assert "Hello" in result or "hello" in result.lower()

    def test_example_greet_default_name(self) -> None:
        """example_greet uses default name when not provided."""
        from bot._example.tools import execute_tool

        result = execute_tool("example_greet", {}, {})
        assert "friend" in result.lower()

    def test_example_add_returns_sum(self) -> None:
        """example_add tool returns correct sum."""
        from bot._example.tools import execute_tool

        result = execute_tool("example_add", {"a": 5, "b": 3}, {})
        assert "8" in result

    def test_example_add_handles_floats(self) -> None:
        """example_add handles floating point numbers."""
        from bot._example.tools import execute_tool

        result = execute_tool("example_add", {"a": 2.5, "b": 1.5}, {})
        assert "4" in result

    def test_unknown_tool_returns_error(self) -> None:
        """Unknown tool name returns error message."""
        from bot._example.tools import execute_tool

        result = execute_tool("nonexistent_tool", {}, {})
        assert "Unknown" in result or "unknown" in result.lower()


class TestAbilityContext:
    """Tests for tool execution context."""

    def test_execute_tool_receives_telegram_id(self, sample_execute_tool) -> None:
        """Tool executor receives telegram_id in context."""
        context = {"telegram_id": "12345", "user": {}, "session_data": None}
        # This is a demonstration - in real ability you'd use context
        result = sample_execute_tool("test_tool", {"arg1": "value"}, context)
        assert "value" in result

    def test_execute_tool_receives_user_dict(self, sample_execute_tool) -> None:
        """Tool executor receives user dict in context."""
        user = {"telegram_id": "123", "telegram_username": "testuser"}
        context = {"telegram_id": "123", "user": user, "session_data": None}
        result = sample_execute_tool("test_tool", {"arg1": "test"}, context)
        assert result is not None

    def test_execute_tool_receives_session_data(self, sample_execute_tool) -> None:
        """Tool executor receives session_data in context."""
        session = {"preference": "dark"}
        context = {"telegram_id": "123", "user": {}, "session_data": session}
        result = sample_execute_tool("test_tool", {"arg1": "test"}, context)
        assert result is not None


class TestDynamicAbilityLoading:
    """Tests for dynamic ability module loading."""

    def test_load_ability_via_importlib(self) -> None:
        """Ability can be loaded dynamically via importlib."""
        module = importlib.import_module("bot._example.tools")
        tools = getattr(module, "TOOLS", [])
        execute = getattr(module, "execute_tool", None)

        assert len(tools) >= 1
        assert execute is not None
        assert callable(execute)

    def test_missing_ability_raises_import_error(self) -> None:
        """Loading non-existent ability raises ImportError."""
        with pytest.raises(ImportError):
            importlib.import_module("bot.nonexistent.tools")

    def test_getattr_with_default_for_missing_exports(self) -> None:
        """Missing exports can use getattr defaults."""
        module = importlib.import_module("bot._example.tools")

        # These exist
        assert getattr(module, "TOOLS", []) != []
        assert getattr(module, "execute_tool", None) is not None

        # This doesn't exist, should return default
        assert getattr(module, "NONEXISTENT_EXPORT", "default") == "default"
