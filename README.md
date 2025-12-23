# Telegram Bot Template

<!-- TODO: Update badge URLs after pushing to your GitHub repository -->
[![CI](https://github.com/NathanNorman/telegram-bot-framework/actions/workflows/ci.yml/badge.svg)](https://github.com/NathanNorman/telegram-bot-framework/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A template for building single-purpose Telegram bots powered by Claude AI. Each bot has one "ability" that defines its tools and behavior - the framework handles all infrastructure.

> ⚠️ **macOS Required**: This template uses macOS Keychain for secure credential storage. Linux/Windows users need to modify `scripts/credentials.sh` to use environment variables or `.env` files instead.

> **Use this template**: Click the green "Use this template" button above to create your own bot repository.

## Quick Start

The fastest way to create a new bot:

```bash
./scripts/new-bot.sh
```

This interactive script will:
- Create a new directory with all template files
- Set up your ability folder
- Update all configuration files
- Initialize a git repository
- Generate an encryption key
- Print step-by-step instructions for completing setup

---

## Manual Setup

If you prefer to set things up manually, follow these steps:

### 1. Clone the Template

```bash
git clone https://github.com/NathanNorman/telegram-bot-framework my-bot
cd my-bot
rm -rf .git && git init
```

### 2. Create Your Telegram Bot

1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Send `/newbot` and follow the prompts
3. Copy the bot token

### 3. Store Credentials in Keychain

All secrets are stored in macOS Keychain, never in files:

```bash
# Required: Telegram bot token
security add-generic-password -a "$(whoami)" -s "telegram-mybot-bot" -w "YOUR_BOT_TOKEN" -U

# Required: Anthropic API key (you may already have this)
security add-generic-password -a "$(whoami)" -s "anthropic-api-key" -w "YOUR_API_KEY" -U

# Optional: Encryption key for storing user credentials
KEY=$(uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
security add-generic-password -a "$(whoami)" -s "mybot-encryption-key" -w "$KEY" -U

# Optional: Supabase for persistent storage
security add-generic-password -a "$(whoami)" -s "supabase-mybot-url" -w "https://xxx.supabase.co" -U
security add-generic-password -a "$(whoami)" -s "supabase-mybot-key" -w "YOUR_SERVICE_KEY" -U
```

### 4. Create Your Ability

```bash
cp -r src/bot/_example src/bot/myability
```

Edit `src/bot/myability/tools.py` - see [Creating an Ability](#creating-an-ability) below.

### 5. Update Configuration

**src/bot/main.py** - Point to your ability:
```python
ABILITY_MODULE = "bot.myability.tools"
```

**scripts/credentials.sh** - Update bot info:
```bash
PROJECT="mybot"
FLY_APP="mybot"
BOT_NAME="My Bot"
BOT_DESCRIPTION="I help you with things."
```

**fly.toml** - Update for deployment:
```toml
app = 'mybot'
BOT_NAME = "My Bot"
BOT_DESCRIPTION = "I help you with things."
```

### 6. Test Locally

```bash
# Check all credentials are set
./scripts/credentials.sh check

# Run the bot
./scripts/credentials.sh start
```

### 7. Deploy to Fly.io

```bash
fly apps create mybot
./scripts/credentials.sh fly-setup   # Push secrets to Fly.io
fly deploy
```

---

## Project Structure

```
├── scripts/
│   ├── new-bot.sh        # Create a new bot from this template
│   └── credentials.sh    # Manage credentials and run locally
├── src/bot/
│   ├── main.py           # Bot entry point, command handlers
│   ├── config.py         # Environment variable configuration
│   ├── claude.py         # Claude API client with tool use loop
│   ├── db.py             # Supabase or in-memory storage
│   ├── security.py       # Fernet encryption for credentials
│   └── _example/         # Example ability (copy this!)
│       ├── __init__.py
│       └── tools.py      # Tool definitions + execution
├── fly.toml              # Fly.io deployment config
├── Dockerfile            # Container build
└── pyproject.toml        # Python dependencies
```

---

## Creating an Ability

An ability defines what your bot can do. It's a folder in `src/bot/` containing a `tools.py` file.

### Required Exports

| Export | Type | Description |
|--------|------|-------------|
| `TOOLS` | `list[dict]` | Claude tool definitions |
| `execute_tool(name, args, context)` | `function` | Handle tool calls |

### Optional Exports

| Export | Type | Description |
|--------|------|-------------|
| `SYSTEM_PROMPT_ADDITION` | `str` | Extra context for Claude |
| `HELP_TEXT` | `str` | Shown to users via /help |

### Example: tools.py

```python
"""My ability - does cool things."""

TOOLS = [
    {
        "name": "myability_search",
        "description": "Search for something. Use when user asks to find things.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "What to search for",
                },
                "limit": {
                    "type": "integer",
                    "description": "Max results (default 5)",
                },
            },
            "required": ["query"],
        },
    },
]

SYSTEM_PROMPT_ADDITION = """
You help users search for things.

## How to respond
- Keep responses brief (this is text messaging)
- Always include relevant details
- If no results, suggest alternatives
"""

HELP_TEXT = """
I help you find things!

Examples:
- "Find restaurants nearby"
- "Search for Python tutorials"
"""


def execute_tool(name: str, args: dict, context: dict) -> str:
    """Execute a tool.

    Args:
        name: Tool name from TOOLS
        args: Arguments from Claude
        context: Contains telegram_id, user, session_data

    Returns:
        String result for Claude to use in response
    """
    if name == "myability_search":
        query = args.get("query", "")
        limit = args.get("limit", 5)

        # Example: search implementation (replace with your actual search logic)
        # This could call an external API, query a database, etc.
        results = [f"Result {i+1} for '{query}'" for i in range(min(limit, 3))]

        if not results:
            return f"No results for '{query}'"

        return "\n".join(f"- {r}" for r in results)

    return f"Unknown tool: {name}"
```

### Tool Context

The `context` dict passed to `execute_tool()` contains:

| Key | Type | Description |
|-----|------|-------------|
| `telegram_id` | `str` | User's Telegram ID |
| `user` | `dict` | User record from database |
| `session_data` | `dict` | Deserialized session (for API sessions, preferences) |

### Storing User Data

Use `session_data` to persist user preferences:

```python
from bot.db import db

def execute_tool(name: str, args: dict, context: dict) -> str:
    telegram_id = context["telegram_id"]

    # Read session data
    session = db.get_session(telegram_id) or {}
    user_preference = session.get("preference", "default")

    # Update session data
    session["preference"] = "new_value"
    db.update_session(telegram_id, session)
```

---

## Scripts Reference

### ./scripts/new-bot.sh

Creates a new bot from this template:

```bash
# Interactive mode
./scripts/new-bot.sh

# With arguments
./scripts/new-bot.sh weather-bot ~/weather-bot
```

### ./scripts/credentials.sh

Manages credentials and runs the bot:

```bash
./scripts/credentials.sh list        # Show credential status
./scripts/credentials.sh check       # Verify all credentials exist
./scripts/credentials.sh start       # Run bot locally
./scripts/credentials.sh fly-setup   # Push secrets to Fly.io
./scripts/credentials.sh fly-secrets # List Fly.io secrets
./scripts/credentials.sh deploy      # Deploy to Fly.io
```

---

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | Yes | - | From @BotFather |
| `ANTHROPIC_API_KEY` | Yes | - | Claude API key |
| `BOT_NAME` | No | "Assistant" | Display name |
| `BOT_DESCRIPTION` | No | "I can help you with tasks." | Bot description |
| `CLAUDE_MODEL` | No | "claude-haiku-4-5" | Claude model |
| `MAX_TOKENS` | No | 300 | Max response tokens |
| `MAX_CONVERSATION_TURNS` | No | 8 | Messages before session reset |
| `SUPABASE_URL` | No | - | Supabase project URL |
| `SUPABASE_KEY` | No | - | Supabase service role key |
| `SUPABASE_USERS_TABLE` | No | "users" | Users table name |
| `SUPABASE_LOGS_TABLE` | No | "interaction_logs" | Logs table name |
| `ENCRYPTION_KEY` | No | - | Fernet key for credential encryption |

---

## Telegram Commands

| Command | Description |
|---------|-------------|
| `/start` | Welcome message, shows ability help |
| `/help` | Show help text |
| `/new` | Clear conversation history |
| `/status` | Show session message count |

Quick reset: Typing "new", "reset", or "start over" also clears conversation.

---

## Database

### In-Memory Mode (Default)

With no Supabase configured, data is stored in memory:
- Good for development and testing
- Data resets on bot restart
- No setup required

### Supabase Mode (Production)

For persistent storage, set up Supabase:

1. Create a project at [supabase.com](https://supabase.com)

2. Run this SQL in the SQL Editor:

```sql
-- Users table
CREATE TABLE IF NOT EXISTS users (
  telegram_id TEXT PRIMARY KEY,
  telegram_username TEXT,
  session_data TEXT,
  conversation JSONB DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now()
);

-- Interaction logs
CREATE TABLE IF NOT EXISTS interaction_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  telegram_id TEXT NOT NULL,
  telegram_username TEXT,
  user_message TEXT NOT NULL,
  bot_response TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Index for faster log queries
CREATE INDEX IF NOT EXISTS idx_logs_telegram_id ON interaction_logs(telegram_id);
CREATE INDEX IF NOT EXISTS idx_logs_created_at ON interaction_logs(created_at DESC);
```

3. Store credentials:

```bash
security add-generic-password -a "$(whoami)" -s "supabase-mybot-url" -w "https://xxx.supabase.co" -U
security add-generic-password -a "$(whoami)" -s "supabase-mybot-key" -w "YOUR_SERVICE_ROLE_KEY" -U
```

### Custom Table Names

If you have multiple bots sharing a Supabase project, use custom table names:

```bash
# In credentials.sh
SUPABASE_USERS_TABLE="mybot_users"
SUPABASE_LOGS_TABLE="mybot_logs"
```

Then create tables with those names in Supabase.

---

## Deployment

### Fly.io (Recommended)

1. Install the Fly CLI: https://fly.io/docs/hands-on/install-flyctl/

2. Create your app:
```bash
fly apps create mybot
```

3. Push secrets from Keychain:
```bash
./scripts/credentials.sh fly-setup
```

4. Deploy:
```bash
fly deploy
```

5. Monitor:
```bash
fly logs --app mybot
fly status --app mybot
```

### Other Platforms

The bot runs as a long-polling process (no HTTP server needed). Deploy anywhere that supports:
- Python 3.12+
- Long-running processes
- Environment variables for secrets

---

## Common Recipes

These patterns show how to build common ability types.

### Recipe 1: External API Integration

Call external APIs (weather, news, etc.) from your tools:

```python
"""Weather ability - fetch weather data from API."""

import requests

TOOLS = [
    {
        "name": "get_weather",
        "description": "Get current weather for a city",
        "input_schema": {
            "type": "object",
            "properties": {
                "city": {"type": "string", "description": "City name"},
            },
            "required": ["city"],
        },
    },
]

SYSTEM_PROMPT_ADDITION = """
You can check the weather for any city.
Always include temperature and conditions in your response.
"""

# Store API key in context via session, or use environment variable
def execute_tool(name: str, args: dict, context: dict) -> str:
    if name == "get_weather":
        city = args.get("city", "")

        # Option 1: API key from environment
        import os
        api_key = os.environ.get("WEATHER_API_KEY", "")

        # Option 2: API key from user's stored credentials
        # api_key = context.get("session_data", {}).get("weather_api_key")

        try:
            response = requests.get(
                f"https://api.weatherapi.com/v1/current.json",
                params={"key": api_key, "q": city},
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()

            temp = data["current"]["temp_f"]
            condition = data["current"]["condition"]["text"]
            return f"Weather in {city}: {temp}°F, {condition}"

        except requests.RequestException as e:
            return f"Could not fetch weather: {e}"

    return f"Unknown tool: {name}"
```

### Recipe 2: Database-Backed Tools

Store and retrieve user-specific data:

```python
"""Notes ability - save and retrieve user notes."""

from bot.db import db

TOOLS = [
    {
        "name": "save_note",
        "description": "Save a note for the user",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["title", "content"],
        },
    },
    {
        "name": "list_notes",
        "description": "List all saved notes",
        "input_schema": {"type": "object", "properties": {}},
    },
]


def execute_tool(name: str, args: dict, context: dict) -> str:
    telegram_id = context["telegram_id"]

    # Get or initialize session data
    session = db.get_session(telegram_id) or {"notes": []}

    if name == "save_note":
        note = {"title": args["title"], "content": args["content"]}
        session.setdefault("notes", []).append(note)
        db.update_session(telegram_id, session)
        return f"Saved note: {args['title']}"

    if name == "list_notes":
        notes = session.get("notes", [])
        if not notes:
            return "No notes saved yet."
        return "\n".join(f"- {n['title']}: {n['content']}" for n in notes)

    return f"Unknown tool: {name}"
```

### Recipe 3: User Authentication / Stored Credentials

Store encrypted user credentials for external services:

```python
"""Service connector - authenticate with external service."""

from bot.db import db
from bot.security import encrypt, decrypt
from bot.config import config

TOOLS = [
    {
        "name": "connect_service",
        "description": "Connect to external service with API key",
        "input_schema": {
            "type": "object",
            "properties": {
                "api_key": {"type": "string", "description": "User's API key"},
            },
            "required": ["api_key"],
        },
    },
    {
        "name": "use_service",
        "description": "Use the connected service",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
            },
            "required": ["query"],
        },
    },
]


def execute_tool(name: str, args: dict, context: dict) -> str:
    telegram_id = context["telegram_id"]

    if name == "connect_service":
        api_key = args["api_key"]

        # Encrypt and store the API key
        if config.has_encryption:
            encrypted = encrypt(api_key)
            db.save_user(telegram_id=telegram_id, service_api_key=encrypted)
        else:
            # Store in session (not persistent without Supabase)
            session = db.get_session(telegram_id) or {}
            session["service_api_key"] = api_key
            db.update_session(telegram_id, session)

        return "Connected! Your API key has been securely stored."

    if name == "use_service":
        # Retrieve the stored API key
        api_key = db.get_decrypted_field(telegram_id, "service_api_key")

        if not api_key:
            # Try session fallback
            session = db.get_session(telegram_id) or {}
            api_key = session.get("service_api_key")

        if not api_key:
            return "Please connect first using your API key."

        # Use the API key...
        return f"Queried service for: {args['query']}"

    return f"Unknown tool: {name}"
```

### Recipe 4: Rate Limiting

Prevent abuse with simple rate limiting:

```python
"""Rate-limited ability."""

import time
from bot.db import db

# Rate limit: 10 requests per minute
RATE_LIMIT = 10
RATE_WINDOW = 60  # seconds

TOOLS = [
    {
        "name": "expensive_operation",
        "description": "An operation that should be rate limited",
        "input_schema": {"type": "object", "properties": {}},
    },
]


def check_rate_limit(telegram_id: str) -> tuple[bool, str]:
    """Check if user is within rate limit. Returns (allowed, message)."""
    session = db.get_session(telegram_id) or {}

    now = time.time()
    requests = session.get("rate_requests", [])

    # Remove old requests outside the window
    requests = [t for t in requests if now - t < RATE_WINDOW]

    if len(requests) >= RATE_LIMIT:
        wait_time = int(RATE_WINDOW - (now - requests[0]))
        return False, f"Rate limited. Try again in {wait_time} seconds."

    # Add this request
    requests.append(now)
    session["rate_requests"] = requests
    db.update_session(telegram_id, session)

    return True, ""


def execute_tool(name: str, args: dict, context: dict) -> str:
    telegram_id = context["telegram_id"]

    if name == "expensive_operation":
        allowed, message = check_rate_limit(telegram_id)
        if not allowed:
            return message

        # Do the expensive operation...
        return "Operation completed!"

    return f"Unknown tool: {name}"
```

### Recipe 5: Multi-Step Workflows

Handle complex operations that span multiple tool calls:

```python
"""Order ability - multi-step order workflow."""

from bot.db import db

TOOLS = [
    {
        "name": "start_order",
        "description": "Start a new order",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "add_item",
        "description": "Add item to current order",
        "input_schema": {
            "type": "object",
            "properties": {
                "item": {"type": "string"},
                "quantity": {"type": "integer"},
            },
            "required": ["item"],
        },
    },
    {
        "name": "complete_order",
        "description": "Complete and submit the order",
        "input_schema": {"type": "object", "properties": {}},
    },
]

SYSTEM_PROMPT_ADDITION = """
Guide users through ordering:
1. Start an order
2. Add items (can add multiple)
3. Complete the order

Always confirm items before completing.
"""


def execute_tool(name: str, args: dict, context: dict) -> str:
    telegram_id = context["telegram_id"]
    session = db.get_session(telegram_id) or {}

    if name == "start_order":
        session["current_order"] = {"items": [], "status": "in_progress"}
        db.update_session(telegram_id, session)
        return "Order started! What would you like to add?"

    if name == "add_item":
        order = session.get("current_order")
        if not order or order.get("status") != "in_progress":
            return "No active order. Start one first."

        item = {"name": args["item"], "quantity": args.get("quantity", 1)}
        order["items"].append(item)
        db.update_session(telegram_id, session)

        return f"Added {item['quantity']}x {item['name']}. Add more or complete order."

    if name == "complete_order":
        order = session.get("current_order")
        if not order or not order.get("items"):
            return "No items in order."

        # Process the order...
        items_summary = ", ".join(
            f"{i['quantity']}x {i['name']}" for i in order["items"]
        )

        # Clear the order
        session["current_order"] = None
        db.update_session(telegram_id, session)

        return f"Order completed! Items: {items_summary}"

    return f"Unknown tool: {name}"
```

---

## Development

```bash
# Install dependencies
make install

# Install with dev dependencies (for testing)
make install-dev

# Run locally
make dev

# Run tests
make test

# Type checking
make typecheck

# Linting
make lint
make fmt

# Run with manual env vars (alternative)
TELEGRAM_BOT_TOKEN=xxx ANTHROPIC_API_KEY=xxx uv run python -m bot.main
```

---

## Troubleshooting

### Bot not responding

1. Check logs: `fly logs --app mybot`
2. Verify credentials: `./scripts/credentials.sh check`
3. Ensure bot token is correct (message @BotFather to verify)

### "Session limit reached"

Users see this after MAX_CONVERSATION_TURNS messages. They can:
- Send `/new` to reset
- Type "new" or "reset"

Increase the limit in `fly.toml` if needed:
```toml
MAX_CONVERSATION_TURNS = "16"
```

### Tool errors

Check that your `execute_tool()` function:
- Handles all tool names in `TOOLS`
- Returns strings (not None or other types)
- Catches and handles exceptions

### Credential issues

```bash
# List all credentials
./scripts/credentials.sh list

# Test retrieving a specific credential
security find-generic-password -a "$(whoami)" -s "telegram-mybot-bot" -w
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup and guidelines.

---

## Using as a Template

### Option 1: GitHub Template (Recommended)

1. Click "Use this template" on GitHub
2. Name your new repository
3. Clone and run `./scripts/new-bot.sh`

### Option 2: Manual Clone

```bash
git clone https://github.com/NathanNorman/telegram-bot-framework my-bot
cd my-bot
rm -rf .git
git init
./scripts/new-bot.sh
```

---

## License

MIT
