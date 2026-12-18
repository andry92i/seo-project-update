#!/usr/bin/env python3
"""Fusionner les constats des agents seo-* en un plan ordonné.

Les agents écrivent chacun `findings/<agent>.json`, et `page_checks.py` rend
ses propres constats ; leurs formes diffèrent. Ce script parcourt tout JSON
reçu et garde chaque objet qui porte une gravité et un titre ou un
identifiant — il ne présume d'aucun schéma.

Puis, comme le moteur de Better Claude SEO :
  - un constat se reconnaît à sa **clé**, jamais à sa formulation ; deux agents
    qui voient la même chose donnent une seule ligne, avec leurs deux noms ;
  - la **surface** décide qui agit : `Codebase/CMS` s'applique dans le dépôt,
    `Off-Site Accounts` et `Hosting/DNS` partent au plan humain ;
  - l'ordre suit **ce qui débloque** avant la gravité : un site qu'un robot ne
    peut pas indexer n'a rien à gagner d'une meilleure méta description.

Usage :
  merge_findings.py <dossier-ou-fichiers…> --out <dossier> [--capacity-hours N]
Écrit <out>/plan.json et <out>/PLAN.md. Aucun réseau.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

SEVERITY_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}
SEVERITY_ALIASES = {"blocking": "critical", "bloquant": "critical", "error": "high", "warning": "medium",
                    "warn": "medium", "notice": "low", "pass": "info", "ok": "info", "élevé": "high",
                    "moyen": "medium", "faible": "low", "critique": "critical"}

# Lots d'application, dans l'ordre où ils débloquent les suivants.
BATCHES: list[tuple[str, list[str]]] = [
    ("indexation", ["noindex", "robots", "canonical", "sitemap", "soft-404", "soft 404", "status", "redirect",
                    "crawl", "index", "indexing", "4xx", "5xx", "blocked", "orphan", "orphans", "hreflang", "redirects"]),
    ("rendu", ["client-render", "client rendered", "javascript", "js_gap", "js-gap", "hydrat", "render"]),
    ("metadonnees", ["title", "titles", "description", "h1", "heading", "headings", "lang", "viewport", "open graph", "open-graph", "og:",
                     "twitter", "charset", "meta"]),
    ("donnees_structurees", ["schema", "json-ld", "jsonld", "structured data", "rich result", "breadcrumb"]),
    ("images", ["alt", "image", "images", "img", "lazy", "webp", "avif", "dimension", "dimensions"]),
    ("ia", ["llms", "ai crawler", "ai-crawler", "gptbot", "claudebot", "searchbot", "citab", "agentic", "markdown",
            "geo", "ai search", "content-signal"]),
    ("performance", ["lcp", "cls", "inp", "ttfb", "preload", "render-blocking", "font", "cwv", "core web vitals",
                     "speed", "performance", "bfcache"]),
    ("contenu", ["thin", "content", "e-e-a-t", "eeat", "author", "faq", "internal link", "internal links", "keyword", "keywords", "readability",
                 "duplicate", "freshness", "word"]),
]
OFFSITE = ["gbp", "google business", "review", "backlink", "citation", "nap", "social profile", "wikipedia",
           "wikidata", "directory", "listing", "off-site", "off site", "brand mention"]
HOSTING = ["tls", "ssl", "certificate", "hsts", "security header", "csp", "x-frame", "dns", "cdn", "http to https",
           "server", "hosting", "www redirect", "ttfb"]


# Le même défaut, nommé différemment par chaque outil : `missing-viewport` chez
# page_checks.py, « Meta viewport absent » chez un agent. Fusionner par clé seule
# laissait le plan répéter un défaut deux ou trois fois. Un concept l'emporte
# sur la clé quand il se reconnaît ; l'ordre compte, du plus précis au plus large.
CONCEPTS: list[tuple[str, str]] = [
    ("noindex", r"\bnoindex\b|robots meta tag asks"),
    ("canonical-cross", r"canoni\w*.{0,60}(autre (origine|domaine)|domaine externe|external|other (origin|domain)|different url|names a different)"),
    ("canonical-missing", r"(no|aucune|sans|absent\w*|missing)\W+(\w+\W+){0,3}canoni|canoni\w*\W+(missing|absent)"),
    ("sitemap-missing", r"(no|aucun|missing|absent)\W+(\w+\W+){0,2}sitemap|sitemap\W+(missing|absent)"),
    ("viewport-missing", r"viewport"),
    ("charset-missing", r"charset|character encoding"),
    ("lang-missing", r"\blang\b|page language"),
    ("meta-description", r"meta description|description (absente|manquante|missing)"),
    ("h1", r"\bh1\b"),
    ("title-duplicate", r"titres? dupliqu|duplicate title|title-duplicate"),
    ("title-length", r"title is (shorter|longer)|titre (trop )?(court|long)|title-too"),
    ("open-graph", r"og:title|open.?graph"),
    ("jsonld-invalid", r"json-?ld.{0,40}(invalid|not valid|cass|invalide)|(invalid|invalide).{0,20}json-?ld"),
    ("alt-missing", r"\balt\b"),
    ("image-dimensions", r"width and height|dimensions? (absente|manquante|missing)"),
    ("thin-content", r"fewer than \d+ words|moins de \d+ mots|thin content|contenu mince"),
    ("duplicate-content", r"m[êe]me titre, le m[êe]me h1|duplicate content|contenu dupliqu"),
]


def concept_of(key: str, title: str) -> str | None:
    text = f"{key.replace('-', ' ')} {title}".lower()
    for concept, pattern in CONCEPTS:
        if re.search(pattern, text):
            return concept
    return None


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:80]


def norm_severity(value) -> str | None:
    if not isinstance(value, str):
        return None
    v = value.strip().lower()
    v = SEVERITY_ALIASES.get(v, v)
    return v if v in SEVERITY_RANK else None


def iter_candidates(node, source: str):
    """Tout objet qui ressemble à un constat, où qu'il soit dans le JSON."""
    if isinstance(node, list):
        for item in node:
            yield from iter_candidates(item, source)
    elif isinstance(node, dict):
        severity = norm_severity(node.get("severity") or node.get("priority") or node.get("level"))
        label = node.get("id") or node.get("key") or node.get("check") or node.get("title") or node.get("name")
        if severity and isinstance(label, str) and label.strip():
            yield node, source
            return
        for value in node.values():
            yield from iter_candidates(value, source)


def has_term(text: str, terms: list[str]) -> bool:
    """Un terme entier, pas une sous-chaîne : « preview » ne contient pas « review »."""
    return any(re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", text) for t in terms)


def classify(key: str, text: str, explicit_surface) -> tuple[str, str]:
    """Surface et lot. La clé décide d'abord ; le texte libre seulement s'il le faut.

    Classer sur la phrase envoyait le viewport manquant au lot « rendu » parce
    que la phrase dit « phones render it ».
    """
    k = key.replace("-", " ").lower()
    t = text.lower()
    if isinstance(explicit_surface, str) and explicit_surface.strip():
        s = explicit_surface.lower()
        surface = "Off-Site Accounts" if "off" in s else "Hosting/DNS" if ("host" in s or "dns" in s) else "Codebase/CMS"
    elif has_term(k, OFFSITE) or (not has_term(k, [w for _, ws in BATCHES for w in ws]) and has_term(t, OFFSITE)):
        surface = "Off-Site Accounts"
    elif has_term(k, HOSTING):
        surface = "Hosting/DNS"
    else:
        surface = "Codebase/CMS"
    batch = next((name for name, keys in BATCHES if has_term(k, keys)), None)
    batch = batch or next((name for name, keys in BATCHES if has_term(t, keys)), "autre")
    return surface, batch


def first_str(node: dict, *keys: str) -> str | None:
    for k in keys:
        v = node.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def urls_of(node: dict) -> list[str]:
    out: list[str] = []
    for k in ("url", "page", "urls", "affected_urls", "affectedUrls", "pages"):
        v = node.get(k)
        if isinstance(v, str) and v.startswith("http"):
            out.append(v)
        elif isinstance(v, list):
            out += [x for x in v if isinstance(x, str) and x.startswith("http")]
    return out


def load(paths: list[Path], measured: set[str]):
    for path in paths:
        files = sorted(path.rglob("*.json")) if path.is_dir() else [path]
        for f in files:
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            measured.add(f.stem)
            page_url = data.get("url") if isinstance(data, dict) and isinstance(data.get("url"), str) else None
            for node, source in iter_candidates(data, f.stem):
                yield node, source, page_url


def main() -> int:
    argv = sys.argv[1:]
    if "--out" not in argv:
        print(__doc__, file=sys.stderr)
        return 2
    out = Path(argv[argv.index("--out") + 1])
    capacity = None
    if "--capacity-hours" in argv:
        capacity = float(argv[argv.index("--capacity-hours") + 1])
    inputs = [Path(a) for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--out", "--capacity-hours"))]

    merged: dict[str, dict] = {}
    measured: set[str] = set()
    for node, source, page_url in load(inputs, measured):
        title = first_str(node, "title", "message", "name", "check", "id") or "constat"
        raw_key = slug(first_str(node, "id", "key", "check") or title)
        key = concept_of(raw_key, title) or raw_key
        severity = norm_severity(node.get("severity") or node.get("priority") or node.get("level")) or "info"
        text = " ".join(filter(None, [title, first_str(node, "description", "message", "detail", "category")]))
        surface, batch = classify(key, text, node.get("surface"))
        entry = merged.setdefault(key, {
            "key": key, "title": title, "severity": severity, "surface": surface, "batch": batch,
            "sources": [], "urls": [], "recommendation": None, "verify_check": None, "effort": None,
            "description": None, "by_source": {},
        })
        known = entry["by_source"].get(source)
        if not known or SEVERITY_RANK[severity] > SEVERITY_RANK[known]:
            entry["by_source"][source] = severity
        if SEVERITY_RANK[severity] > SEVERITY_RANK[entry["severity"]]:
            entry["severity"] = severity
        if source not in entry["sources"]:
            entry["sources"].append(source)
        for u in urls_of(node) + ([page_url] if page_url else []):
            if u not in entry["urls"]:
                entry["urls"].append(u)
        entry["recommendation"] = entry["recommendation"] or first_str(node, "recommendation", "fix", "suggestion")
        entry["verify_check"] = entry["verify_check"] or first_str(node, "verify_check", "falsifiability", "verify", "how_to_verify")
        entry["description"] = entry["description"] or first_str(node, "description", "detail", "evidence", "message")
        entry["effort"] = entry["effort"] or first_str(node, "effort")

    batch_order = {name: i for i, (name, _) in enumerate(BATCHES)}
    batch_order["autre"] = len(BATCHES)
    effort_rank = {"low": 0, "faible": 0, "medium": 1, "moyen": 1, "high": 2, "élevé": 2}
    findings = sorted(
        (f for f in merged.values() if f["severity"] != "info"),
        key=lambda f: (batch_order[f["batch"]], -SEVERITY_RANK[f["severity"]],
                       effort_rank.get((f["effort"] or "medium").lower(), 1), f["key"]),
    )
    info = [f for f in merged.values() if f["severity"] == "info"]

    # Une recommandation sans moyen de la réfuter n'est qu'une opinion.
    for f in findings:
        f["needs_verify_check"] = not f["verify_check"]

    out.mkdir(parents=True, exist_ok=True)
    plan = {
        "counts": {
            "total": len(findings), "info": len(info),
            "by_surface": {s: sum(1 for f in findings if f["surface"] == s) for s in ("Codebase/CMS", "Off-Site Accounts", "Hosting/DNS")},
            "by_severity": {s: sum(1 for f in findings if f["severity"] == s) for s in ("critical", "high", "medium", "low")},
        },
        "capacity_hours_per_week": capacity,
        # Ce qui a été mesuré cette fois-ci. compare_runs.py s'en sert pour ne
        # pas déclarer corrigé un constat que personne n'a remesuré.
        "measured_sources": sorted(measured),
        "findings": findings,
        "info": info,
    }
    (out / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# Plan de mise à jour SEO", ""]
    lines.append(f"{len(findings)} constats à traiter ({plan['counts']['by_severity']}), {len(info)} informations.")
    if capacity is not None:
        lines.append(f"Capacité déclarée : {capacity:g} h/semaine — calibrer les lots en conséquence.")
    lines.append("")
    for surface in ("Codebase/CMS", "Hosting/DNS", "Off-Site Accounts"):
        rows = [f for f in findings if f["surface"] == surface]
        if not rows:
            continue
        lines += [f"## {surface}", "", "| Lot | Gravité | Constat | Agents | Vérification |", "|---|---|---|---|---|"]
        for f in rows:
            check = f["verify_check"] or "**À ÉCRIRE avant d'appliquer**"
            lines.append(f"| {f['batch']} | {f['severity']} | {f['title'][:90]} | {', '.join(f['sources'][:3])} | {check[:90]} |")
        lines.append("")
    (out / "PLAN.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(plan["counts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
