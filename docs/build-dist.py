#!/usr/bin/env python3
"""Build the public Cloudflare Pages output directory (`dist/`).

Copies only the files that should be publicly served. Source photographs,
docs, screenshots, README, and preview-only header examples stay in the
repository and are not copied into `dist/`.
"""
from __future__ import annotations

import html
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"

PUBLIC_FILES = (
    "index.html",
    "404.html",
    "privacy.html",
    "terms.html",
    "favicon.ico",
    "favicon.svg",
    "apple-touch-icon.png",
    "robots.txt",
    "sitemap.xml",
)
PUBLIC_DIRS = ("css", "js", "fonts", "assets", "data")
PUBLIC_PAGE_DIRS = (
    "wheel",
    "mammals",
    "birds",
    "ocean",
    "reptiles",
    "extinct",
    "animals",
)
PAGE_TITLES = {
    "wheel": "Animal Wheel — Random Animal Wheel",
    "mammals": "Random Mammal Generator — Mammals with a Licensed Photo & One Fact",
    "birds": "Random Bird Generator — Birds with a Licensed Photo & One Fact",
    "ocean": "Random Ocean Animals — Ocean Animals with Licensed Photos",
    "reptiles": "Random Reptile Generator — Reptiles with a Licensed Photo & One Fact",
    "extinct": "Extinct Animals — Licensed Pictures and One Fact Each",
    "animals": "Random Animal List — Animals with Pictures",
}
PAGE_H1 = {
    "wheel": "Animal Wheel",
    "mammals": "Random Mammal Generator",
    "birds": "Random Bird Generator",
    "ocean": "Random Ocean Animals",
    "reptiles": "Random Reptile Generator",
    "extinct": "Extinct Animals",
    "animals": "Random Animal List",
}
HOME_TITLE = "Random Animal Generator — Random Animal with a Licensed Photo & One Fact"
FORBIDDEN_NAMES = {
    "docs",
    "screenshots",
    "README.md",
    "_headers.preview-example",
    "_source-images",
    ".github",
    ".gitignore",
}


def clear_dist() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)


def copy_tree(src: Path, dest: Path) -> None:
    shutil.copytree(
        src,
        dest,
        ignore=shutil.ignore_patterns(".DS_Store", "__pycache__", "*.pyc"),
    )


def _tag_text(document: str, pattern: str) -> str:
    match = re.search(pattern, document, re.S)
    if not match:
        return ""
    return html.unescape(re.sub(r"<[^>]+>", "", match.group(1))).strip()


def _word_count(fragment: str) -> int:
    text = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    return len(text.split())


def verify() -> list[str]:
    errors: list[str] = []
    for name in PUBLIC_FILES:
        if not (DIST / name).is_file():
            errors.append(f"missing {name}")
    for name in PUBLIC_DIRS:
        if not (DIST / name).is_dir():
            errors.append(f"missing directory {name}")
    for name in FORBIDDEN_NAMES:
        if (DIST / name).exists():
            errors.append(f"forbidden path copied into dist/: {name}")
    # No original photographs in the public bundle
    source_like = list((DIST / "assets").rglob("*")) if (DIST / "assets").exists() else []
    for path in source_like:
        rel = path.relative_to(DIST).as_posix()
        if path.is_dir():
            continue
        if rel.startswith("assets/animals/") and path.suffix.lower() not in {".webp"}:
            errors.append(f"non-WebP animal image in dist/: {rel}")
        if rel.startswith("_source-images/"):
            errors.append(f"source photograph leaked into dist/: {rel}")
    og_dir = DIST / "assets" / "og"
    og = og_dir / "red-fox-alaska-smith.jpg"
    if not og.is_file():
        errors.append("missing dist/assets/og/red-fox-alaska-smith.jpg for og:image")
    if og_dir.is_dir():
        for image in sorted(og_dir.glob("*.jpg")):
            if image.stat().st_size > 150_000:
                errors.append(f"og:image JPEG over 150KB: {image.name} {image.stat().st_size} bytes")
    webps = list((DIST / "assets" / "animals").glob("*.webp")) if (DIST / "assets" / "animals").exists() else []
    if len(webps) != 102:
        errors.append(f"expected 102 WebP files in dist/assets/animals, found {len(webps)}")
    overs = [p for p in webps if p.stat().st_size > 150_000]
    if overs:
        errors.append("WebP over 150KB: " + ", ".join(p.name for p in overs))
    home = (DIST / "index.html").read_text(encoding="utf-8") if (DIST / "index.html").is_file() else ""
    if home:
        if _tag_text(home, r"<title>(.*?)</title>") != HOME_TITLE:
            errors.append("homepage title is not the licensed-photo title")
        if _tag_text(home, r'<meta property="og:title" content="(.*?)">') != HOME_TITLE:
            errors.append("homepage og:title is not the licensed-photo title")
        if 'href="/favicon.svg"' not in home:
            errors.append("homepage favicon link missing")
        if "/?filter=" in home or "/?view=wheel" in home:
            errors.append("homepage still links to a filter or wheel query URL")
    sitemap = (DIST / "sitemap.xml").read_text(encoding="utf-8") if (DIST / "sitemap.xml").is_file() else ""
    for name in PUBLIC_PAGE_DIRS:
        page = DIST / name / "index.html"
        if not page.is_file():
            errors.append(f"missing {name}/index.html")
            continue
        document = page.read_text(encoding="utf-8")
        canonical = f"https://randomanimalgenerator.one/{name}/"
        if f'<link rel="canonical" href="{canonical}">' not in document:
            errors.append(f"{name}: canonical is not {canonical}")
        og_match = re.search(
            r'<meta property="og:image" content="https://randomanimalgenerator.one/(assets/og/[^"]+\.jpg)">',
            document,
        )
        if not og_match:
            errors.append(f"{name}: og:image is not an absolute assets/og JPEG")
        elif not (DIST / og_match.group(1)).is_file():
            errors.append(f"{name}: og:image file missing: {og_match.group(1)}")
        if canonical not in sitemap:
            errors.append(f"sitemap missing {canonical}")
        if re.search(r"noindex", document, re.I):
            errors.append(f"{name}: noindex on a production page")
        if 'href="/favicon.svg"' not in document:
            errors.append(f"{name}: favicon link missing")
        if _tag_text(document, r"<title>(.*?)</title>") != PAGE_TITLES[name]:
            errors.append(f"{name}: unexpected title")
        if _tag_text(document, r"<h1\b[^>]*>(.*?)</h1>") != PAGE_H1[name]:
            errors.append(f"{name}: unexpected h1")
        if name in {"birds", "mammals", "reptiles", "extinct", "ocean"}:
            if "?filter=" in document or "?view=" in document:
                errors.append(f"{name}: query filter or view URL in the page")
            if 'data-lock-path="true"' not in document:
                errors.append(f"{name}: missing data-lock-path")
            if f'data-default-filter="{name}"' not in document:
                errors.append(f"{name}: missing locked category")
            if "view-switch" in document or 'class="chip' in document:
                errors.append(f"{name}: wheel switch or filter chips are present")
            if 'id="btn-generate"' not in document:
                errors.append(f"{name}: missing generate button")
        copy = re.search(r'<div class="category-copy">(.*?)</div>', document, re.S)
        if not copy:
            errors.append(f"{name}: missing category description")
        else:
            words = _word_count(copy.group(1))
            if not 200 <= words <= 300:
                errors.append(f"{name}: category description is {words} words; need 200–300")
    return errors


def main() -> int:
    for name in PUBLIC_FILES:
        if not (ROOT / name).is_file():
            print(f"Source file missing: {name}", file=sys.stderr)
            return 1
    for name in PUBLIC_DIRS:
        if not (ROOT / name).is_dir():
            print(f"Source directory missing: {name}", file=sys.stderr)
            return 1
    for name in PUBLIC_PAGE_DIRS:
        if not (ROOT / name / "index.html").is_file():
            print(f"Source page missing: {name}/index.html", file=sys.stderr)
            return 1
    clear_dist()
    for name in PUBLIC_FILES:
        shutil.copy2(ROOT / name, DIST / name)
    for name in PUBLIC_DIRS:
        copy_tree(ROOT / name, DIST / name)
    for name in PUBLIC_PAGE_DIRS:
        copy_tree(ROOT / name, DIST / name)
    errors = verify()
    if errors:
        print("dist/ build failed:")
        for line in errors:
            print("  " + line)
        return 1
    print("Built dist/ with public site files only (no docs, screenshots, README, preview headers, or source photographs).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
