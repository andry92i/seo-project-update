#!/usr/bin/env python3
"""Lire un dépôt pour savoir où vit son SEO, avant de le modifier.

Sortie JSON sur stdout :
  framework   — la pile reconnue (next-app, next-pages, nuxt, astro, …, static)
  commands    — build / dev / start déclarés
  site_url    — l'URL publique trouvée dans la configuration, si elle y est
  surfaces    — pour chaque surface SEO, les fichiers qui la portent
  git         — branche courante et état de l'arbre
  notes       — ce que la détection n'a pas pu trancher

Aucune écriture, aucun réseau. Usage : detect_stack.py [racine] [--max-files N]
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {
    "node_modules", ".git", ".next", ".nuxt", ".output", ".svelte-kit", ".astro",
    "dist", "build", "out", "public/build", "vendor", ".vercel", ".turbo", "coverage",
    "__pycache__", ".venv", "venv", "generated", ".cache", "resources/_gen",
}
# Dossiers qui parlent de SEO sans en porter : documentation, tests, jeux d'essai.
# Les compter faisait désigner CLAUDE.md ou un analyseur comme « surface robots ».
NON_SURFACE_PARTS = {"docs", "doc", "test", "tests", "__tests__", "e2e", "fixtures", "__fixtures__",
                     "spec", "specs", "examples", "stories", "storybook", "research", "scripts"}
# Extensions de gabarit ou de code de rendu. Le Markdown n'en est pas : il porte
# du contenu (son front-matter est lu par la pile, pas écrit à la main en HTML).
TEMPLATE_EXT = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro",
                ".html", ".htm", ".njk", ".liquid", ".hbs", ".php", ".erb", ".py", ".rb"}
TEXT_EXT = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro",
    ".html", ".htm", ".md", ".mdx", ".njk", ".liquid", ".hbs", ".php", ".py",
    ".rb", ".erb", ".toml", ".yaml", ".yml", ".json", ".txt", ".xml",
}

# Chaque surface : motifs de contenu et motifs de nom de fichier.
SURFACES: dict[str, dict[str, list[str]]] = {
    "metadata": {
        "content": [r"generateMetadata\s*\(", r"export\s+const\s+metadata\b", r"<Head\b", r"useHead\s*\(",
                    r"useSeoMeta\s*\(", r"<title[\s>]", r"<meta\s+name=[\"']description", r"definePageMeta\s*\(",
                    r"wp_head\s*\(", r"\{\{\s*\.Title\s*\}\}", r"<svelte:head>"],
        "name": [],
    },
    "robots": {
        "content": [r"<meta\s+name=[\"']robots", r"X-Robots-Tag", r"robots:\s*\{"],
        "name": [r"(^|/)robots\.(txt|ts|js|mjs)$"],
    },
    "sitemap": {
        "content": [r"next-sitemap", r"@astrojs/sitemap", r"@nuxtjs/sitemap", r"MetadataRoute\.Sitemap"],
        "name": [r"(^|/)sitemap[^/]*\.(xml|ts|js|mjs)$"],
    },
    "canonical": {"content": [r"rel=[\"']canonical", r"alternates\s*:\s*\{[^}]*canonical", r"canonical\s*:"], "name": []},
    "structured_data": {"content": [r"application/ld\+json", r"[\"']@context[\"']\s*:\s*[\"']https?://schema\.org"], "name": []},
    "open_graph": {"content": [r"og:title", r"openGraph\s*:", r"twitter:card", r"opengraph-image"], "name": [r"opengraph-image\.(tsx|jsx|png|jpg)$"]},
    "images": {"content": [r"from\s+[\"']next/image[\"']", r"<img\b", r"<Image\b", r"<NuxtImg\b"], "name": []},
    "i18n_hreflang": {"content": [r"hreflang", r"next-intl", r"i18next", r"@nuxtjs/i18n", r"alternates\s*:\s*\{[^}]*languages"], "name": []},
    "llms_txt": {"content": [], "name": [r"(^|/)llms(-full)?\.txt$"]},
    "headers_redirects": {"content": [r"async\s+headers\s*\(", r"async\s+redirects\s*\(", r"\"redirects\"\s*:", r"\"headers\"\s*:"],
                          "name": [r"(^|/)_redirects$", r"(^|/)_headers$", r"(^|/)vercel\.json$", r"(^|/)netlify\.toml$", r"(^|/)\.htaccess$"]},
}


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def iter_files(root: Path, limit: int = 20000):
    count = 0
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            entries = sorted(current.iterdir())
        except OSError:
            continue
        for entry in entries:
            rel = entry.relative_to(root).as_posix()
            if entry.is_dir():
                if entry.name in SKIP_DIRS or rel in SKIP_DIRS or entry.name.startswith("."):
                    continue
                stack.append(entry)
            elif entry.suffix.lower() in TEXT_EXT or entry.name in {"_redirects", "_headers", ".htaccess"}:
                count += 1
                if count > limit:
                    return
                yield entry, rel


def detect_framework(root: Path, pkg: dict) -> tuple[str, list[str]]:
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    notes: list[str] = []
    if "next" in deps:
        app_dir = any((root / d / "layout.tsx").exists() or (root / d / "layout.jsx").exists() or (root / d / "layout.js").exists()
                      for d in ("app", "src/app"))
        pages_dir = (root / "pages").is_dir() or (root / "src/pages").is_dir()
        if app_dir and pages_dir:
            notes.append("Next.js avec app/ et pages/ : les métadonnées vivent aux deux endroits.")
        return ("next-app" if app_dir else "next-pages"), notes
    for dep, name in (("nuxt", "nuxt"), ("astro", "astro"), ("gatsby", "gatsby"), ("@remix-run/react", "remix"),
                      ("@react-router/dev", "react-router"), ("@sveltejs/kit", "sveltekit"),
                      ("@docusaurus/core", "docusaurus"), ("@11ty/eleventy", "eleventy"), ("vitepress", "vitepress"),
                      ("@angular/core", "angular"), ("vue", "vue-spa"), ("react", "react-spa")):
        if dep in deps:
            if name.endswith("-spa"):
                notes.append("Application monopage : le HTML servi peut être vide sans rendu serveur — vérifier le rendu avant tout.")
            return name, notes
    if any((root / f).exists() for f in ("hugo.toml", "hugo.yaml", "config.toml")) and (root / "content").is_dir():
        return "hugo", notes
    if (root / "_config.yml").exists():
        return "jekyll", notes
    if (root / "wp-content").is_dir() or (root / "wp-config.php").exists():
        return "wordpress", notes
    if (root / "manage.py").exists():
        return "django", notes
    if (root / "Gemfile").exists() and (root / "config/routes.rb").exists():
        return "rails", notes
    if (root / "index.html").exists() or (root / "public/index.html").exists():
        return "static", notes
    notes.append("Aucune pile reconnue : demander où vivent les gabarits HTML.")
    return "unknown", notes


def find_site_url(root: Path, pkg: dict) -> tuple[str | None, str | None]:
    """L'URL publique déclarée quelque part dans la configuration."""
    if isinstance(pkg.get("homepage"), str) and pkg["homepage"].startswith("http"):
        return pkg["homepage"], "package.json homepage"
    probes = [
        (".env.example", r"^(?:NEXT_PUBLIC_(?:SITE|APP)_URL|SITE_URL|PUBLIC_SITE_URL|NUXT_PUBLIC_SITE_URL|BASE_URL)\s*=\s*[\"']?(https?://[^\s\"']+)"),
        (".env", r"^(?:NEXT_PUBLIC_(?:SITE|APP)_URL|SITE_URL|PUBLIC_SITE_URL|NUXT_PUBLIC_SITE_URL|BASE_URL)\s*=\s*[\"']?(https?://[^\s\"']+)"),
        ("astro.config.mjs", r"site\s*:\s*[\"'](https?://[^\"']+)"),
        ("astro.config.ts", r"site\s*:\s*[\"'](https?://[^\"']+)"),
        ("hugo.toml", r"^baseURL\s*=\s*[\"'](https?://[^\"']+)"),
        ("config.toml", r"^baseURL\s*=\s*[\"'](https?://[^\"']+)"),
        ("_config.yml", r"^url\s*:\s*[\"']?(https?://[^\s\"']+)"),
        ("docusaurus.config.js", r"url\s*:\s*[\"'](https?://[^\"']+)"),
    ]
    for name, pattern in probes:
        path = root / name
        if path.is_file():
            match = re.search(pattern, path.read_text(encoding="utf-8", errors="ignore"), re.M)
            if match and "localhost" not in match.group(1) and "example" not in match.group(1):
                return match.group(1).rstrip("/"), name
    return None, None


def git_state(root: Path) -> dict:
    def run(*args: str) -> str:
        try:
            return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception:
            return ""
    branch = run("rev-parse", "--abbrev-ref", "HEAD")
    if not branch:
        return {"repo": False}
    dirty = run("status", "--porcelain")
    return {"repo": True, "branch": branch, "dirty_files": len(dirty.splitlines()) if dirty else 0,
            "default_branch": (run("symbolic-ref", "--short", "refs/remotes/origin/HEAD") or "").replace("origin/", "") or None}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    max_files = 15
    for a in sys.argv[1:]:
        if a.startswith("--max-files="):
            max_files = int(a.split("=", 1)[1])
    root = Path(args[0] if args else ".").resolve()
    pkg = read_json(root / "package.json")
    framework, notes = detect_framework(root, pkg)

    compiled = {s: ([re.compile(p, re.I) for p in spec["content"]], [re.compile(p, re.I) for p in spec["name"]])
                for s, spec in SURFACES.items()}
    surfaces: dict[str, list[str]] = {s: [] for s in SURFACES}
    for path, rel in iter_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore") if path.stat().st_size < 400_000 else ""
        except OSError:
            continue
        parts = set(rel.lower().split("/")[:-1])
        if parts & NON_SURFACE_PARTS:
            continue
        is_template = path.suffix.lower() in TEMPLATE_EXT
        for surface, (content_res, name_res) in compiled.items():
            if len(surfaces[surface]) >= max_files:
                continue
            by_name = any(r.search(rel) for r in name_res)
            by_content = is_template and text and any(r.search(text) for r in content_res)
            if by_name or by_content:
                surfaces[surface].append(rel)

    # Les gabarits et les routes d'abord : c'est là qu'une surface SEO se pose.
    # Le reste (bibliothèques, utilitaires) peut ne faire qu'en parler.
    render_hint = re.compile(r"(^|/)(app|pages|routes|layouts?|components|templates|views|themes|_includes|_layouts|partials)(/|$)|(layout|page|head|seo|meta)[^/]*\.\w+$", re.I)
    for surface in surfaces:
        surfaces[surface].sort(key=lambda rel: (0 if render_hint.search(rel) else 1, rel.count("/"), rel))

    scripts = pkg.get("scripts", {}) if isinstance(pkg.get("scripts"), dict) else {}
    pm = "pnpm" if (root / "pnpm-lock.yaml").exists() else "yarn" if (root / "yarn.lock").exists() else "bun" if (root / "bun.lockb").exists() else "npm"
    commands = {k: f"{pm} run {k}" for k in ("build", "dev", "start", "preview", "lint", "test", "typecheck") if k in scripts}
    if framework == "hugo":
        commands = {"build": "hugo", "dev": "hugo server"}
    elif framework == "jekyll":
        commands = {"build": "bundle exec jekyll build", "dev": "bundle exec jekyll serve"}

    site_url, site_url_source = find_site_url(root, pkg)
    if not site_url:
        notes.append("Aucune URL publique trouvée : la demander, ou n'auditer que le rendu local.")
    for surface in ("robots", "sitemap", "structured_data", "canonical"):
        if not surfaces[surface]:
            notes.append(f"Aucun fichier ne porte « {surface} » : surface absente ou générée ailleurs (CMS, CDN).")

    print(json.dumps({
        "root": str(root),
        "framework": framework,
        "package_manager": pm if pkg else None,
        "commands": commands,
        "site_url": site_url,
        "site_url_source": site_url_source,
        "surfaces": surfaces,
        "git": git_state(root),
        "notes": notes,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
