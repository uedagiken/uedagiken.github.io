#!/usr/bin/env python3
"""Check HTML essentials, internal routes, and local assets using only Python stdlib."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import argparse
import re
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
        self.assets = []
        self.ids = set()
        self.fragments = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1_count += 1
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "meta":
            if attrs.get("name", "").lower() == "description":
                self.description = bool(attrs.get("content", "").strip())
            if attrs.get("name", "").lower() == "robots":
                self.robots = attrs.get("content", "")
        if tag == "img":
            self.images.append(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag in ("link", "script"):
            url = attrs.get("href") if tag == "link" else attrs.get("src")
            if url:
                self.assets.append(url)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_text += data


def check_page(path: Path, relative_path: str, built: bool, errors: list[str]) -> None:
    try:
        source = path.read_text(encoding="utf-8")
    except OSError:
        errors.append(f"missing HTML page: {relative_path}")
        return
    page = PageParser()
    page.feed(source)
    if not page.title_text.strip():
        errors.append(f"{relative_path}: missing title")
    if page.h1_count != 1:
        errors.append(f"{relative_path}: expected 1 h1, found {page.h1_count}")
    if page.lang != "ja":
        errors.append(f"{relative_path}: html lang must be ja")
    if not page.description:
        errors.append(f"{relative_path}: missing meta description")
    if not page.robots:
        errors.append(f"{relative_path}: missing robots meta")
    if not built and "noindex" not in page.robots:
        errors.append(f"{relative_path}: source files should default to noindex")

    base = path.parent
    for img in page.images:
        src = img.get("src", "")
        if not img.get("alt", "").strip():
            errors.append(f"{relative_path}: image missing alt ({src})")
        if src.startswith(("http://", "https://")):
            remote = urlsplit(src)
            allowed_original_photo = (
                remote.scheme == "https"
                and remote.netloc.lower() == "ueda-giken.co.jp"
                and remote.path.startswith("/business/images/")
            )
            if not allowed_original_photo:
                errors.append(f"{relative_path}: unapproved remote image dependency ({src})")
        elif src and not (base / src).resolve().is_file():
            errors.append(f"{relative_path}: missing local image ({src})")
    for asset in page.assets:
        if asset.startswith(("http://", "https://", "data:")):
            continue
        if asset.startswith("#") or not asset:
            continue
        if not (base / asset).resolve().is_file():
            errors.append(f"{relative_path}: missing local CSS/JS asset ({asset})")
    for href in page.links:
        if not href or href.startswith(("http://", "https://", "tel:", "mailto:", "javascript:")):
            continue
        parsed = urlsplit(href)
        if parsed.path == "" and parsed.fragment:
            if parsed.fragment not in page.ids:
                errors.append(f"{relative_path}: broken fragment #{parsed.fragment}")
            continue
        if built:
            target = (base / parsed.path).resolve()
            if parsed.path.endswith("/"):
                target = target / "index.html"
            elif target.is_dir():
                target = target / "index.html"
            if parsed.path and not target.is_file():
                errors.append(f"{relative_path}: broken local link ({href})")
        else:
            p = parsed.path
            if p in SOURCE_PAGES.values() and p:
                target = ROOT / next(k for k, v in SOURCE_PAGES.items() if v == p)
            elif p:
                target = ROOT / p
            else:
                target = None
            if target is not None and not target.is_file() and not target.is_dir():
                errors.append(f"{relative_path}: broken local link ({href})")



def route_key(url_path: str) -> str:
    path = url_path or "/"
    if not path.startswith("/"):
        path = "/" + path
    if path.endswith("/index.html"):
        path = path[:-10]
    if not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
        path += "/"
    return path


def check_route_graph(site: Path, errors: list[str]) -> None:
    """Ensure every route is reachable from every other route via visible local links."""
    routes = {
        "/": site / "index.html",
        "/business/": site / "business/index.html",
        "/strong/": site / "strong/index.html",
        "/result/": site / "result/index.html",
        "/company/": site / "company/index.html",
        "/contact/": site / "contact/index.html",
        "/recruit/": site / "recruit/index.html",
    }
    graph = {route: set() for route in routes}
    for route, file_path in routes.items():
        try:
            source = file_path.read_text(encoding="utf-8")
        except OSError:
            continue
        parser = PageParser()
        parser.feed(source)
        for href in parser.links:
            parsed = urlsplit(href)
            if parsed.scheme or parsed.netloc or parsed.path.startswith(("mailto:", "tel:")):
                continue
            destination = urljoin("https://internal.example" + route, href)
            target_route = route_key(urlsplit(destination).path)
            if target_route in routes and target_route != route:
                graph[route].add(target_route)

    # Every page must link directly to each other top-level route (global nav + footer).
    for route, targets in graph.items():
        missing = sorted(set(routes) - {route} - targets)
        if missing:
            errors.append(f"{route}: missing cross-links to {', '.join(missing)}")

    # Verify the whole route graph is strongly connected.
    for start in routes:
        visited = set()
        stack = [start]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            stack.extend(graph.get(current, set()) - visited)
        if visited != set(routes):
            errors.append(f"{start}: route graph is not fully connected")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--built", action="store_true", help="Check generated _site output")
    args = parser.parse_args()
    errors: list[str] = []
    if args.built:
        site = ROOT / "_site"
        pages = BUILT_PAGES
        for rel in pages:
            check_page(site / rel, f"_site/{rel}", True, errors)
        for required in ("assets/css/style.css", "assets/js/main.js", "robots.txt", "404.html"):
            if not (site / required).is_file():
                errors.append(f"_site missing required file: {required}")
        check_route_graph(site, errors)
    else:
        for filename in SOURCE_PAGES:
            check_page(ROOT / filename, filename, False, errors)
        for required in ("assets/css/style.css", "assets/js/main.js", "scripts/build_site.py"):
            if not (ROOT / required).is_file():
                errors.append(f"missing required file: {required}")

    if errors:
        print("SITE VALIDATION FAILED")
        for error in errors:
            print(f"- {error}")
        sys.exit(1)
    label = "generated site" if args.built else "source site"
    print(f"SITE VALIDATION PASSED: {label}; 7 pages, navigation, images, CSS/JS references checked.")


if __name__ == "__main__":
    main()
