"""ux-copy-mcp: an MCP server that checks UI copy against your own rules.

Run it with `python server.py` (stdio). Point RULES_DIR at another folder to
use a different set of rules.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

try:  # mcp 2.x
    from mcp.server.mcpserver import MCPServer
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as MCPServer

from copycheck import Rules, check_copy, lookup

RULES_DIR = Path(os.environ.get("RULES_DIR") or Path(__file__).parent / "rules")

mcp = MCPServer(
    "ux-copy",
    instructions=(
        "Checks UI copy (buttons, errors, empty states, confirmations, tooltips) "
        "against the team's voice, glossary and UI patterns. Call check_ux_copy "
        "with the copy and its surface, then rewrite anything marked fix."
    ),
)


def rules() -> Rules:
    # Read the files on every call so rule edits take effect without a restart.
    return Rules(RULES_DIR)


@mcp.resource("ux://voice-and-tone", mime_type="text/markdown")
def voice_and_tone() -> str:
    """The team's voice and tone rules."""
    return rules().voice


@mcp.resource("ux://glossary-and-patterns", mime_type="application/json")
def glossary_and_patterns() -> str:
    """Preferred terms, words to avoid, and rules for each UI surface."""
    r = rules()
    return json.dumps({"glossary": r.glossary, "ui_patterns": r.patterns}, indent=2)


@mcp.prompt()
def review_ux_copy(copy: str, surface: str = "any") -> str:
    """Review one piece of UI copy against the loaded rules."""
    return (
        f"Review this {surface.replace('_', ' ')} copy:\n\n“{copy}”\n\n"
        "First call the check_ux_copy tool with it. Then read the ux://voice-and-tone "
        "resource. Reply with: the verdict, each problem in one line, and two rewrites "
        "that pass every rule. Keep the meaning; change only the words."
    )


@mcp.tool()
def check_ux_copy(copy: str, surface: str = "any", goal: str = "") -> dict[str, Any]:
    """Check UI copy against the glossary and the rules for its surface.

    surface: where the copy appears, such as primary_button, error_message,
    empty_state, confirmation or tooltip. Use "any" if unsure.
    goal: optional, what the copy should get the reader to do.
    Returns a verdict (pass, check or fix) and one finding per broken rule.
    """
    report = check_copy(copy, rules(), surface=surface)
    if goal:
        report["goal"] = goal
    return report


@mcp.tool()
def lookup_ux_rule(topic_or_term: str) -> dict[str, Any]:
    """Find the glossary entries and UI pattern rules that mention a word or topic."""
    return lookup(topic_or_term, rules())


if __name__ == "__main__":
    mcp.run()
