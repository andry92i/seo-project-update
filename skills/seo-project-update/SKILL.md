---
name: seo-project-update
description: Updates a project's SEO end to end inside Claude Code. Reads the repository (stack, files that carry metadata, robots, sitemap, JSON-LD, images), measures the live site and the local build with claude-seo's tools, delegates the diagnosis to the 20 seo-* agents in parallel, merges their findings into a plan ordered by what unblocks the most and sized to the real capacity, then applies in the code, batch by batch, whatever belongs to the code — each batch built, re-measured, compared before/after and committed on a branch. What is not in the code (hosting, off-site accounts) goes into an action plan. Nothing invented, nothing pushed without consent. Run it explicitly with /seo-project-update.
argument-hint: "[live-url] [--scope=full|technical|content|ai] [--dry-run] [--verify-only]"
disable-model-invocation: true
license: MIT
metadata:
  sources: "claude-seo v3.0.0 (MIT); method taken from the Better Claude SEO engine"
---

# Project SEO update

Diagnose with claude-seo, apply in the code, prove every fix. `/seo audit`
produces a report and a fix kit to paste; this skill goes all the way to the
commit, and verifies what it changed.

Arguments received: `$ARGUMENTS`

- `live-url` — the project's public URL. Without it, take it from the
  configuration (`detect_stack.py`) or ask for it; failing that, audit only the
  local build and say so.
- `--scope` — `full` by default. `technical` (batches 1-3, 7), `content`
  (batches 3, 8), `ai` (batch 6) narrow the agents and the batches.
- `--dry-run` — stop after the plan (step 5): nothing is modified.
- `--verify-only` — re-check: steps 1 and 3, then `compare_runs.py` against the
  latest `after/plan.json`.

## Standing rules

They hold until the end of the task; the skill is not re-read along the way.

- **Speak the user's language.** Questions, the plan, the summary and
  `SEO-UPDATE-REPORT.md` / `ACTION-PLAN.md` are written in the language the
  user writes in. Commit messages follow the project's existing convention.
- **The method in `references/method.md` is not negotiable**: every
  recommendation states what would refute it; what is not measured is
  declared, never estimated; no invented price, rating, review count, date or
  statistic — use `TO CONFIRM` instead; an AI crawler governs only one
  capability.
- **Agents diagnose, the main thread edits.** No seo-* agent has `Edit`. Every
  change to the repository happens here, with `Edit`, after the plan is
  approved.
- **Read-only outside the repository.** Never write to Search Console,
  Analytics, a production CMS or any third-party account. Never push, open a
  PR or deploy without explicit consent in the conversation.
- **A regression stops everything.** `compare_runs.py` exits with code 1 when a
  blocking finding appears or worsens: fix or revert the batch before the next
  one.
- **The crawl stays polite**: robots.txt is honored, one request at a time as
  soon as a firewall answers 403/429, never a workaround.
- **Every upstream command** starts with the `export` lines from step 1 — the
  shell does not keep its environment from one call to the next.

Working variables: `SK` = `${CLAUDE_SKILL_DIR}` (this skill's folder, wherever
it is installed), `RUN` = `seo-update/<YYYY-MM-DD>` at the project root.

## Step 1 — Prepare

1. Run `bash "$SK/scripts/preflight.sh" .`. It finds claude-seo
   (`~/.claude/claude-seo` from the installer, an installed plugin, the
   project's `vendor/claude-seo`), or else **clones** it, pinned to the
   version this skill was tested on (v3.0.0). It sets up its Python runtime if
   needed (about 20 s) and prints `CLAUDE_PLUGIN_ROOT=…`, `SEO_LAUNCHER=…`,
   `SEO_BROWSER_READY=…`.
   - Exit code 3: neither installed nor clonable (network). Suggest
     re-running the installer
     (`curl -fsSL https://raw.githubusercontent.com/andry92i/seo-project-update/main/install.sh | bash`),
     then stop.
   - These variables are **required**, and they **override** the one Claude
     Code sets: inside a plugin, `CLAUDE_PLUGIN_ROOT` points to the plugin that
     runs this skill, not to claude-seo. Without the export, every
     `${CLAUDE_PLUGIN_ROOT}/scripts/claude-seo` call from the agents fails.
   - **Where the seo-* agents and skills are.** The installer puts them in
     `~/.claude/agents` and `~/.claude/skills`, so they appear in the agent
     list (as a plugin, sometimes prefixed `claude-seo:seo-technical`): use
     the name exactly as the list gives it.
     If they are not listed (claude-seo only cloned), launch a
     `general-purpose` agent whose prompt starts with the body of
     `$CLAUDE_PLUGIN_ROOT/agents/<name>.md`, and read
     `$CLAUDE_PLUGIN_ROOT/skills/<name>/SKILL.md` instead of loading the skill.
     Say so in the report.
2. `SEO_BROWSER_READY=no`: JavaScript rendering, screenshots and local
   Lighthouse will be **not measured**. Note it for the report; do not hide it.
3. Git state: a clean tree is required before any change. Dirty tree → say so
   and ask (stash, commit, or continue with `--dry-run`). Create the branch
   `seo/update-<date>` from the current branch.
4. Create `RUN/`, and offer to add `seo-update/` to the project's `.gitignore`.

## Step 2 — Understand the project

1. `python3 "$SK/scripts/detect_stack.py" . > "$RUN/project.json"`: stack,
   `build`/`dev`/`start` commands, declared public URL, files per SEO surface,
   Git state.
2. **Read** the top files of each surface to confirm: detection is a heuristic
   (a utility that *mentions* `robots` is not the robots surface). Note where
   titles, descriptions, canonicals, robots, sitemap, JSON-LD, images and
   `hreflang` are set.
3. Spot the conventions to follow when editing: existing head components, i18n
   (a visible string goes into the translation catalogs if the project has
   them), typing, tests.
4. Build and serve the project locally (`commands.build` then `start` or
   `preview`, in the background); note the port. Build failure: report it,
   continue with the live URL only, and apply nothing until the build passes.
5. Ask, in one grouped question, what the code does not say: business type if
   ambiguous (local, e-commerce, publisher, SaaS), **capacity** (hours per
   week, development resource), pages that must not be indexed, facts never to
   assert.

## Step 3 — Measure (baseline)

Everything under `RUN/raw/`, once — agents re-read this corpus instead of
repeating the requests. Each command preceded by the step 1 `export` lines.

1. Live URL: `crawl_site.py <url> --output RUN/raw/crawl-summary.json --json`
   (100 pages by default). Read `meta`: `crawl_blocked_reason` set → stop and
   say why, score nothing; partial crawl → say so, counts become lower bounds.
2. `sitemap_discovery.py <url> --json`, robots.txt, `render_page.py` on the
   home page if `SEO_BROWSER_READY=yes`.
3. `page_checks.py --url <page> --json > RUN/raw/page-<slug>.json` on the home
   page and the 10 to 20 most important pages of the crawl (different templates
   first: home, listing, detail, article, contact).
4. Local build: the same `page_checks.py` on `http://127.0.0.1:<port>/…`, with
   `export CLAUDE_SEO_LOCAL_TARGETS=127.0.0.1:<port>` (otherwise the tool
   refuses a local target). This is the build the batches will change.
5. Drift baseline: `drift_baseline.py <url> --skip-cwv` on the home page and
   2-3 key templates.
6. `--verify-only` mode: stop here, `merge_findings.py RUN/raw --out
   RUN/after`, then `compare_runs.py <latest after/plan.json>
   RUN/after/plan.json`, and report the result.

## Step 4 — Diagnose in parallel

Pick the agents from `references/agents-and-skills.md` (always:
`seo-technical`, `seo-content`, `seo-schema`, `seo-sitemap`,
`seo-performance`, `seo-geo`, `seo-agentic`, `seo-cluster`, `seo-sxo`,
`seo-backlinks`; depending on signals: `seo-local`, `seo-maps`, `seo-google`,
`seo-ecommerce`, `seo-drift`, `seo-posthog`, `seo-dataforseo`, `seo-visual`).
`--scope` narrows the list.

- **Launch them all in one message, in the foreground**: in the background a
  sub-agent loses most of its tools.
- **Each prompt is self-contained** — the agent does not see the conversation.
  Include: the URL; `output_dir=RUN`; the `export` lines (including
  `CLAUDE_SEO_LOCAL_TARGETS` if the local build is involved); the business
  type; the stack and the surface files relevant to it; the instruction to read
  `RUN/raw/` before any request; the instruction to write
  `RUN/findings/<agent>.md` and `RUN/findings/<agent>.json`, each finding with
  `id`, `title`, `severity`, `surface` (`Codebase/CMS`, `Off-Site Accounts`,
  `Hosting/DNS`), `recommendation`, `verify_check`, `urls`; the ban on
  modifying the repository and on inventing any fact.
- Add to the prompt of `seo-technical`, `seo-geo` and `seo-agentic`: **one
  finding per AI-crawler capability**, never a grouped finding. Blocking
  `OAI-SearchBot` or `Claude-SearchBot` removes citation (at least HIGH);
  blocking `GPTBot`, `ClaudeBot`, `CCBot`, `Google-Extended` only removes
  training (INFO, it is not a defect). Seen in testing: an agent merged all
  three into one INFO, which hid the loss of citation.
- Require the agent to **run its claude-seo tools** and quote their output; a
  report drawn only from reading `RUN/raw/` says so in its `.md`.
- `seo-cluster`: without `--autocomplete`, unless the user explicitly agrees
  (keywords are sent to third parties).
- `seo-dataforseo`: only if the user accepts the announced cost.
- A failed agent: record it under "Not measured", do not invent its share.

## Step 5 — Plan, and get approval

1. `python3 "$SK/scripts/merge_findings.py" RUN/findings RUN/raw --out
   RUN/baseline --capacity-hours <h>`: merge by concept and key, surface,
   batch, order "what unblocks, then severity, then effort". Writes
   `plan.json` and `PLAN.md`.
2. Review the plan and fix it where the heuristic is wrong:
   - **attach symptoms to their cause** (client-side rendering → "thin"
     content; `noindex` → everything else on the page);
   - **write the verification** for every finding marked
     `needs_verify_check`; a finding that cannot have one is not applied;
   - **size to capacity**: what does not fit goes to "Later", dated.
3. Present the plan in three blocks — **in the code** (batches 1-8 of
   `references/edit-batches.md`), **hosting**, **off-site** — with, for the
   code, the list of files each batch will touch.
4. **Ask for approval**, batch by batch (AskUserQuestion, multiple choice).
   Anything that touches a user decision — removing a `noindex`, blocking or
   allowing a training crawler, rewriting a brand title — is asked by name.
5. `--dry-run`: stop here and deliver the plan.

## Step 6 — Apply, batch by batch

For each approved batch, in the order of `references/edit-batches.md`:

1. Load the batch's skill if it produces the fix (`seo-schema` for JSON-LD,
   `seo-sitemap`, `seo-hreflang`, `seo-images`, `seo-agentic` and
   `agentic_fix.py` for robots/AI, `seo-content` for a final text pass).
2. Edit with `Edit`, in the files identified in step 2, following the
   project's conventions. Facts not provided → `TO CONFIRM`, never in
   production.
3. Build and run the project's tests. Failure → fix or revert the batch.
4. Re-serve the build, re-run `page_checks.py` on the touched pages (local
   build), `merge_findings.py` into `RUN/lot-<n>/`, then
   `compare_runs.py RUN/<previous>/plan.json RUN/lot-<n>/plan.json`.
   Exit code 1 → **regression: stop**, fix or revert, do not move to the next
   batch.
5. Commit the batch on `seo/update-<date>`; the message says why (the finding,
   the verification passed), not what.
6. Content (batch 8): drafts in `RUN/drafts/`, labeled, with the open
   questions. Never published as the owner's text.

## Step 7 — Verify the whole

1. Redo step 3 on the final local build → `RUN/after/plan.json`, then
   `compare_runs.py RUN/baseline/plan.json RUN/after/plan.json`.
2. `drift_compare.py` on the drift-baseline URLs, once live.
3. `compare_runs.py` only compares sources measured on both sides: a finding
   raised by an agent alone comes out as "not re-measured", not "fixed". If a
   batch targeted it, re-run the tool or agent that raised it; otherwise it
   stays "not verified" in the report.

## Step 8 — Deliver

1. Write `RUN/SEO-UPDATE-REPORT.md` and `RUN/ACTION-PLAN.md` following
   `references/report-templates.md` — verdict, coverage and limits, applied
   (files, commits, verifications), before/after, not applied and why, **not
   measured**, sized hosting and off-site plan, 30-day re-check.
2. Summarize for the user in a few lines: branch, number of commits, fixed /
   remaining, what awaits their action.
3. **Offer** — without doing it — to push the branch, open a PR
   (`seo-publish` for a Markdown/MDX article), capture a new drift baseline
   after deployment.

## Resources

- `scripts/preflight.sh` — claude-seo runtime, environment variables.
- `scripts/detect_stack.py` — stack, commands, public URL, SEO surfaces.
- `scripts/merge_findings.py` — finding merge, surface, batch, order.
- `scripts/compare_runs.py` — before/after, regression rule.
- `scripts/selftest.py` — checks the two scripts above on synthetic data.
- `references/agents-and-skills.md` — the 20 agents and 30 skills, when to
  launch them.
- `references/edit-batches.md` — the batches, where to edit per stack, what
  never to do.
- `references/method.md` — the ten method rules.
- `references/report-templates.md` — `RUN/` layout, report, plan, re-check.
