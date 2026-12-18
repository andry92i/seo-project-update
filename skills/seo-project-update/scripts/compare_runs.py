#!/usr/bin/env python3
"""Avant / après : ce qu'un lot de correctifs a corrigé, et ce qu'il a cassé.

Portage de `compareAudits` (src/lib/seo-engine/audit-diff.ts de Better Claude
SEO, vérifié par `test:monitoring`), sur deux `plan.json` de merge_findings.py.

Deux règles, reprises telles quelles :
  - un constat se reconnaît à sa **clé**, jamais à son titre ni à son rang ;
  - seule l'**apparition ou l'aggravation d'un constat bloquant** (critical ou
    high) est une régression. Un compte qui bouge seul n'en est pas une : il
    bouge aussi quand une page de plus est mesurée.

Et une troisième, propre au skill : on ne compare que ce qui a été **remesuré**.
Un lot se vérifie en relançant page_checks.py sur les pages touchées, pas les
vingt agents ; sans cette règle, tout constat qu'un agent seul avait relevé
paraissait « corrigé » dès le premier lot — vu à l'essai : 13 corrigés annoncés
pour un lot qui en traitait 5. Un constat se compare sur les sources présentes
des deux côtés (`measured_sources`), sa gravité aussi ; s'il n'en partage
aucune, il est « non remesuré ».

Usage : compare_runs.py <avant/plan.json> <après/plan.json> [--json]
Code de sortie : 0 sans régression, 1 en cas de régression, 2 sur erreur.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
BLOCKING = RANK["high"]


def by_key(plan: dict, common: set[str] | None) -> tuple[dict[str, dict], list[dict]]:
    """Constats par clé, restreints aux sources communes. Le second élément
    liste ceux qu'aucune source commune ne couvre."""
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
        print(f"Lecture impossible : {error}", file=sys.stderr)
        return 2
    result = compare(before, after)
    if "--json" in sys.argv:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Corrigés : {len(result['resolved'])} · Apparus : {len(result['appeared'])} · "
              f"Aggravés : {len(result['worsened'])} · Atténués : {len(result['improved'])} · Restés : {result['persisting']} · "
              f"Non remesurés : {len(result['not_remeasured'])}")
        for f in result["appeared"]:
            print(f"  + [{f['severity']}] {f['title'][:100]}")
        for w in result["worsened"]:
            print(f"  ↑ [{w['before']} → {w['after']}] {w['title'][:100]}")
        if result["regression"]:
            print("RÉGRESSION : un constat bloquant est apparu ou s'est aggravé. Arrêter et corriger avant le lot suivant.")
    return 1 if result["regression"] else 0


if __name__ == "__main__":
    sys.exit(main())
