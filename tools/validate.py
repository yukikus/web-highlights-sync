#!/usr/bin/env python3
"""Structural checks for data.json.

Run before committing a store change:  python tools/validate.py
Exit code 1 means the store breaks an invariant documented in CONTRIBUTING.md.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

STORE = Path(__file__).resolve().parent.parent / "data.json"
SCHEMA = 3
SETTINGS_KEYS = {
    "drawColor",
    "drawOpacity",
    "drawWidth",
    "eraseWholeStroke",
    "lastColor",
    "quickHighlightOn",
}


def check_rev(rev, where: str, errors: list[str]) -> None:
    if not isinstance(rev, list) or len(rev) != 2:
        errors.append(f"{where}: rev must be [counter, deviceId]")
        return
    counter, device = rev
    if not isinstance(counter, int):
        errors.append(f"{where}: rev counter must be int")
    if not isinstance(device, str) or not device:
        errors.append(f"{where}: rev deviceId must be a non-empty string")


def main() -> int:
    store = json.loads(STORE.read_text(encoding="utf-8"))
    errors: list[str] = []

    if store.get("schemaVersion") != SCHEMA:
        errors.append(f"schemaVersion is {store.get('schemaVersion')}, expected {SCHEMA}")

    for name in ("bookmarks", "highlights", "drawings"):
        if not isinstance(store.get(name), list):
            errors.append(f"{name} must be a list")

    for name in ("bookmarks", "highlights", "drawings"):
        ids = [r.get("id") for r in store.get(name, [])]
        dupes = [i for i, n in Counter(ids).items() if n > 1]
        if dupes:
            errors.append(f"{name}: duplicate ids {dupes[:5]}")
        for rec in store.get(name, []):
            where = f"{name}/{rec.get('id')}"
            check_rev(rec.get("rev"), where, errors)
            if not isinstance(rec.get("deleted"), bool):
                errors.append(f"{where}: deleted must be bool")

    for h in store.get("highlights", []):
        where = f"highlights/{h.get('id')}"
        # tombstones keep only id/rev/deleted: a delete must not carry the
        # selection text it erased, so those records are exempt from the
        # payload checks below.
        if h.get("deleted") and set(h) <= {"id", "rev", "deleted"}:
            continue
        for field in ("url", "anchorText", "containerSelector", "color", "title"):
            if not isinstance(h.get(field), str):
                errors.append(f"{where}: {field} must be a string")
        if "anchor" in h and not isinstance(h["anchor"], (dict, str)):
            errors.append(f"{where}: anchor must be an object or string")
        if not isinstance(h.get("occurrenceIndex"), int):
            errors.append(f"{where}: occurrenceIndex must be int")
        if not isinstance(h.get("createdAt"), int):
            errors.append(f"{where}: createdAt must be int (epoch ms)")
        if not isinstance(h.get("note"), str):
            errors.append(f"{where}: note must be a string")

    settings = store.get("settings", {})
    missing = SETTINGS_KEYS - set(settings)
    extra = set(settings) - SETTINGS_KEYS
    if missing:
        errors.append(f"settings: missing keys {sorted(missing)}")
    if extra:
        errors.append(f"settings: unknown keys {sorted(extra)}")
    for key, val in settings.items():
        check_rev(val.get("rev"), f"settings/{key}", errors)
        if "value" not in val:
            errors.append(f"settings/{key}: missing value")

    live = [h for h in store.get("highlights", []) if not h["deleted"]]
    hosts = Counter()
    for h in live:
        try:
            hosts[h["url"].split("/")[2]] += 1
        except IndexError:
            errors.append(f"highlights/{h['id']}: url has no host")

    print(f"schema        v{store.get('schemaVersion')}")
    print(f"highlights    {len(store.get('highlights', []))} ({len(live)} live)")
    print(f"bookmarks     {len(store.get('bookmarks', []))}")
    print(f"drawings      {len(store.get('drawings', []))}")
    print(f"settings      {len(settings)} keys")
    print("hosts         " + ", ".join(f"{k}={v}" for k, v in hosts.most_common()))

    if errors:
        print("\nFAIL")
        for e in errors[:40]:
            print("  - " + e)
        if len(errors) > 40:
            print(f"  … and {len(errors) - 40} more")
        return 1

    print("\nOK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
