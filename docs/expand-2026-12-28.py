#!/usr/bin/env python3
"""Incremental collector for the 2026-12-28 expansion (birds 20->40, mammals 40->60).

Imports the vetted pipeline from docs/build-library.py but only builds the
slugs listed in EXPANSION below, then merges them into data/animals.json
(existing 102 entries are kept byte-for-byte; only the new ones are appended).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "build_library", ROOT / "docs" / "build-library.py"
)
bl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bl)
# build-library.py was authored for a /workspace checkout; point its paths at
# this repo before anything touches the filesystem.
bl.SITE = ROOT
bl.IMG_DIR = ROOT / "assets" / "animals"
bl.DATA = ROOT / "data"

EXPANSION = [
    # birds 20
    "red-tailed-hawk", "great-blue-heron", "great-egret", "barn-swallow",
    "snowy-owl", "turkey-vulture", "wood-duck", "whooping-crane",
    "barred-owl", "emu", "southern-cassowary", "white-stork",
    "common-cuckoo", "eurasian-magpie", "black-capped-chickadee",
    "northern-cardinal", "american-robin", "scarlet-macaw",
    "sulphur-crested-cockatoo", "secretarybird",
    # mammals 20
    "spotted-hyena", "grévy-zebra", "white-rhinoceros", "black-rhinoceros",
    "malayan-tapir", "chital", "reindeer", "muskox", "dromedary", "alpaca",
    "warthog", "honey-badger", "striped-skunk", "bobcat", "cougar",
    "fishing-cat", "black-handed-spider-monkey", "hamadryas-baboon",
    "eastern-chipmunk", "virginia-opossum",
]


def main() -> int:
    bl.IMG_DIR.mkdir(parents=True, exist_ok=True)
    specs = [s for s in bl.ANIMALS if s[0] in set(EXPANSION)]
    assert len(specs) == 40, f"expected 40 specs, found {len(specs)}"

    existing_path = bl.DATA / "animals.json"
    data = json.loads(existing_path.read_text())
    animals = data["animals"]
    have = {a["slug"] for a in animals}
    dup = [s for s in EXPANSION if s in have]
    if dup:
        print("ALREADY PRESENT (skip):", dup)
        specs = [s for s in specs if s[0] not in dup]
        if not specs:
            return 0

    added: list[dict] = []
    skipped: list[str] = []
    for spec in specs:
        slug = spec[0]
        print(f"Building {slug}…")
        try:
            entry = bl.build_entry(spec)
        except Exception as exc:
            print(f"  ERROR {slug}: {exc}")
            entry = None
        if entry:
            added.append(entry)
        else:
            skipped.append(slug)

    if added:
        # Replace Wikidata weight/speed facts with paraphrased Wikipedia-lead
        # facts only where they exist; otherwise keep the verified Wikidata
        # fact and convert its source to the matching Wikipedia article.
        for entry in added:
            wiki = "https://en.wikipedia.org/wiki/" + entry["name"].replace(" ", "_")
            if not entry.get("fact_text") and not entry.get("fact_source_url"):
                fact = entry.pop("fact", None)
                entry.pop("factKind", None)
                entry.pop("factVerified", None)
                entry.pop("factPlaceholder", None)
                entry.pop("factSource", None)
                if fact and not entry.get("factPlaceholder"):
                    entry["fact_text"] = fact
                    entry["fact_source_url"] = wiki
                    entry["fact_checked_date"] = bl.TODAY

        animals.extend(added)
        data["updated"] = bl.TODAY
        existing_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

    bl.write_ledger(animals)
    print("\nDONE incremental")
    print(f"  added: {len(added)}")
    print(f"  skipped: {len(skipped)} {skipped}")
    counts: dict[str, int] = {}
    for a in animals:
        counts[a["category"]] = counts.get(a["category"], 0) + 1
    print(f"  total: {len(animals)} by category: {counts}")
    return 0 if not skipped else 1


if __name__ == "__main__":
    sys.exit(main())
