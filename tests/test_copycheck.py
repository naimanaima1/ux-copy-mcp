import json
from pathlib import Path

from copycheck import Rules, check_copy, lookup

ROOT = Path(__file__).resolve().parent.parent
RULES = Rules(ROOT / "rules")


def test_samples_get_the_expected_verdict():
    samples = json.loads((ROOT / "examples" / "sample-strings.json").read_text())["strings"]
    for s in samples:
        report = check_copy(s["copy"], RULES, surface=s["surface"])
        assert report["verdict"] == s["expect"], (s, report["findings"])


def test_whole_words_only():
    # "registered" shouldn't trip the "register" rule.
    assert check_copy("You're registered for the webinar.", RULES)["verdict"] == "pass"


def test_unknown_surface_is_explained():
    report = check_copy("Save", RULES, surface="carousel")
    assert "No rules for surface" in report["note"]


def test_lookup_finds_glossary_and_patterns():
    result = lookup("button", RULES)
    assert result["ui_patterns"]
    assert lookup("login", RULES)["glossary"][0]["preferred"] == "Sign in"


def test_plurals_and_whole_words():
    from copycheck import _term_pattern
    assert _term_pattern("fee").search("Pay the fees")
    assert not _term_pattern("fee").search("Send feedback")
    assert _term_pattern("entry").search("two entries")
    assert _term_pattern("tax").search("taxes")
    assert not _term_pattern("post").search("posted")
