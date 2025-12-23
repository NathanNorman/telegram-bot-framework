# Telegram Bot Template

A template for building single-purpose Telegram bots powered by Claude AI. Each bot has one "ability" that defines its tools and behavior - the framework handles all infrastructure.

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
git clone https://github.com/yourusername/telegram-bot-template my-bot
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

        # Do the search...
        results = do_search(query, limit)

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

## Development

```bash
# Install dependencies
uv sync

# Run locally
./scripts/credentials.sh start

# Type checking
uv run mypy src/

# Linting
uv run ruff check src/
uv run ruff format src/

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

## License

MIT
