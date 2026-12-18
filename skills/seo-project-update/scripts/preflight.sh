#!/usr/bin/env bash
# Prépare le runtime claude-seo pour une mise à jour SEO de projet.
#
# Les compétences et agents seo-* appellent tous
# "${CLAUDE_PLUGIN_ROOT}/scripts/claude-seo". Installés comme plugin, Claude
# Code pose la variable — mais pour le plugin qui lance le skill, pas pour
# claude-seo ; copiés dans un .claude/, elle est vide. Dans les deux cas chacun
# de ces appels échoue. Ce script trouve une copie du dépôt claude-seo (ou la
# clone, épinglée),
# vérifie son runtime, le monte si besoin, et imprime les lignes `export` à
# reprendre dans chaque commande Bash et dans chaque prompt d'agent.
#
# Usage : bash preflight.sh [racine-du-projet]
# Sortie : lignes KEY=VALUE sur stdout ; diagnostic sur stderr. Code 0 si le
# runtime est prêt, 3 si aucun claude-seo n'a été trouvé, 4 si l'installation a échoué.
set -uo pipefail

project_root="$(cd "${1:-.}" && pwd -P)"

# Version de claude-seo sur laquelle ce skill a été écrit et essayé. Le clone de
# dernier recours s'y tient : une version plus récente peut renommer un script
# ou un agent, et le skill échouerait alors au milieu d'un lot.
CLAUDE_SEO_REPO="https://github.com/AgriciDaniel/claude-seo"
CLAUDE_SEO_TAG="${CLAUDE_SEO_TAG:-v3.0.0}"
CLAUDE_SEO_HOME="${CLAUDE_SEO_HOME:-${HOME}/.claude/claude-seo}"

is_runtime() { [[ -x "${1}/scripts/claude-seo" && -f "${1}/scripts/runtime.py" ]]; }

candidates=()
[[ -n "${CLAUDE_PLUGIN_ROOT:-}" ]] && candidates+=("${CLAUDE_PLUGIN_ROOT}")
candidates+=("${project_root}/vendor/claude-seo")
# Plugin claude-seo (installé avec celui-ci comme dépendance, ou seul) : la
# version la plus récente du cache. Le lanceur y est à
# cache/<marketplace>/claude-seo/<version>/scripts/claude-seo, soit cinq
# niveaux : une recherche limitée à quatre ne le trouvait pas.
if [[ -d "${HOME}/.claude/plugins/cache" ]]; then
  while IFS= read -r dir; do candidates+=("$dir"); done < <(
    find "${HOME}/.claude/plugins/cache" -maxdepth 6 -type f -name claude-seo -path "*/scripts/*" 2>/dev/null \
      | sed 's#/scripts/claude-seo$##' | sort -V -r
  )
fi
candidates+=("${CLAUDE_SEO_HOME}" "${HOME}/.claude/skills/seo")

root=""
for c in "${candidates[@]}"; do
  if is_runtime "$c"; then
    root="$(cd "$c" && pwd -P)"
    break
  fi
done

# Dernier recours : cloner le dépôt amont, épinglé. C'est ce qui rend le skill
# utilisable seul, copié dans n'importe quel ~/.claude/skills.
if [[ -z "$root" && "${SEO_NO_CLONE:-}" != "1" ]]; then
  echo "Aucun claude-seo installé : clone de ${CLAUDE_SEO_REPO} (${CLAUDE_SEO_TAG}) dans ${CLAUDE_SEO_HOME}…" >&2
  mkdir -p "$(dirname "$CLAUDE_SEO_HOME")"
  if git clone -q --depth 1 --branch "$CLAUDE_SEO_TAG" "$CLAUDE_SEO_REPO" "$CLAUDE_SEO_HOME" >&2 && is_runtime "$CLAUDE_SEO_HOME"; then
    root="$(cd "$CLAUDE_SEO_HOME" && pwd -P)"
  fi
fi

if [[ -z "$root" ]]; then
  echo "Aucun claude-seo trouvé ni cloné (essayé : ${candidates[*]})." >&2
  echo "Installer le plugin : /plugin marketplace add AgriciDaniel/claude-seo puis /plugin install claude-seo@agricidaniel-claude-seo." >&2
  exit 3
fi

export CLAUDE_PLUGIN_ROOT="$root"
launcher="${root}/scripts/claude-seo"

doctor() { "$launcher" doctor --json 2>/dev/null; }
ready() { doctor | python3 -c 'import json,sys; d=json.load(sys.stdin); print("yes" if d.get("ready") else "no")' 2>/dev/null; }

if [[ "$(ready)" != "yes" ]]; then
  echo "Runtime claude-seo absent : installation (environ 20 s)…" >&2
  if ! "$launcher" setup >&2; then
    # `setup` sort en erreur quand seul Chromium manque ; le cœur peut être prêt.
    [[ "$(ready)" == "yes" ]] || { echo "Installation du runtime échouée." >&2; exit 4; }
  fi
fi

browser="$(doctor | python3 -c 'import json,sys; print("yes" if json.load(sys.stdin).get("browser_ready") else "no")' 2>/dev/null)"

echo "CLAUDE_PLUGIN_ROOT=${root}"
echo "SEO_LAUNCHER=${launcher}"
echo "SEO_BROWSER_READY=${browser:-no}"
echo "PROJECT_ROOT=${project_root}"
if [[ "${browser}" != "yes" ]]; then
  echo "Chromium indisponible : rendu JS, captures et Lighthouse local seront déclarés non mesurés." >&2
fi
