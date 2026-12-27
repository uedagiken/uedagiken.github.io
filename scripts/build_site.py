#!/usr/bin/env python3
"""Build a clean GitHub Pages artifact and preserve the site's legacy URL paths."""
from pathlib import Path
import argparse
import os
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "business.html": "business",
    "strength.html": "strong",
    "works.html": "result",
    "company.html": "company",
    "contact.html": "contact",
    "recruit.html": "recruit",
}
ROUTES = {
    "index.html": "/",
    "business.html": "/business/",
    "strength.html": "/strong/",
    "works.html": "/result/",
    "company.html": "/company/",
    "contact.html": "/contact/",
    "recruit.html": "/recruit/",
}


def finalize(html: str, filename: str, base_url: str, allow_indexing: bool) -> str:
    route = ROUTES[filename]
    robots = "index,follow" if allow_indexing else "noindex,nofollow"
    html, count = re.subn(
        r'<meta\s+name="robots"\s+content="[^"]*"\s*/?>',
        f'<meta name="robots" content="{robots}">',
        html,
        count=1,
        flags=re.I,
    )
    if count == 0:
        html = html.replace("</head>", f'<meta name="robots" content="{robots}"></head>')

    if base_url:
        canonical = f'<link rel="canonical" href="{base_url}{route}">'
        if re.search(r'<link\s+rel="canonical"[^>]*>', html, re.I):
            html = re.sub(r'<link\s+rel="canonical"[^>]*>', canonical, html, count=1, flags=re.I)
        else:
            html = html.replace("</head>", canonical + "</head>")
        og_url = f'<meta property="og:url" content="{base_url}{route}">'
        if re.search(r'<meta\s+property="og:url"[^>]*>', html, re.I):
            html = re.sub(r'<meta\s+property="og:url"[^>]*>', og_url, html, count=1, flags=re.I)
        else:
            html = html.replace("</head>", og_url + "</head>")
    return html


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="_site", help="Output directory (default: _site)")
    args = parser.parse_args()

    base_url = os.getenv("SITE_BASE_URL", "").strip().rstrip("/")
    allow_indexing = os.getenv("ALLOW_INDEXING", "").strip().lower() == "true"
    if allow_indexing and not base_url:
        raise SystemExit("ERROR: ALLOW_INDEXING=true requires SITE_BASE_URL.")
    if base_url and not re.match(r"^https://[^/]+(?:/[^\s]*)?$", base_url):
        raise SystemExit("ERROR: SITE_BASE_URL must be an https:// URL without a trailing slash.")

    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)

    shutil.copy2(ROOT / "index.html", output / "index.html")
    shutil.copytree(ROOT / "assets", output / "assets")
    (output / ".nojekyll").write_text("", encoding="utf-8")

    root_html = (output / "index.html").read_text(encoding="utf-8")
    (output / "index.html").write_text(
        finalize(root_html, "index.html", base_url, allow_indexing), encoding="utf-8"
    )

    for source_name, slug in PAGES.items():
        html = (ROOT / source_name).read_text(encoding="utf-8")
        # The legacy pages were served from directories; from those routes all common assets and
        # the homepage are one directory above. Internal routes are kept relative for project sites.
        html = html.replace('href="index.html"', 'href="../index.html"')
        html = re.sub(r'(href|src)="assets/', r'\1="../assets/', html)
        for route_slug in ("business", "strong", "result", "company", "contact", "recruit"):
            html = html.replace(f'href="{route_slug}/"', f'href="../{route_slug}/"')
        html = finalize(html, source_name, base_url, allow_indexing)
        route_dir = output / slug
        route_dir.mkdir(parents=True, exist_ok=True)
        (route_dir / "index.html").write_text(html, encoding="utf-8")

    robots = "User-agent: *\nAllow: /\n"
    if allow_indexing:
        robots += f"Sitemap: {base_url}/sitemap.xml\n"
        url_items = "\n".join(
            f"  <url><loc>{base_url}{path}</loc></url>" for path in ROUTES.values()
        )
        sitemap = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{url_items}\n</urlset>\n"
        )
        (output / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (output / "robots.txt").write_text(robots, encoding="utf-8")

    not_found = '''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>ページが見つかりません｜有限会社ウエダ技建</title>
<link rel="stylesheet" href="assets/css/style.css"></head>
<body><main class="section"><div class="container"><p class="eyebrow">404 / PAGE NOT FOUND</p>
<h1>ページが見つかりません</h1><p>ページが移動または削除された可能性があります。</p>
<a class="btn" href="index.html">トップページへ戻る</a></div></main></body></html>'''
    (output / "404.html").write_text(not_found, encoding="utf-8")
    print(f"Built {output} — 7 public routes; search indexing {'enabled' if allow_indexing else 'disabled'}.")


if __name__ == "__main__":
    main()
