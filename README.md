# seo-project-update

Un plugin Claude Code qui met à jour le SEO d'un projet de bout en bout : il lit
le dépôt, mesure le site en ligne et le rendu local, délègue le diagnostic aux
20 agents de [claude-seo](https://github.com/AgriciDaniel/claude-seo), applique
les correctifs dans le code lot par lot, et prouve chacun avant/après.

## Installer

Dans Claude Code :

```
/plugin marketplace add AgriciDaniel/claude-seo
/plugin marketplace add andry92i/seo-project-update
/plugin install seo-project-update@seo-project-update
```

claude-seo s'installe avec lui (dépendance déclarée).

## Lancer

Dans le dossier du projet à mettre à jour :

```
/seo-project-update https://votre-site.fr
```

Options : `--scope=technical|content|ai`, `--dry-run` (plan sans
modification), `--verify-only` (remesure seule).

## Sans le plugin

Le dossier `skills/seo-project-update/` fonctionne aussi copié seul dans
`~/.claude/skills/` : à la première exécution, il clone claude-seo v3.0.0 dans
`~/.claude/claude-seo` et lance les agents à partir de leurs fichiers.

## Prérequis

Python 3.10+, Git. Chromium (installé par claude-seo) pour le rendu JavaScript,
les captures et Lighthouse ; sans lui, ces mesures sont déclarées non faites.

## Tests

`python3 skills/seo-project-update/scripts/selftest.py` vérifie la fusion des
constats et la comparaison avant/après sur des données synthétiques.

## Crédits

Diagnostic : [claude-seo](https://github.com/AgriciDaniel/claude-seo) d'AgriciDaniel
(MIT), installé comme dépendance et jamais recopié ici. Méthode (réfutabilité,
non-mesuré déclaré, capacité, avant/après) reprise de Better Claude SEO.
