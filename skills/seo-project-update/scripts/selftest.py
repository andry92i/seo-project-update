#!/usr/bin/env python3
"""Checks merge_findings.py and compare_runs.py on synthetic data.

Each case matches a defect found while trying the skill on a real project,
not a style rule:

  1. The same defect, named differently by page_checks.py and by an agent,
     came out two or three times in the plan (37 findings for 22 defects).
  2. A batch is verified by re-measuring the touched pages, not by re-running
     the agents: every agent finding then looked "fixed" (13 announced for 3
     real ones).
  3. A blocking appearance must stay a regression (exit code 1).

Usage: python3 selftest.py   (exit code 0 if everything passes)
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("✓ " if ok else "✗ ") + name + ("" if ok else f" — {detail}"))
    if not ok:
        failures.append(name)


def write(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def merge(out: Path, *inputs: Path) -> dict:
    subprocess.run([sys.executable, "-I", str(HERE / "merge_findings.py"), *map(str, inputs), "--out", str(out)],
                   check=True, capture_output=True)
    return json.loads((out / "plan.json").read_text(encoding="utf-8"))


def compare(before: Path, after: Path) -> tuple[int, dict]:
    r = subprocess.run([sys.executable, "-I", str(HERE / "compare_runs.py"), str(before), str(after), "--json"],
                       capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout) if r.stdout.strip() else {}


with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    # page_checks.py: its own identifiers.
    write(t / "raw/page-index.json", {"url": "http://x/", "findings": [
        {"id": "missing-viewport", "severity": "high", "title": "The page has no viewport meta tag."},
        {"id": "noindex", "severity": "critical", "title": "The robots meta tag asks search engines not to index."},
    ]})
    # An agent: its own identifiers for the same defects, plus one of its own.
    write(t / "findings/seo-technical.json", {"findings": [
        {"id": "T-03", "severity": "medium", "title": "Meta viewport absent sur l'accueil", "verify_check": "grep viewport"},
        {"id": "T-01", "severity": "critical", "title": "Page /tarifs en noindex", "verify_check": "curl | grep robots"},
        {"id": "T-09", "severity": "medium", "title": "Aucun sitemap XML déclaré", "verify_check": "curl /sitemap.xml"},
    ]})
    base = merge(t / "baseline", t / "findings", t / "raw")
    keys = sorted(f["key"] for f in base["findings"])
    check("a defect named twice comes out once", keys == ["noindex", "sitemap-missing", "viewport-missing"], str(keys))
    vp = next((f for f in base["findings"] if f["key"] == "viewport-missing"), {})
    check("the merged severity keeps the highest", vp.get("severity") == "high", str(vp.get("severity")))
    check("plan.json declares what was measured",
          base.get("measured_sources") == ["page-index", "seo-technical"], str(base.get("measured_sources")))

    # Batch: only page_checks is re-run; the noindex is gone, the viewport remains.
    write(t / "lot/raw/page-index.json", {"url": "http://x/", "findings": [
        {"id": "missing-viewport", "severity": "high", "title": "The page has no viewport meta tag."},
    ]})
    merge(t / "lot", t / "lot/raw")
    code, diff = compare(t / "baseline/plan.json", t / "lot/plan.json")
    resolved = [r["key"] for r in diff.get("resolved", [])]
    check("only what was re-measured can be fixed", resolved == ["noindex"], str(resolved))
    check("an agent finding not re-measured is declared as such",
          diff.get("not_remeasured") == ["sitemap-missing"], str(diff.get("not_remeasured")))
    check("severity is compared on the common sources", diff.get("improved") == [], str(diff.get("improved")))
    check("no regression, exit code 0", code == 0, str(code))

    # Regression: a noindex comes back.
    write(t / "bad/raw/page-index.json", {"url": "http://x/", "findings": [
        {"id": "noindex", "severity": "critical", "title": "The robots meta tag asks search engines not to index."},
    ]})
    merge(t / "bad", t / "bad/raw")
    code, diff = compare(t / "lot/plan.json", t / "bad/plan.json")
    check("a blocking appearance is a regression (exit code 1)", code == 1 and diff.get("regression") is True, str(code))

print("ALL PASS" if not failures else f"{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
