# Deliverables

All under `seo-update/<YYYY-MM-DD>/` at the project root (added to the
project's `.gitignore` if the user does not want it versioned). Write them in
the user's language; the structure below stays the same.

```
seo-update/<date>/
├── project.json          # detect_stack.py
├── raw/                  # Stage 0: rendering, robots, sitemap, crawl
├── findings/             # one .md and one .json per agent
├── baseline/plan.json    # merge_findings.py, before
├── lot-<n>/plan.json     # merge_findings.py, after each batch
├── after/plan.json       # merge_findings.py, after the last batch
├── drafts/               # content drafts, labeled
├── SEO-UPDATE-REPORT.md
└── ACTION-PLAN.md
```

## SEO-UPDATE-REPORT.md

```markdown
# SEO update — <project> (<date>)

## Verdict
<two sentences: what was fixed in the code, what remains and who must act>

## Coverage and limits
| Measurement | Source | Status |
|---|---|---|
| Crawl | crawl_site.py, <n> pages | complete / partial (<reason>) |
| JS rendering | render_page.py | measured / not measured (Chromium unavailable) |
| Field data | CrUX / GSC | measured / not connected |
| Keyword volumes | — | not measured |

## Applied in the code
| Batch | Finding | Files | Commit | Verification |
|---|---|---|---|---|

## Before / after
<compare_runs.py output: fixed, appeared, worsened, persisting, not re-measured>

## Not applied, and why
<Codebase findings declined by the user, or with no possible verification>

## Not measured
<exhaustive list, each line with what it would take to measure it>
```

## ACTION-PLAN.md

What the code cannot do: `Hosting/DNS` and `Off-Site Accounts` surfaces, plus
content the owner must write.

```markdown
| Priority | Surface | Action | Effort | Unblocks | Verify / refute | Leading indicator | Due |
|---|---|---|---|---|---|---|---|
```

Size the due dates to the declared capacity (`method.md` §4).

## 30-day re-check

1. Re-run `/seo-project-update <url> --verify-only`: step 3 only, then
   `compare_runs.py` against `after/plan.json`.
2. Search Console: index coverage of the touched URLs, rising queries.
3. `seo-drift compare <url>` if a baseline was captured.
