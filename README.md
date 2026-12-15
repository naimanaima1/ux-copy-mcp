# ux-copy-mcp

**ux-copy-mcp is an MCP server that checks UI copy against your own writing rules, inside Claude or any app that speaks MCP.**

![ux-copy-mcp checking six UI strings: one passes, one needs a check, four need fixing](docs/demo.gif)

Your style guide lives in a doc nobody opens once work moves fast. This puts it where the writing happens. Ask your AI assistant to check a button, an error or an empty state, and it gets back exactly which of *your* rules the copy breaks, and why.

```text
You:     Check this primary button: "Click here to continue now!"
Claude:  Fix. Four problems:
         - "Click here" is vague link text.
         - 5 words; buttons stay at 3 or fewer.
         - No exclamation marks.
         - "Click" is a generic word; say what happens.
         Try: "Continue" or "Go to checkout".
```

## What it gives your assistant

| Kind | Name | What it does |
|---|---|---|
| Tool | `check_ux_copy` | Checks one piece of copy for its surface (button, error, empty state, confirmation, tooltip). Returns `pass`, `check` or `fix`, with one line per broken rule. |
| Tool | `lookup_ux_rule` | Finds every rule that mentions a word or topic, like "login" or "button". |
| Resource | `ux://voice-and-tone` | Your voice and tone rules. |
| Resource | `ux://glossary-and-patterns` | Preferred terms, words to avoid, and the rules for each surface. |
| Prompt | `review_ux_copy` | A ready-made review: runs the check, then writes two rewrites that pass. |

## Try it in two minutes

You need Python 3.10 or newer.

```bash
git clone https://github.com/naimanaima1/ux-copy-mcp
cd ux-copy-mcp
pip install mcp
python scripts/check_strings.py examples/sample-strings.json
```

That last line checks 11 sample strings with no AI at all, so you can see the rules working.

## Connect it to Claude Desktop

Add this to `claude_desktop_config.json` (Settings, Developer, Edit config), with the full path to your copy:

```json
{
  "mcpServers": {
    "ux-copy": {
      "command": "python",
      "args": ["/full/path/to/ux-copy-mcp/server.py"]
    }
  }
}
```

On Windows, write the path with forward slashes (or doubled backslashes), and give the full path to Python if Claude Desktop can't find it. Run `where python` in Command Prompt to get it:

```json
{
  "mcpServers": {
    "ux-copy": {
      "command": "C:/Users/you/AppData/Local/Programs/Python/Python312/python.exe",
      "args": ["C:/Users/you/ux-copy-mcp/server.py"]
    }
  }
}
```

On a Mac, if the server doesn't start, use the full path from `which python3` as the command.

Restart Claude Desktop, then ask: *"Check this error message with ux-copy: Oops! Invalid input."*

## Make the rules yours

Everything the checker knows is in plain files in `rules/`. Edit them and the next check uses them; there's nothing to restart.

| File | What goes in it |
|---|---|
| `voice-and-tone.md` | Your voice in plain words. Your assistant reads it before rewriting. |
| `glossary.json` | One entry per term: the `preferred` word, words to `avoid` (always a fix), words to `watch` (worth a second look) and the `rule`. |
| `ui-patterns.json` | One entry per surface: `max_words`, `max_chars`, `no_exclamation`, and phrases to `ban`. The `any` surface applies everywhere. |
| `claims.json` (optional) | Words that need sign-off before they ship, like "guaranteed". |
| `audiences.json` (optional) | How copy should change for each reader. |

To keep several rule sets, put each in its own folder and start the server with `RULES_DIR=/path/to/rules`.

## Check a whole batch

Export your UI strings to CSV with `copy` and `surface` columns, then:

```bash
python scripts/check_strings.py my-strings.csv
```

It prints a verdict for every row and exits with an error if anything needs fixing, so it can run in CI before a release.

## How it's built

- `copycheck.py`: the rule engine. Plain Python, no AI, matches whole words only.
- `server.py`: the MCP server, built on the official [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk). Works with SDK 1.x and 2.x.
- `tests/`: run `pytest`.

## What's next

- `check_live_url`: pull the text from a page and check it.
- A finance version with a finance glossary and audience rules: [finance-copy-mcp](https://github.com/naimanaima1/finance-copy-mcp).
- A builder that turns an existing style guide into these rule files.

## License

MIT. See [LICENSE](LICENSE).
