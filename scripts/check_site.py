#!/usr/bin/env python3
"""Check the static site: required files, internal links, and a few content guards."""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML_SUFFIXES = {".html"}
REQUIRED = [
    "index.html",
    "404.html",
    "CNAME",
    "robots.txt",
    "sitemap.xml",
    "favicon.svg",
    ".nojekyll",
    "css/styles.css",
    "js/theme.js",
    "img/idanlevy.jpg",
    "fonts/newsreader-roman.woff2",
    "fonts/newsreader-italic.woff2",
    "fonts/OFL.txt",
    "projects/ecg-classification/index.html",
    "projects/atrial-fibrillation/index.html",
]
STALE = (
    "al-folio",
    "MSc. student",
    "lorem ipsum",
    "{{ site.",
    "atrial fibrillation",
    "line-of-sight",
    "machine unlearning",
    "explain themselves",
)


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.refs: list[tuple[str, str]] = []
        self.alts: list[tuple[str | None, bool]] = []
        self.has_main = False
        self.h1 = 0
        self.lang = False
        self.charset = False
        self.theme_toggle = False
        self.redirect = False
        self.css = False
        self.title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key: value for key, value in attrs}
        if tag == "html" and attr.get("lang"):
            self.lang = True
        if tag == "meta":
            if (attr.get("charset") or "").lower() == "utf-8":
                self.charset = True
            if (attr.get("http-equiv") or "").lower() == "refresh":
                self.redirect = True
        if tag == "title":
            self.title = True
        if tag == "link" and (attr.get("rel") or "").lower() == "stylesheet":
            self.css = True
        if attr.get("id"):
            self.ids.add(attr["id"])
        if tag == "main":
            self.has_main = True
        if tag == "h1":
            self.h1 += 1
        if tag == "img":
            self.alts.append((attr.get("src"), "alt" in attr and bool(attr.get("alt"))))
        if "data-theme-toggle" in attr:
            self.theme_toggle = True
        for key in ("href", "src"):
            if attr.get(key):
                self.refs.append((key, attr[key] or ""))


def site_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT).as_posix()
        if relative.startswith((".git/", "scripts/")) or relative.startswith("assets/"):
            continue
        files.append(path)
    return files


def resolve(url: str, page: Path) -> tuple[Path | None, str | None]:
    cleaned = url.split("#", 1)[0].split("?", 1)[0]
    anchor = url.split("#", 1)[1] if "#" in url else None
    if cleaned.startswith(("http://", "https://", "mailto:", "data:")):
        return None, None
    if cleaned.startswith("/"):
        target = ROOT / cleaned.lstrip("/")
    elif cleaned == "":
        target = page
    else:
        target = (page.parent / cleaned).resolve()
    if target.is_dir():
        target = target / "index.html"
    return target, anchor


def main() -> int:
    errors: list[str] = []
    for relative in REQUIRED:
        if not (ROOT / relative).is_file():
            errors.append(f"missing {relative}")

    cname = (ROOT / "CNAME").read_text(encoding="utf-8")
    if cname.strip() != "idanlevy.com" or not cname.endswith("\n"):
        errors.append("CNAME must be exactly idanlevy.com")

    for font in ("fonts/newsreader-roman.woff2", "fonts/newsreader-italic.woff2"):
        magic = (ROOT / font).read_bytes()[:4]
        if magic != b"wOF2":
            errors.append(f"{font} is not a woff2 file")

    pages = [path for path in site_files() if path.suffix in HTML_SUFFIXES]
    parsed: dict[Path, Page] = {}
    for page in pages:
        text = page.read_text(encoding="utf-8")
        parser = Page()
        parser.feed(text)
        parsed[page] = parser
        relative = page.relative_to(ROOT).as_posix()
        lowered = text.lower()
        for phrase in STALE:
            if phrase.lower() in lowered:
                errors.append(f"{relative} still contains {phrase!r}")
        if not parser.lang:
            errors.append(f"{relative} is missing a lang attribute")
        if not parser.charset:
            errors.append(f"{relative} is missing charset utf-8")
        if not parser.title:
            errors.append(f"{relative} is missing a title")
        if parser.redirect:
            continue
        if not parser.has_main:
            errors.append(f"{relative} is missing <main>")
        if parser.h1 != 1:
            errors.append(f"{relative} has {parser.h1} h1 elements")
        if not parser.theme_toggle:
            errors.append(f"{relative} is missing the theme toggle")
        if not parser.css:
            errors.append(f"{relative} is missing the stylesheet")
        for src, has_alt in parser.alts:
            if not has_alt:
                errors.append(f"{relative} image {src} needs alt text")

    for page, parser in parsed.items():
        relative = page.relative_to(ROOT).as_posix()
        for _kind, url in parser.refs:
            if url.startswith(("http://", "https://", "mailto:", "data:")):
                continue
            target, anchor = resolve(url, page)
            if target is None:
                continue
            try:
                target.relative_to(ROOT)
            except ValueError:
                errors.append(f"{relative} links outside the site: {url}")
                continue
            if not target.is_file():
                errors.append(f"{relative} broken link {url} -> {target.relative_to(ROOT)}")
                continue
            if anchor:
                destination = parsed.get(target)
                if destination is None:
                    errors.append(f"{relative} anchor {url} does not point at HTML")
                elif anchor not in destination.ids:
                    errors.append(f"{relative} missing anchor #{anchor} on {target.relative_to(ROOT)}")

    css = (ROOT / "css/styles.css").read_text(encoding="utf-8")
    for match in re.findall(r"url\(([^)]+)\)", css):
        url = match.strip("\"' ")
        if url.startswith(("data:", "http://", "https://")):
            continue
        target, _anchor = resolve(url, ROOT / "css/styles.css")
        if target is None or not target.is_file():
            errors.append(f"css missing asset {url}")

    home = (ROOT / "index.html").read_text(encoding="utf-8")
    for needle in ("Snap Inc.", "ActionAI", "Rafael", "Technion", "npj Digital Medicine", "2406.19997", "10.1038/s41746-025-01467-8", "easylens.snapchat.com/web-lenses"):
        if needle not in home:
            errors.append(f"homepage is missing {needle}")

    root_absolute = re.compile(
        r"""(?:href|src)=["']/(?!/)"""
        r"""|url\(\s*["']/(?!/)"""
        r"""|location\.replace\(\s*["']/(?!/)"""
        r"""|url=/(?!/)"""
    )
    for page in pages:
        relative = page.relative_to(ROOT).as_posix()
        for match in root_absolute.finditer(page.read_text(encoding="utf-8")):
            errors.append(f"{relative} still has a root-absolute path: {match.group(0)}")
    for match in root_absolute.finditer(css):
        errors.append(f"css/styles.css still has a root-absolute path: {match.group(0)}")

    if errors:
        print("\n".join(errors))
        return 1
    print(f"ok: {len(pages)} html files, internal links resolved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
