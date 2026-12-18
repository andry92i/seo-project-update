#!/usr/bin/env python3
"""Before / after: what a batch of fixes fixed, and what it broke.

Port of `compareAudits` (src/lib/seo-engine/audit-diff.ts in Better Claude
SEO, checked by `test:monitoring`), applied to two `plan.json` files from
merge_findings.py.

Two rules, taken as they are:
  - a finding is matched by its **key**, never by its title or its rank;
  - only the **appearance or worsening of a blocking finding** (critical or
    high) is a regression. A count that moves on its own is not one: it also
    moves when one more page is measured.

And a third one, specific to this skill: only what was **re-measured** is
compared. A batch is verified by re-running page_checks.py on the touched
pages, not the twenty agents; without this rule, every finding raised by an
agent alone looked "fixed" from the first batch on — seen in testing: 13
fixes announced for a batch that handled 5. A finding, and its severity, is
compared on the sources present on both sides (`measured_sources`); if it
shares none, it is "not re-measured".

Usage: compare_runs.py <before/plan.json> <after/plan.json> [--json]
Exit code: 0 without regression, 1 on regression, 2 on error.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
BLOCKING = RANK["high"]


def by_key(plan: dict, common: set[str] | None) -> tuple[dict[str, dict], list[dict]]:
    """Findings by key, restricted to the common sources. The second item
    lists those no common source covers."""
    out: dict[str, dict] = {}
    skipped: list[dict] = []
    for f in plan.get("findings", []) + plan.get("info", []):
        severity = f["severity"]
        by_source = f.get("by_source")
        if common is not None and by_source:
            shared = [s for s in by_source if s in common]
            if not shared:
                skipped.append(f)
                continue
            severity = max((by_source[s] for s in shared), key=lambda v: RANK.get(v, 0))
        known = out.get(f["key"])
        if not known or RANK.get(severity, 0) > RANK.get(known["severity"], 0):
            out[f["key"]] = {**f, "severity": severity}
    return out, skipped


def compare(before: dict, after: dict) -> dict:
    mb, ma = before.get("measured_sources"), after.get("measured_sources")
    common = set(mb) & set(ma) if mb is not None and ma is not None else None
    b, not_remeasured = by_key(before, common)
    a, _ = by_key(after, common)
    resolved = [b[k] for k in b if k not in a]
    appeared = [a[k] for k in a if k not in b]
    worsened, improved, persisting = [], [], []
    for k in b.keys() & a.keys():
        diff = RANK[a[k]["severity"]] - RANK[b[k]["severity"]]
        entry = {"key": k, "title": a[k]["title"], "before": b[k]["severity"], "after": a[k]["severity"]}
        (worsened if diff > 0 else improved if diff < 0 else persisting).append(entry)
    regression = any(RANK[f["severity"]] >= BLOCKING for f in appeared) or any(RANK[w["after"]] >= BLOCKING for w in worsened)
    return {
        "resolved": [{"key": f["key"], "title": f["title"], "severity": f["severity"]} for f in resolved],
        "appeared": [{"key": f["key"], "title": f["title"], "severity": f["severity"]} for f in appeared],
        "worsened": worsened,
        "improved": improved,
        "persisting": len(persisting),
        "not_remeasured": sorted({f["key"] for f in not_remeasured} - a.keys() - b.keys()),
        "regression": regression,
    }


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        before, after = (json.loads(Path(p).read_text(encoding="utf-8")) for p in args)
    except Exception as error:
        print(f"Cannot read input: {error}", file=sys.stderr)
        return 2
    result = compare(before, after)
    if "--json" in sys.argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Fixed: {len(result['resolved'])} · Appeared: {len(result['appeared'])} · "
              f"Worsened: {len(result['worsened'])} · Improved: {len(result['improved'])} · Persisting: {result['persisting']} · "
              f"Not re-measured: {len(result['not_remeasured'])}")
        for f in result["appeared"]:
            print(f"  + [{f['severity']}] {f['title'][:100]}")
        for w in result["worsened"]:
            print(f"  ↑ [{w['before']} → {w['after']}] {w['title'][:100]}")
        if result["regression"]:
            print("REGRESSION: a blocking finding appeared or worsened. Stop and fix it before the next batch.")
    return 1 if result["regression"] else 0


if __name__ == "__main__":
    sys.exit(main())
