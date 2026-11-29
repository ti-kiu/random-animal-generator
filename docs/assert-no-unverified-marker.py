#!/usr/bin/env python3
"""Fail if the site package is not ready to deploy.

This script is a build-time gate. Do not deploy when it exits with a
non-zero status. It checks:

1. The unverified-fact marker is absent from the site package
   (including HTML comments and JSON). README.md and this script are
   skipped because they document the rule and may name the marker.
2. Every library entry has a fact source URL, an image author, and a
   licence. Missing fields fail the build; they must not be left to a
   silent on-page fallback.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEEDLE = "PLACE" + "HOLDER"
SKIP_NAMES = {Path(__file__).name, "README.md"}
SKIP_DIRS = {".git", "__pycache__", "screenshots", "node_modules"}
MISSING_AUTHOR = "Unknown author"
MISSING_LICENSE = "licence not recorded"

errors: list[str] = []


def check_marker() -> None:
    hits: list[str] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.name in SKIP_NAMES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if NEEDLE in text:
            rel = path.relative_to(ROOT)
            for i, line in enumerate(text.splitlines(), 1):
                if NEEDLE in line:
                    hits.append(f"{rel}:{i}: {line.strip()[:200]}")
    if hits:
        errors.append("Unverified-fact marker still present:")
        errors.extend("  " + h for h in hits)


def _blank(value: object) -> bool:
    return value is None or not str(value).strip()


def check_library() -> None:
    library_path = ROOT / "data" / "animals.json"
    try:
        data = json.loads(library_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"Could not read data/animals.json: {exc}")
        return
    animals = data.get("animals")
    if not isinstance(animals, list) or not animals:
        errors.append("data/animals.json has no animals array.")
        return
    for index, animal in enumerate(animals):
        if not isinstance(animal, dict):
            errors.append(f"animals[{index}] is not an object.")
            continue
        slug = animal.get("slug") or f"index {index}"
        if _blank(animal.get("fact_text")):
            errors.append(f"{slug}: missing fact_text")
        if _blank(animal.get("fact_source_url")):
            errors.append(f"{slug}: missing fact_source_url")
        else:
            url = str(animal.get("fact_source_url")).strip()
            if not url.startswith("https://"):
                errors.append(f"{slug}: fact_source_url is not an https URL")
        credit = animal.get("credit") or {}
        if not isinstance(credit, dict):
            errors.append(f"{slug}: missing credit object")
            continue
        author = str(credit.get("author") or "").strip()
        license_name = str(credit.get("license") or "").strip()
        if not author or author == MISSING_AUTHOR:
            errors.append(f"{slug}: missing credit.author")
        if not license_name or license_name == MISSING_LICENSE:
            errors.append(f"{slug}: missing credit.license")
        if _blank(credit.get("filePage")):
            errors.append(f"{slug}: missing credit.filePage")


def main() -> int:
    check_marker()
    check_library()
    if errors:
        print("Deploy check failed.")
        for line in errors:
            print(line)
        print("Do not deploy until every error is fixed.")
        return 1
    print("Deploy check passed: no unverified-fact marker, and every library entry has a source, author, and licence.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
