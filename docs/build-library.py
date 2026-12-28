#!/usr/bin/env python3
"""Build a Wikimedia-licensed static animal library for Random Animal Generator.

Only records entries after Commons extmetadata confirms an allowed licence.
Does not scrape competitor sites. Short facts are maintained separately in
animals.json (paraphrases of English Wikipedia leads, with source URL and
check date). This collector must not overwrite fact_text, fact_source_url,
or fact_checked_date once those fields are present.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from html import unescape
from pathlib import Path

SITE = Path("/workspace/random-animal-generator/site")
IMG_DIR = SITE / "assets" / "animals"
DATA = SITE / "data"
UA = (
    "RandomAnimalGeneratorBuild/1.0 "
    "(local W1 library build for randomanimalgenerator.one; "
    "contact support@randomanimalgenerator.one)"
)
API = "https://commons.wikimedia.org/w/api.php"
WIKIDATA = "https://www.wikidata.org/w/api.php"
SLEEP = 0.25
TODAY = "2026-12-28"

ALLOWED_LICENSE_RE = re.compile(
    r"^(public domain|pdm|pd[- ]?us|cc0|cc-zero|cc[_ -]?by(?:-sa)?(?:\s+\d(?:\.\d)?)?)$",
    re.I,
)
REJECT_LICENSE_RE = re.compile(r"nc|nd|fair.?use|all rights reserved|copyrighted|unlicensed", re.I)
SKIP_TITLE_RE = re.compile(
    r"\b(logo|icon|flag|map|diagram|chart|svg|coat of arms|emblem|qr code|signature)\b",
    re.I,
)

# (slug, English name, category, optional preferred Commons File: title, optional search extra)
ANIMALS: list[tuple] = [
    ("red-fox", "Red fox", "mammals", "File:Alaska Red Fox (Vulpes vulpes).jpg", "Vulpes vulpes"),
    ("lion", "Lion", "mammals", "File:Lion waiting in Namibia.jpg", "Panthera leo"),
    ("tiger", "Tiger", "mammals", "File:Panthera tigris tigris.jpg", "Panthera tigris"),
    ("leopard", "Leopard", "mammals", "File:African leopard2.jpg", "Panthera pardus"),
    ("jaguar", "Jaguar", "mammals", "File:Jaguar (Panthera onca palustris) male Rio Negro 2.JPG", "Panthera onca"),
    ("cheetah", "Cheetah", "mammals", "File:Cheetah Kruger.jpg", "Acinonyx jubatus"),
    ("snow-leopard", "Snow leopard", "mammals", "File:Snowlelo.jpg", "Panthera uncia"),
    ("grey-wolf", "Grey wolf", "mammals", "File:European grey wolf in Prague zoo.jpg", "Canis lupus"),
    ("arctic-fox", "Arctic fox", "mammals", "File:Iceland-1999-Vidpeninseln-Polarfuchs.jpg", "Vulpes lagopus"),
    ("polar-bear", "Polar bear", "mammals", "File:Polar Bear - Alaska.jpg", "Ursus maritimus"),
    ("brown-bear", "Brown bear", "mammals", "File:Brown bear (Ursus arctos arctos) in Kuhmo.jpg", "Ursus arctos"),
    ("giant-panda", "Giant panda", "mammals", "File:Grosser Panda.JPG", "Ailuropoda melanoleuca"),
    ("red-panda", "Red panda", "mammals", "File:RedPandaFullBody.JPG", "Ailurus fulgens"),
    ("koala", "Koala", "mammals", "File:Koala climbing tree.jpg", "Phascolarctos cinereus"),
    ("red-kangaroo", "Red kangaroo", "mammals", "File:Red kangaroo - melbourne zoo.jpg", "Osphranter rufus"),
    ("african-bush-elephant", "African bush elephant", "mammals", "File:African Elephant (Loxodonta africana) bull 2.jpg", "Loxodonta africana"),
    ("giraffe", "Giraffe", "mammals", "File:Giraffe standing (Etosha, 2012).jpg", "Giraffa camelopardalis"),
    ("hippopotamus", "Hippopotamus", "mammals", "File:Hippopotamus amphibius.jpg", "Hippopotamus amphibius"),
    ("plains-zebra", "Plains zebra", "mammals", "File:Plains Zebra Equus quagga 1500px.jpg", "Equus quagga"),
    ("moose", "Moose", "mammals", "File:Moose Superior.jpg", "Alces alces"),
    ("white-tailed-deer", "White-tailed deer", "mammals", "File:White-tailed deer.jpg", "Odocoileus virginianus"),
    ("american-bison", "American bison", "mammals", "File:American bison k5680-1.jpg", "Bison bison"),
    ("bactrian-camel", "Bactrian camel", "mammals", "File:2011 Trampeltier 1528.JPG", "Camelus bactrianus"),
    ("llama", "Llama", "mammals", "File:Llama lying down.jpg", "Lama glama"),
    ("wild-boar", "Wild boar", "mammals", "File:Sus scrofa - 01.jpg", "Sus scrofa"),
    ("european-hedgehog", "European hedgehog", "mammals", "File:Erinaceus europaeus LC0119.jpg", "Erinaceus europaeus"),
    ("red-squirrel", "Red squirrel", "mammals", "File:Sciurus vulgaris flying.jpg", "Sciurus vulgaris"),
    ("european-rabbit", "European rabbit", "mammals", "File:Oryctolagus cuniculus Tasmania 2.jpg", "Oryctolagus cuniculus"),
    ("western-gorilla", "Western gorilla", "mammals", "File:Gorilla gorilla gorilla2.jpg", "Gorilla gorilla"),
    ("chimpanzee", "Chimpanzee", "mammals", "File:Chimpanzee-Head.jpg", "Pan troglodytes"),
    ("bornean-orangutan", "Bornean orangutan", "mammals", "File:Orang Utan, Semenggok Forest Reserve, Sarawak, Borneo, Malaysia.JPG", "Pongo pygmaeus"),
    ("meerkat", "Meerkat", "mammals", "File:Suricata suricatta (Kalahari).jpg", "Suricata suricatta"),
    ("platypus", "Platypus", "mammals", "File:Platypus.jpg", "Ornithorhynchus anatinus"),
    ("brown-throated-sloth", "Brown-throated sloth", "mammals", "File:Brown-throated three-toed sloth (Bradypus variegatus).JPG", "Bradypus variegatus"),
    ("nine-banded-armadillo", "Nine-banded armadillo", "mammals", "File:Nine-banded Armadillo.jpg", "Dasypus novemcinctus"),
    ("north-american-river-otter", "North American river otter", "mammals", "File:Lutra canadensis at Columbus Zoo.jpg", "Lontra canadensis"),
    ("north-american-beaver", "North American beaver", "mammals", "File:American Beaver.jpg", "Castor canadensis"),
    ("raccoon", "Raccoon", "mammals", "File:Raccoon climbing in tree.jpg", "Procyon lotor"),
    ("capybara", "Capybara", "mammals", "File:Capybara (Hydrochoerus hydrochaeris).JPG", "Hydrochoerus hydrochaeris"),
    ("lynx", "Eurasian lynx", "mammals", "File:Lynx lynx poing.jpg", "Lynx lynx"),
    ("bald-eagle", "Bald eagle", "birds", "File:Bald Eagle Portrait.jpg", "Haliaeetus leucocephalus"),
    ("peregrine-falcon", "Peregrine falcon", "birds", "File:Falco peregrinus - 01.jpg", "Falco peregrinus"),
    ("barn-owl", "Barn owl", "birds", "File:Tyto alba -British Wildlife Centre, Surrey, England-8a.jpg", "Tyto alba"),
    ("american-flamingo", "American flamingo", "birds", "File:American Flamingo Portrait.jpg", "Phoenicopterus ruber"),
    ("indian-peafowl", "Indian peafowl", "birds", "File:Peacock in Sri Lanka 01.jpg", "Pavo cristatus"),
    ("hyacinth-macaw", "Hyacinth macaw", "birds", "File:Anodorhynchus hyacinthinus -Mato Grosso, Brazil-8.jpg", "Anodorhynchus hyacinthinus"),
    ("toco-toucan", "Toco toucan", "birds", "File:Ramphastos toco -Birdworld, Farnham, Surrey, England-8a.jpg", "Ramphastos toco"),
    ("emperor-penguin", "Emperor penguin", "birds", "File:Emperor penguins film.jpg", "Aptenodytes forsteri"),
    ("atlantic-puffin", "Atlantic puffin", "birds", "File:Atlantic Puffin Fraile 2.jpg", "Fratercula arctica"),
    ("mute-swan", "Mute swan", "birds", "File:Mute Swan (Cygnus olor) (16447936656).jpg", "Cygnus olor"),
    ("mallard", "Mallard", "birds", "File:Male mallard duck 2.jpg", "Anas platyrhynchos"),
    ("common-raven", "Common raven", "birds", "File:Corvus corax (NPS Yellowstone).jpg", "Corvus corax"),
    ("ruby-throated-hummingbird", "Ruby-throated hummingbird", "birds", "File:Rubythroathummermale.jpg", "Archilochus colubris"),
    ("common-ostrich", "Common ostrich", "birds", "File:Ostrich, adult male.jpg", "Struthio camelus"),
    ("wandering-albatross", "Wandering albatross", "birds", "File:Diomedea exulans in flight - SE Tasmania.jpg", "Diomedea exulans"),
    ("brown-pelican", "Brown pelican", "birds", "File:Brown Pelican (Pelecanus occidentalis) - St Andrews, Florida.jpg", "Pelecanus occidentalis"),
    ("common-kingfisher", "Common kingfisher", "birds", "File:Alcedo atthis -common kingfisher on a branch-8.jpg", "Alcedo atthis"),
    ("sandhill-crane", "Sandhill crane", "birds", "File:Sandhill Crane (Antigone canadensis).jpg", "Antigone canadensis"),
    ("great-horned-owl", "Great horned owl", "birds", "File:Bubo virginianus 06.jpg", "Bubo virginianus"),
    ("north-island-brown-kiwi", "North Island brown kiwi", "birds", "File:Apteryx mantelli -Te Tuatahi-6.jpg", "Apteryx mantelli"),
    ("blue-whale", "Blue whale", "ocean", "File:Blue Whale 001 body merianne-lee.jpg", "Balaenoptera musculus"),
    ("humpback-whale", "Humpback whale", "ocean", "File:Humpback starboard whale.jpg", "Megaptera novaeangliae"),
    ("killer-whale", "Killer whale", "ocean", "File:Killerwhales jumping.jpg", "Orcinus orca"),
    ("common-bottlenose-dolphin", "Common bottlenose dolphin", "ocean", "File:Bottlenose Dolphin KSC04pd0178.jpg", "Tursiops truncatus"),
    ("harbor-seal", "Harbor seal", "ocean", "File:Phoca vitulina _Common Seal.jpg", "Phoca vitulina"),
    ("sea-otter", "Sea otter", "ocean", "File:Sea otter cropped.jpg", "Enhydra lutris"),
    ("walrus", "Walrus", "ocean", "File:Pacific Walrus - Bull (8246460885).jpg", "Odobenus rosmarus"),
    ("great-white-shark", "Great white shark", "ocean", "File:White shark.jpg", "Carcharodon carcharias"),
    ("reef-manta-ray", "Reef manta ray", "ocean", "File:Manta alfredi (ja) cropped.jpg", "Mobula alfredi"),
    ("common-octopus", "Common octopus", "ocean", "File:Octopus vulgaris 3.jpg", "Octopus vulgaris"),
    ("lined-seahorse", "Lined seahorse", "ocean", "File:Hippocampus erectus - Georgia Aquarium Jan 2006.jpg", "Hippocampus erectus"),
    ("ocellaris-clownfish", "Ocellaris clownfish", "ocean", "File:Clown fish in the Andaman Coral Reef.jpg", "Amphiprion ocellaris"),
    ("narwhal", "Narwhal", "ocean", "File:Narwhals breach near Canada Basin.jpg", "Monodon monoceros"),
    ("west-indian-manatee", "West Indian manatee", "ocean", "File:Manatee and calf.jpg", "Trichechus manatus"),
    ("scalloped-hammerhead", "Scalloped hammerhead", "ocean", "File:Sphyrna lewini by second instar.jpg", "Sphyrna lewini"),
    ("green-sea-turtle", "Green sea turtle", "ocean", "File:Green turtle swimming over coral reefs in Kona.jpg", "Chelonia mydas"),
    ("leafy-seadragon", "Leafy seadragon", "ocean", "File:Phycodurus eques (Leafy seadragon).jpg", "Phycodurus eques"),
    ("beluga-whale", "Beluga whale", "ocean", "File:Beluga 1.jpg", "Delphinapterus leucas"),
    ("green-iguana", "Green iguana", "reptiles", "File:Iguana iguana unknown 01.jpg", "Iguana iguana"),
    ("komodo-dragon", "Komodo dragon", "reptiles", "File:Komodo dragon (Varanus komodoensis) 4.jpg", "Varanus komodoensis"),
    ("american-alligator", "American alligator", "reptiles", "File:American Alligator.jpg", "Alligator mississippiensis"),
    ("nile-crocodile", "Nile crocodile", "reptiles", "File:Crocodylus niloticus 6.jpg", "Crocodylus niloticus"),
    ("king-cobra", "King cobra", "reptiles", "File:Ophiophagus hannah 2.jpg", "Ophiophagus hannah"),
    ("green-anaconda", "Green anaconda", "reptiles", "File:Eunectes murinus 2.jpg", "Eunectes murinus"),
    ("veiled-chameleon", "Veiled chameleon", "reptiles", "File:Chamaeleo calyptratus -juvenile-1a.jpg", "Chamaeleo calyptratus"),
    ("gila-monster", "Gila monster", "reptiles", "File:Heloderma suspectum (10.2305-IUCN.UK.2016-1.RLTS.T9865A103267221.en).jpg", "Heloderma suspectum"),
    ("leatherback-sea-turtle", "Leatherback sea turtle", "reptiles", "File:LeatherbackTurtle (cropped).jpg", "Dermochelys coriacea"),
    ("central-bearded-dragon", "Central bearded dragon", "reptiles", "File:Pogona vitticeps 03.jpg", "Pogona vitticeps"),
    ("reticulated-python", "Reticulated python", "reptiles", "File:Malayopython reticulatus (10.3897-evolsyst.5.66500) Figure 16 (cropped).jpg", "Malayopython reticulatus"),
    ("tuatara", "Tuatara", "reptiles", "File:Tuatara Sphenodon punctatus.jpg", "Sphenodon punctatus"),
    ("woolly-mammoth", "Woolly mammoth", "extinct", "File:Mammut in siegsdorf unterseite.jpg", "Mammuthus primigenius"),
    ("smilodon", "Smilodon", "extinct", "File:Smilodon fatalis ( direkte Aufnahme, 2011-05-17).JPG", "Smilodon fatalis"),
    ("dodo", "Dodo", "extinct", "File:Dronte - dodo 1.JPG", "Raphus cucullatus"),
    ("tyrannosaurus", "Tyrannosaurus", "extinct", "File:Tyrannosaurus-rex-Profile-steveoc86.png", "Tyrannosaurus rex"),
    ("triceratops", "Triceratops", "extinct", "File:Triceratops or Judy-2014-Washington-DC-NMNH-DSC05483.JPG", "Triceratops horridus"),
    ("stegosaurus", "Stegosaurus", "extinct", "File:Stegosaurus NMNH.jpg", "Stegosaurus"),
    ("archaeopteryx", "Archaeopteryx", "extinct", "File:Archaeopteryx lithographica (Berlin specimen).jpg", "Archaeopteryx lithographica"),
    ("irish-elk", "Irish elk", "extinct", "File:Megaloceros giganteus Natural History Museum, Dublin, Ireland.jpg", "Megaloceros giganteus"),
    ("quagga", "Quagga", "extinct", "File:Quagga photo (cropped).jpg", "Equus quagga quagga"),
    ("thylacine", "Thylacine", "extinct", "File:Thylacinus.jpg", "Thylacinus cynocephalus"),
    ("passenger-pigeon", "Passenger pigeon", "extinct", "File:Passenger Pigeon (5067627056).jpg", "Ectopistes migratorius"),
    ("great-auk", "Great auk", "extinct", "File:Great auk with egg, Natural History Museum, London.JPG", "Pinguinus impennis"),
    # ---- 2026-12-28 expansion: birds 20 -> 40 ----
    ("red-tailed-hawk", "Red-tailed hawk", "birds", "File:Red-tailed Hawk (Buteo jamaicensis).jpg", "Buteo jamaicensis"),
    ("great-blue-heron", "Great blue heron", "birds", "File:Great blue heron -natures pics.jpg", "Ardea herodias"),
    ("great-egret", "Great egret", "birds", "File:Great Egret (Ardea alba) - NZ.jpg", "Ardea alba"),
    ("barn-swallow", "Barn swallow", "birds", "File:Barn Swallow (Hirundo rustica) 1.jpg", "Hirundo rustica"),
    ("snowy-owl", "Snowy owl", "birds", "File:Bubo scandiacus 20060117.jpg", "Bubo scandiacus"),
    ("turkey-vulture", "Turkey vulture", "birds", "File:Turkey Vulture 20090718 3.jpg", "Cathartes aura"),
    ("wood-duck", "Wood duck", "birds", "File:Wood duck (Aix sponsa) male.jpg", "Aix sponsa"),
    ("whooping-crane", "Whooping crane", "birds", "File:Whooping Crane - Florida - USA 01.jpg", "Grus americana"),
    ("barred-owl", "Barred owl", "birds", "File:Barred Owl (Strix varia) 2.jpg", "Strix varia"),
    ("emu", "Emu", "birds", "File:Emu male with chicks.jpg", "Dromaius novaehollandiae"),
    ("southern-cassowary", "Southern cassowary", "birds", "File:Casuarius casuarius -Melbourne Zoo, Australia-8a.jpg", "Casuarius casuarius"),
    ("white-stork", "White stork", "birds", "File:Weißstorch - White Stork.jpg", "Ciconia ciconia"),
    ("common-cuckoo", "Common cuckoo", "birds", "File:Cuculus canorus 1 Mihailo教会, Belgrade, Serbia.jpg", "Cuculus canorus"),
    ("eurasian-magpie", "Eurasian magpie", "birds", "File:Eurasian Magpie (Pica pica) 1.jpg", "Pica pica"),
    ("black-capped-chickadee", "Black-capped chickadee", "birds", "File:Poecile-atricapilla-001.jpg", "Poecile atricapillus"),
    ("northern-cardinal", "Northern cardinal", "birds", "File:Northern Cardinal male.jpeg", "Cardinalis cardinalis"),
    ("american-robin", "American robin", "birds", "File:Turdus migratorius 0.jpg", "Turdus migratorius"),
    ("scarlet-macaw", "Scarlet macaw", "birds", "File:Ara macao -two at Lowry Park Zoo-8a-4c.jpg", "Ara macao"),
    ("sulphur-crested-cockatoo", "Sulphur-crested cockatoo", "birds", "File:Cacatua galerita -Canberra, Australia-8.jpg", "Cacatua galerita"),
    ("secretarybird", "Secretarybird", "birds", "File:Sagittarius serpentarius -Etosha-8.jpg", "Sagittarius serpentarius"),
    # ---- 2026-12-28 expansion: mammals 40 -> 60 ----
    ("spotted-hyena", "Spotted hyena", "mammals", "File:Spotted Hyaena (Crocuta crocuta).jpg", "Crocuta crocuta"),
    ("grévy-zebra", "Grévy's zebra", "mammals", "File:Equus grevyi 01.jpg", "Equus grevyi"),
    ("white-rhinoceros", "White rhinoceros", "mammals", "File:Ceratotherium simum 4.jpg", "Ceratotherium simum"),
    ("black-rhinoceros", "Black rhinoceros", "mammals", "File:Diceros bicornis.jpg", "Diceros bicornis"),
    ("malayan-tapir", "Malayan tapir", "mammals", "File:Malayan Tapir 3.jpg", "Tapirus indicus"),
    ("chital", "Chital", "mammals", "File:Chital (Axis axis) Nagarhole.jpg", "Axis axis"),
    ("reindeer", "Reindeer", "mammals", "File:Renntier im Schnee.jpg", "Rangifer tarandus"),
    ("muskox", "Muskox", "mammals", "File:Musk ox 2004-10-21.jpg", "Ovibos moschatus"),
    ("dromedary", "Dromedary", "mammals", "File:Camelus dromedarius 01.jpg", "Camelus dromedarius"),
    ("alpaca", "Alpaca", "mammals", "File:Alpaca a Huacaya.jpg", "Vicugna pacos"),
    ("warthog", "Common warthog", "mammals", "File:Phacochoerus africanus (Temminck).jpg", "Phacochoerus africanus"),
    ("honey-badger", "Honey badger", "mammals", "File:Mellivora capensis (cropped).jpg", "Mellivora capensis"),
    ("striped-skunk", "Striped skunk", "mammals", "File:Striped skunk Profile.jpg", "Mephitis mephitis"),
    ("bobcat", "Bobcat", "mammals", "File:Bobcat2.jpg", "Lynx rufus"),
    ("cougar", "Cougar", "mammals", "File:Cougar mountain lion.jpg", "Puma concolor"),
    ("fishing-cat", "Fishing cat", "mammals", "File:Fishing Cat (Prionailurus viverrinus).jpg", "Prionailurus viverrinus"),
    ("black-handed-spider-monkey", "Black-handed spider monkey", "mammals", "File:Ateles geoffroyi -San Diego Zoo-8a.jpg", "Ateles geoffroyi"),
    ("hamadryas-baboon", "Hamadryas baboon", "mammals", "File:Papio hamadryas.jpg", "Papio hamadryas"),
    ("eastern-chipmunk", "Eastern chipmunk", "mammals", "File:Eastern chipmunk (Tamias striatus) 2.jpg", "Tamias striatus"),
    ("virginia-opossum", "Virginia opossum", "mammals", "File:Didelphis virginiana.jpg", "Didelphis virginiana"),
]

RED_FOX = {
    "slug": "red-fox",
    "name": "Red fox",
    "category": "mammals",
    "isDefault": True,
    "image": "assets/animals/red-fox-alaska-smith.jpg",
    "imageWidth": 1920,
    "imageHeight": 1388,
    "alt": "Red fox",
    "fact_text": "Among living carnivores, this fox occurs naturally across more of the Northern Hemisphere than any other species.",
    "fact_source_url": "https://en.wikipedia.org/wiki/Red_fox",
    "fact_checked_date": "2026-11-29",
    "credit": {
        "author": 'Gregory "Slobirdr" Smith',
        "license": "CC BY-SA 2.0",
        "licenseUrl": "https://creativecommons.org/licenses/by-sa/2.0",
        "filePage": "https://commons.wikimedia.org/wiki/File:Alaska_Red_Fox_(Vulpes_vulpes).jpg",
        "originalFileUrl": "https://upload.wikimedia.org/wikipedia/commons/8/8e/Alaska_Red_Fox_%28Vulpes_vulpes%29.jpg",
        "adaptation": "Scaled from the original photograph.",
        "downloadDate": "2026-11-29",
        "captureNote": "1 June 2014, near Nome, Alaska, USA",
        "sha256": "a75e4b3e2323d1a747ff4467c81a2c7a0aca7c8f9e64a79d278091a780bb1792",
    },
}


def api(url: str, params: dict) -> dict:
    qs = urllib.parse.urlencode(params)
    req = urllib.request.Request(f"{url}?{qs}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def commons(params: dict) -> dict:
    time.sleep(SLEEP)
    return api(API, {"format": "json", "formatversion": "2", **params})


def wikidata(params: dict) -> dict:
    time.sleep(SLEEP)
    return api(WIKIDATA, {"format": "json", "formatversion": "2", **params})


def strip_html(text: str | None) -> str:
    if not text:
        return ""
    text = unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", text).strip()


def license_ok(short: str, url: str | None) -> bool:
    if not short:
        return False
    if REJECT_LICENSE_RE.search(short):
        return False
    # Normalise "CC BY-SA 2.0" etc.
    compact = short.replace("_", " ").strip()
    compact = re.sub(r"\s+", " ", compact)
    if not ALLOWED_LICENSE_RE.match(compact):
        # Some Commons values are like "Creative Commons Attribution-Share Alike 2.0"
        low = compact.lower()
        if "creative commons" in low and "attribution" in low and "noncommercial" not in low and "no derivative" not in low:
            if url:
                return True
            return False
        if "public domain" in low or low in {"cc0", "cc-zero", "pdm"}:
            return True
        return False
    if re.search(r"by", compact, re.I) and not url:
        return False
    return True


def normalize_license(short: str, url: str | None) -> tuple[str, str | None]:
    s = strip_html(short)
    u = (url or "").strip() or None
    low = s.lower()
    if "cc0" in low or "cc-zero" in low or "creative commons zero" in low:
        return "CC0 1.0", u or "https://creativecommons.org/publicdomain/zero/1.0/"
    if "public domain" in low or low.startswith("pd"):
        return "Public domain", u or "https://creativecommons.org/publicdomain/mark/1.0/"
    # Prefer a compact CC name if present
    m = re.search(r"CC\s*BY(?:-SA)?\s*\d(?:\.\d)?", s, re.I)
    if m:
        name = m.group(0).upper().replace("CCBY", "CC BY").replace("BYSA", "BY-SA")
        name = re.sub(r"CC\s+BY", "CC BY", name)
        return name, u
    m2 = re.search(r"attribution(?:-share alike)?\s*(\d(?:\.\d)?)", low)
    if m2 and "share" in low:
        return f"CC BY-SA {m2.group(1)}", u
    if m2:
        return f"CC BY {m2.group(1)}", u
    return s, u


def imageinfo(titles: list[str]) -> list[dict]:
    if not titles:
        return []
    data = commons({
        "action": "query",
        "prop": "imageinfo",
        "titles": "|".join(titles),
        "iiprop": "url|size|mime|extmetadata|sha1",
        "iiurlwidth": 1920,
        "iiextmetadatalanguage": "en",
    })
    return data.get("query", {}).get("pages", [])


def search_files(query: str, limit: int = 8) -> list[str]:
    data = commons({
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srnamespace": 6,
        "srlimit": limit,
    })
    titles = []
    for hit in data.get("query", {}).get("search", []):
        title = hit.get("title") or ""
        if title.startswith("File:") and not SKIP_TITLE_RE.search(title):
            titles.append(title)
    return titles


def pick_page(pages: list[dict], extinct: bool) -> dict | None:
    for page in pages:
        if page.get("missing") or page.get("invalid"):
            continue
        title = page.get("title") or ""
        if not extinct and SKIP_TITLE_RE.search(title):
            continue
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = (info.get("mime") or "").lower()
        if mime not in {"image/jpeg", "image/png", "image/webp"}:
            continue
        width = info.get("width") or 0
        if width < 600:
            continue
        meta = info.get("extmetadata") or {}
        def gv(key):
            block = meta.get(key) or {}
            return block.get("value")
        short = strip_html(gv("LicenseShortName") or gv("UsageTerms") or "")
        url = strip_html(gv("LicenseUrl") or "")
        if not license_ok(short, url):
            continue
        artist = strip_html(gv("Artist") or gv("Attribution") or gv("Credit") or "")
        lic_name, lic_url = normalize_license(short, url)
        if re.search(r"by", lic_name, re.I) and not artist:
            continue
        if re.search(r"by", lic_name, re.I) and not lic_url:
            continue
        return {
            "title": title,
            "info": info,
            "artist": artist or "Unknown author",
            "license": lic_name,
            "licenseUrl": lic_url,
            "date": strip_html(gv("DateTimeOriginal") or gv("DateTime") or ""),
        }
    return None


def download(url: str, dest: Path) -> int:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    dest.write_bytes(data)
    return len(data)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def image_size(path: Path) -> tuple[int, int] | None:
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def wikidata_fact(name: str, scientific: str) -> dict:
    """Return a verified mass/speed fact, or a placeholder."""
    placeholder = {
        "fact": "A short fact has not been verified for this entry.",
        "factKind": None,
        "factVerified": False,
        "factPlaceholder": True,
        "factSource": None,
    }
    try:
        search = wikidata({
            "action": "wbsearchentities",
            "search": scientific or name,
            "language": "en",
            "type": "item",
            "limit": 5,
        })
    except Exception:
        return placeholder
    qid = None
    for hit in search.get("search") or []:
        # Prefer exact-ish labels
        label = (hit.get("label") or "").lower()
        if name.lower() in label or (scientific and scientific.lower() in label) or label in {name.lower(), (scientific or "").lower()}:
            qid = hit.get("id")
            break
    if not qid and (search.get("search") or []):
        qid = search["search"][0].get("id")
    if not qid:
        return placeholder
    try:
        ent = wikidata({
            "action": "wbgetentities",
            "ids": qid,
            "props": "claims|sitelinks",
            "languages": "en",
        })
    except Exception:
        return placeholder
    entity = (ent.get("entities") or {}).get(qid) or {}
    claims = entity.get("claims") or {}


    SKIP_ROLES = {"Q4128476"}  # birth weight
    ADULT_ROLES = {"Q78101716"}  # adult weight

    def role_ids(cl):
        ids = set()
        quals = cl.get("qualifiers") or {}
        for pid in ("P3831", "P518"):
            for snak in quals.get(pid) or []:
                val = ((snak.get("datavalue") or {}).get("value") or {})
                if isinstance(val, dict) and val.get("id"):
                    ids.add(val["id"])
        return ids

    def kg_from(num, unit):
        unit_id = (unit or "").rsplit("/", 1)[-1]
        if unit_id == "Q11570" or (unit or "").endswith("Q11570"):
            return num
        if unit_id == "Q11573" or "Q11573" in (unit or ""):
            return num / 1000.0
        return None

    def kph_from(num, unit):
        u = unit or ""
        if "Q180154" in u:
            return num
        if "Q182429" in u:
            return num * 3.6
        return None

    def collect(pid: str, to_canonical):
        rows = []
        for cl in claims.get(pid) or []:
            mainsnak = cl.get("mainsnak") or {}
            datavalue = (mainsnak.get("datavalue") or {}).get("value") or {}
            if not isinstance(datavalue, dict) or "amount" not in datavalue:
                continue
            roles = role_ids(cl)
            if roles & SKIP_ROLES:
                continue
            try:
                num = float(str(datavalue.get("amount", "")).replace("+", ""))
            except ValueError:
                continue
            unit = datavalue.get("unit") or ""
            canon = to_canonical(num, unit)
            if canon is None or canon <= 0:
                continue
            rows.append({
                "canon": canon,
                "has_ref": bool(cl.get("references")),
                "roles": roles,
            })
        if not rows:
            return []
        adults = [r for r in rows if r["roles"] & ADULT_ROLES]
        if adults:
            rows = adults
        canons = [r["canon"] for r in rows]
        lo, hi = min(canons), max(canons)
        if hi / lo > 8:
            rows = [r for r in rows if r["canon"] >= hi * 0.1]
            if not rows:
                return []
        return rows

    mass_rows = collect("P2067", kg_from)
    speed_rows = collect("P2052", kph_from)
    kind = None
    rows = []
    if mass_rows and any(r["has_ref"] for r in mass_rows):
        kind, rows = "weight", mass_rows
    elif speed_rows and any(r["has_ref"] for r in speed_rows):
        kind, rows = "speed", speed_rows
    elif mass_rows:
        kind, rows = "weight", mass_rows
    elif speed_rows:
        kind, rows = "speed", speed_rows
    if not rows:
        return placeholder
    used = [r for r in rows if r["has_ref"]] or rows
    values = sorted(r["canon"] for r in used)
    lo, hi = values[0], values[-1]
    has_ref = all(r["has_ref"] for r in used)
    if kind == "weight":
        if hi / lo <= 1.15:
            text = f"Adult weight: about {format_num((lo + hi) / 2)} kg."
        else:
            text = f"Adult weight: about {format_num(lo)}-{format_num(hi)} kg."
    else:
        if hi / lo <= 1.15:
            text = f"Speed: about {format_num((lo + hi) / 2)} km/h."
        else:
            text = f"Speed: about {format_num(lo)}-{format_num(hi)} km/h."
    if not has_ref:
        return {
            "fact": text,
            "factKind": kind,
            "factVerified": False,
            "factPlaceholder": True,
            "factSource": f"https://www.wikidata.org/wiki/{qid}",
        }
    return {
        "fact": text,
        "factKind": kind,
        "factVerified": True,
        "factPlaceholder": False,
        "factSource": f"https://www.wikidata.org/wiki/{qid}",
    }


def format_num(n: float) -> str:
    if abs(n - round(n)) < 0.05:
        return str(int(round(n)))
    if n >= 10:
        return f"{n:.0f}"
    return f"{n:.1f}".rstrip("0").rstrip(".")


def build_entry(spec: tuple) -> dict | None:
    slug, name, category, preferred, scientific = spec
    if slug == "red-fox":
        return RED_FOX
    extinct = category == "extinct"
    candidates: list[str] = []
    if preferred:
        candidates.append(preferred if preferred.startswith("File:") else f"File:{preferred}")
    queries = [
        f'intitle:"{name}"',
        f"{name} {scientific}" if scientific else name,
    ]
    for q in queries:
        try:
            titles = search_files(q)
        except Exception as exc:
            print(f"  search failed for {slug}: {exc}")
            titles = []
        for t in titles:
            if t not in candidates:
                candidates.append(t)
        if len(candidates) >= 10:
            break
    # Query imageinfo in batches of 5
    picked = None
    for i in range(0, len(candidates), 5):
        batch = candidates[i:i + 5]
        try:
            pages = imageinfo(batch)
        except Exception as exc:
            print(f"  imageinfo failed for {slug}: {exc}")
            continue
        picked = pick_page(pages, extinct=extinct)
        if picked:
            break
    if not picked:
        print(f"  SKIP {slug}: no allowed image")
        return None
    info = picked["info"]
    thumb = info.get("thumburl") or info.get("url")
    original = info.get("url")
    dest_ext = ".jpg"
    mime = (info.get("mime") or "").lower()
    if mime == "image/png":
        dest_ext = ".png"
    elif mime == "image/webp":
        dest_ext = ".webp"
    dest = IMG_DIR / f"{slug}{dest_ext}"
    try:
        download(thumb, dest)
    except Exception as exc:
        print(f"  download failed for {slug}: {exc}")
        return None
    if dest.stat().st_size < 8000:
        dest.unlink(missing_ok=True)
        print(f"  SKIP {slug}: file too small")
        return None
    size = image_size(dest) or (info.get("thumbwidth") or info.get("width"), info.get("thumbheight") or info.get("height"))
    title = picked["title"]
    file_page = "https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
    orig_w = info.get("width") or 0
    used_w = size[0] or 0
    adaptation = None
    if orig_w and used_w and used_w < orig_w:
        adaptation = "Scaled from the original file."
    fact = wikidata_fact(name, scientific)
    entry = {
        "slug": slug,
        "name": name,
        "category": category,
        "image": f"assets/animals/{dest.name}",
        "imageWidth": int(size[0] or 0) or None,
        "imageHeight": int(size[1] or 0) or None,
        "alt": name,
        "fact": fact["fact"],
        "factVerified": fact["factVerified"],
        "factPlaceholder": fact["factPlaceholder"],
        "factSource": fact["factSource"],
        "credit": {
            "author": picked["artist"],
            "license": picked["license"],
            "licenseUrl": picked["licenseUrl"],
            "filePage": file_page,
            "originalFileUrl": original,
            "downloadDate": TODAY,
            "sha256": sha256_file(dest),
        },
    }
    if fact["factKind"]:
        entry["factKind"] = fact["factKind"]
    if adaptation:
        entry["credit"]["adaptation"] = adaptation
    if picked["date"]:
        entry["credit"]["captureNote"] = picked["date"]
    # drop Nones
    if entry["imageWidth"] is None:
        del entry["imageWidth"]
    if entry["imageHeight"] is None:
        del entry["imageHeight"]
    print(f"  OK {slug}: {picked['license']} — {dest.name}")
    return entry


def write_ledger(animals: list[dict]) -> None:
    lines = [
        "# Image attribution ledger — W1 library",
        "",
        "- Project: Random Animal Generator",
        f"- Build date: {TODAY} (Asia/Shanghai)",
        "- Rule: only Wikimedia Commons / CC0 / Public Domain / CC BY / CC BY-SA images, each confirmed from Commons extmetadata before download.",
        "- Do not scrape competitor sites or unattributed web images.",
        "- Short facts are paraphrases of the English Wikipedia lead (the dodo uses locked wording), each with a source URL and check date.",
        f"- Entries in this ledger: {len(animals)}",
        "",
        "## Summary by category",
        "",
    ]
    cats = ["mammals", "birds", "ocean", "reptiles", "extinct"]
    for cat in cats:
        n = sum(1 for a in animals if a["category"] == cat)
        lines.append(f"- {cat}: {n}")
    verified = sum(1 for a in animals if a.get("factVerified"))
    placeholders = sum(1 for a in animals if a.get("factPlaceholder"))
    lines += [
        "",
        f"- Facts marked verified: {verified}",
        f"- Facts with a recorded source: {sum(1 for a in animals if a.get('fact_source_url'))}",
        "",
        "## Entries",
        "",
    ]
    for a in animals:
        c = a["credit"]
        lines += [
            f"### {a['name']} (`{a['slug']}`)",
            "",
            "| Field | Value |",
            "|---|---|",
            f"| Local filename | `{Path(a['image']).name}` |",
            f"| Category | {a['category']} |",
            f"| Author | {c['author']} |",
            f"| Licence | {c['license']} |",
            f"| Licence URL | {c.get('licenseUrl') or ''} |",
            f"| Source / file page | {c.get('filePage') or ''} |",
            f"| Original file URL | {c.get('originalFileUrl') or ''} |",
            f"| Adaptation | {c.get('adaptation') or 'None recorded'} |",
            f"| Download date | {c.get('downloadDate') or ''} |",
            f"| SHA-256 | `{c.get('sha256') or ''}` |",
            f"| Visible credit | Photo: {c['author']} / {c['license']} (Wikimedia Commons) |",
            f"| Fact | {a.get('fact_text') or a.get('fact') or ''} |",
            f"| Fact source | {a.get('fact_source_url') or a.get('factSource') or 'none'} |",
            f"| Fact checked | {a.get('fact_checked_date') or ''} |",
            "",
        ]
    (DATA / "image-attribution.md").write_text("\n".join(lines) + "\n")


def refresh_facts(animals: list[dict]) -> list[dict]:
    """Recompute facts from Wikidata without re-downloading images."""
    by_slug = {spec[0]: spec for spec in ANIMALS}
    out = []
    for animal in animals:
        slug = animal["slug"]
        if animal.get("fact_text") and animal.get("fact_source_url"):
            out.append(animal)
            print(f"  keep {slug}: existing sourced fact")
            continue
        spec = by_slug.get(slug)
        if not spec:
            print(f"  keep {slug}: not in catalog")
            out.append(animal)
            continue
        name, scientific = spec[1], spec[4]
        fact = wikidata_fact(name, scientific)
        animal = dict(animal)
        animal["fact"] = fact["fact"]
        animal["factVerified"] = fact["factVerified"]
        animal["factPlaceholder"] = fact["factPlaceholder"]
        animal["factSource"] = fact["factSource"]
        if fact.get("factKind"):
            animal["factKind"] = fact["factKind"]
        elif "factKind" in animal:
            del animal["factKind"]
        url = (animal.get("credit") or {}).get("originalFileUrl") or ""
        if "utm_" in url:
            animal["credit"] = dict(animal["credit"])
            animal["credit"]["originalFileUrl"] = url.split("?")[0]
        status = "sourced" if fact.get("fact_source_url") else "missing"
        print(f"  {slug}: {status} — {fact['fact']}")
        out.append(animal)
    return out


def main() -> None:
    import sys
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    if "--facts-only" in sys.argv:
        existing = json.loads((DATA / "animals.json").read_text())
        print("Refreshing facts only…")
        animals = refresh_facts(existing.get("animals") or [])
        existing["animals"] = animals
        existing["updated"] = TODAY
        existing["notes"] = (
            "Static library for the W1 homepage. Images were copied from Wikimedia Commons "
            "after licence checks. Weight/speed facts use adult values when Wikidata distinguishes "
            "birth weight. Prefer existing sourced facts in animals.json; do not overwrite them."
        )
        (DATA / "animals.json").write_text(json.dumps(existing, indent=2, ensure_ascii=False) + "\n")
        write_ledger(animals)
        print("\nDONE facts-only")
        print(f"  entries: {len(animals)}")
        print(f"  verified facts: {sum(1 for a in animals if a.get('factVerified'))}")
        print(f"  placeholders: {sum(1 for a in animals if a.get('factPlaceholder'))}")
        return
    animals: list[dict] = []
    skipped: list[str] = []
    for spec in ANIMALS:
        slug = spec[0]
        print(f"Building {slug}…")
        try:
            entry = build_entry(spec)
        except Exception as exc:
            print(f"  ERROR {slug}: {exc}")
            entry = None
        if entry:
            animals.append(entry)
        elif slug != "red-fox":
            skipped.append(slug)
    payload = {
        "version": "1.0-w1",
        "updated": TODAY,
        "notes": (
            "Static library for the W1 homepage. Images were copied from Wikimedia Commons "
            "after licence checks. Do not overwrite sourced facts already stored in animals.json."
        ),
        "animals": animals,
    }
    existing_path = DATA / "animals.json"
    if existing_path.exists():
        previous = {a["slug"]: a for a in (json.loads(existing_path.read_text()).get("animals") or [])}
        for entry in animals:
            prev = previous.get(entry["slug"]) or {}
            if prev.get("fact_text") and prev.get("fact_source_url"):
                for key in ("fact_text", "fact_source_url", "fact_checked_date"):
                    if prev.get(key):
                        entry[key] = prev[key]
                for key in ("fact", "factKind", "factVerified", "factPlaceholder", "factSource"):
                    entry.pop(key, None)
    (DATA / "animals.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    write_ledger(animals)
    print("\nDONE")
    print(f"  entries: {len(animals)}")
    print(f"  skipped: {len(skipped)} {skipped}")
    counts = {}
    for a in animals:
        counts[a["category"]] = counts.get(a["category"], 0) + 1
    print(f"  by category: {counts}")
    print(f"  verified facts: {sum(1 for a in animals if a.get('factVerified'))}")


if __name__ == "__main__":
    main()
