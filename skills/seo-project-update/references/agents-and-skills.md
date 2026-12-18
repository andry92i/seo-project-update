# Agents et compétences : qui fait quoi, et quand le lancer

Tous viennent de claude-seo (https://github.com/AgriciDaniel/claude-seo, MIT).
Installé en plugin, claude-seo les enregistre dans Claude Code ; sinon ils sont
dans `$CLAUDE_PLUGIN_ROOT/agents/` et `$CLAUDE_PLUGIN_ROOT/skills/` (voir
l'étape 1 du skill pour les lancer quand même). Les règles de lancement reprennent celles de
`seo-audit` (étape 3 de son processus).

## Règles communes à toute délégation

- **Lancer les agents d'une étape dans un seul message, en premier plan.** Un
  sous-agent en arrière-plan perd la plupart de ses outils (documentation
  Claude Code) ; un diagnostic qui ne peut plus lancer `Bash` rend un rapport
  vide.
- **Le prompt de chaque agent se suffit à lui-même** — il ne voit pas la
  conversation. Y mettre : l'URL, `output_dir=<run>`, la ligne
  `export CLAUDE_PLUGIN_ROOT=…` issue de `preflight.sh`, le type d'activité
  détecté, la pile du projet, et la consigne d'écrire
  `<run>/findings/<agent>.md` et `<run>/findings/<agent>.json`, chaque constat
  avec `title`, `severity`, `surface`, `recommendation`, `verify_check`.
- **Réutiliser le corpus** : `<run>/raw/` (Stage 0) évite que vingt agents
  refassent les mêmes requêtes sur le site.
- **Aucun agent ne modifie le dépôt.** Aucun n'a l'outil `Edit` : ils
  diagnostiquent. L'application reste dans le fil principal (étape 6).
- **Cible locale** : un serveur de développement sur `127.0.0.1` est refusé par
  les outils amont, sauf `CLAUDE_SEO_LOCAL_TARGETS=127.0.0.1:<port>`.

## Les 20 agents

| Agent | Lancer quand | Ce qu'il rend |
|---|---|---|
| `seo-technical` | toujours | robots, sitemaps, canoniques, TLS et en-têtes (`transport_check.py`), `page_checks.py`, CWV |
| `seo-content` | toujours | E-E-A-T, lisibilité, contenu mince, cohérence des faits entre pages, lignes de métadonnées candidates |
| `seo-schema` | toujours | détection, validation, JSON-LD **à partir de faits vérifiés seulement** |
| `seo-sitemap` | toujours | structure, seuils de qualité, pages manquantes |
| `seo-performance` | toujours | LCP, INP, CLS |
| `seo-visual` | Chromium prêt (`SEO_BROWSER_READY=yes`) | captures, mobile, cibles tactiles, au-dessus de la ligne de flottaison |
| `seo-geo` | toujours | accès des robots d'IA, citabilité, ancrage d'entité |
| `seo-agentic` | toujours | fraction Lighthouse Agentic Browsing, arbre d'accessibilité, fichiers de découverte |
| `seo-cluster` | toujours (mode audit) | opportunités de mots-clés, questions, écarts de contenu — **sans** `--autocomplete` sauf accord explicite |
| `seo-sxo` | toujours | inadéquation type de page / intention, personas |
| `seo-backlinks` | Common Crawl toujours ; Bing si `backlinks_auth.py --check` | profil de liens au niveau domaine |
| `seo-local` | activité locale (boutique, zone desservie, hybride) | GBP, NAP, avis, schéma local |
| `seo-maps` | activité locale **et** données DataForSEO fournies dans le prompt | grille géographique ; sinon niveau gratuit, déclaré |
| `seo-google` | `google_auth.py --check` réussit | CrUX, Search Console, GA4 — lecture seule |
| `seo-posthog` | outil MCP PostHog disponible | trafic organique, pages d'entrée |
| `seo-drift` | une base de référence existe (`drift_history.py <url>`) | changements depuis la base |
| `seo-ecommerce` | e-commerce détecté | schéma produit, signaux marchands |
| `seo-dataforseo` | MCP DataForSEO disponible **et** budget accepté | SERP, volumes, liens mesurés |
| `seo-flow` | demandé | lecture FLOW (Find → Leverage → Optimize → Win) |
| `seo-image-gen` | jamais en audit ; sur demande pour des images OG | plan d'images, pas de génération automatique |

## Les 30 compétences, par étape

| Étape | Compétences | Rôle ici |
|---|---|---|
| 3. Mesurer | `seo-audit` (Stage 0), `seo-drift` (base), `seo-google` | corpus partagé, base de référence, données de terrain |
| 4. Diagnostiquer | `seo-technical`, `seo-page`, `seo-content`, `seo-schema`, `seo-sitemap`, `seo-images`, `seo-hreflang`, `seo-geo`, `seo-agentic`, `seo-sxo`, `seo-cluster`, `seo-backlinks`, `seo-local`, `seo-maps`, `seo-ecommerce`, `seo-dataforseo`, `seo-bing`, `seo-posthog`, `seo-shopify` | une compétence par agent, plus celles sans agent (`seo-page`, `seo-images`, `seo-hreflang`, `seo-bing`, `seo-shopify`) chargées par le fil principal quand le signal existe |
| 5. Planifier | `seo-plan`, `seo-flow`, `seo` (orchestrateur, pour le type d'activité) | gabarits de plan, ordre de travail |
| 6. Appliquer | `seo-schema` (génération), `seo-sitemap` (génération), `seo-hreflang` (génération), `seo-agentic` (`agentic_fix.py`), `seo-images`, `seo-content` (dernière passe de rédaction) | produire le correctif exact à poser dans le code |
| 6. Contenu (sur demande) | `seo-content-brief`, `seo-competitor-pages`, `seo-programmatic`, `seo-image-gen` | brouillons marqués, jamais publiés sans relecture |
| 8. Livrer | `seo-publish` (article Markdown/MDX vers une branche), `seo-drift` (nouvelle base) | publication relue, recontrôle |

Une compétence se charge par l'outil Skill (`seo-schema`, …) ; ses scripts
s'appellent par `"$CLAUDE_PLUGIN_ROOT/scripts/claude-seo" run <script.py>`.
