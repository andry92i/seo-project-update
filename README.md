# seo-project-update

A Claude Code plugin that updates a project's SEO end to end: it reads the
repository, measures the live site and the local build, delegates the
diagnosis to the 20 agents of [claude-seo](https://github.com/AgriciDaniel/claude-seo),
applies the fixes in the code batch by batch, and proves each one before/after.

## Install

In Claude Code:

```
/plugin marketplace add AgriciDaniel/claude-seo
/plugin marketplace add andry92i/seo-project-update
/plugin install seo-project-update@seo-project-update
```

claude-seo is installed with it (declared dependency).

## Run

In the folder of the project to update:

```
/seo-project-update https://your-site.com
```

Options: `--scope=technical|content|ai`, `--dry-run` (plan without changes),
`--verify-only` (re-measure only).

The skill is written in English for the model, but it talks to you and writes
its reports in the language you use.

## Without the plugin

The `skills/seo-project-update/` folder also works copied on its own into
`~/.claude/skills/`: on first run it clones claude-seo v3.0.0 into
`~/.claude/claude-seo` and launches the agents from their files.

## Requirements

Python 3.10+, Git. Chromium (installed by claude-seo) for JavaScript
rendering, screenshots and Lighthouse; without it, those measurements are
declared not done.

## Tests

`python3 skills/seo-project-update/scripts/selftest.py` checks the finding
merge and the before/after comparison on synthetic data.

## Credits

Diagnosis: [claude-seo](https://github.com/AgriciDaniel/claude-seo) by
AgriciDaniel (MIT), installed as a dependency and never copied here. Method
(falsifiability, declared not-measured, capacity, before/after) taken from
Better Claude SEO.
