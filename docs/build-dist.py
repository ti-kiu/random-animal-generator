#!/usr/bin/env python3
"""Build the public Cloudflare Pages output directory (`dist/`).

Copies only the files that should be publicly served. Source photographs,
docs, screenshots, README, and preview-only header examples stay in the
repository and are not copied into `dist/`.
"""
from __future__ import annotations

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
    og = DIST / "assets" / "og" / "red-fox-alaska-smith.jpg"
    if not og.is_file():
        errors.append("missing dist/assets/og/red-fox-alaska-smith.jpg for og:image")
    webps = list((DIST / "assets" / "animals").glob("*.webp")) if (DIST / "assets" / "animals").exists() else []
    if len(webps) != 102:
        errors.append(f"expected 102 WebP files in dist/assets/animals, found {len(webps)}")
    overs = [p for p in webps if p.stat().st_size > 150_000]
    if overs:
        errors.append("WebP over 150KB: " + ", ".join(p.name for p in overs))
    if og.is_file() and og.stat().st_size > 150_000:
        errors.append(f"og:image JPEG over 150KB: {og.stat().st_size} bytes")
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
    clear_dist()
    for name in PUBLIC_FILES:
        shutil.copy2(ROOT / name, DIST / name)
    for name in PUBLIC_DIRS:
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
