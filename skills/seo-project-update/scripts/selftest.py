#!/usr/bin/env python3
"""Vérifie merge_findings.py et compare_runs.py sur des données synthétiques.

Chaque cas correspond à un défaut constaté en essayant le skill sur un vrai
projet, pas à une règle de style :

  1. Le même défaut, nommé différemment par page_checks.py et par un agent,
     sortait deux ou trois fois dans le plan (37 constats pour 22 défauts).
  2. Un lot se vérifie en remesurant les pages touchées, pas en relançant les
     agents : tout constat d'agent paraissait alors « corrigé » (13 annoncés
     pour 3 réels).
  3. Une apparition bloquante doit rester une régression (code 1).

Usage : python3 selftest.py   (code 0 si tout passe)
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
    # page_checks.py : identifiants maison.
    write(t / "raw/page-index.json", {"url": "http://x/", "findings": [
        {"id": "missing-viewport", "severity": "high", "title": "The page has no viewport meta tag."},
        {"id": "noindex", "severity": "critical", "title": "The robots meta tag asks search engines not to index."},
    ]})
    # Un agent : ses propres identifiants, pour les mêmes défauts, plus un à lui.
    write(t / "findings/seo-technical.json", {"findings": [
        {"id": "T-03", "severity": "medium", "title": "Meta viewport absent sur l'accueil", "verify_check": "grep viewport"},
        {"id": "T-01", "severity": "critical", "title": "Page /tarifs en noindex", "verify_check": "curl | grep robots"},
        {"id": "T-09", "severity": "medium", "title": "Aucun sitemap XML déclaré", "verify_check": "curl /sitemap.xml"},
    ]})
    base = merge(t / "baseline", t / "findings", t / "raw")
    keys = sorted(f["key"] for f in base["findings"])
    check("un défaut nommé deux fois ne sort qu'une fois", keys == ["noindex", "sitemap-missing", "viewport-missing"], str(keys))
    vp = next((f for f in base["findings"] if f["key"] == "viewport-missing"), {})
    check("la gravité fusionnée garde la plus haute", vp.get("severity") == "high", str(vp.get("severity")))
    check("plan.json déclare ce qui a été mesuré",
          base.get("measured_sources") == ["page-index", "seo-technical"], str(base.get("measured_sources")))

    # Lot : seul page_checks est relancé ; le noindex a disparu, le viewport reste.
    write(t / "lot/raw/page-index.json", {"url": "http://x/", "findings": [
        {"id": "missing-viewport", "severity": "high", "title": "The page has no viewport meta tag."},
    ]})
    merge(t / "lot", t / "lot/raw")
    code, diff = compare(t / "baseline/plan.json", t / "lot/plan.json")
    resolved = [r["key"] for r in diff.get("resolved", [])]
    check("seul ce qui a été remesuré peut être corrigé", resolved == ["noindex"], str(resolved))
    check("un constat d'agent non remesuré est déclaré comme tel",
          diff.get("not_remeasured") == ["sitemap-missing"], str(diff.get("not_remeasured")))
    check("la gravité se compare sur les sources communes", diff.get("improved") == [], str(diff.get("improved")))
    check("sans régression, code 0", code == 0, str(code))

    # Régression : un noindex réapparaît.
    write(t / "bad/raw/page-index.json", {"url": "http://x/", "findings": [
        {"id": "noindex", "severity": "critical", "title": "The robots meta tag asks search engines not to index."},
    ]})
    merge(t / "bad", t / "bad/raw")
    code, diff = compare(t / "lot/plan.json", t / "bad/plan.json")
    check("une apparition bloquante est une régression (code 1)", code == 1 and diff.get("regression") is True, str(code))

print("TOUT PASSE" if not failures else f"{len(failures)} échec(s)")
sys.exit(1 if failures else 0)
