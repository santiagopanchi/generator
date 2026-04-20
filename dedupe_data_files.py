"""One-time dataset deduplication for local JSON script files.

Keeps the first occurrence of each content signature and removes later duplicates.
Then regenerate SQL snapshot via:
  python3 generate_mongo_script.py && node mongo_to_postgres.js
"""

from __future__ import annotations

import json
from pathlib import Path

from generate_mongo_script import BASE, FILES, FALLBACKS


IGNORED_SIGNATURE_FIELDS = {
    "_id",
    "id",
    "name",
    "audio_path",
    "audio_url",
    "image_path",
    "image_url",
}


def _normalize(value):
    if isinstance(value, dict):
        return {k: _normalize(v) for k, v in sorted(value.items())}
    if isinstance(value, list):
        return [_normalize(v) for v in value]
    return value


def _signature(doc: dict) -> str:
    content = {k: v for k, v in doc.items() if k not in IGNORED_SIGNATURE_FIELDS}
    return json.dumps(_normalize(content), ensure_ascii=False, sort_keys=True)


def _dedupe_file(path: Path) -> tuple[int, int]:
    if not path.exists():
        return 0, 0
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        return 0, 0

    seen: set[str] = set()
    out: list[dict] = []
    removed = 0
    for row in data:
        if not isinstance(row, dict):
            out.append(row)
            continue
        sig = _signature(row)
        if sig in seen:
            removed += 1
            continue
        seen.add(sig)
        out.append(row)

    if removed:
        with path.open("w", encoding="utf-8") as f:
            json.dump(out, f, indent=2, ensure_ascii=False)
    return len(data), removed


def main() -> None:
    targets: set[Path] = set()

    for script_file, collection, _ in FILES:
        p = BASE / script_file
        if p.exists():
            targets.add(p)
        fallback = FALLBACKS.get(collection)
        if fallback:
            fp = BASE / fallback
            if fp.exists():
                targets.add(fp)

    total_removed = 0
    print("Deduping JSON files...\n")
    for p in sorted(targets):
        before, removed = _dedupe_file(p)
        if before == 0:
            continue
        total_removed += removed
        if removed:
            print(f"- {p.name}: removed {removed} duplicates (from {before})")
        else:
            print(f"- {p.name}: no duplicates")

    print(f"\nTotal duplicates removed: {total_removed}")


if __name__ == "__main__":
    main()
