# Contributing

Thanks for your interest in contributing to the Telegram Bot Framework!

## Quick Start

```bash
# Clone the repo (update URL to your fork)
git clone https://github.com/NathanNorman/telegram-bot-framework
cd telegram-bot-framework

# Install dev dependencies
make install-dev

# Run tests
make test

# Run linters
make lint
make typecheck
```

## Development Workflow

1. **Fork and clone** the repository
2. **Create a branch** for your changes: `git checkout -b feature/my-feature`
3. **Make your changes** and add tests
4. **Run the checks**: `make lint && make typecheck && make test`
5. **Commit** with a clear message
6. **Push** and open a Pull Request

## Code Style

- **Python 3.12+** required
- **Type hints** on all public functions
- **Ruff** for linting and formatting
- **mypy** for type checking (relaxed mode for Telegram SDK compatibility)

Run before committing:
```bash
make fmt      # Auto-format code
make lint     # Check for issues
make typecheck # Verify types
```

## Testing

Tests are in `tests/` using pytest:

```bash
make test              # Run all tests
uv run pytest -v       # Verbose output
uv run pytest -k name  # Run specific tests
```

### Writing Tests

- Add tests for new features in `tests/test_<module>.py`
- Use fixtures from `tests/conftest.py`
- Mock external APIs (Telegram, Claude, Supabase)

Example:
```python
def test_my_feature(fresh_db, mock_env):
    """Test description."""
    # Arrange
    fresh_db.save_user(telegram_id="123")

    # Act
    result = my_function()

    # Assert
    assert result == expected
```

## Project Structure

```
src/bot/
├── main.py      # Bot entry, handlers
├── config.py    # Environment config
├── claude.py    # Claude API client
├── db.py        # Database layer
├── security.py  # Encryption
└── _example/    # Example ability template

tests/
├── conftest.py  # Shared fixtures
├── test_*.py    # Test modules
```

## Adding Features

### New Ability Patterns

If you're adding a new recipe/pattern:

1. Add the code example to `README.md` under "Common Recipes"
2. Keep examples self-contained and copy-pasteable
3. Include comments explaining key concepts

### Framework Changes

For changes to the core framework:

1. Update relevant tests
2. Update `CLAUDE.md` if behavior changes
3. Update `README.md` if user-facing

## Questions?

Open an issue for:
- Bug reports
- Feature requests
- Questions about contributing
