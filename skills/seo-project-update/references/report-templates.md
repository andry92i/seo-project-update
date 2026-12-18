# Livrables

Tous sous `seo-update/<AAAA-MM-JJ>/` à la racine du projet (ajouté au
`.gitignore` du projet si l'utilisateur ne veut pas le versionner).

```
seo-update/<date>/
├── project.json          # detect_stack.py
├── raw/                  # Stage 0 : rendu, robots, sitemap, crawl
├── findings/             # un .md et un .json par agent
├── baseline/plan.json    # merge_findings.py, avant
├── after/plan.json       # merge_findings.py, après le dernier lot
├── drafts/               # brouillons de contenu, marqués
├── SEO-UPDATE-REPORT.md
└── ACTION-PLAN.md
```

## SEO-UPDATE-REPORT.md

```markdown
# Mise à jour SEO — <projet> (<date>)

## Verdict
<deux phrases : ce qui a été corrigé dans le code, ce qui reste et qui doit agir>

## Couverture et limites
| Mesure | Source | Statut |
|---|---|---|
| Crawl | crawl_site.py, <n> pages | complet / partiel (<raison>) |
| Rendu JS | render_page.py | mesuré / non mesuré (Chromium indisponible) |
| Données de terrain | CrUX / GSC | mesuré / non connecté |
| Volumes de mots-clés | — | non mesuré |

## Appliqué dans le code
| Lot | Constat | Fichiers | Commit | Vérification |
|---|---|---|---|---|

## Avant / après
<sortie de compare_runs.py : corrigés, apparus, aggravés, restés>

## Non appliqué, et pourquoi
<constats Codebase refusés par l'utilisateur, ou sans vérification possible>

## Non mesuré
<liste exhaustive, chaque ligne avec ce qu'il faudrait pour la mesurer>
```

## ACTION-PLAN.md

Ce que le code ne peut pas faire : surfaces `Hosting/DNS` et `Off-Site
Accounts`, plus le contenu à rédiger par le propriétaire.

```markdown
| Priorité | Surface | Action | Effort | Débloque | Vérifier / réfuter | Indicateur avancé | Échéance |
|---|---|---|---|---|---|---|---|
```

Calibrer les échéances sur la capacité déclarée (`method.md` §4).

## Recontrôle à 30 jours

1. Relancer `/seo-project-update <url> --verify-only` : étape 3 seulement, puis
   `compare_runs.py` contre `after/plan.json`.
2. Search Console : couverture d'index des URL touchées, requêtes en hausse.
3. `seo-drift compare <url>` si une base a été capturée.
