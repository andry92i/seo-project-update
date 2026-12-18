#!/usr/bin/env bash
# Prepares the claude-seo runtime for a project SEO update.
#
# Every seo-* skill and agent calls "${CLAUDE_PLUGIN_ROOT}/scripts/claude-seo".
# Installed as a plugin, Claude Code sets that variable — but for the plugin
# that runs this skill, not for claude-seo; copied into a .claude/, it is
# empty. Either way each of those calls fails. This script finds a copy of the
# claude-seo repository (or clones it, pinned), checks its runtime, sets it up
# if needed, and prints the `export` lines to repeat in every Bash command and
# every agent prompt.
#
# Usage: bash preflight.sh [project-root]
# Output: KEY=VALUE lines on stdout; diagnostics on stderr. Exit code 0 if the
# runtime is ready, 3 if no claude-seo was found, 4 if setup failed.
set -uo pipefail

project_root="$(cd "${1:-.}" && pwd -P)"

# The claude-seo version this skill was written and tested against. The
# last-resort clone sticks to it: a newer version may rename a script or an
# agent, and the skill would then fail in the middle of a batch.
CLAUDE_SEO_REPO="https://github.com/AgriciDaniel/claude-seo"
CLAUDE_SEO_TAG="${CLAUDE_SEO_TAG:-v3.0.0}"
CLAUDE_SEO_HOME="${CLAUDE_SEO_HOME:-${HOME}/.claude/claude-seo}"

is_runtime() { [[ -x "${1}/scripts/claude-seo" && -f "${1}/scripts/runtime.py" ]]; }

candidates=()
[[ -n "${CLAUDE_PLUGIN_ROOT:-}" ]] && candidates+=("${CLAUDE_PLUGIN_ROOT}")
candidates+=("${project_root}/vendor/claude-seo")
# The claude-seo plugin (installed with this one as a dependency, or alone):
# the newest version in the cache. The launcher sits at
# cache/<marketplace>/claude-seo/<version>/scripts/claude-seo, five levels
# down: a search limited to four did not find it.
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

# Last resort: clone the upstream repository, pinned. This is what makes the
# skill usable on its own, copied into any ~/.claude/skills.
if [[ -z "$root" && "${SEO_NO_CLONE:-}" != "1" ]]; then
  echo "No claude-seo installed: cloning ${CLAUDE_SEO_REPO} (${CLAUDE_SEO_TAG}) into ${CLAUDE_SEO_HOME}…" >&2
  mkdir -p "$(dirname "$CLAUDE_SEO_HOME")"
  if git clone -q --depth 1 --branch "$CLAUDE_SEO_TAG" "$CLAUDE_SEO_REPO" "$CLAUDE_SEO_HOME" >&2 && is_runtime "$CLAUDE_SEO_HOME"; then
    root="$(cd "$CLAUDE_SEO_HOME" && pwd -P)"
  fi
fi

if [[ -z "$root" ]]; then
  echo "No claude-seo found or cloned (tried: ${candidates[*]})." >&2
  echo "Install the plugin: /plugin marketplace add AgriciDaniel/claude-seo, then /plugin install claude-seo@agricidaniel-claude-seo." >&2
  exit 3
fi

export CLAUDE_PLUGIN_ROOT="$root"
launcher="${root}/scripts/claude-seo"

doctor() { "$launcher" doctor --json 2>/dev/null; }
ready() { doctor | python3 -c 'import json,sys; d=json.load(sys.stdin); print("yes" if d.get("ready") else "no")' 2>/dev/null; }

if [[ "$(ready)" != "yes" ]]; then
  echo "claude-seo runtime missing: setting it up (about 20 s)…" >&2
  if ! "$launcher" setup >&2; then
    # `setup` exits with an error when only Chromium is missing; the core may be ready.
    [[ "$(ready)" == "yes" ]] || { echo "Runtime setup failed." >&2; exit 4; }
  fi
fi

browser="$(doctor | python3 -c 'import json,sys; print("yes" if json.load(sys.stdin).get("browser_ready") else "no")' 2>/dev/null)"

echo "CLAUDE_PLUGIN_ROOT=${root}"
echo "SEO_LAUNCHER=${launcher}"
echo "SEO_BROWSER_READY=${browser:-no}"
echo "PROJECT_ROOT=${project_root}"
if [[ "${browser}" != "yes" ]]; then
  echo "Chromium unavailable: JS rendering, screenshots and local Lighthouse will be declared not measured." >&2
fi
