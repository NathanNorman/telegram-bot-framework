#!/bin/bash
# Create a new Telegram bot from this template
# Usage: ./scripts/new-bot.sh [bot-name] [target-directory]
#
# Example: ./scripts/new-bot.sh weather-bot ~/weather-bot

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_step() { echo -e "${BLUE}==>${NC} $1"; }
print_success() { echo -e "${GREEN}✓${NC} $1"; }
print_warning() { echo -e "${YELLOW}⚠${NC} $1"; }
print_error() { echo -e "${RED}✗${NC} $1"; }

# Get script directory (template root)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATE_DIR="$(dirname "$SCRIPT_DIR")"

# ─────────────────────────────────────────────────────────────
# Gather information
# ─────────────────────────────────────────────────────────────

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║           Telegram Bot Template - New Bot Setup          ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Bot name (used for Keychain, Fly app, directory)
if [ -n "$1" ]; then
    BOT_ID="$1"
else
    read -p "Bot ID (lowercase, no spaces, e.g., 'weather-bot'): " BOT_ID
fi

# Validate bot ID
if [[ ! "$BOT_ID" =~ ^[a-z0-9-]+$ ]]; then
    print_error "Bot ID must be lowercase letters, numbers, and hyphens only"
    exit 1
fi

# Target directory
if [ -n "$2" ]; then
    TARGET_DIR="$2"
else
    DEFAULT_DIR="$HOME/$BOT_ID"
    read -p "Target directory [$DEFAULT_DIR]: " TARGET_DIR
    TARGET_DIR="${TARGET_DIR:-$DEFAULT_DIR}"
fi

# Expand ~ if present
TARGET_DIR="${TARGET_DIR/#\~/$HOME}"

if [ -d "$TARGET_DIR" ]; then
    print_error "Directory already exists: $TARGET_DIR"
    exit 1
fi

# Bot display name
read -p "Bot display name (e.g., 'Weather Bot'): " BOT_NAME
BOT_NAME="${BOT_NAME:-$BOT_ID}"

# Bot description
read -p "Bot description: " BOT_DESCRIPTION
BOT_DESCRIPTION="${BOT_DESCRIPTION:-I can help you with tasks.}"

# Ability name
read -p "Ability name (e.g., 'weather', will create src/bot/weather/): " ABILITY_NAME
ABILITY_NAME="${ABILITY_NAME:-myability}"

# Validate ability name (must be valid Python module name)
if [[ ! "$ABILITY_NAME" =~ ^[a-z][a-z0-9_]*$ ]]; then
    print_error "Ability name must be a valid Python identifier (lowercase letters, numbers, underscores, cannot start with number)"
    exit 1
fi

echo ""
print_step "Configuration Summary"
echo "  Bot ID:       $BOT_ID"
echo "  Directory:    $TARGET_DIR"
echo "  Display Name: $BOT_NAME"
echo "  Description:  $BOT_DESCRIPTION"
echo "  Ability:      $ABILITY_NAME"
echo ""

read -p "Continue? [Y/n] " confirm
if [[ "$confirm" == "n" || "$confirm" == "N" ]]; then
    echo "Aborted."
    exit 1
fi

# ─────────────────────────────────────────────────────────────
# Create new bot directory
# ─────────────────────────────────────────────────────────────

print_step "Creating bot directory..."

mkdir -p "$TARGET_DIR"

# Copy template files (excluding .git, .claude-work, etc.)
cp -r "$TEMPLATE_DIR/src" "$TARGET_DIR/"
cp -r "$TEMPLATE_DIR/scripts" "$TARGET_DIR/"
cp -r "$TEMPLATE_DIR/tests" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/pyproject.toml" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/Dockerfile" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/fly.toml" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/README.md" "$TARGET_DIR/"
cp "$TEMPLATE_DIR/Makefile" "$TARGET_DIR/"
[ -f "$TEMPLATE_DIR/.gitignore" ] && cp "$TEMPLATE_DIR/.gitignore" "$TARGET_DIR/"
[ -f "$TEMPLATE_DIR/CONTRIBUTING.md" ] && cp "$TEMPLATE_DIR/CONTRIBUTING.md" "$TARGET_DIR/"
[ -f "$TEMPLATE_DIR/.env.example" ] && cp "$TEMPLATE_DIR/.env.example" "$TARGET_DIR/"

print_success "Created $TARGET_DIR"

# ─────────────────────────────────────────────────────────────
# Create ability from template
# ─────────────────────────────────────────────────────────────

print_step "Creating ability: $ABILITY_NAME..."

ABILITY_DIR="$TARGET_DIR/src/bot/$ABILITY_NAME"
cp -r "$TARGET_DIR/src/bot/_example" "$ABILITY_DIR"

print_success "Created $ABILITY_DIR"

# ─────────────────────────────────────────────────────────────
# Update configuration files
# ─────────────────────────────────────────────────────────────

print_step "Updating configuration files..."

# Update main.py to use the new ability
sed -i '' "s|ABILITY_MODULE = \"bot._example.tools\"|ABILITY_MODULE = \"bot.$ABILITY_NAME.tools\"|" "$TARGET_DIR/src/bot/main.py"
print_success "Updated src/bot/main.py"

# Update fly.toml
sed -i '' "s|app = 'your-bot-name'|app = '$BOT_ID'|" "$TARGET_DIR/fly.toml"
sed -i '' "s|BOT_NAME = \"Assistant\"|BOT_NAME = \"$BOT_NAME\"|" "$TARGET_DIR/fly.toml"
sed -i '' "s|BOT_DESCRIPTION = \"I can help you with tasks.\"|BOT_DESCRIPTION = \"$BOT_DESCRIPTION\"|" "$TARGET_DIR/fly.toml"
print_success "Updated fly.toml"

# Update credentials.sh
sed -i '' "s|PROJECT=\"mybot\"|PROJECT=\"$BOT_ID\"|" "$TARGET_DIR/scripts/credentials.sh"
sed -i '' "s|FLY_APP=\"mybot\"|FLY_APP=\"$BOT_ID\"|" "$TARGET_DIR/scripts/credentials.sh"
sed -i '' "s|BOT_NAME=\"My Bot\"|BOT_NAME=\"$BOT_NAME\"|" "$TARGET_DIR/scripts/credentials.sh"
sed -i '' "s|BOT_DESCRIPTION=\"I help you with things.\"|BOT_DESCRIPTION=\"$BOT_DESCRIPTION\"|" "$TARGET_DIR/scripts/credentials.sh"
print_success "Updated scripts/credentials.sh"

# Update pyproject.toml
sed -i '' "s|name = \"telegram-bot-template\"|name = \"$BOT_ID\"|" "$TARGET_DIR/pyproject.toml"
sed -i '' "s|description = \"Template for building Telegram bots with Claude AI\"|description = \"$BOT_DESCRIPTION\"|" "$TARGET_DIR/pyproject.toml"
print_success "Updated pyproject.toml"

# ─────────────────────────────────────────────────────────────
# Initialize git repo
# ─────────────────────────────────────────────────────────────

print_step "Initializing git repository..."

cd "$TARGET_DIR"
git init -q
git add -A
git commit -q -m "Initial commit: $BOT_NAME bot from template"
print_success "Git repository initialized"

# ─────────────────────────────────────────────────────────────
# Generate encryption key
# ─────────────────────────────────────────────────────────────

print_step "Installing dependencies and generating encryption key..."

cd "$TARGET_DIR"
uv sync -q 2>/dev/null || print_warning "Could not install dependencies (uv not available?)"
ENCRYPTION_KEY=$(uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" 2>/dev/null || echo "")

if [ -n "$ENCRYPTION_KEY" ]; then
    print_success "Encryption key generated"
else
    print_warning "Could not generate encryption key (run 'uv sync' first)"
fi

# ─────────────────────────────────────────────────────────────
# Summary and next steps
# ─────────────────────────────────────────────────────────────

echo ""
echo "╔══════════════════════════════════════════════════════════╗"
echo "║                    Setup Complete!                       ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
echo "Your new bot is ready at: $TARGET_DIR"
echo ""
echo "─────────────────────────────────────────────────────────────"
echo "NEXT STEPS:"
echo "─────────────────────────────────────────────────────────────"
echo ""
echo "1. CREATE TELEGRAM BOT"
echo "   - Message @BotFather on Telegram"
echo "   - Send /newbot and follow prompts"
echo "   - Save the token:"
echo ""
echo "   security add-generic-password -a \"\$(whoami)\" -s \"telegram-$BOT_ID-bot\" -w \"YOUR_TOKEN\" -U"
echo ""
echo "2. STORE ANTHROPIC KEY (if not already stored)"
echo ""
echo "   security add-generic-password -a \"\$(whoami)\" -s \"anthropic-api-key\" -w \"YOUR_KEY\" -U"
echo ""

if [ -n "$ENCRYPTION_KEY" ]; then
echo "3. STORE ENCRYPTION KEY"
echo ""
echo "   security add-generic-password -a \"\$(whoami)\" -s \"$BOT_ID-encryption-key\" -w \"$ENCRYPTION_KEY\" -U"
echo ""
echo "4. (OPTIONAL) SET UP SUPABASE"
else
echo "3. (OPTIONAL) SET UP SUPABASE"
fi

echo "   - Create project at supabase.com"
echo "   - Run the SQL schema (see README.md)"
echo "   - Store credentials:"
echo ""
echo "   security add-generic-password -a \"\$(whoami)\" -s \"supabase-$BOT_ID-url\" -w \"URL\" -U"
echo "   security add-generic-password -a \"\$(whoami)\" -s \"supabase-$BOT_ID-key\" -w \"KEY\" -U"
echo ""

if [ -n "$ENCRYPTION_KEY" ]; then
echo "5. IMPLEMENT YOUR ABILITY"
else
echo "4. IMPLEMENT YOUR ABILITY"
fi
echo "   Edit: $TARGET_DIR/src/bot/$ABILITY_NAME/tools.py"
echo "   - Define TOOLS list"
echo "   - Implement execute_tool()"
echo "   - Add SYSTEM_PROMPT_ADDITION"
echo "   - Add HELP_TEXT"
echo ""

if [ -n "$ENCRYPTION_KEY" ]; then
echo "6. TEST LOCALLY"
else
echo "5. TEST LOCALLY"
fi
echo ""
echo "   cd $TARGET_DIR"
echo "   ./scripts/credentials.sh check   # Verify credentials"
echo "   ./scripts/credentials.sh start   # Run locally"
echo ""

if [ -n "$ENCRYPTION_KEY" ]; then
echo "7. DEPLOY TO FLY.IO"
else
echo "6. DEPLOY TO FLY.IO"
fi
echo ""
echo "   fly apps create $BOT_ID"
echo "   ./scripts/credentials.sh fly-setup"
echo "   fly deploy"
echo ""
echo "─────────────────────────────────────────────────────────────"
echo ""
print_success "Happy bot building!"
echo ""
