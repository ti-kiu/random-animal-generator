#!/usr/bin/env python3
"""One-off: replace striped-skunk placeholder fact with a sourced paraphrase."""
import json
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "data" / "animals.json"
d = json.loads(p.read_text())
for x in d["animals"]:
    if x["slug"] == "striped-skunk":
        x["fact_text"] = (
            "Native to North America, the striped skunk is the best known of the "
            "skunks and can spray its musk up to 10 feet with accuracy."
        )
        x["fact_source_url"] = "https://en.wikipedia.org/wiki/Striped_skunk"
        x["fact_checked_date"] = "2026-12-28"
p.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
check = json.loads(p.read_text())
bad = [x["slug"] for x in check["animals"] if "not been verified" in (x.get("fact_text") or "")]
print("valid json, remaining placeholder facts:", bad)
