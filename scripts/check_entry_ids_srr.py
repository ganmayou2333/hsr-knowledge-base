#!/usr/bin/env python3
"""Cross-check entity IDs and titles of tracked entries against a local StarRailRes snapshot.

This is a transcription check against one third-party index, not an independent
verification of game facts: many entries were built from the same StarRailRes data.

Input: repository-relative entry paths, one per line, on stdin (for example the
`version` and `old` rows printed by scripts/sample_version_closure.py).
Snapshot: a StarRailRes `index_new/cn` directory, passed with --srr-dir. The snapshot
is not part of this repository and is not copied into it.

Categories per entry:
  match          numeric 实体ID found in an index and the title (without any trailing
                 parenthesised suffix) equals that index's name
  placeholder    the index stores a template name such as {NICKNAME} (protagonist IDs)
  name_mismatch  ID found, but the title differs from every indexed name
  id_not_in_srr  numeric ID not present in the indexes checked (enemies are not indexed here)
  no_numeric_id  the entry has no numeric 实体ID line
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_FILES = [
    "items.json", "light_cones.json", "characters.json", "relics.json",
    "relic_sets.json", "simulated_blessings.json", "simulated_curios.json",
    "simulated_events.json",
]
ID_RE = re.compile(r"实体ID[：:]\s*\|?\s*(\d+)")
SUFFIX_RE = re.compile(r"[（(].*[）)]$")


def load_indexes(srr_dir):
    indexes = {}
    for name in INDEX_FILES:
        data = json.loads((srr_dir / name).read_text(encoding="utf-8"))
        records = data.values() if isinstance(data, dict) else data
        for record in records:
            if not isinstance(record, dict) or "id" not in record:
                continue
            indexes.setdefault(str(record["id"]), []).append(record.get("name", ""))
    return indexes


def classify(path, indexes):
    text = (ROOT / path).read_text(encoding="utf-8")
    match = ID_RE.search(text)
    if not match:
        return "no_numeric_id", None
    entity_id = match.group(1)
    title = SUFFIX_RE.sub("", text.splitlines()[0].lstrip("# ").strip()).strip()
    names = indexes.get(entity_id)
    if not names:
        return "id_not_in_srr", entity_id
    if any("{" in n for n in names):
        return "placeholder", entity_id
    if title in names:
        return "match", entity_id
    return "name_mismatch", f"{entity_id}: title={title!r} index={names!r}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--srr-dir", required=True, type=Path,
                        help="StarRailRes index_new/cn directory")
    args = parser.parse_args()
    indexes = load_indexes(args.srr_dir)
    counts = Counter()
    details = []
    for line in sys.stdin:
        path = line.strip()
        if not path:
            continue
        category, info = classify(path, indexes)
        counts[category] += 1
        if category == "name_mismatch":
            details.append(f"{category}\t{path}\t{info}")
    print("counts\t" + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    for row in details:
        print(row)


if __name__ == "__main__":
    main()
