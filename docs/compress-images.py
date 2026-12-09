#!/usr/bin/env python3
"""Resize and convert library photographs for the public site.

Source photographs live in `_source-images/animals/` and stay out of `dist/`.
This script writes:

- `assets/animals/<stem>.webp` — width at most 1200px, target size ≤ 150KB
- `assets/og/red-fox-alaska-smith.jpg` — compressed JPEG for `og:image`

It also updates `data/animals.json`, the attribution ledger, and the default
Red fox paths in `index.html` and `js/app.js`.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "_source-images" / "animals"
WEBP_DIR = ROOT / "assets" / "animals"
OG_DIR = ROOT / "assets" / "og"
OG_NAME = "red-fox-alaska-smith.jpg"
FOX_STEM = "red-fox-alaska-smith"
CWEBP = Path("/tmp/libwebp/bin/cwebp")
if not CWEBP.exists():
    found = shutil.which("cwebp")
    CWEBP = Path(found) if found else CWEBP

MAX_WIDTH = 1200
MAX_BYTES = 150_000  # 150 KB
TARGET_NOTE = (
    "The published file is a WebP derivative, scaled to at most 1200px wide."
)


def move_originals() -> None:
    SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    if not WEBP_DIR.exists():
        return
    for src in sorted(WEBP_DIR.iterdir()):
        if src.suffix.lower() in {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"} and src.is_file():
            # Already-compressed webp stays; move only legacy originals.
            if src.suffix.lower() == ".webp":
                continue
            dest = SOURCE_DIR / src.name
            if dest.exists() and dest.stat().st_size != src.stat().st_size:
                raise SystemExit(f"Refusing to overwrite different original: {dest}")
            if not dest.exists():
                shutil.move(str(src), str(dest))
            else:
                src.unlink()


def source_for(image_path: str) -> Path:
    name = Path(image_path).name
    stem = Path(image_path).stem
    for candidate in (
        SOURCE_DIR / name,
        SOURCE_DIR / f"{stem}.jpg",
        SOURCE_DIR / f"{stem}.jpeg",
        SOURCE_DIR / f"{stem}.png",
    ):
        if candidate.exists():
            return candidate
    matches = list(SOURCE_DIR.glob(stem + ".*"))
    if len(matches) == 1:
        return matches[0]
    raise FileNotFoundError(f"No source image for {image_path}")


def image_size(path: Path) -> tuple[int, int]:
    with Image.open(path) as im:
        return im.size


def encode_webp(src: Path, dest: Path) -> tuple[int, int, int, int]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    width, height = image_size(src)
    target_w = min(width, MAX_WIDTH)
    q = 82
    last = None
    while q >= 20:
        cmd = [str(CWEBP), "-quiet", "-m", "6", "-q", str(q), "-metadata", "none"]
        if target_w < width:
            cmd.extend(["-resize", str(target_w), "0"])
        cmd.extend([str(src), "-o", str(dest)])
        subprocess.run(cmd, check=True)
        size = dest.stat().st_size
        last = (q, size)
        if size <= MAX_BYTES:
            out_w, out_h = image_size(dest)
            return out_w, out_h, size, q
        q -= 4
    # Last-resort size target
    cmd = [str(CWEBP), "-quiet", "-m", "6", "-pass", "10", "-size", str(MAX_BYTES), "-metadata", "none"]
    if target_w < width:
        cmd.extend(["-resize", str(target_w), "0"])
    cmd.extend([str(src), "-o", str(dest)])
    subprocess.run(cmd, check=True)
    size = dest.stat().st_size
    out_w, out_h = image_size(dest)
    if size > MAX_BYTES:
        raise SystemExit(f"{src.name} compressed to {size} bytes, over {MAX_BYTES} (last q={last})")
    return out_w, out_h, size, 0


def encode_og_jpeg(src: Path, dest: Path) -> tuple[int, int, int, int]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = im.convert("RGB")
        if im.width > MAX_WIDTH:
            height = round(im.height * MAX_WIDTH / im.width)
            im = im.resize((MAX_WIDTH, height), Image.Resampling.LANCZOS)
        for q in range(85, 19, -3):
            im.save(dest, format="JPEG", quality=q, optimize=True, progressive=True, subsampling=2)
            size = dest.stat().st_size
            if size <= MAX_BYTES:
                return im.width, im.height, size, q
    raise SystemExit(f"og:image JPEG still over {MAX_BYTES} bytes")


def merge_adaptation(existing: str | None) -> str:
    text = (existing or "").strip()
    if TARGET_NOTE in text:
        return text
    if not text or text == "None recorded":
        return TARGET_NOTE
    if text.endswith("."):
        return text + " " + TARGET_NOTE
    return text + ". " + TARGET_NOTE


def update_ledger(animals: list[dict]) -> None:
    path = ROOT / "data" / "image-attribution.md"
    text = path.read_text(encoding="utf-8")
    for animal in animals:
        slug = animal["slug"]
        name = animal["name"]
        credit = animal["credit"]
        published = Path(animal["image"]).name
        source = source_for(published).name
        adaptation = credit.get("adaptation") or TARGET_NOTE
        pat = rf"(### {re.escape(name)} \(`{re.escape(slug)}`\)\n\n\| Field \| Value \|\n\|---\|---\|\n)(.*?)(\n### |\Z)"
        match = re.search(pat, text, flags=re.S)
        if not match:
            raise SystemExit(f"Ledger heading not found for {slug}")
        rows = match.group(2)

        def set_row(block: str, field: str, value: str) -> str:
            row = rf"\| {re.escape(field)} \| .*? \|"
            repl = f"| {field} | {value} |"
            new_block, n = re.subn(row, repl, block, count=1)
            if n == 1:
                return new_block
            # insert after Local filename
            return re.sub(
                r"(\| Local filename \| .*? \|\n)",
                r"\1" + repl + "\n",
                block,
                count=1,
            )

        rows = set_row(rows, "Local filename", f"`{published}`")
        rows = set_row(rows, "Source photograph", f"`_source-images/animals/{source}`")
        rows = set_row(rows, "Adaptation", adaptation)
        text = text[: match.start(2)] + rows + text[match.end(2) :]
    path.write_text(text, encoding="utf-8")


def patch_text_paths(fox: dict) -> None:
    webp = fox["image"]
    w, h = fox["imageWidth"], fox["imageHeight"]
    og = f"assets/og/{OG_NAME}"
    index = ROOT / "index.html"
    html = index.read_text(encoding="utf-8")
    html = html.replace(
        "https://randomanimalgenerator.one/assets/animals/red-fox-alaska-smith.jpg",
        f"https://randomanimalgenerator.one/{og}",
    )
    html = re.sub(
        r'(id="result-art" src=")assets/animals/red-fox-alaska-smith\.[a-z]+(" width=")\d+(" height=")\d+"',
        lambda m: m.group(1) + webp + m.group(2) + str(w) + m.group(3) + str(h) + '"',
        html,
        count=1,
    )
    index.write_text(html, encoding="utf-8")

    app = ROOT / "js" / "app.js"
    js = app.read_text(encoding="utf-8")
    js = js.replace("assets/animals/red-fox-alaska-smith.jpg", webp)
    js = re.sub(r'(imageWidth:\s*)\d+', rf"\g<1>{w}", js, count=1)
    js = re.sub(r'(imageHeight:\s*)\d+', rf"\g<1>{h}", js, count=1)
    app.write_text(js, encoding="utf-8")


def main() -> int:
    if not CWEBP.exists():
        print("cwebp not found. Place a binary at /tmp/libwebp/bin/cwebp or on PATH.", file=sys.stderr)
        return 1
    move_originals()
    library_path = ROOT / "data" / "animals.json"
    data = json.loads(library_path.read_text(encoding="utf-8"))
    animals = data["animals"]
    # Red fox first, then the rest, stable order otherwise.
    ordered = sorted(animals, key=lambda a: (0 if a["slug"] == "red-fox" else 1, a["slug"]))
    report = []
    by_slug = {a["slug"]: a for a in animals}
    for animal in ordered:
        src = source_for(animal["image"])
        dest = WEBP_DIR / (src.stem + ".webp")
        w, h, size, q = encode_webp(src, dest)
        animal["image"] = f"assets/animals/{dest.name}"
        animal["imageWidth"] = w
        animal["imageHeight"] = h
        animal["credit"]["adaptation"] = merge_adaptation(animal["credit"].get("adaptation"))
        # sha256 remains the hash of the source photograph already stored
        report.append((animal["slug"], dest.name, w, h, size, q))
        print(f"  {animal['slug']}: {dest.name} {w}x{h} {size}B q={q}")
        by_slug[animal["slug"]].update(animal)

    fox_src = source_for(f"{FOX_STEM}.jpg")
    og_path = OG_DIR / OG_NAME
    og_w, og_h, og_size, og_q = encode_og_jpeg(fox_src, og_path)
    print(f"  og:image: assets/og/{OG_NAME} {og_w}x{og_h} {og_size}B q={og_q}")

    library_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    update_ledger(data["animals"])
    patch_text_paths(by_slug["red-fox"])

    overs = [row for row in report if row[4] > MAX_BYTES]
    if overs or og_size > MAX_BYTES:
        print("SIZE FAILURES:", overs, "og", og_size)
        return 1
    print(f"Compressed {len(report)} WebP files; og:image JPEG {og_size} bytes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
