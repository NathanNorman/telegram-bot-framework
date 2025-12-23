#!/bin/bash
# Credential management for Telegram bots
# Usage: ./scripts/credentials.sh [list|check|start|fly-setup|fly-secrets|deploy]
#
# CUSTOMIZE THIS FILE:
# 1. Update PROJECT to match your bot name (lowercase, no spaces)
# 2. Update FLY_APP to match your Fly.io app name
# 3. Update BOT_NAME and BOT_DESCRIPTION
# 4. Add any ability-specific credentials to CREDENTIALS array

set -e

# ─────────────────────────────────────────────────────────────
# CUSTOMIZE THESE VALUES
# ─────────────────────────────────────────────────────────────

PROJECT="mybot"                    # Used for Keychain service names
FLY_APP="mybot"                    # Fly.io app name

# Bot display info
BOT_NAME="My Bot"
BOT_DESCRIPTION="I help you with things."

# Supabase table names (default: users, interaction_logs)
SUPABASE_USERS_TABLE="users"
SUPABASE_LOGS_TABLE="interaction_logs"

# Claude settings
MAX_TOKENS=300

# ─────────────────────────────────────────────────────────────
# CREDENTIALS (Keychain service names)
# ─────────────────────────────────────────────────────────────

CREDENTIALS=(
  "telegram-${PROJECT}-bot"        # Telegram bot token from @BotFather
  "supabase-${PROJECT}-url"        # Supabase project URL
  "supabase-${PROJECT}-key"        # Supabase service role key
  "${PROJECT}-encryption-key"      # Fernet encryption key (optional)
  "anthropic-api-key"              # Shared Anthropic API key
)

# ─────────────────────────────────────────────────────────────
# HELPER FUNCTIONS (don't modify)
# ─────────────────────────────────────────────────────────────

get_cred() {
  security find-generic-password -a "$(whoami)" -s "$1" -w 2>/dev/null
}

# ─────────────────────────────────────────────────────────────
# COMMANDS
# ─────────────────────────────────────────────────────────────

case "${1:-list}" in
  list)
    echo "=== $PROJECT credentials ==="
    for svc in "${CREDENTIALS[@]}"; do
      if get_cred "$svc" > /dev/null 2>&1; then
        echo "✓ $svc"
      else
        echo "✗ $svc (MISSING)"
      fi
    done
    ;;

  check)
    echo "Checking all credentials..."
    missing=0
    for svc in "${CREDENTIALS[@]}"; do
      if ! get_cred "$svc" > /dev/null 2>&1; then
        echo "MISSING: $svc"
        missing=$((missing + 1))
      fi
    done
    if [ $missing -eq 0 ]; then
      echo "All credentials present!"
      exit 0
    else
      echo "$missing credential(s) missing"
      exit 1
    fi
    ;;

  start)
    echo "Starting $BOT_NAME locally..."
    exec env \
      TELEGRAM_BOT_TOKEN="$(get_cred "telegram-${PROJECT}-bot")" \
      ANTHROPIC_API_KEY="$(get_cred "anthropic-api-key")" \
      SUPABASE_URL="$(get_cred "supabase-${PROJECT}-url")" \
      SUPABASE_KEY="$(get_cred "supabase-${PROJECT}-key")" \
      SUPABASE_USERS_TABLE="$SUPABASE_USERS_TABLE" \
      SUPABASE_LOGS_TABLE="$SUPABASE_LOGS_TABLE" \
      ENCRYPTION_KEY="$(get_cred "${PROJECT}-encryption-key")" \
      BOT_NAME="$BOT_NAME" \
      BOT_DESCRIPTION="$BOT_DESCRIPTION" \
      MAX_TOKENS=$MAX_TOKENS \
      uv run python -m bot.main
    ;;

  fly-setup)
    echo "Setting up Fly.io secrets for $FLY_APP..."
    echo "This will push all credentials from Keychain to Fly.io"
    read -p "Continue? [y/N] " confirm
    if [[ "$confirm" != "y" && "$confirm" != "Y" ]]; then
      echo "Aborted."
      exit 1
    fi

    fly secrets set \
      TELEGRAM_BOT_TOKEN="$(get_cred "telegram-${PROJECT}-bot")" \
      ANTHROPIC_API_KEY="$(get_cred "anthropic-api-key")" \
      SUPABASE_URL="$(get_cred "supabase-${PROJECT}-url")" \
      SUPABASE_KEY="$(get_cred "supabase-${PROJECT}-key")" \
      SUPABASE_USERS_TABLE="$SUPABASE_USERS_TABLE" \
      SUPABASE_LOGS_TABLE="$SUPABASE_LOGS_TABLE" \
      ENCRYPTION_KEY="$(get_cred "${PROJECT}-encryption-key")" \
      BOT_NAME="$BOT_NAME" \
      BOT_DESCRIPTION="$BOT_DESCRIPTION" \
      MAX_TOKENS="$MAX_TOKENS" \
      --app "$FLY_APP"

    echo "Done! Secrets set on Fly.io"
    ;;

  fly-secrets)
    echo "=== Fly.io secrets for $FLY_APP ==="
    fly secrets list --app "$FLY_APP"
    ;;

  deploy)
    echo "Deploying to Fly.io..."
    fly deploy --app "$FLY_APP"
    ;;

  *)
    echo "Usage: $0 [command]"
    echo ""
    echo "Local development:"
    echo "  list        - Show all credentials and their status"
    echo "  check       - Verify all required credentials exist"
    echo "  start       - Start the bot locally with Keychain credentials"
    echo ""
    echo "Fly.io production:"
    echo "  fly-setup   - Push all credentials from Keychain to Fly.io"
    echo "  fly-secrets - List secrets configured on Fly.io"
    echo "  deploy      - Deploy to Fly.io"
    exit 1
    ;;
esac
