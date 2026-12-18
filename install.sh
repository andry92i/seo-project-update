#!/usr/bin/env bash
# One-command global install of seo-project-update for Claude Code.
#
#   curl -fsSL https://raw.githubusercontent.com/andry92i/seo-project-update/main/install.sh | bash
#
# Installs into ~/.claude (or $CLAUDE_CONFIG_DIR), so the skill works in every
# project:
#   - skills/seo-project-update        this skill
#   - claude-seo/                      the SEO toolkit it drives, pinned
#   - skills/seo*, agents/seo-*.md     that toolkit's skills and agents, so
#                                      Claude Code lists them natively
# No plugin marketplace is needed: a plugin dependency on another marketplace
# does not load unless the user adds that marketplace first, which is what
# made the three-command install fail.
#
# Re-run the same command to update. Requires git and Python 3.10+.
set -euo pipefail

SRC="${SEO_PU_SRC:-https://github.com/andry92i/seo-project-update}"
SRC_REF="${SEO_PU_REF:-main}"
TOOLKIT="https://github.com/AgriciDaniel/claude-seo"
TOOLKIT_TAG="${CLAUDE_SEO_TAG:-v3.0.0}"
dest="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

command -v git >/dev/null || { echo "git is required." >&2; exit 1; }
command -v python3 >/dev/null || { echo "python3 is required." >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

echo "Downloading seo-project-update…"
if [[ -d "$SRC" ]]; then
  cp -R "$SRC" "$tmp/self"
else
  git clone -q --depth 1 --branch "$SRC_REF" "$SRC" "$tmp/self"
fi
echo "Downloading the SEO toolkit (${TOOLKIT_TAG})…"
git clone -q --depth 1 --branch "$TOOLKIT_TAG" "$TOOLKIT" "$tmp/toolkit"
[[ -x "$tmp/toolkit/scripts/claude-seo" ]] || { echo "Toolkit download incomplete." >&2; exit 4; }

mkdir -p "$dest/skills" "$dest/agents"

rm -rf "$dest/claude-seo"
cp -R "$tmp/toolkit" "$dest/claude-seo"
rm -rf "$dest/claude-seo/.git"

skills=0
for d in "$tmp/toolkit"/skills/seo*/; do
  name="$(basename "$d")"
  rm -rf "$dest/skills/$name"
  cp -R "$d" "$dest/skills/$name"
  skills=$((skills + 1))
done
agents=0
for f in "$tmp/toolkit"/agents/seo-*.md; do
  cp "$f" "$dest/agents/"
  agents=$((agents + 1))
done

rm -rf "$dest/skills/seo-project-update"
cp -R "$tmp/self/skills/seo-project-update" "$dest/skills/seo-project-update"
chmod +x "$dest/claude-seo/scripts/claude-seo" "$dest/skills/seo-project-update/scripts/"*.sh

echo
echo "Installed in $dest: seo-project-update, $skills SEO skills, $agents SEO agents."
echo "Restart Claude Code, then in any project: /seo-project-update https://your-site.com"
