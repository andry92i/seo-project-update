# seo-project-update

A Claude Code skill that updates a project's SEO end to end: it reads the
repository, measures the live site and the local build, delegates the
diagnosis to 20 specialized SEO agents, applies the fixes in the code batch by
batch, and proves each one before/after.

## Install

One command, in a terminal (or inside Claude Code, prefixed with `!`):

```
curl -fsSL https://raw.githubusercontent.com/andry92i/seo-project-update/main/install.sh | bash
```

Then restart Claude Code. The skill is installed globally, in `~/.claude`, and
works in every project. Run the same command again to update.

## Claude app (web, desktop, mobile)

Download [`dist/seo-project-update.zip`](https://github.com/andry92i/seo-project-update/raw/main/dist/seo-project-update.zip),
then in Claude: Settings → Capabilities → Skills → Upload skill. Code
execution must be on. There the skill can plan and audit a site, but it cannot
edit your local repository or launch the 20 agents: the full update runs in
Claude Code.

## Run

In the folder of the project to update:

```
/seo-project-update https://your-site.com
```

Options: `--scope=technical|content|ai`, `--dry-run` (plan without changes),
`--verify-only` (re-measure only).

The skill is written in English for the model, but it talks to you and writes
its reports in the language you use.

## Requirements

Git and Python 3.10+. Chromium for JavaScript rendering, screenshots and
Lighthouse; without it, those measurements are declared not done.

## Tests

`python3 skills/seo-project-update/scripts/selftest.py` checks the finding
merge and the before/after comparison on synthetic data.

## License

MIT.
