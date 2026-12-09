#!/usr/bin/env python3
"""Write the seven directory pages from data/animals.json and the essays below.

    python3 docs/build-pages.py

docs/build-dist.py copies the resulting directories into dist/. It does not
regenerate them, so rerun this script after a library or essay change.

Essays state only claims that the linked source supports. Animal cards use
the library's English name, picture, fact, and Wikimedia Commons credit.
Scientific names are not added: animals.json has no such field.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY_PATH = ROOT / "data" / "animals.json"
ORIGIN = "https://randomanimalgenerator.one"

NAV = (
    ("/", "Home", "Random Animal Generator"),
    ("/wheel/", "Animal wheel", "Animal wheel"),
    ("/mammals/", "Mammals", "Random mammal generator"),
    ("/birds/", "Birds", "Random bird generator"),
    ("/ocean/", "Ocean", "Random ocean animals"),
    ("/reptiles/", "Reptiles", "Random reptile generator"),
    ("/extinct/", "Extinct", "Extinct animals"),
    ("/animals/", "All animals", "Random animal list"),
)

CATEGORY_LABEL = {
    "mammals": "Mammals",
    "birds": "Birds",
    "ocean": "Ocean",
    "reptiles": "Reptiles",
    "extinct": "Extinct",
}

CATEGORY_ORDER = ("mammals", "birds", "ocean", "reptiles", "extinct")
CATEGORY_BUTTON = {
    "birds": "Generate a bird",
    "mammals": "Generate a mammal",
    "reptiles": "Generate a reptile",
    "extinct": "Generate an extinct animal",
    "ocean": "Generate an ocean animal",
}

# JPEG social previews in assets/og/, same convention as the red fox file
# (max width 1200, at most 150KB). Library WebP files are not used here.
OG_IMAGE = {
    "mammals": "red-fox-alaska-smith.jpg",
    "birds": "wandering-albatross.jpg",
    "ocean": "humpback-whale.jpg",
    "reptiles": "nile-crocodile.jpg",
    "extinct": "woolly-mammoth.jpg",
    "wheel": "red-fox-alaska-smith.jpg",
    "animals": "red-fox-alaska-smith.jpg",
}

CATEGORY_DESCRIPTION = {
    "mammals": "Random mammal generator: pull one mammal from 40, with a licensed photo and one sourced fact.",
    "birds": "Random bird generator: pull one bird from 20, with a licensed photo and one sourced fact.",
    "ocean": "Random ocean animals: pull one ocean animal from 18, with a licensed photo and one sourced fact.",
    "reptiles": "Random reptile generator: pull one reptile from 12, with a licensed photo and one sourced fact.",
    "extinct": "Extinct animals: pull one extinct animal from 12, with a licensed photo and one sourced fact.",
}

ESSAY_DIR = Path(__file__).resolve().parent / "essays"
ESSAY_KEYS = ("mammals", "birds", "ocean", "reptiles", "extinct", "animals", "wheel")


def essay_html(key: str) -> str:
    return (ESSAY_DIR / f"{key}.html").read_text(encoding="utf-8").strip()


def word_count(fragment: str) -> int:
    text = re.sub(r"<[^>]+>", " ", fragment)
    text = html.unescape(text)
    return len(text.split())


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def asset_url(path: str) -> str:
    if path.startswith("/"):
        return path
    return "/" + path.lstrip("./")


def credit_html(animal: dict) -> str:
    credit = animal["credit"]
    author = esc(str(credit["author"]).strip())
    license_name = esc(str(credit["license"]).strip())
    file_page = esc(str(credit["filePage"]).strip())
    return (
        f'Photo: <a href="{file_page}">{author}</a> / '
        f'<a href="{file_page}">{license_name}</a> (Wikimedia Commons)'
    )


def fact_html(animal: dict) -> str:
    return (
        f'{esc(animal["fact_text"])} '
        f'<a class="fact-source" href="{esc(animal["fact_source_url"])}">Source</a>'
    )


def card_html(animal: dict, show_category: bool) -> str:
    name = esc(animal["name"])
    alt = esc(animal.get("alt") or animal["name"])
    src = esc(asset_url(animal["image"]))
    width = int(animal.get("imageWidth") or 1200)
    height = int(animal.get("imageHeight") or 900)
    category = animal["category"]
    category_html = ""
    if show_category:
        href = f"/{category}/"
        label = esc(CATEGORY_LABEL[category])
        category_html = f'\n      <p class="catalog-cat"><a href="{href}">{label}</a></p>'
    return f"""    <article class="catalog-card">
      <div class="catalog-frame">
        <img src="{src}" width="{width}" height="{height}" alt="{alt}" loading="lazy" decoding="async">
      </div>
      <h3 class="catalog-name">{name}</h3>{category_html}
      <p class="catalog-fact">{fact_html(animal)}</p>
      <p class="catalog-credit">{credit_html(animal)}</p>
    </article>"""


def explore_nav(current: str) -> str:
    links = []
    for href, short, _long in NAV:
        current_attr = ' aria-current="page"' if href == current else ""
        links.append(f'<a href="{href}"{current_attr}>{esc(short)}</a>')
    return "\n        ".join(links)


def more_links(current: str) -> str:
    items = []
    for href, _short, long in NAV:
        if href == current:
            continue
        items.append(f"              <li><a href=\"{href}\">{esc(long)}</a></li>")
    return "\n".join(items)


def head(title: str, description: str, path: str, og_image: str) -> str:
    canonical = ORIGIN + path
    ld = {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "url": canonical,
        "description": description,
        "isPartOf": {
            "@type": "WebSite",
            "name": "Random Animal Generator",
            "url": ORIGIN + "/",
        },
    }
    ld_json = json.dumps(ld, ensure_ascii=False, indent=2)
    return f"""  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:image" content="{ORIGIN}/assets/og/{esc(og_image)}">
  <meta property="og:url" content="{esc(canonical)}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="/favicon.ico" sizes="32x32">
  <link rel="apple-touch-icon" href="/apple-touch-icon.png">
  <link rel="stylesheet" href="/css/tokens.css">
  <link rel="stylesheet" href="/css/styles.css">
  <script type="application/ld+json">
{ld_json}
  </script>"""


def header(wheel_view: bool = False) -> str:
    toggle = ""
    if wheel_view:
        toggle = """
      <div class="view-toggle">
        <span class="view-label" id="view-label">View</span>
        <div class="view-switch" role="radiogroup" aria-labelledby="view-label" aria-label="Switch between card view and wheel view">
          <a class="view-opt" id="view-card" href="/" role="radio" aria-checked="false">Card</a>
          <a class="view-opt" id="view-wheel" href="/wheel/" role="radio" aria-checked="true" aria-current="true">Wheel</a>
        </div>
        <p class="view-hint">This page opens on the animal wheel. Card returns home.</p>
      </div>"""
    return f"""  <a class="skip" href="#content">Skip to content</a>
  <header class="site-header">
    <div class="wrap site-header-inner">
      <a class="brand" href="/" aria-label="Random Animal Generator home">
        <img class="brand-mark" src="/assets/mark.svg" width="28" height="16" alt="">
        <span class="brand-name">Random Animal Generator</span>
      </a>{toggle}
    </div>
  </header>"""


def explore(current: str) -> str:
    return f"""  <nav class="explore-nav" aria-label="Animal pages">
    <div class="wrap">
        {explore_nav(current)}
    </div>
  </nav>"""


def footer() -> str:
    return """  <footer class="site-footer">
    <div class="wrap footer-inner">
      <p class="footer-name">Random Animal Generator</p>
      <nav class="footer-nav" aria-label="Legal">
        <a href="/privacy">Privacy</a>
        <a href="/terms">Terms</a>
      </nav>
      <p class="footer-contact"><a href="mailto:support@randomanimalgenerator.one">support@randomanimalgenerator.one</a></p>
    </div>
  </footer>"""


def more_block(current: str) -> str:
    return f"""    <section class="below">
      <div class="wrap">
        <div class="block" id="more">
          <h2>More animal pages</h2>
          <ul class="internal-links">
{more_links(current)}
          </ul>
        </div>
      </div>
    </section>"""


def essay_block(key: str, intro_class: str) -> str:
    essay = essay_html(key).strip()
    return f"""    <section class="{intro_class}">
      <div class="wrap">
        <div class="category-copy">
          {essay}
        </div>
      </div>
    </section>"""


def grid_section(animals: list[dict], heading: str, heading_id: str, show_category: bool) -> str:
    cards = "\n".join(card_html(animal, show_category) for animal in animals)
    return f"""    <section class="catalog wrap" aria-labelledby="{heading_id}">
      <h2 id="{heading_id}">{esc(heading)}</h2>
      <div class="catalog-grid">
{cards}
      </div>
    </section>"""


def sibling_links(current: str) -> str:
    links = []
    for key in CATEGORY_ORDER:
        if key == current:
            continue
        links.append(f'<a href="/{key}/">{esc(CATEGORY_LABEL[key])}</a>')
    return "\n                ".join(links)


def result_plate(animal: dict) -> str:
    src = esc(asset_url(animal["image"]))
    width = int(animal.get("imageWidth") or 1200)
    height = int(animal.get("imageHeight") or 900)
    alt = esc(animal.get("alt") or animal["name"])
    return f"""        <div class="result-plate" id="result-plate">
            <p class="result-label">Your random animal:</p>
              <div class="result-image-frame" id="result-image-frame">
                <img class="result-art" id="result-art" src="{src}" width="{width}" height="{height}" alt="{alt}">
              </div>
            <p class="result-name" id="result-name">{esc(animal["name"])}</p>
            <p class="result-fact" id="result-fact">{fact_html(animal)}</p>
            <p class="result-credit" id="result-credit">{credit_html(animal)}</p>
            <div class="result-actions" id="result-actions">
              <button class="cta-reroll" id="btn-reroll" type="button">Re-roll</button>
              <button class="cta-save" id="btn-save" type="button">Save</button>
              <button class="cta-share" id="btn-share" type="button">Share</button>
            </div>
            <div id="result-status"></div>
        </div>"""


def category_tool(key: str, group: list[dict], h1: str) -> str:
    return f"""    <section class="tool" id="tool" tabindex="-1">
      <div class="wrap tool-grid">
        <div class="tool-left">
          <h1 class="tool-h1">{esc(h1)}</h1>
          <div class="tool-controls">
            <nav class="sibling-links" aria-label="Other categories">
                {sibling_links(key)}
            </nav>
            <div class="primary-slot primary-slot--tool">
              <button class="cta-generate" id="btn-generate" type="button">{esc(CATEGORY_BUTTON[key])}</button>
            </div>
            <p class="keyboard-hint">Press Space to re-roll, or S to share.</p>
          </div>
        </div>
{result_plate(group[0])}
      </div>
    </section>"""


def wheel_tool() -> str:
    return """    <section class="tool" id="tool" tabindex="-1">
      <div class="wrap tool-grid">
        <div class="tool-left">
          <h1 class="tool-h1">Animal Wheel</h1>
          <div class="tool-controls">
            <div class="filter-block">
              <span class="filter-label" id="filter-label">Filter</span>
              <div class="chips" role="radiogroup" aria-labelledby="filter-label">
                <a class="chip is-selected" data-filter="all" href="/" role="radio" aria-checked="true" aria-current="true">All</a>
                <a class="chip" data-filter="mammals" href="/mammals/" role="radio" aria-checked="false">Mammals</a>
                <a class="chip" data-filter="birds" href="/birds/" role="radio" aria-checked="false">Birds</a>
                <a class="chip" data-filter="ocean" href="/ocean/" role="radio" aria-checked="false">Ocean</a>
                <a class="chip" data-filter="reptiles" href="/reptiles/" role="radio" aria-checked="false">Reptiles</a>
                <a class="chip" data-filter="extinct" href="/extinct/" role="radio" aria-checked="false">Extinct</a>
              </div>
            </div>
            <div class="primary-slot primary-slot--tool">
              <button class="cta-generate" id="btn-generate" type="button">Generate an animal</button>
            </div>
            <p class="keyboard-hint">Press Space to re-roll, or S to share.</p>
          </div>
        </div>
        <div class="result-plate" id="result-plate">
            <p class="result-label">Your random animal:</p>
              <div class="result-image-frame" id="result-image-frame">
                <img class="result-art" id="result-art" src="/assets/animals/red-fox-alaska-smith.webp" width="1200" height="868" alt="Red fox">
              </div>
            <p class="result-name" id="result-name">Red fox</p>
            <p class="result-fact" id="result-fact">Among living carnivores, this fox occurs naturally across more of the Northern Hemisphere than any other species. <a class="fact-source" href="https://en.wikipedia.org/wiki/Red_fox">Source</a></p>
            <p class="result-credit" id="result-credit">Photo: <a href="https://commons.wikimedia.org/wiki/File:Alaska_Red_Fox_(Vulpes_vulpes).jpg">Gregory &quot;Slobirdr&quot; Smith</a> / <a href="https://commons.wikimedia.org/wiki/File:Alaska_Red_Fox_(Vulpes_vulpes).jpg">CC BY-SA 2.0</a> (Wikimedia Commons)</p>
            <div class="result-actions" id="result-actions">
              <button class="cta-reroll" id="btn-reroll" type="button">Re-roll</button>
              <button class="cta-save" id="btn-save" type="button">Save</button>
              <button class="cta-share" id="btn-share" type="button">Share</button>
            </div>
            <div id="result-status"></div>
        </div>
      </div>
    </section>"""


def page_shell(title: str, description: str, path: str, body_attrs: str, main: str, script: str = "", wheel_view: bool = False, og_image: str = OG_IMAGE["animals"]) -> str:
    script_tag = f"\n  <script src=\"/js/app.js\" defer></script>" if script else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
{head(title, description, path, og_image)}
</head>
<body {body_attrs}>
{header(wheel_view)}
{explore(path)}
  <main id="content">
{main}
  </main>
{footer()}{script_tag}
</body>
</html>
"""


def build_wheel(animals: list[dict]) -> str:
    title = "Animal Wheel — Random Animal Wheel"
    description = (
        "Spin an animal wheel that draws one animal from a library of 102 licensed pictures, "
        "each with an English name and one sourced fact."
    )
    main = "\n".join([
        wheel_tool(),
        essay_block("wheel", "below"),
        grid_section(animals, "Animals on this wheel", "wheel-grid", True),
        more_block("/wheel/"),
    ])
    return page_shell(
        title,
        description,
        "/wheel/",
        'class="page-home view-wheel page-wheel" data-default-view="wheel" data-lock-path="true"',
        main,
        script="app",
        wheel_view=True,
        og_image=OG_IMAGE["wheel"],
    )


def build_category(key: str, animals: list[dict], title: str, h1: str, grid_title: str) -> str:
    description = CATEGORY_DESCRIPTION[key]
    group = [animal for animal in animals if animal["category"] == key]
    main = "\n".join([
        category_tool(key, group, h1),
        essay_block(key, "below"),
        grid_section(group, grid_title, f"{key}-grid", False),
        more_block(f"/{key}/"),
    ])
    return page_shell(
        title,
        description,
        f"/{key}/",
        f'class="page-home view-card page-category" data-default-filter="{key}" data-lock-path="true"',
        main,
        script="app",
        og_image=OG_IMAGE[key],
    )


def build_animals(animals: list[dict]) -> str:
    title = "Random Animal List — Animals with Pictures"
    description = (
        "A random animal list of all 102 animals in this library, with a picture, "
        "an English name, a category, and one sourced fact."
    )
    sections = [
        """    <header class="wrap catalog-heading">
      <h1 class="tool-h1">Random Animal List</h1>
    </header>""",
        essay_block("animals", "below catalog-intro"),
    ]
    for key in CATEGORY_ORDER:
        group = [animal for animal in animals if animal["category"] == key]
        label = CATEGORY_LABEL[key]
        sections.append(
            grid_section(
                group,
                f"{label} ({len(group)})",
                f"list-{key}",
                True,
            )
        )
    sections.append(more_block("/animals/"))
    return page_shell(title, description, "/animals/", 'class="page-catalog"', "\n".join(sections))


def check_counts(animals: list[dict]) -> list[str]:
    errors = []
    counts: dict[str, int] = {}
    for animal in animals:
        counts[animal["category"]] = counts.get(animal["category"], 0) + 1
    expected = {"mammals": 40, "birds": 20, "ocean": 18, "reptiles": 12, "extinct": 12}
    if len(animals) != 102:
        errors.append(f"expected 102 animals, found {len(animals)}")
    for key, count in expected.items():
        if counts.get(key) != count:
            errors.append(f"expected {count} {key}, found {counts.get(key, 0)}")
    for key in ESSAY_KEYS:
        essay = essay_html(key)
        count = word_count(essay)
        print(f"  {key}: {count} words")
        if not 200 <= count <= 300:
            errors.append(f"{key} description is {count} words; need 200–300")
        marker = "PLACE" + "HOLDER"
        if marker in essay or marker in essay.upper():
            errors.append(f"{key} contains an unverified marker")
    return errors


def main() -> int:
    data = json.loads(LIBRARY_PATH.read_text(encoding="utf-8"))
    animals = data["animals"]
    print("Category description word counts:")
    errors = check_counts(animals)
    if errors:
        print("Refusing to write pages:", file=sys.stderr)
        for line in errors:
            print("  " + line, file=sys.stderr)
        return 1

    pages = {
        "wheel": build_wheel(animals),
        "mammals": build_category(
            "mammals",
            animals,
            "Random Mammal Generator — Mammals with a Licensed Photo & One Fact",
            "Random Mammal Generator",
            "Mammals in this library",
        ),
        "birds": build_category(
            "birds",
            animals,
            "Random Bird Generator — Birds with a Licensed Photo & One Fact",
            "Random Bird Generator",
            "Birds in this library",
        ),
        "ocean": build_category(
            "ocean",
            animals,
            "Random Ocean Animals — Ocean Animals with Licensed Photos",
            "Random Ocean Animals",
            "Ocean animals in this library",
        ),
        "reptiles": build_category(
            "reptiles",
            animals,
            "Random Reptile Generator — Reptiles with a Licensed Photo & One Fact",
            "Random Reptile Generator",
            "Reptiles in this library",
        ),
        "extinct": build_category(
            "extinct",
            animals,
            "Extinct Animals — Licensed Pictures and One Fact Each",
            "Extinct Animals",
            "Extinct animals in this library",
        ),
        "animals": build_animals(animals),
    }
    for folder, document in pages.items():
        dest = ROOT / folder
        dest.mkdir(parents=True, exist_ok=True)
        (dest / "index.html").write_text(document, encoding="utf-8")
        print(f"Wrote {folder}/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
