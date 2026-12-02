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
    "fonts/geist-sans.woff2",
    "fonts/OFL-Geist.txt",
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
        if attr.get("srcset"):
            for part in (attr.get("srcset") or "").split(","):
                url = part.strip().split(" ")[0]
                if url:
                    self.refs.append(("srcset", url))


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

    def png_size(path: Path) -> tuple[int, int]:
        data = path.read_bytes()
        if data[1:4] != b"PNG":
            raise ValueError(f"{path.name} is not a PNG")
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")

    def jpeg_size(path: Path) -> tuple[int, int]:
        data = path.read_bytes()
        if data[:2] != b"\xff\xd8":
            raise ValueError(f"{path.name} is not a JPEG")
        index = 2
        while index + 8 < len(data):
            if data[index] != 0xFF:
                break
            marker = data[index + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                height = int.from_bytes(data[index + 5:index + 7], "big")
                width = int.from_bytes(data[index + 7:index + 9], "big")
                return width, height
            if marker in (0xD8, 0xD9):
                index += 2
                continue
            length = int.from_bytes(data[index + 2:index + 4], "big")
            index += 2 + length
        raise ValueError(f"{path.name} has no JPEG size")

    expected = {
        "img/og.jpg": (1200, 630),
        "img/og@2x.jpg": (2400, 1260),
        "img/og-ecg.jpg": (1200, 630),
        "img/og-ecg@2x.jpg": (2400, 1260),
        "favicon-32x32.png": (32, 32),
        "favicon-16x16.png": (16, 16),
        "apple-touch-icon.png": (180, 180),
    }
    for relative, size in expected.items():
        path = ROOT / relative
        if not path.is_file():
            errors.append(f"missing {relative}")
            continue
        try:
            actual = jpeg_size(path) if path.suffix.lower() in {".jpg", ".jpeg"} else png_size(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if actual != size:
            errors.append(f"{relative} is {actual[0]}x{actual[1]}, expected {size[0]}x{size[1]}")

    svg = (ROOT / "favicon.svg").read_text(encoding="utf-8")
    if "<text" in svg.lower():
        errors.append("favicon.svg must draw the mark with paths, not text")
    if "prefers-color-scheme" not in svg:
        errors.append("favicon.svg should follow prefers-color-scheme")

    for relative in ("index.html", "404.html", "projects/ecg-classification/index.html"):
        text = (ROOT / relative).read_text(encoding="utf-8")
        for needle in ("favicon.svg", "favicon-32x32.png", "favicon-16x16.png", "apple-touch-icon.png"):
            if needle not in text:
                errors.append(f"{relative} is missing {needle}")
    home_text = (ROOT / "index.html").read_text(encoding="utf-8")
    for needle in ("og:image:alt", "og:site_name", "summary_large_image", "img/og.jpg"):
        if needle not in home_text:
            errors.append(f"homepage is missing {needle}")
    ecg_text = (ROOT / "projects/ecg-classification/index.html").read_text(encoding="utf-8")
    if "img/og-ecg.jpg" not in ecg_text:
        errors.append("ECG page is missing its Open Graph image")

    if errors:
        print("\n".join(errors))
        return 1
    print(f"ok: {len(pages)} html files, internal links resolved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
