# The method: what the skill does not negotiate

These rules come from the Better Claude SEO engine (each one checked by a test
suite there) and converge with claude-seo's "Honesty Gate". They apply to
everything the skill writes: plan, code, report.

## 1. Every recommendation is falsifiable

Each finding carries what would prove it wrong (`verify_check`) and a leading
indicator that will show whether the fix works. A finding without one is not
applied: `merge_findings.py` marks it `needs_verify_check`.

## 2. What is not measured is declared

Search volumes, difficulty, competitor positions, full link profile, field data
without CrUX, rendering without Chromium: declared in a "Not measured" section
of the report, never estimated or scored by guesswork. An unknown field is
`null`, not a plausible number.

## 3. The plan is a graph

A symptom attaches to its cause: a site in `noindex` has nothing to gain from a
better meta description; client-side rendering explains half the content
findings. The order follows what unblocks, before severity.

## 4. The plan fits the real capacity

Ask before planning: hours per week, team size, available development
resource. A 40-hour plan for someone who has 3 is not ambitious, it is useless.
What does not fit goes to "Later", dated.

## 5. Read-only outside the repository

The skill modifies **the local repository**, on a branch, after approval. It
touches neither Search Console, nor Analytics, nor a production CMS, nor any
third-party account. Google scopes stay read-only. No push, no PR, no
deployment without explicit consent in the conversation.

## 6. Nothing invented in a deliverable

Prices, ratings, review counts, dates, certifications, statistics, quotes:
provided by the owner or measured, otherwise `TO CONFIRM`. An SEO deliverable
built on invented facts is fiction presented as a strategy.

## 7. AI crawlers: one capability at a time

Never conclude from one crawler about another capability. Blocking `GPTBot`
removes the site from no ChatGPT answer; `OAI-SearchBot` decides citation.
Google's AI answers come from the `Googlebot` index, not from
`Google-Extended`. `Perplexity-User`, `Google-Agent` and `ChatGPT-User` ignore
or may ignore robots.txt: never report blocking them as effective. Dated table:
`skills/seo-agentic/references/vendor-matrix.md` in claude-seo.

## 8. Before / after

Two findings are matched by their key, never by their title. Only the
appearance or worsening of a blocking finding (critical, high) is a
regression; a score that moves on its own is not — it also moves when one more
page is measured. `compare_runs.py` applies this rule.

## 9. The crawl stays polite

Honor robots.txt, one request at a time as soon as a firewall answers 403 or
429 after some 200s, never a workaround (user agent, proxy, cookie replay).
`keyword_discover.py --autocomplete` sends keywords to third parties: only with
the user's consent in the conversation.

## 10. A content deliverable has a shape

When the skill writes (drafts): title/meta block, one H1, a quotable 40-60
word answer at the top, H2 sections, tables and lists where the information
fits them, internal links with their anchor text, FAQ **without** `FAQPage`
markup.
