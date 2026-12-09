---
name: seo-audit
description: Audit and guard technical SEO, sitemaps, 404 handling, structured data, and metadata budgets on compatifont.com (Cloudflare Pages static site). Use before shipping site changes or new font pages, and after deploys.
---

# Compatifont Technical SEO Audit

Run this checklist whenever changing `site/` templates, adding font families, or updating Cloudflare Pages configuration. All structural invariants are enforced in `site/scripts/seo.test.mjs` (`npm --prefix site run build && npm --prefix site test`).

## 1. Soft-404 Prevention & Crawl Files

- **Keep `site/404.html` built into `site/dist/404.html`** with `<meta name="robots" content="noindex" />` and no `<link rel="canonical">`. Cloudflare Pages automatically disables SPA fallback (which otherwise serves `index.html` with HTTP `200` on missing paths) only when a root `404.html` exists in `dist/`.
- **Serve real `robots.txt`, `sitemap.xml`, `llms.txt`, and `favicon.ico`:** generated into `site/public/` by `site/scripts/generate.mjs` (or checked in for static `robots.txt` / `favicon.ico`) and copied into `site/dist/`.
- **Every `<loc>` in `sitemap.xml`** must match the exact self-referencing canonical URL (`https://compatifont.com/` and `https://compatifont.com/fonts/<slug>`) and return HTTP `200` (no trailing slash on font pages).

## 2. Metadata & Structured Data Budgets

- **`<title>`:** keep at or under **65 characters** on `/` and every `/fonts/<slug>` page (no bloated symbol lists).
- **`<meta name="description">`:** keep between **50 and 155 characters** (hard test ceiling: **160 characters**) on `/` and every `/fonts/<slug>` page.
- **One `<h1>` per page** (font pages include the replaced font name in the `<h1>` text), visible `<nav aria-label="Breadcrumb">` on font pages, self-referencing `<link rel="canonical">`, `/favicon.ico` + `/favicon.svg` links, Open Graph (`og:site_name`, `og:type`, `og:title`, `og:description`, `og:url`, `og:image`, `og:image:alt`), and Twitter Card (`summary_large_image`) tags.
- **Font preloads:** preload only the single Regular WOFF2 UI face (`/fonts/ui/ArimoCF-Regular.woff2`); lazy-load specimen and comparison fonts on scroll or interaction.
- **Valid Schema.org JSON-LD (`application/ld+json`):**
  - `/`: `WebSite` + `ItemList` listing every published font family.
  - `/fonts/<slug>`: `BreadcrumbList` + `CreativeWork` (with `alternateName`, `license`, `version`, and `DataDownload` CDN URLs).

## 3. Post-Deploy Live Verification

Run after deploying `compatifont.com`:

```bash
for path in / /fonts/celeborn-cf /fonts/plumeria-cf /robots.txt /sitemap.xml /llms.txt /favicon.ico; do
  printf "%-22s " "$path"
  curl -sI "https://compatifont.com${path}" | awk 'tolower($1) ~ /^http|^content-type:/ {printf "%s ", $0} END {print ""}'
done
# Missing path must return HTTP 404 (not SPA-fallback 200)
curl -sI "https://compatifont.com/does-not-exist-seo-check" | head -n 3
# Trailing-slash font URL returns permanent redirect -> no-trailing-slash canonical
curl -sI "https://compatifont.com/fonts/celeborn-cf/" | awk 'tolower($1) ~ /^http|^location:/ {print}'
```
