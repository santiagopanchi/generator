"""Generate MongoDB shell script for NoSQL Booster from JSON files."""
import json
from pathlib import Path

BASE = Path(__file__).parent

# Merged into every document in mongo_insert.js if missing (same as mongo_update_flags.js)
DEFAULT_DOC_FLAGS = {
    "isAI": True,
    "isExam": False,
    "isFree": False,
    "isNotification": False,
}


def with_default_flags(doc: dict) -> dict:
    out = dict(doc)
    for key, val in DEFAULT_DOC_FLAGS.items():
        if key not in out:
            out[key] = val
    return out


# (file, collection, optional max_docs)
# Reading / writing use base JSON (no _with_audio); spoken skills use generated audio.
FILES = [
    ("script_with_audio.json", "answer_short_question", 100),
    ("script_dictation_with_audio.json", "dictation", None),
    ("script_repeatsentence_with_audio.json", "repeat_sentence", None),
    ("script_retelllecture_with_audio.json", "retell_lecture", None),
    ("script_summarizegroupdiscussion_with_audio.json", "summarise_group_discussion", None),
    ("script_respondtoasituation_with_audio.json", "respond_situation", None),
    ("script_summarizespokentext_with_audio.json", "listeningsummary", None),
    ("script_listening_mcq_single_with_audio.json", "listening_mcq_single", None),
    ("script_listening_mcq_multiple_with_audio.json", "listening_mcq_multiple", None),
    ("script_listening_fib_with_audio.json", "listeningFib", None),
    ("script_select_missing_word_with_audio.json", "selectmissingword", None),
    ("script_highlight_correct_summary_with_audio.json", "highlightcorrectsummary", None),
    ("script_listening_hiw_with_audio.json", "listening_hiw", None),
    ("script_describeimage_with_images.json", "describe_image", None),
    # Reading
    ("script_reading_fib.json", "reading_fib", None),
    ("script_reading_mcq_single.json", "reading_mcq_single", None),
    ("script_reading_mcq_multiple.json", "reading_mcq_multiple", None),
    ("script_reading_reorder.json", "reading_reorder", None),
    ("script_reading_drag_drop.json", "reading_drag_drop", None),
    ("script_readaloud_with_audio.json", "read_aloud", None),
    # Writing
    ("script_writingessay.json", "writing_essay", None),
    ("script_writingsummary.json", "writing_summary", None),
]

FALLBACKS = {
    "answer_short_question": "script.json",
    "read_aloud": "script_readaloud.json",
}
for row in FILES:
    f, c = row[0], row[1]
    if "_with_audio" in f:
        FALLBACKS[c] = f.replace("_with_audio", "")
    elif "_with_images" in f:
        FALLBACKS[c] = f.replace("_with_images", "")


def to_js_value(val):
    """Convert Python value to MongoDB shell JavaScript string."""
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, (int, float)):
        return json.dumps(val)
    if isinstance(val, str):
        # UTF-8 literals in output (no \\uXXXX escapes) for readability in mongo_insert.js
        return json.dumps(val, ensure_ascii=False)
    if isinstance(val, dict):
        if list(val.keys()) == ["$oid"]:
            return f'ObjectId("{val["$oid"]}")'
        parts = [f"{k}: {to_js_value(v)}" for k, v in val.items()]
        return "{" + ", ".join(parts) + "}"
    if isinstance(val, list):
        parts = [to_js_value(v) for v in val]
        return "[" + ", ".join(parts) + "]"
    return "null"


def main():
    out = [
        '// MongoDB script for NoSQL Booster - paste and run',
        '// Use database: db = db.getSiblingDB("pte"); or switch DB first',
        '// Includes: spoken/listening, Describe Image, reading_*, read_aloud, writing_*',
        '// Each doc includes flags if absent in source JSON: isAI=true, isExam=false, isFree=false, isNotification=false',
        '// Regenerate: python generate_mongo_script.py',
        '',
    ]
    for row in FILES:
        if len(row) == 3:
            file, coll, max_docs = row
        else:
            file, coll = row[0], row[1]
            max_docs = None
        path = BASE / file
        if not path.exists():
            path = BASE / FALLBACKS.get(coll, file)
        if not path.exists():
            continue
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            data = [data]
        if max_docs is not None:
            data = data[:max_docs]
        if not data:
            continue
        data = [with_default_flags(d) if isinstance(d, dict) else d for d in data]
        out.append(f'// {coll} ({len(data)} docs)')
        out.append(f'db.getCollection("{coll}").deleteMany({{}});')
        out.append(f'db.getCollection("{coll}").insertMany(')
        out.append(to_js_value(data))
        out.append(');')
        out.append('')
    with open(BASE / "mongo_insert.js", "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"Wrote mongo_insert.js")


if __name__ == "__main__":
    main()
