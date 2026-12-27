#!/usr/bin/env python3
"""Check HTML essentials, header/footer mutual routes, cross-page anchors, 404, and assets."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import argparse
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PAGES = {
    "index.html": ".",
    "business.html": "business/",
    "strength.html": "strong/",
    "works.html": "result/",
    "company.html": "company/",
    "contact.html": "contact/",
    "recruit.html": "recruit/",
}
SOURCE_ROUTE_TO_FILE = {
    "index.html": "index.html",
    "": "index.html",
    "business/": "business.html",
    "strong/": "strength.html",
    "result/": "works.html",
    "company/": "company.html",
    "contact/": "contact.html",
    "recruit/": "recruit.html",
}
BUILT_PAGES = [
    "index.html", "business/index.html", "strong/index.html", "result/index.html",
    "company/index.html", "contact/index.html", "recruit/index.html",
]


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title_text = ""
        self.in_title = False
        self.lang = None
        self.h1_count = 0
        self.description = False
        self.robots = ""
        self.images = []
        self.links = []
        self.nav_links = []
        self.footer_links = []
        self.cta_links = []
        self.assets = []
        self.ids = set()
        self._in_nav = False
        self._footer_links_depth = 0
        self._cta_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set(attrs.get("class", "").split())
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1_count += 1
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "nav" and "nav" in classes:
            self._in_nav = True
        if tag == "div" and "footer-links" in classes:
            self._footer_links_depth = 1
        elif self._footer_links_depth > 0 and tag == "div":
            self._footer_links_depth += 1
        if tag == "section" and "cta-band" in classes:
            self._cta_depth = 1
        elif self._cta_depth > 0 and tag == "section":
            self._cta_depth += 1

        if tag == "meta":
            if attrs.get("name", "").lower() == "description":
                self.description = bool(attrs.get("content", "").strip())
            if attrs.get("name", "").lower() == "robots":
                self.robots = attrs.get("content", "")
        if tag == "img":
            self.images.append(attrs)
        if tag == "a" and attrs.get("href"):
            href = attrs["href"]
            self.links.append(href)
            if self._in_nav:
                self.nav_links.append(href)
            if self._footer_links_depth > 0:
                self.footer_links.append(href)
            if self._cta_depth > 0:
                self.cta_links.append(href)
        if tag in ("link", "script"):
            url = attrs.get("href") if tag == "link" else attrs.get("src")
            if url:
                self.assets.append(url)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "nav" and self._in_nav:
            self._in_nav = False
        if self._footer_links_depth > 0 and tag == "div":
            self._footer_links_depth -= 1
        if self._cta_depth > 0 and tag == "section":
            self._cta_depth -= 1

    def handle_data(self, data):
        if self.in_title:
            self.title_text += data


def route_key(url_path: str) -> str:
    path = url_path or "/"
    if not path.startswith("/"):
        path = "/" + path
    if path.endswith("/index.html"):
        path = path[:-10]
    if not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
        path += "/"
    return path


def check_page(path: Path, relative_path: str, built: bool, allow_indexing: bool, errors: list[str]):
    try:
        source = path.read_text(encoding="utf-8")
    except OSError:
        errors.append(f"missing HTML page: {relative_path}")
        return None
    page = PageParser()
    page.feed(source)
    if not page.title_text.strip():
        errors.append(f"{relative_path}: missing title")
    if page.h1_count != 1:
        errors.append(f"{relative_path}: expected 1 h1, found {page.h1_count}")
    if page.lang != "ja":
        errors.append(f"{relative_path}: html lang must be ja")
    if not page.description and not relative_path.endswith("404.html"):
        errors.append(f"{relative_path}: missing meta description")
    if not page.robots:
        errors.append(f"{relative_path}: missing robots meta")
    if not built and "noindex" not in page.robots:
        errors.append(f"{relative_path}: source files should default to noindex")

    if relative_path in ("index.html", "_site/index.html"):
        required_home_markers = (
            'id="about"', 'id="strengths"', 'id="methods"', 'id="projects"',
            'id="company"', 'id="access"', 'id="contact"', 'id="recruit"',
            'id="site-paths"', 'GTM-WD3FWGV', 'ogp-home.png',
            '完全自社設計・自社施工', '豊富な実績と技術', 'あらゆる「土質」を熟知',
            '043-297-3821', '未経験者も大歓迎です。様々な職種で仲間を募集しています。'
        )
        for marker in required_home_markers:
            if marker not in source:
                errors.append(f"{relative_path}: missing home content marker ({marker})")

    base = path.parent
    for img in page.images:
        src = img.get("src", "")
        if not img.get("alt", "").strip():
            errors.append(f"{relative_path}: image missing alt ({src})")
        if src.startswith(("http://", "https://")):
            remote = urlsplit(src)
            allowed_original_photo = (
                not allow_indexing
                and remote.scheme == "https"
                and remote.netloc.lower() == "ueda-giken.co.jp"
                and remote.path.startswith("/business/images/")
            )
            if not allowed_original_photo:
                errors.append(
                    f"{relative_path}: remote image dependency must be localized before indexing ({src})"
                )
        elif src and not (base / src).resolve().is_file():
            errors.append(f"{relative_path}: missing local image ({src})")

    for asset in page.assets:
        if asset.startswith(("http://", "https://", "data:", "#")) or not asset:
            continue
        asset_path = (ROOT / "_site" / asset.lstrip("/")) if (built and asset.startswith("/")) else (base / asset)
        if not asset_path.resolve().is_file():
            errors.append(f"{relative_path}: missing local CSS/JS asset ({asset})")
    return page


def check_source_links(pages: dict[str, PageParser], errors: list[str]) -> None:
    all_source_files = set(SOURCE_PAGES)
    for filename, page in pages.items():
        if page is None:
            continue
        for href in page.links:
            if not href or href.startswith(("http://", "https://", "tel:", "mailto:", "javascript:")):
                continue
            parsed = urlsplit(href)
            if parsed.path == "" and parsed.fragment:
                if parsed.fragment not in page.ids:
                    errors.append(f"{filename}: broken fragment #{parsed.fragment}")
                continue
            target_file = SOURCE_ROUTE_TO_FILE.get(parsed.path)
            if not target_file:
                target_path = ROOT / parsed.path
                if not target_path.is_file() and not target_path.is_dir():
                    errors.append(f"{filename}: broken local link ({href})")
                continue
            if parsed.fragment:
                target_page = pages.get(target_file)
                if target_page and parsed.fragment not in target_page.ids:
                    errors.append(f"{filename}: broken cross-page fragment #{parsed.fragment} in ({href})")

        for area_name, link_list in (("header nav", page.nav_links), ("footer links", page.footer_links)):
            found_files = {
                SOURCE_ROUTE_TO_FILE.get(urlsplit(h).path)
                for h in link_list
                if not h.startswith(("http://", "https://", "tel:", "mailto:"))
            }
            missing = sorted(all_source_files - found_files)
            if missing:
                errors.append(f"{filename}: {area_name} missing link(s) to {', '.join(missing)}")

        if filename == "contact.html":
            for h in page.cta_links:
                if SOURCE_ROUTE_TO_FILE.get(urlsplit(h).path) == "contact.html":
                    errors.append("contact.html: .cta-band must not link to contact/ itself")


def check_built_links_and_graph(site: Path, pages: dict[str, PageParser], errors: list[str]) -> None:
    route_to_file = {
        "/": "index.html",
        "/business/": "business/index.html",
        "/strong/": "strong/index.html",
        "/result/": "result/index.html",
        "/company/": "company/index.html",
        "/contact/": "contact/index.html",
        "/recruit/": "recruit/index.html",
    }
    file_to_route = {v: k for k, v in route_to_file.items()}
    all_routes = set(route_to_file)

    graph = {r: set() for r in all_routes}
    for rel, page in pages.items():
        if page is None:
            continue
        current_route = file_to_route.get(rel, "/")
        current_url = "https://internal.example" + current_route

        for href in page.links:
            if not href or href.startswith(("http://", "https://", "tel:", "mailto:", "javascript:")):
                continue
            resolved = urljoin(current_url, href)
            parsed = urlsplit(resolved)
            target_route = route_key(parsed.path)
            target_rel = route_to_file.get(target_route)
            if not target_rel:
                target_file = site / parsed.path.lstrip("/")
                if parsed.path.endswith("/"):
                    target_file = target_file / "index.html"
                if not target_file.is_file():
                    errors.append(f"_site/{rel}: broken local link ({href})")
                continue
            if parsed.fragment:
                target_page = pages.get(target_rel)
                if target_page and parsed.fragment not in target_page.ids:
                    errors.append(f"_site/{rel}: broken fragment #{parsed.fragment} in ({href})")
            if rel != "404.html" and target_route != current_route:
                graph[current_route].add(target_route)

        if rel == "404.html":
            continue

        for area_name, link_list in (("header nav", page.nav_links), ("footer links", page.footer_links)):
            found_routes = {
                route_key(urlsplit(urljoin(current_url, h)).path)
                for h in link_list
                if not h.startswith(("http://", "https://", "tel:", "mailto:"))
            }
            missing = sorted(all_routes - found_routes)
            if missing:
                errors.append(f"_site/{rel}: {area_name} missing route(s): {', '.join(missing)}")

        if current_route == "/contact/":
            for h in page.cta_links:
                if route_key(urlsplit(urljoin(current_url, h)).path) == "/contact/":
                    errors.append("_site/contact/index.html: .cta-band must not link to /contact/ itself")

    for route, targets in graph.items():
        missing = sorted(all_routes - {route} - targets)
        if missing:
            errors.append(f"{route}: missing cross-links to {', '.join(missing)}")

    for start in all_routes:
        visited = set()
        stack = [start]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            stack.extend(graph.get(current, set()) - visited)
        if visited != all_routes:
            errors.append(f"{start}: route graph is not fully connected")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--built", action="store_true", help="Check generated _site output")
    args = parser.parse_args()
    allow_indexing = os.getenv("ALLOW_INDEXING", "").strip().lower() == "true"
    errors: list[str] = []

    if args.built:
        site = ROOT / "_site"
        parsed_pages = {}
        for rel in BUILT_PAGES + ["404.html"]:
            parsed_pages[rel] = check_page(site / rel, f"_site/{rel}", True, allow_indexing, errors)
        for required in ("assets/css/style.css", "assets/js/main.js", "assets/images/ogp-home.png", "robots.txt", "404.html"):
            if not (site / required).is_file():
                errors.append(f"_site missing required file: {required}")
        if allow_indexing and not (site / "sitemap.xml").is_file():
            errors.append("_site missing sitemap.xml when ALLOW_INDEXING=true")
        check_built_links_and_graph(site, parsed_pages, errors)
    else:
        parsed_sources = {}
        for filename in SOURCE_PAGES:
            parsed_sources[filename] = check_page(ROOT / filename, filename, False, False, errors)
        for required in ("assets/css/style.css", "assets/js/main.js", "assets/images/ogp-home.png", "scripts/build_site.py"):
            if not (ROOT / required).is_file():
                errors.append(f"missing required file: {required}")
        check_source_links(parsed_sources, errors)

    if errors:
        print("SITE VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        sys.exit(1)
    label = "generated site" if args.built else "source site"
    print(f"SITE VALIDATION PASSED: {label}; header/footer 7-route nav, cross-page anchors, 404, images, CSS/JS checked.")


if __name__ == "__main__":
    main()
