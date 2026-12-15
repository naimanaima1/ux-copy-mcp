"""Check a batch of UI strings from a JSON or CSV file, no AI needed.

    python scripts/check_strings.py examples/sample-strings.json
    python scripts/check_strings.py my-strings.csv      # columns: copy, surface

Set RULES_DIR to use another rules folder.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from copycheck import Rules, check_copy  # noqa: E402


def load(path: Path) -> list[dict]:
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8", newline="") as f:
            return [{"copy": r.get("copy") or r.get("string") or "", "surface": r.get("surface") or "any"}
                    for r in csv.DictReader(f)]
    with path.open(encoding="utf-8") as f:
        return json.load(f)["strings"]


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    rules = Rules(os.environ.get("RULES_DIR") or ROOT / "rules")
    rows = load(Path(sys.argv[1]))
    counts = {"pass": 0, "check": 0, "fix": 0}
    for row in rows:
        report = check_copy(row["copy"], rules, surface=row.get("surface"))
        counts[report["verdict"]] += 1
        print(f"[{report['verdict'].upper():5}] ({report['surface']}) {row['copy']}")
        for f in report["findings"]:
            tip = f" -> {f['suggestion']}" if f.get("suggestion") else ""
            print(f"         - {f['found']}: {f['message']}{tip}")
    print(f"\n{counts['pass']} pass, {counts['check']} to check, {counts['fix']} to fix")
    return 1 if counts["fix"] else 0


if __name__ == "__main__":
    sys.exit(main())
