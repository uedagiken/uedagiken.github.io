#!/usr/bin/env python3
"""Build a clean GitHub Pages artifact and preserve the site's legacy URL paths."""
from pathlib import Path
from urllib.parse import urlsplit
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
SLUG_PATTERN = "|".join(PAGES.values())


def rewrite_subpage_paths(html: str) -> str:
    """Rewrite root-relative links and assets (including #fragment links) for /<slug>/index.html."""
    html = re.sub(r'href="index\.html((?:#[^"]*)?)"', r'href="../\1"', html)
    html = re.sub(r'(href|src)="assets/([^"]*)"', r'\1="../assets/\2"', html)
    html = re.sub(
        rf'href="((?:{SLUG_PATTERN})/(?:[^"]*))"',
        r'href="../\1"',
        html,
    )
    return html


def rewrite_root_paths(html: str) -> str:
    """Normalize index.html links on the root page to ./ for canonical consistency."""
    html = re.sub(r'href="index\.html((?:#[^"]*)?)"', r'href="./\1"', html)
    return html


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

        if filename == "index.html":
            og_image = f'<meta property="og:image" content="{base_url}/assets/images/ogp-home.png">'
            if re.search(r'<meta\s+property="og:image"[^>]*>', html, re.I):
                html = re.sub(r'<meta\s+property="og:image"[^>]*>', og_image, html, count=1, flags=re.I)
            else:
                html = html.replace("</head>", og_image + "</head>")

            # Keep Organization JSON-LD url synchronized with SITE_BASE_URL
            html = re.sub(
                r'("url"\s*:\s*")https://uedagiken\.github\.io/(")',
                rf'\g<1>{base_url}/\g<2>',
                html,
            )
    return html


def build_404(base_prefix: str) -> str:
    return f'''<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="robots" content="noindex,nofollow">
  <title>ページが見つかりません｜有限会社ウエダ技建</title>
  <link rel="icon" href="{base_prefix}assets/images/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="{base_prefix}assets/css/style.css">
</head>
<body>
  <main class="section">
    <div class="container">
      <p class="eyebrow">404 / PAGE NOT FOUND</p>
      <h1 class="jp" style="margin:14px 0 12px">ページが見つかりません</h1>
      <p class="jp muted" style="margin:0 0 28px">お探しのページは移動または削除された可能性があります。以下の主要ページからご覧ください。</p>
      <div class="hero-actions">
        <a class="btn" href="{base_prefix}">トップページへ戻る <span class="arrow" aria-hidden="true">↗</span></a>
        <a class="btn btn--ghost" href="{base_prefix}business/">事業内容</a>
        <a class="btn btn--ghost" href="{base_prefix}contact/">お問い合わせ</a>
      </div>
    </div>
  </main>
</body>
</html>
'''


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

    base_path = urlsplit(base_url).path.rstrip("/") if base_url else ""
    base_prefix = f"{base_path}/" if base_path else "/"

    output = Path(args.output)
    if not output.is_absolute():
        output = ROOT / output
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)

    shutil.copytree(ROOT / "assets", output / "assets")
    (output / ".nojekyll").write_text("", encoding="utf-8")

    root_html = rewrite_root_paths((ROOT / "index.html").read_text(encoding="utf-8"))
    (output / "index.html").write_text(
        finalize(root_html, "index.html", base_url, allow_indexing), encoding="utf-8"
    )

    for source_name, slug in PAGES.items():
        html = rewrite_subpage_paths((ROOT / source_name).read_text(encoding="utf-8"))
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
    (output / "404.html").write_text(build_404(base_prefix), encoding="utf-8")

    print(f"Built {output} — 7 public routes; search indexing {'enabled' if allow_indexing else 'disabled'}.")


if __name__ == "__main__":
    main()
