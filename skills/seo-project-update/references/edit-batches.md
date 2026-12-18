# Lots d'application : quoi modifier, où, et comment le prouver

Les lots suivent l'ordre de `merge_findings.py` : chacun débloque les suivants.
Avant chaque lot, relire les fichiers que `detect_stack.py` a désignés —
c'est une heuristique, pas une vérité.

## Règle de chaque lot

1. Écrire, pour chaque constat du lot, la vérification qui prouverait que le
   correctif a échoué (`verify_check`). Pas de vérification, pas de correctif.
2. Appliquer avec `Edit`, dans le fil principal, en suivant les conventions du
   projet (composants existants, i18n, typage).
3. Construire et lancer les tests du projet (`commands` de `detect_stack.py`).
   Un échec arrête le lot.
4. Servir la construction en local et relancer la mesure de l'étape 3 sur les
   URL touchées ; `compare_runs.py` contre la mesure précédente. Code 1 =
   régression : annuler ou corriger avant d'aller plus loin.
5. Commiter le lot sur la branche de travail, message qui dit *pourquoi*.

## 1. Indexation — ce qui empêche d'être trouvé

| Constat | Correctif | Ne jamais |
|---|---|---|
| `noindex` sur une page qui doit ranker | Retirer la directive (balise, en-tête `X-Robots-Tag`, `robots` de la config) | Retirer un `noindex` sans demander : il peut être voulu (préproduction, page privée) |
| robots.txt injoignable (5xx, 429, réseau) | Côté hébergement : c'est une surface `Hosting/DNS` | Le confondre avec un robots.txt absent : RFC 9309 §2.3.1.4, le robot suppose un blocage complet |
| robots.txt qui bloque un robot de recherche | Corriger le groupe concerné ; un jeton `User-agent` se compare **entier** | Bloquer ou débloquer les robots d'**entraînement** sans demander : c'est un choix de licence |
| Canonique manquante ou vers un autre site | Canonique absolue, auto-référente, résolue contre `<base href>` | Pointer vers une variante qui redirige |
| Sitemap absent ou incomplet | Générer depuis les routes, `lastmod` réels seulement | Inventer des `lastmod` ou y mettre des URL en `noindex` |

## 2. Rendu

Une page dont le contenu n'existe qu'après JavaScript est vide pour les robots
d'IA. Passer en rendu serveur ou statique. Correctif d'architecture : demander
avant, c'est rarement un petit lot.

## 3. Métadonnées

Titre (50-60 caractères comme repère d'affichage, pas comme règle Google),
méta description, un H1, `lang`, `viewport`, `charset`, Open Graph. Écrire à
partir du contenu réel de la page ; **jamais** de chiffre, de prix ou de
promesse que la page ne porte pas.

## 4. Données structurées

Charger `seo-schema`. Types d'après ce que la page montre ; **faits vérifiés
seulement** — un prix, une note, un nombre d'avis ou une adresse non confirmés
restent `TO CONFIRM` et ne partent pas en production. `FAQPage` et `HowTo` ne
donnent plus de résultat enrichi : ne pas les ajouter pour cela.

## 5. Images

`alt` descriptif sur les images de **contenu** ; `alt=""` sur les décoratives
(c'est le balisage correct, pas un manque) ; pixels de suivi exclus. `width`
et `height`, `loading="lazy"` hors de l'image principale, formats modernes si
la pile les sert.

## 6. Recherche IA

Un constat par capacité de robot, jamais un verdict global : citation
(`OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot`), entraînement (`GPTBot`,
`ClaudeBot`, `CCBot`, `Google-Extended`, `Applebot-Extended`), lecture à la
demande (`Claude-User`). `llms.txt` est une information, pas un levier de
citation : ne le recommander que si on le demande.

## 7. Performance

Image LCP préchargée (`fetchpriority="high"`), polices, scripts bloquants,
`bfcache` (pas de gestionnaire `unload`). Mesurer avant/après ; sans Chromium,
déclarer non mesuré.

## 8. Contenu

Le skill **ne publie pas** de texte au nom du propriétaire. Il produit des
brouillons marqués (`seo-content-brief`, `seo-content`) dans `<run>/drafts/`,
avec les questions à trancher. Liens internes : seulement entre pages
existantes, ancre descriptive.

## Où vivent les surfaces, par pile

| Pile | Métadonnées | robots / sitemap | JSON-LD |
|---|---|---|---|
| Next.js (app/) | `export const metadata` / `generateMetadata` dans `layout.tsx` et `page.tsx` | `app/robots.ts`, `app/sitemap.ts` | `<script type="application/ld+json">` dans la page |
| Next.js (pages/) | `next/head` dans `_app`, `_document` ou la page | `public/robots.txt`, `next-sitemap` | idem |
| Nuxt | `useSeoMeta`, `useHead`, `app.head` dans `nuxt.config` | `@nuxtjs/robots`, `@nuxtjs/sitemap` | `useHead({ script: [...] })` |
| Astro | `<head>` du layout, props de page | `public/robots.txt`, `@astrojs/sitemap` | `<script type="application/ld+json" set:html=…>` |
| SvelteKit | `<svelte:head>` | `static/robots.txt`, route `sitemap.xml/+server.ts` | idem dans `<svelte:head>` |
| Hugo | `layouts/partials/head.html`, front-matter | `layouts/robots.txt` (`enableRobotsTXT`), sitemap intégré | partial dédié |
| Jekyll | `_includes/head.html`, `jekyll-seo-tag` | `robots.txt`, `jekyll-sitemap` | `_includes` |
| WordPress | thème ou extension SEO | extension SEO | extension ; **demander** avant de toucher un thème en production |
| Statique | chaque `.html` | fichiers à la racine | dans chaque page |
