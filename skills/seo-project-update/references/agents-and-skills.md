# Agents and skills: who does what, and when to launch them

All come from claude-seo (https://github.com/AgriciDaniel/claude-seo, MIT).
Installed as a plugin, claude-seo registers them in Claude Code; otherwise they
live in `$CLAUDE_PLUGIN_ROOT/agents/` and `$CLAUDE_PLUGIN_ROOT/skills/` (see
step 1 of the skill for how to launch them anyway). The launch rules follow
those of `seo-audit` (step 3 of its process).

## Rules for every delegation

- **Launch a step's agents in one message, in the foreground.** A background
  sub-agent loses most of its tools (Claude Code documentation); a diagnosis
  that can no longer run `Bash` returns an empty report.
- **Each agent's prompt is self-contained** — it does not see the
  conversation. Include: the URL, `output_dir=<run>`, the
  `export CLAUDE_PLUGIN_ROOT=…` line from `preflight.sh`, the detected business
  type, the project's stack, and the instruction to write
  `<run>/findings/<agent>.md` and `<run>/findings/<agent>.json`, each finding
  with `title`, `severity`, `surface`, `recommendation`, `verify_check`.
- **Reuse the corpus**: `<run>/raw/` (Stage 0) keeps twenty agents from
  repeating the same requests against the site.
- **No agent modifies the repository.** None has the `Edit` tool: they
  diagnose. Applying stays in the main thread (step 6).
- **Local target**: a development server on `127.0.0.1` is refused by the
  upstream tools, unless `CLAUDE_SEO_LOCAL_TARGETS=127.0.0.1:<port>`.

## The 20 agents

| Agent | Launch when | What it returns |
|---|---|---|
| `seo-technical` | always | robots, sitemaps, canonicals, TLS and headers (`transport_check.py`), `page_checks.py`, CWV |
| `seo-content` | always | E-E-A-T, readability, thin content, fact consistency across pages, candidate metadata lines |
| `seo-schema` | always | detection, validation, JSON-LD **from verified facts only** |
| `seo-sitemap` | always | structure, quality gates, missing pages |
| `seo-performance` | always | LCP, INP, CLS |
| `seo-visual` | Chromium ready (`SEO_BROWSER_READY=yes`) | screenshots, mobile, tap targets, above the fold |
| `seo-geo` | always | AI-crawler access, citability, entity grounding |
| `seo-agentic` | always | Lighthouse Agentic Browsing fraction, accessibility tree, discovery files |
| `seo-cluster` | always (audit mode) | keyword opportunities, questions, content gaps — **without** `--autocomplete` unless explicitly approved |
| `seo-sxo` | always | page-type / intent mismatch, personas |
| `seo-backlinks` | Common Crawl always; Bing if `backlinks_auth.py --check` | domain-level link profile |
| `seo-local` | local business (storefront, service area, hybrid) | GBP, NAP, reviews, local schema |
| `seo-maps` | local business **and** DataForSEO data passed in the prompt | geo-grid; otherwise free tier, declared |
| `seo-google` | `google_auth.py --check` succeeds | CrUX, Search Console, GA4 — read-only |
| `seo-posthog` | PostHog MCP tool available | organic traffic, landing pages |
| `seo-drift` | a baseline exists (`drift_history.py <url>`) | changes since the baseline |
| `seo-ecommerce` | e-commerce detected | product schema, merchant signals |
| `seo-dataforseo` | DataForSEO MCP available **and** budget accepted | SERP, volumes, measured links |
| `seo-flow` | requested | FLOW reading (Find → Leverage → Optimize → Win) |
| `seo-image-gen` | never in an audit; on request for OG images | image plan, no automatic generation |

## The 30 skills, by step

| Step | Skills | Role here |
|---|---|---|
| 3. Measure | `seo-audit` (Stage 0), `seo-drift` (baseline), `seo-google` | shared corpus, baseline, field data |
| 4. Diagnose | `seo-technical`, `seo-page`, `seo-content`, `seo-schema`, `seo-sitemap`, `seo-images`, `seo-hreflang`, `seo-geo`, `seo-agentic`, `seo-sxo`, `seo-cluster`, `seo-backlinks`, `seo-local`, `seo-maps`, `seo-ecommerce`, `seo-dataforseo`, `seo-bing`, `seo-posthog`, `seo-shopify` | one skill per agent, plus those without an agent (`seo-page`, `seo-images`, `seo-hreflang`, `seo-bing`, `seo-shopify`) loaded by the main thread when the signal exists |
| 5. Plan | `seo-plan`, `seo-flow`, `seo` (orchestrator, for the business type) | plan templates, work order |
| 6. Apply | `seo-schema` (generation), `seo-sitemap` (generation), `seo-hreflang` (generation), `seo-agentic` (`agentic_fix.py`), `seo-images`, `seo-content` (final writing pass) | produce the exact fix to put in the code |
| 6. Content (on request) | `seo-content-brief`, `seo-competitor-pages`, `seo-programmatic`, `seo-image-gen` | labeled drafts, never published without review |
| 8. Deliver | `seo-publish` (Markdown/MDX article to a branch), `seo-drift` (new baseline) | reviewed publication, re-check |

A skill is loaded with the Skill tool (`seo-schema`, …); its scripts are called
with `"$CLAUDE_PLUGIN_ROOT/scripts/claude-seo" run <script.py>`.
