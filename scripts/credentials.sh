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

  validate)
    echo "Validating credentials..."
    errors=0

    # Check Telegram token
    echo -n "Telegram token: "
    TG_TOKEN=$(get_cred "telegram-${PROJECT}-bot" 2>/dev/null)
    if [ -z "$TG_TOKEN" ]; then
      echo "✗ MISSING"
      errors=$((errors + 1))
    else
      TG_RESPONSE=$(curl -s "https://api.telegram.org/bot${TG_TOKEN}/getMe")
      if echo "$TG_RESPONSE" | grep -q '"ok":true'; then
        BOT_USERNAME=$(echo "$TG_RESPONSE" | grep -o '"username":"[^"]*"' | cut -d'"' -f4)
        echo "✓ Valid (@$BOT_USERNAME)"
      else
        echo "✗ INVALID (API rejected token)"
        errors=$((errors + 1))
      fi
    fi

    # Check Anthropic API key
    echo -n "Anthropic API key: "
    ANTHROPIC_KEY=$(get_cred "anthropic-api-key" 2>/dev/null)
    if [ -z "$ANTHROPIC_KEY" ]; then
      echo "✗ MISSING"
      errors=$((errors + 1))
    else
      ANTHROPIC_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" \
        -H "x-api-key: $ANTHROPIC_KEY" \
        -H "anthropic-version: 2023-06-01" \
        -H "content-type: application/json" \
        -d '{"model":"claude-sonnet-4-20250514","max_tokens":1,"messages":[{"role":"user","content":"hi"}]}' \
        "https://api.anthropic.com/v1/messages")
      if [ "$ANTHROPIC_RESPONSE" = "200" ]; then
        echo "✓ Valid"
      elif [ "$ANTHROPIC_RESPONSE" = "401" ]; then
        echo "✗ INVALID (authentication failed)"
        errors=$((errors + 1))
      else
        echo "? Unknown (HTTP $ANTHROPIC_RESPONSE)"
      fi
    fi

    # Check Supabase (optional)
    echo -n "Supabase: "
    SUPA_URL=$(get_cred "supabase-${PROJECT}-url" 2>/dev/null)
    SUPA_KEY=$(get_cred "supabase-${PROJECT}-key" 2>/dev/null)
    if [ -z "$SUPA_URL" ] || [ -z "$SUPA_KEY" ]; then
      echo "- Skipped (not configured)"
    else
      SUPA_RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" \
        -H "apikey: $SUPA_KEY" \
        -H "Authorization: Bearer $SUPA_KEY" \
        "${SUPA_URL}/rest/v1/")
      if [ "$SUPA_RESPONSE" = "200" ]; then
        echo "✓ Valid"
      else
        echo "✗ INVALID (HTTP $SUPA_RESPONSE)"
        errors=$((errors + 1))
      fi
    fi

    # Check encryption key (optional)
    echo -n "Encryption key: "
    ENC_KEY=$(get_cred "${PROJECT}-encryption-key" 2>/dev/null)
    if [ -z "$ENC_KEY" ]; then
      echo "- Skipped (not configured)"
    else
      # Fernet keys are base64 and 44 characters
      if [ ${#ENC_KEY} -eq 44 ]; then
        echo "✓ Valid format"
      else
        echo "✗ INVALID (wrong length, expected 44 chars)"
        errors=$((errors + 1))
      fi
    fi

    echo ""
    if [ $errors -eq 0 ]; then
      echo "All credentials validated!"
      exit 0
    else
      echo "$errors credential(s) failed validation"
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

    # Pre-flight check: verify Fly app exists
    if ! fly status --app "$FLY_APP" > /dev/null 2>&1; then
      echo ""
      echo "ERROR: Fly.io app '$FLY_APP' does not exist."
      echo ""
      echo "Create it first with:"
      echo "  fly apps create $FLY_APP"
      echo ""
      exit 1
    fi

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
    echo "  validate    - Test that credentials actually work (calls APIs)"
    echo "  start       - Start the bot locally with Keychain credentials"
    echo ""
    echo "Fly.io production:"
    echo "  fly-setup   - Push all credentials from Keychain to Fly.io"
    echo "  fly-secrets - List secrets configured on Fly.io"
    echo "  deploy      - Deploy to Fly.io"
    exit 1
    ;;
esac
