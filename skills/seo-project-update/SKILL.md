---
name: seo-project-update
description: Met à jour le SEO d'un projet de bout en bout dans Claude Code. Lit le dépôt (pile, fichiers qui portent métadonnées, robots, sitemap, JSON-LD, images), mesure le site en ligne et le rendu local avec les outils de claude-seo, délègue le diagnostic aux 20 agents seo-* en parallèle, fusionne leurs constats en un plan ordonné par ce qui débloque et calibré sur la capacité réelle, puis applique dans le code, lot par lot, ce qui relève du code — chaque lot construit, revérifié, comparé avant/après et commité sur une branche. Ce qui n'est pas dans le code (hébergement, comptes hors site) part dans un plan d'action. Rien d'inventé, rien de poussé sans accord. À lancer explicitement par /seo-project-update.
argument-hint: "[url-en-ligne] [--scope=full|technical|content|ai] [--dry-run] [--verify-only]"
disable-model-invocation: true
license: MIT
metadata:
  sources: "AgriciDaniel/claude-seo v3.0.0 (MIT), https://github.com/AgriciDaniel/claude-seo ; méthode reprise du moteur Better Claude SEO"
---

# Mise à jour SEO d'un projet

Diagnostiquer avec claude-seo, appliquer dans le code, prouver chaque
correctif. `/seo audit` produit un rapport et un kit de correctifs à coller ;
ce skill va jusqu'au commit, et vérifie ce qu'il a posé.

Arguments reçus : `$ARGUMENTS`

- `url-en-ligne` — l'URL publique du projet. Sans elle, la prendre dans la
  configuration (`detect_stack.py`) ou la demander ; à défaut, n'auditer que le
  rendu local et le déclarer.
- `--scope` — `full` par défaut. `technical` (lots 1-3, 7), `content` (lots
  3, 8), `ai` (lot 6) restreignent les agents et les lots.
- `--dry-run` — s'arrêter après le plan (étape 5) : rien n'est modifié.
- `--verify-only` — recontrôle : étapes 1 et 3, puis `compare_runs.py`
  contre le dernier `after/plan.json`.

## Règles permanentes

Elles valent jusqu'à la fin de la tâche ; le skill n'est pas relu en route.

- **La méthode de `references/method.md` ne se négocie pas** : chaque
  recommandation dit ce qui la réfuterait ; ce qui n'est pas mesuré est
  déclaré, jamais estimé ; aucun prix, note, nombre d'avis, date ou
  statistique inventé — sinon `TO CONFIRM` ; un robot d'IA ne gouverne qu'une
  capacité.
- **Les agents diagnostiquent, le fil principal modifie.** Aucun agent seo-*
  n'a `Edit`. Toute modification du dépôt se fait ici, avec `Edit`, après
  accord sur le plan.
- **Lecture seule hors du dépôt.** Ne jamais écrire dans la Search Console,
  Analytics, un CMS en production ou un compte tiers. Ne jamais pousser, ouvrir
  de PR ni déployer sans accord explicite dans la conversation.
- **Une régression arrête tout.** `compare_runs.py` sort en code 1 quand un
  constat bloquant apparaît ou s'aggrave : corriger ou annuler le lot avant le
  suivant.
- **Le crawl reste poli** : robots.txt respecté, une requête à la fois dès
  qu'un pare-feu répond 403/429, jamais de contournement.
- **Chaque commande amont** commence par les lignes `export` de l'étape 1 —
  le shell ne garde pas l'environnement d'un appel à l'autre.

Variables de travail : `SK` = `${CLAUDE_SKILL_DIR}` (dossier de ce skill, où
qu'il soit installé), `RUN` = `seo-update/<AAAA-MM-JJ>` à la
racine du projet.

## Étape 1 — Préparer

1. Lancer `bash "$SK/scripts/preflight.sh" .`. Il trouve claude-seo (plugin
   installé, `vendor/claude-seo` du projet, `~/.claude/claude-seo`), sinon le
   **clone** depuis `github.com/AgriciDaniel/claude-seo`, épinglé sur la
   version essayée (v3.0.0). Il monte son runtime Python si besoin (environ
   20 s) et imprime `CLAUDE_PLUGIN_ROOT=…`, `SEO_LAUNCHER=…`,
   `SEO_BROWSER_READY=…`.
   - Code 3 : ni installé ni clonable (réseau). Proposer
     `/plugin marketplace add AgriciDaniel/claude-seo`, puis s'arrêter.
   - Ces variables sont **indispensables**, et elles **remplacent** celle que
     Claude Code pose : dans un plugin, `CLAUDE_PLUGIN_ROOT` désigne le plugin
     qui lance ce skill, pas claude-seo. Sans l'export, chaque appel
     `${CLAUDE_PLUGIN_ROOT}/scripts/claude-seo` des agents échoue.
   - **Où sont les agents et compétences seo-*.** Installés avec le plugin
     claude-seo, ils figurent dans la liste des agents, parfois préfixés
     (`claude-seo:seo-technical`) : employer le nom tel que la liste le donne.
     S'ils n'y figurent pas (claude-seo seulement cloné), lancer un agent
     `general-purpose` dont le prompt commence par le corps de
     `$CLAUDE_PLUGIN_ROOT/agents/<nom>.md`, et lire
     `$CLAUDE_PLUGIN_ROOT/skills/<nom>/SKILL.md` au lieu de charger la
     compétence. Le dire dans le rapport.
2. `SEO_BROWSER_READY=no` : rendu JavaScript, captures et Lighthouse local
   seront **non mesurés**. Le noter pour le rapport ; ne pas le cacher.
3. État Git : arbre propre exigé avant toute modification. Arbre sale → le
   dire et demander (mettre de côté, commiter, ou continuer en `--dry-run`).
   Créer la branche `seo/update-<date>` depuis la branche courante.
4. Créer `RUN/`, et proposer d'ajouter `seo-update/` au `.gitignore` du projet.

## Étape 2 — Comprendre le projet

1. `python3 "$SK/scripts/detect_stack.py" . > "$RUN/project.json"` : pile,
   commandes `build`/`dev`/`start`, URL publique déclarée, fichiers par
   surface SEO, état Git.
2. **Lire** les premiers fichiers de chaque surface pour confirmer : la
   détection est une heuristique (un utilitaire qui *mentionne* `robots` n'est
   pas la surface robots). Retenir où se posent titres, descriptions,
   canoniques, robots, sitemap, JSON-LD, images, `hreflang`.
3. Repérer les conventions à respecter en modifiant : composants de tête
   existants, i18n (une chaîne visible va dans les catalogues de traduction si
   le projet en a), typage, tests.
4. Construire et servir le projet en local (`commands.build` puis `start` ou
   `preview`, en arrière-plan) ; noter le port. Échec de construction : le
   signaler, continuer sur l'URL en ligne seule, et ne rien appliquer tant que
   la construction ne passe pas.
5. Demander, en une question groupée, ce que le code ne dit pas : type
   d'activité si ambigu (local, e-commerce, éditeur, SaaS), **capacité**
   (heures par semaine, ressource de développement), pages qui ne doivent pas
   être indexées, faits à ne jamais affirmer.

## Étape 3 — Mesurer (base de référence)

Tout sous `RUN/raw/`, une seule fois — les agents relisent ce corpus au lieu
de refaire les requêtes. Chaque commande précédée des `export` de l'étape 1.

1. URL en ligne : `crawl_site.py <url> --output RUN/raw/crawl-summary.json
   --json` (100 pages par défaut). Lire `meta` : `crawl_blocked_reason`
   renseigné → arrêter et dire pourquoi, ne rien noter ; crawl partiel →
   le dire, les comptes deviennent des bornes basses.
2. `sitemap_discovery.py <url> --json`, robots.txt, `render_page.py` sur la
   page d'accueil si `SEO_BROWSER_READY=yes`.
3. `page_checks.py --url <page> --json > RUN/raw/page-<slug>.json` sur la page
   d'accueil et les 10 à 20 pages les plus importantes du crawl (gabarits
   différents d'abord : accueil, liste, détail, article, contact).
4. Rendu local : mêmes `page_checks.py` sur `http://127.0.0.1:<port>/…`, avec
   `export CLAUDE_SEO_LOCAL_TARGETS=127.0.0.1:<port>` (sinon l'outil refuse une
   cible locale). C'est ce rendu-là que les lots modifieront.
5. Base de dérive : `drift_baseline.py <url> --skip-cwv` sur l'accueil et 2-3
   gabarits clés.
6. Mode `--verify-only` : s'arrêter ici, `merge_findings.py RUN/raw --out
   RUN/after`, puis `compare_runs.py <dernier after/plan.json> RUN/after/plan.json`,
   et rendre le résultat.

## Étape 4 — Diagnostiquer en parallèle

Choisir les agents selon `references/agents-and-skills.md` (toujours :
`seo-technical`, `seo-content`, `seo-schema`, `seo-sitemap`,
`seo-performance`, `seo-geo`, `seo-agentic`, `seo-cluster`, `seo-sxo`,
`seo-backlinks` ; selon les signaux : `seo-local`, `seo-maps`, `seo-google`,
`seo-ecommerce`, `seo-drift`, `seo-posthog`, `seo-dataforseo`, `seo-visual`).
`--scope` restreint la liste.

- **Les lancer tous dans un seul message, en premier plan** : en arrière-plan
  un sous-agent perd la plupart de ses outils.
- **Chaque prompt se suffit à lui-même** — l'agent ne voit pas la
  conversation. Y mettre : l'URL ; `output_dir=RUN` ; les lignes `export`
  (dont `CLAUDE_SEO_LOCAL_TARGETS` si le rendu local est en jeu) ; le type
  d'activité ; la pile et les fichiers de surface pertinents pour lui ; la
  consigne de lire `RUN/raw/` avant toute requête ; la consigne d'écrire
  `RUN/findings/<agent>.md` et `RUN/findings/<agent>.json`, chaque constat avec
  `id`, `title`, `severity`, `surface` (`Codebase/CMS`, `Off-Site Accounts`,
  `Hosting/DNS`), `recommendation`, `verify_check`, `urls` ; l'interdiction de
  modifier le dépôt et d'inventer un fait.
- Ajouter au prompt de `seo-technical`, `seo-geo` et `seo-agentic` : **un
  constat par capacité de robot d'IA**, jamais un constat groupé. Bloquer
  `OAI-SearchBot` ou `Claude-SearchBot` retire la citation (au moins HIGH) ;
  bloquer `GPTBot`, `ClaudeBot`, `CCBot`, `Google-Extended` ne retire que
  l'entraînement (INFO, ce n'est pas un défaut). Vu à l'essai : un agent a fondu
  les trois en un INFO, ce qui cachait la perte de citation.
- Exiger que l'agent **lance ses outils claude-seo** et cite leur sortie ; un
  rapport tiré de la seule lecture de `RUN/raw/` le dit dans son `.md`.
- `seo-cluster` : sans `--autocomplete`, sauf accord explicite de
  l'utilisateur (des mots-clés partent chez des tiers).
- `seo-dataforseo` : seulement si l'utilisateur accepte la dépense annoncée.
- Un agent en échec : le noter dans « Non mesuré », ne pas inventer sa part.

## Étape 5 — Planifier, et faire valider

1. `python3 "$SK/scripts/merge_findings.py" RUN/findings RUN/raw --out
   RUN/baseline --capacity-hours <h>` : fusion par clé, surface, lot, ordre
   « ce qui débloque, puis gravité, puis effort ». Écrit `plan.json` et
   `PLAN.md`.
2. Relire le plan et le corriger là où l'heuristique se trompe :
   - **rattacher les symptômes à leur cause** (rendu côté client → contenus
     « minces » ; `noindex` → tout le reste de la page) ;
   - **écrire la vérification** de chaque constat marqué
     `needs_verify_check` ; un constat qui ne peut pas en avoir n'est pas
     appliqué ;
   - **calibrer sur la capacité** : ce qui ne tient pas part dans
     « Ensuite », daté.
3. Présenter le plan en trois blocs — **dans le code** (lots 1-8 de
   `references/edit-batches.md`), **hébergement**, **hors site** — avec, pour
   le code, la liste des fichiers que chaque lot touchera.
4. **Demander l'accord**, lot par lot (AskUserQuestion, choix multiple). Ce
   qui touche une décision de l'utilisateur — retirer un `noindex`, bloquer ou
   ouvrir un robot d'entraînement, réécrire un titre de marque — se demande
   nommément.
5. `--dry-run` : s'arrêter ici et livrer le plan.

## Étape 6 — Appliquer, lot par lot

Pour chaque lot accepté, dans l'ordre de `references/edit-batches.md` :

1. Charger la compétence du lot si elle produit le correctif
   (`seo-schema` pour le JSON-LD, `seo-sitemap`, `seo-hreflang`,
   `seo-images`, `seo-agentic` et `agentic_fix.py` pour robots/IA,
   `seo-content` pour une dernière passe de texte).
2. Modifier avec `Edit`, dans les fichiers identifiés à l'étape 2, en suivant
   les conventions du projet. Faits non fournis → `TO CONFIRM`, jamais en
   production.
3. Construire et lancer les tests du projet. Échec → corriger ou annuler le
   lot.
4. Resservir la construction, relancer `page_checks.py` sur les pages
   touchées (rendu local), `merge_findings.py` vers `RUN/lot-<n>/`, puis
   `compare_runs.py RUN/<précédent>/plan.json RUN/lot-<n>/plan.json`.
   Code 1 → **régression : arrêter**, corriger ou annuler, ne pas passer au
   lot suivant.
5. Commiter le lot sur `seo/update-<date>` ; le message dit pourquoi (le
   constat, la vérification passée), pas quoi.
6. Contenu (lot 8) : brouillons dans `RUN/drafts/`, marqués, avec les
   questions à trancher. Jamais publiés comme texte du propriétaire.

## Étape 7 — Vérifier l'ensemble

1. Refaire l'étape 3 sur le rendu local final → `RUN/after/plan.json`, puis
   `compare_runs.py RUN/baseline/plan.json RUN/after/plan.json`.
2. `drift_compare.py` sur les URL de la base de dérive, une fois en ligne.
3. `compare_runs.py` ne compare que les sources mesurées des deux côtés : un
   constat relevé par un agent seul sort en « non remesuré », pas en
   « corrigé ». S'il était visé par un lot, relancer l'outil ou l'agent qui
   l'avait relevé ; sinon il reste « non vérifié » dans le rapport.

## Étape 8 — Livrer

1. Écrire `RUN/SEO-UPDATE-REPORT.md` et `RUN/ACTION-PLAN.md` selon
   `references/report-templates.md` — verdict, couverture et limites,
   appliqué (fichiers, commits, vérifications), avant/après, non appliqué et
   pourquoi, **non mesuré**, plan hébergement et hors site calibré, recontrôle
   à 30 jours.
2. Résumer à l'utilisateur en quelques lignes : branche, nombre de commits,
   corrigés / restants, ce qui attend une action de sa part.
3. **Proposer** — sans le faire — de pousser la branche, d'ouvrir une PR
   (`seo-publish` pour un article Markdown/MDX), de capturer une nouvelle base
   de dérive après déploiement.

## Ressources

- `scripts/preflight.sh` — runtime claude-seo, variables d'environnement.
- `scripts/detect_stack.py` — pile, commandes, URL publique, surfaces SEO.
- `scripts/merge_findings.py` — fusion des constats, surface, lot, ordre.
- `scripts/compare_runs.py` — avant/après, règle de régression.
- `references/agents-and-skills.md` — les 20 agents et 30 compétences, quand
  les lancer.
- `references/edit-batches.md` — les lots, où modifier selon la pile, quoi ne
  jamais faire.
- `references/method.md` — les dix règles de méthode.
- `references/report-templates.md` — structure de `RUN/`, rapport, plan,
  recontrôle.
