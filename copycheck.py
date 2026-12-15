"""The rule engine behind ux-copy-mcp.

It loads plain rule files (Markdown and JSON) from a folder and checks a piece
of copy against them. There is no MCP code in here, so the same checks run in
the MCP server, in scripts and in tests.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass
class Finding:
    severity: str  # "fix": breaks a rule. "check": worth a second look.
    rule: str  # where the rule lives, e.g. "glossary:Saved"
    found: str  # the words that triggered it
    message: str
    suggestion: str | None = None


def _plural(term: str) -> str:
    """Regex for a term plus its simple plural, e.g. fee/fees, entry/entries."""
    lower = term.lower()
    if len(term) > 1 and lower[-1] == "y" and lower[-2] not in "aeiou":
        return re.escape(term[:-1]) + "(?:y|ies)"
    if lower.endswith(("s", "x", "z", "ch", "sh")):
        return re.escape(term) + "(?:es)?"
    if term[-1].isalpha():
        return re.escape(term) + "s?"
    return re.escape(term)


def _term_pattern(term: str) -> re.Pattern[str]:
    # Whole words or phrases only, so "post" doesn't match inside "posted"
    # and "fee" doesn't match inside "feedback". Simple plurals of the last
    # word count too, so "fee" also catches "fees".
    return re.compile(r"(?<![\w-])" + _plural(term) + r"(?![\w-])", re.IGNORECASE)


def _load_json(path: Path, key: str) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return json.load(f).get(key, [])


class Rules:
    """Everything in one rules folder. Reload it to pick up edits."""

    def __init__(self, rules_dir: str | Path):
        self.dir = Path(rules_dir)
        voice = self.dir / "voice-and-tone.md"
        self.voice = voice.read_text(encoding="utf-8") if voice.exists() else ""
        self.glossary = _load_json(self.dir / "glossary.json", "terms")
        self.patterns = _load_json(self.dir / "ui-patterns.json", "ui_patterns")
        self.claims = _load_json(self.dir / "claims.json", "claims")
        self.audiences = _load_json(self.dir / "audiences.json", "audiences")

    def pattern_for(self, surface: str | None) -> dict[str, Any] | None:
        if not surface:
            return None
        for p in self.patterns:
            if p.get("surface") == surface:
                return p
        return None

    def audience_for(self, audience: str | None) -> dict[str, Any] | None:
        if not audience:
            return None
        for a in self.audiences:
            if a.get("id") == audience:
                return a
        return None

    def surfaces(self) -> list[str]:
        return [p["surface"] for p in self.patterns if p.get("surface") != "any"]


def check_terms(text: str, rules: Rules) -> list[Finding]:
    """Glossary and claims only: the words themselves, whatever the surface."""
    findings: list[Finding] = []
    for entry in rules.glossary:
        preferred = entry.get("preferred", "")
        for bad in entry.get("avoid", []):
            m = _term_pattern(bad).search(text)
            if m:
                findings.append(Finding(
                    "fix", f"glossary:{preferred}", m.group(0),
                    entry.get("rule", ""), suggestion=f"Use “{preferred}”" if preferred else None,
                ))
        for watch in entry.get("watch", []):
            m = _term_pattern(watch).search(text)
            if m:
                findings.append(Finding(
                    "check", f"glossary:{preferred}", m.group(0),
                    f"Check \u201c{m.group(0)}\u201d is the right word here. {entry.get('rule', '')}".strip(),
                ))
    for claim in rules.claims:
        m = _term_pattern(claim["term"]).search(text)
        if m:
            needs = claim.get("needs")
            message = claim.get("rule", "")
            if needs:
                message = f"{message} Needs: {needs}.".strip()
            findings.append(Finding("fix", f"claim:{claim['term']}", m.group(0), message))
    # A word can sit on a list twice (say "tag" and "tags"); report it once.
    seen: set[tuple[str, str]] = set()
    unique: list[Finding] = []
    for f in findings:
        key = (f.rule, f.found.lower())
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique


def check_pattern(text: str, pattern: dict[str, Any]) -> list[Finding]:
    """Rules for one UI surface, such as a button or an error message."""
    findings: list[Finding] = []
    name = pattern.get("surface", "any")
    words = re.findall(r"[\w'’-]+", text)
    max_words = pattern.get("max_words")
    if max_words and len(words) > max_words:
        findings.append(Finding(
            "fix", f"pattern:{name}", f"{len(words)} words",
            f"Keep {name.replace('_', ' ')} copy to {max_words} words or fewer. {pattern.get('rule', '')}".strip(),
        ))
    max_chars = pattern.get("max_chars")
    if max_chars and len(text) > max_chars:
        findings.append(Finding(
            "fix", f"pattern:{name}", f"{len(text)} characters",
            f"Keep {name.replace('_', ' ')} copy to {max_chars} characters or fewer.",
        ))
    if pattern.get("no_exclamation") and "!" in text:
        findings.append(Finding(
            "fix", f"pattern:{name}", "!",
            "State the outcome calmly, without exclamation marks.",
        ))
    for phrase in pattern.get("ban", []):
        m = _term_pattern(phrase).search(text)
        if m:
            findings.append(Finding(
                "fix", f"pattern:{name}", m.group(0),
                pattern.get("ban_reason", f"Avoid “{phrase}” here."),
            ))
    return findings


def check_copy(text: str, rules: Rules, surface: str | None = None,
               audience: str | None = None) -> dict[str, Any]:
    """Run every check that applies and return a plain report."""
    findings = check_terms(text, rules)
    general = rules.pattern_for("any")
    if general:
        findings += check_pattern(text, general)
    pattern = rules.pattern_for(surface)
    if pattern:
        findings += check_pattern(text, pattern)
    aud = rules.audience_for(audience)
    report: dict[str, Any] = {
        "copy": text,
        "surface": surface or "any",
        "verdict": "fix" if any(f.severity == "fix" for f in findings)
        else "check" if findings else "pass",
        "findings": [asdict(f) for f in findings],
        "surface_rule": pattern.get("rule") if pattern else None,
    }
    if surface and surface != "any" and not pattern:
        report["note"] = f"No rules for surface “{surface}”. Known surfaces: {', '.join(rules.surfaces())}."
    if audience:
        report["audience_rule"] = aud if aud else f"No rules for audience “{audience}”."
    return report


def lookup(query: str, rules: Rules) -> dict[str, Any]:
    """Find every rule that mentions a word or topic."""
    q = query.lower().strip()

    def hit(obj: Any) -> bool:
        return q in json.dumps(obj, ensure_ascii=False).lower()

    return {
        "query": query,
        "glossary": [t for t in rules.glossary if hit(t)],
        "ui_patterns": [p for p in rules.patterns if hit(p)],
        "claims": [c for c in rules.claims if hit(c)],
        "audiences": [a for a in rules.audiences if hit(a)],
    }
