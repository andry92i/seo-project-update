# Edit batches: what to change, where, and how to prove it

The batches follow the order of `merge_findings.py`: each unblocks the next.
Before each batch, re-read the files `detect_stack.py` pointed to — it is a
heuristic, not the truth.

## Rule for every batch

1. For each finding in the batch, write the check that would prove the fix
   failed (`verify_check`). No check, no fix.
2. Apply with `Edit`, in the main thread, following the project's conventions
   (existing components, i18n, typing).
3. Build and run the project's tests (`commands` from `detect_stack.py`). A
   failure stops the batch.
4. Serve the build locally and re-run the step 3 measurement on the touched
   URLs; `compare_runs.py` against the previous measurement. Exit code 1 =
   regression: revert or fix before going further.
5. Commit the batch on the working branch, with a message that says *why*.

## 1. Indexing — what prevents being found

| Finding | Fix | Never |
|---|---|---|
| `noindex` on a page that should rank | Remove the directive (tag, `X-Robots-Tag` header, `robots` in config) | Remove a `noindex` without asking: it may be intended (staging, private page) |
| robots.txt unreachable (5xx, 429, network) | On the hosting side: it is a `Hosting/DNS` surface | Confuse it with a missing robots.txt: RFC 9309 §2.3.1.4, the crawler assumes a full block |
| robots.txt blocking a search crawler | Fix the group concerned; a `User-agent` token is compared **whole** | Block or unblock **training** crawlers without asking: it is a licensing choice |
| Missing canonical, or pointing to another site | Absolute, self-referencing canonical, resolved against `<base href>` | Point to a variant that redirects |
| Missing or incomplete sitemap | Generate from the routes, real `lastmod` only | Invent `lastmod` values or list `noindex` URLs |

## 2. Rendering

A page whose content only exists after JavaScript is empty to AI crawlers.
Move to server-side or static rendering. Architecture fix: ask first, it is
rarely a small batch.

## 3. Metadata

Title (50-60 characters as a display guide, not a Google rule), meta
description, one H1, `lang`, `viewport`, `charset`, Open Graph. Write from the
page's actual content; **never** a number, price or promise the page does not
carry.

## 4. Structured data

Load `seo-schema`. Types follow what the page shows; **verified facts only** —
an unconfirmed price, rating, review count or address stays `TO CONFIRM` and
does not go to production. `FAQPage` and `HowTo` no longer yield rich results:
do not add them for that.

## 5. Images

Descriptive `alt` on **content** images; `alt=""` on decorative ones (that is
correct markup, not a gap); tracking pixels excluded. `width` and `height`,
`loading="lazy"` except on the main image, modern formats if the stack serves
them.

## 6. AI search

One finding per crawler capability, never a global verdict: citation
(`OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot`), training (`GPTBot`,
`ClaudeBot`, `CCBot`, `Google-Extended`, `Applebot-Extended`), on-demand
reading (`Claude-User`). `llms.txt` is information, not a citation lever: only
recommend it when asked.

## 7. Performance

Preloaded LCP image (`fetchpriority="high"`), fonts, render-blocking scripts,
`bfcache` (no `unload` handler). Measure before/after; without Chromium,
declare it not measured.

## 8. Content

The skill **does not publish** text on the owner's behalf. It produces labeled
drafts (`seo-content-brief`, `seo-content`) in `<run>/drafts/`, with the open
questions. Internal links: only between existing pages, descriptive anchor.

## Where the surfaces live, per stack

| Stack | Metadata | robots / sitemap | JSON-LD |
|---|---|---|---|
| Next.js (app/) | `export const metadata` / `generateMetadata` in `layout.tsx` and `page.tsx` | `app/robots.ts`, `app/sitemap.ts` | `<script type="application/ld+json">` in the page |
| Next.js (pages/) | `next/head` in `_app`, `_document` or the page | `public/robots.txt`, `next-sitemap` | same |
| Nuxt | `useSeoMeta`, `useHead`, `app.head` in `nuxt.config` | `@nuxtjs/robots`, `@nuxtjs/sitemap` | `useHead({ script: [...] })` |
| Astro | layout `<head>`, page props | `public/robots.txt`, `@astrojs/sitemap` | `<script type="application/ld+json" set:html=…>` |
| SvelteKit | `<svelte:head>` | `static/robots.txt`, `sitemap.xml/+server.ts` route | same, in `<svelte:head>` |
| Hugo | `layouts/partials/head.html`, front matter | `layouts/robots.txt` (`enableRobotsTXT`), built-in sitemap | dedicated partial |
| Jekyll | `_includes/head.html`, `jekyll-seo-tag` | `robots.txt`, `jekyll-sitemap` | `_includes` |
| WordPress | theme or SEO plugin | SEO plugin | plugin; **ask** before touching a production theme |
| Static | each `.html` | files at the root | in each page |
