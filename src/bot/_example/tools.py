"""Example ability tools - copy and customize for your bot.

This file must export:
- TOOLS: List of Claude tool definitions
- execute_tool(name, args, context): Function to execute tools
- SYSTEM_PROMPT_ADDITION: Additional context for Claude (optional)
- HELP_TEXT: User-friendly help shown by /help command (optional)
"""

# Tool definitions for Claude
# See: https://docs.anthropic.com/en/docs/build-with-claude/tool-use
TOOLS = [
    {
        "name": "example_greet",
        "description": "Greet a user by name. Use this when the user asks to be greeted.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "The name to greet",
                },
            },
            "required": ["name"],
        },
    },
    {
        "name": "example_add",
        "description": "Add two numbers together. Use for basic math.",
        "input_schema": {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "First number"},
                "b": {"type": "number", "description": "Second number"},
            },
            "required": ["a", "b"],
        },
    },
]

# Additional context for Claude's system prompt
SYSTEM_PROMPT_ADDITION = """
You are an example bot demonstrating the bot framework.
You can greet users and do basic math.
This is a template - replace with your own abilities!
"""

# Help text shown to users (supports Markdown)
HELP_TEXT = """
*Example Bot* - A template for building Telegram bots

**What I can do:**
- Greet you by name
- Add numbers together

**Try saying:**
- "Hello, my name is Alex"
- "What's 5 plus 3?"

This is just an example - customize me for your needs!
"""


def execute_tool(name: str, args: dict, context: dict) -> str:
    """Execute a tool by name.

    Args:
        name: The tool name (matches TOOLS[].name)
        args: Arguments from Claude (matches input_schema)
        context: Execution context with:
            - telegram_id: User's Telegram ID
            - user: User record from database
            - session_data: Deserialized session data

    Returns:
        String result to send back to Claude
    """
    if name == "example_greet":
        user_name = args.get("name", "friend")
        return f"Hello, {user_name}! Nice to meet you."

    if name == "example_add":
        a = args.get("a", 0)
        b = args.get("b", 0)
        result = a + b
        return f"The sum of {a} and {b} is {result}."

    return f"Unknown tool: {name}"
