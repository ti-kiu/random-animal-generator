#!/usr/bin/env python3
"""Fail if the site package still contains the unverified-fact marker.

Scan every file under the site root except this script and README.md
(README documents the rule and may name the marker). A match in HTML
comments, JSON, CSS, JS, or any other tracked file fails the check.
Do not deploy when this script exits with a non-zero status.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEEDLE = "PLACE" + "HOLDER"
SKIP_NAMES = {Path(__file__).name, "README.md"}
SKIP_DIRS = {".git", "__pycache__", "screenshots", "node_modules"}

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
    print("Deploy check failed: unverified-fact marker still present.")
    print(f"Found {len(hits)} line(s):")
    for h in hits:
        print("  " + h)
    print("Do not deploy until every match is removed.")
    sys.exit(1)

print("Deploy check passed: no unverified-fact marker in the site package.")
sys.exit(0)
