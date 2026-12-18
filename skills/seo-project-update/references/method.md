# La méthode : ce que le skill ne négocie pas

Ces règles viennent du moteur de Better Claude SEO (`src/lib/seo-engine/`,
chacune vérifiée par une suite de tests) et convergent avec la « Honesty Gate »
de claude-seo. Elles valent pour tout ce que le skill écrit : plan, code,
rapport.

## 1. Toute recommandation est réfutable

Chaque constat porte ce qui prouverait qu'il est faux (`verify_check`) et un
indicateur avancé qui dira si le correctif agit. Un constat qui n'en a pas
n'est pas appliqué : `merge_findings.py` le marque `needs_verify_check`.

## 2. Ce qui n'est pas mesuré est déclaré

Volumes de recherche, difficulté, positions concurrentes, profil de liens
complet, données de terrain sans CrUX, rendu sans Chromium : déclarés dans
une section « Non mesuré » du rapport, jamais estimés ni notés au jugé. Un
champ inconnu vaut `null`, pas un chiffre plausible.

## 3. Le plan est un graphe

Un symptôme se rattache à sa cause : un site en `noindex` n'a rien à gagner
d'une meilleure méta description ; un rendu côté client explique la moitié des
constats de contenu. L'ordre suit ce qui débloque, avant la gravité.

## 4. Le plan tient dans la capacité réelle

Demander, avant de planifier : heures par semaine, taille de l'équipe,
ressource de développement disponible. Un plan de 40 h pour quelqu'un qui en
a 3 n'est pas ambitieux, il est inutile. Ce qui ne tient pas part dans
« Ensuite », daté.

## 5. Lecture seule hors du dépôt

Le skill modifie **le dépôt local**, sur une branche, après accord. Il ne
touche ni la Search Console, ni Analytics, ni un CMS en production, ni un
compte tiers. Les portées Google restent en lecture seule. Aucune poussée,
aucune PR, aucun déploiement sans accord explicite dans la conversation.

## 6. Rien d'inventé dans un livrable

Prix, notes, nombre d'avis, dates, certifications, statistiques, citations :
fournis par le propriétaire ou mesurés, sinon `TO CONFIRM`. Un livrable SEO
produit sur des faits inventés est une invention présentée comme une
stratégie.

## 7. Robots d'IA : une capacité à la fois

On ne conclut jamais d'un robot sur une autre capacité. Bloquer `GPTBot` ne
retire le site d'aucune réponse de ChatGPT ; c'est `OAI-SearchBot` qui décide
de la citation. Les réponses d'IA de Google sortent de l'index de `Googlebot`,
pas de `Google-Extended`. `Perplexity-User`, `Google-Agent` et `ChatGPT-User`
ignorent ou peuvent ignorer robots.txt : ne jamais rapporter leur blocage
comme effectif. Table datée : `skills/seo-agentic/references/vendor-matrix.md`.

## 8. Avant / après

Deux constats se reconnaissent à leur clé, jamais à leur titre. Seule
l'apparition ou l'aggravation d'un constat bloquant (critical, high) est une
régression ; un score qui bouge seul n'en est pas une — il bouge aussi quand
une page de plus est mesurée. `compare_runs.py` applique cette règle.

## 9. Le crawl reste poli

Respect de robots.txt, une requête à la fois dès qu'un pare-feu répond 403 ou
429 après des 200, jamais de contournement (agent utilisateur, proxy, rejeu de
cookie). `keyword_discover.py --autocomplete` envoie des mots-clés à des tiers :
seulement avec l'accord de l'utilisateur dans la conversation.

## 10. Le livrable de contenu a une forme

Quand le skill rédige (brouillons) : bloc title/meta, un H1, une réponse
citable de 40 à 60 mots en tête, sections en H2, tableaux et listes quand
l'information s'y prête, liens internes avec leur ancre, FAQ **sans**
balisage `FAQPage`.
