"""Main Telegram bot with Claude AI and ability integration.

This is a template bot framework. To create your own bot:
1. Copy _example/ to your_ability/
2. Implement your tools in your_ability/tools.py
3. Update ABILITY_MODULE below to point to your ability
4. Set environment variables (see README.md)
5. Deploy!
"""

from __future__ import annotations

import importlib
import logging
from datetime import datetime
from typing import TYPE_CHECKING, Any

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from bot.claude import get_claude
from bot.config import config
from bot.db import db

if TYPE_CHECKING:
    from collections.abc import Callable

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# Ability Configuration
# ─────────────────────────────────────────────────────────────
# Change this to your ability module path (e.g., "bot.weather.tools")
# The module should export: TOOLS, execute_tool, SYSTEM_PROMPT_ADDITION, HELP_TEXT

ABILITY_MODULE = "bot._example.tools"

# Loaded ability (populated at startup)
_ability_tools: list[dict] = []
_ability_execute: Callable[[str, dict, dict], str] | None = None
_ability_system_prompt: str = ""
_ability_help_text: str = ""


def _load_ability() -> None:
    """Load the configured ability module."""
    global _ability_tools, _ability_execute, _ability_system_prompt, _ability_help_text

    try:
        module = importlib.import_module(ABILITY_MODULE)
        _ability_tools = getattr(module, "TOOLS", [])
        _ability_execute = getattr(module, "execute_tool", None)
        _ability_system_prompt = getattr(module, "SYSTEM_PROMPT_ADDITION", "")
        _ability_help_text = getattr(module, "HELP_TEXT", "")
        logger.info(f"Loaded ability: {ABILITY_MODULE} ({len(_ability_tools)} tools)")
    except ImportError as e:
        logger.warning(f"Could not load ability {ABILITY_MODULE}: {e}")
        logger.info("Running without ability tools")


# ─────────────────────────────────────────────────────────────
# Command Handlers
# ─────────────────────────────────────────────────────────────


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    if not update.effective_user or not update.message:
        return
    telegram_id = str(update.effective_user.id)
    user = db.get_user(telegram_id)

    # Create user record if needed
    if not user:
        db.save_user(
            telegram_id=telegram_id,
            telegram_username=update.effective_user.username,
        )

    # Show ability help text or default welcome
    if _ability_help_text:
        await update.message.reply_text(_ability_help_text, parse_mode="Markdown")
    else:
        await update.message.reply_text(
            f"Hey! I'm {config.bot_name}.\n\n{config.bot_description}\n\n"
            "Just send me a message to get started!"
        )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /help command."""
    if not update.message:
        return
    if _ability_help_text:
        await update.message.reply_text(_ability_help_text, parse_mode="Markdown")
    else:
        await update.message.reply_text(
            f"I'm {config.bot_name}. {config.bot_description}\n\n"
            "Just send me a message and I'll help you out!\n\n"
            "Commands: /new (fresh start), /status (check session)"
        )


async def new_session(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /new command - clear conversation."""
    if not update.effective_user or not update.message:
        return
    telegram_id = str(update.effective_user.id)
    db.clear_conversation(telegram_id)
    await update.message.reply_text("Fresh start! How can I help?")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /status command."""
    if not update.effective_user or not update.message:
        return
    telegram_id = str(update.effective_user.id)
    user = db.get_user(telegram_id)
    message_count = db.get_message_count(telegram_id)

    if user:
        await update.message.reply_text(
            f"Session: {message_count}/{config.max_conversation_turns} messages\n"
            f"Send /new to start fresh."
        )
    else:
        await update.message.reply_text("Send /start to begin!")


# ─────────────────────────────────────────────────────────────
# Message Handler
# ─────────────────────────────────────────────────────────────


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle regular messages with Claude + abilities."""
    if not update.effective_user or not update.message:
        return
    telegram_id = str(update.effective_user.id)
    text = update.message.text or ""
    user = db.get_user(telegram_id)

    # Quick reset keywords
    if text.strip().lower() in ("new", "reset", "start over"):
        db.clear_conversation(telegram_id)
        await update.message.reply_text("Fresh start! How can I help?")
        return

    # Create user if needed
    if not user:
        db.save_user(
            telegram_id=telegram_id,
            telegram_username=update.effective_user.username,
        )
        user = db.get_user(telegram_id)

    # Check session limit
    if db.is_session_expired(telegram_id):
        await update.message.reply_text(
            "Session limit reached. Send /new or 'new' to start fresh."
        )
        return

    # Build conversation
    conversation = db.get_conversation(telegram_id)
    messages = conversation + [{"role": "user", "content": text}]

    # Build system prompt
    system_prompt = (
        f"You are {config.bot_name}, a helpful assistant.\n"
        f"Today is {datetime.now().strftime('%Y-%m-%d')} ({datetime.now().strftime('%A')}).\n\n"
        f"{config.bot_description}\n\n"
        "Keep responses concise - this is text messaging.\n"
    )

    # Add ability-specific prompt
    if _ability_system_prompt:
        system_prompt += f"\n{_ability_system_prompt}"

    # Context for tool execution
    tool_context = {
        "telegram_id": telegram_id,
        "user": user,
        "session_data": db.get_session(telegram_id),
    }

    def execute_tool(name: str, args: dict[str, Any]) -> str:
        if _ability_execute is None:
            return f"No ability loaded to execute tool: {name}"
        return _ability_execute(name, args, tool_context)

    try:
        # Get response from Claude
        reply = get_claude().chat_with_tools(
            messages=messages,
            tools=_ability_tools,
            execute_tool=execute_tool,
            system_prompt=system_prompt,
        )

        # Check for session ending
        current_count = db.get_message_count(telegram_id) + 1
        if current_count >= config.max_conversation_turns:
            reply += "\n\n(Session ended. Send /new to start fresh.)"

        # Save conversation
        db.add_to_conversation(telegram_id, "user", text)
        db.add_to_conversation(telegram_id, "assistant", reply)

        # Log interaction
        db.log_interaction(
            telegram_id=telegram_id,
            user_message=text,
            bot_response=reply,
            username=update.effective_user.username,
        )

        await update.message.reply_text(reply)

    except Exception as e:
        logger.error(f"Error handling message: {e}", exc_info=True)
        await update.message.reply_text(
            "Sorry, something went wrong. Please try again."
        )


# ─────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────


def main() -> None:
    """Run the bot."""
    # Load ability
    _load_ability()

    # Create application
    app = Application.builder().token(config.telegram_token).build()

    # Add handlers
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("new", new_session))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Run
    logger.info(f"Starting {config.bot_name}...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
