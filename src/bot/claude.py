"""Claude AI client with tool use support."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

import anthropic

from bot.config import config

logger = logging.getLogger(__name__)


class ClaudeClient:
    """Claude API client with tool use support."""

    def __init__(self):
        self._client = anthropic.Anthropic(api_key=config.anthropic_key)

    def chat(
        self,
        messages: list[dict],
        tools: list[dict],
        system_prompt: str,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> anthropic.types.Message:
        """Send a chat request to Claude with optional tools."""
        return self._client.messages.create(
            model=model or config.claude_model,
            max_tokens=max_tokens or config.max_tokens,
            system=system_prompt,
            tools=tools if tools else None,  # type: ignore[arg-type]
            messages=messages,  # type: ignore[arg-type]
        )

    def chat_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
        execute_tool: Callable[[str, dict[str, Any]], str],
        system_prompt: str,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Chat with automatic tool execution loop. Returns final text response."""
        response = self.chat(
            messages=messages,
            tools=tools,
            system_prompt=system_prompt,
            model=model,
            max_tokens=max_tokens,
        )

        # Tool use loop
        while response.stop_reason == "tool_use":
            tool_block = next(b for b in response.content if b.type == "tool_use")
            logger.info(f"Executing tool: {tool_block.name}")

            try:
                tool_result = execute_tool(tool_block.name, tool_block.input)
            except Exception as e:
                logger.error(f"Tool {tool_block.name} failed: {e}")
                tool_result = f"Error: {e}"

            # Add assistant response and tool result
            messages.append({"role": "assistant", "content": response.content})
            messages.append({
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": tool_block.id, "content": tool_result}
                ],
            })

            # Continue conversation
            response = self.chat(
                messages=messages,
                tools=tools,
                system_prompt=system_prompt,
                model=model,
                max_tokens=max_tokens,
            )

        # Extract text response
        return next(
            (b.text for b in response.content if hasattr(b, "text")),
            "Sorry, I couldn't process that request.",
        )


# Global client instance (lazy loaded)
_client: ClaudeClient | None = None


def get_claude() -> ClaudeClient:
    """Get or create Claude client."""
    global _client
    if _client is None:
        _client = ClaudeClient()
    return _client
