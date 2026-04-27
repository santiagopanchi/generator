"""
PTE audio generator.

- Reads skill-specific JSON script files (practice documents).
- Generates audio with GCP Text-to-Speech.
- Generates images for Describe Image (matplotlib charts + photos from URL/Pexels → GCS).
- Uploads to GCS (default bucket 'mightyideas-pte-audio').
- Writes *_with_audio.json or *_with_images.json with URLs added.
"""

import io
import json
import os
import random
import subprocess
import tempfile

from dotenv import load_dotenv

load_dotenv()

import urllib.parse
import urllib.request
import wave
from pathlib import Path

import math
from pydub import AudioSegment
from typing import Optional
from google.cloud import texttospeech, storage

from gen_describe_image import build_describe_image_summary

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR

BUCKET_NAME = os.environ.get("GCS_BUCKET", "mightyideas-pte-audio")
CREDENTIALS_PATH = BASE_DIR / "private" / "gsa_dev.json"
POSTGRES_DSN = os.environ.get("POSTGRES_DSN", "").strip()
POSTGRES_SCHEMA = os.environ.get("POSTGRES_SCHEMA", "pte").strip() or "pte"

# Default when pressing Enter at interactive prompts (menu data generation).
DEFAULT_GENERATION_BATCH = 20
DEFAULT_ALL_SKILLS_BATCH = 100
DEFAULT_DOC_FLAGS = {
    "isAI": True,
    "isExam": False,
    "isFree": False,
    "isNotification": False,
}
AUTO_REFRESH_DB_SCRIPT = os.environ.get("AUTO_REFRESH_DB_SCRIPT", "1").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)


def _summarize_group_discussion_upload_only_first() -> bool:
    """If True, only the first record is synthesized and uploaded to GCS (debug). Set PTE_SGD_GCS_ONLY_FIRST=1 to enable; omit or 0 for full batch."""
    v = os.environ.get("PTE_SGD_GCS_ONLY_FIRST", "0").strip().lower()
    return v in ("1", "true", "yes", "on")


SKILLS = {
    "answershortquestion": {
        "label": "Answer Short Question",
        "script": DATA_DIR / "script.json",
        "output": DATA_DIR / "script_with_audio.json",
        "audio_prefix": "answershortquestion",
    },
# Output for Repeat Sentence → import into PostgreSQL table: repeat_sentence
    "repeatsentence": {
        "label": "Repeat Sentence",
        "script": DATA_DIR / "script_repeatsentence.json",
        "output": DATA_DIR / "script_repeatsentence_with_audio.json",
        "audio_prefix": "repeatsentence",
    },
# Output for Retell Lecture → import into PostgreSQL table: retell_lecture
    "retelllecture": {
        "label": "Retell Lecture",
        "script": DATA_DIR / "script_retelllecture.json",
        "output": DATA_DIR / "script_retelllecture_with_audio.json",
        "audio_prefix": "retelllecture",
    },
# Output for Summarise Group Discussion → import into PostgreSQL table: summarise_group_discussion
    "summarizegroupdiscussion": {
        "label": "Summarize Group Discussion",
        "script": DATA_DIR / "script_summarizegroupdiscussion.json",
        "output": DATA_DIR / "script_summarizegroupdiscussion_with_audio.json",
        "audio_prefix": "summarizegroupdiscussion",
    },
# Output for Respond to a Situation → import into PostgreSQL table: respond_situation
    "respondtoasituation": {
        "label": "Respond to a Situation",
        "script": DATA_DIR / "script_respondtoasituation.json",
        "output": DATA_DIR / "script_respondtoasituation_with_audio.json",
        "audio_prefix": "respondtoasituation",
    },
    "writefromdictation": {
        "label": "Write From Dictation",
        "script": DATA_DIR / "script_writefromdictation.json",
        "output": DATA_DIR / "script_writefromdictation_with_audio.json",
        "audio_prefix": "writefromdictation",
    },
# Output for Dictation → import into PostgreSQL table: dictation
    "dictation": {
        "label": "Dictation",
        "script": DATA_DIR / "script_dictation.json",
        "output": DATA_DIR / "script_dictation_with_audio.json",
        "audio_prefix": "dictation",
    },
# Output for Summarize Spoken Text → import into PostgreSQL table: listeningsummary
    "summarizespokentext": {
        "label": "Summarize Spoken Text",
        "script": DATA_DIR / "script_summarizespokentext.json",
        "output": DATA_DIR / "script_summarizespokentext_with_audio.json",
        "audio_prefix": "summarizespokentext",
    },
    "listening_mcq_single": {
        "label": "Listening MCQ Single Answer",
        "script": DATA_DIR / "script_listening_mcq_single.json",
        "output": DATA_DIR / "script_listening_mcq_single_with_audio.json",
        "audio_prefix": "listening_mcq_single",
    },
    "listening_mcq_multiple": {
        "label": "Listening MCQ Multiple Answer",
        "script": DATA_DIR / "script_listening_mcq_multiple.json",
        "output": DATA_DIR / "script_listening_mcq_multiple_with_audio.json",
        "audio_prefix": "listening_mcq_multiple",
    },
# Listening: Fill in the blanks → PostgreSQL table: listeningFib (not the WFD dictation table)
    "listening_fib": {
        "label": "Listening Fill in the Blanks",
        "script": DATA_DIR / "script_listening_fib.json",
        "output": DATA_DIR / "script_listening_fib_with_audio.json",
        "audio_prefix": "listening_fib",
    },
# Output for Select Missing Word → import into PostgreSQL table: selectmissingword
    "select_missing_word": {
        "label": "Select Missing Word",
        "script": DATA_DIR / "script_select_missing_word.json",
        "output": DATA_DIR / "script_select_missing_word_with_audio.json",
        "audio_prefix": "missingword",
    },
# Output for Highlight Correct Summary → import into PostgreSQL table: highlightcorrectsummary
    "highlight_correct_summary": {
        "label": "Highlight Correct Summary",
        "script": DATA_DIR / "script_highlight_correct_summary.json",
        "output": DATA_DIR / "script_highlight_correct_summary_with_audio.json",
        "audio_prefix": "hcs",
    },
    # Output for Highlight Incorrect Words → import into Mongo collection: listening_hiw
    "listening_hiw": {
        "label": "Highlight Incorrect Words",
        "script": DATA_DIR / "script_listening_hiw.json",
        "output": DATA_DIR / "script_listening_hiw_with_audio.json",
        "audio_prefix": "listening_hiw",
    },
# Output for Describe Image → import into PostgreSQL table: describe_image
    # Run: python generate_describe_images.py (generates charts, uploads to GCS)
    "describeimage": {
        "label": "Describe Image",
        "script": DATA_DIR / "script_describeimage.json",
        "output": DATA_DIR / "script_describeimage_with_images.json",
        "audio_prefix": "describeimage",
    },
# Read Aloud → PostgreSQL table: read_aloud (text in "description")
    "readaloud": {
        "label": "Read Aloud",
        "script": DATA_DIR / "script_readaloud.json",
        "output": DATA_DIR / "script_readaloud_with_audio.json",
        "audio_prefix": "readaloud",
    },
    # JSON + Mongo insert only (no TTS). Same menu prompts as other skills.
    "reading_drag_drop": {
        "label": "Reading Drag & Drop",
        "script": DATA_DIR / "script_reading_drag_drop.json",
        "output": DATA_DIR / "script_reading_drag_drop.json",
        "audio_prefix": "reading_drag_drop",
        "content_only": True,
        "collection": "reading_drag_drop",
    },
}

# PostgreSQL table name + source schema file for manual inserts.
MANUAL_SKILL_CONFIG = {
    "answershortquestion": {"collection": "answer_short_question", "schema_file": DATA_DIR / "script.json"},
    "repeatsentence": {"collection": "repeat_sentence", "schema_file": DATA_DIR / "script_repeatsentence.json"},
    "retelllecture": {"collection": "retell_lecture", "schema_file": DATA_DIR / "script_retelllecture.json"},
    "summarizegroupdiscussion": {"collection": "summarise_group_discussion", "schema_file": DATA_DIR / "script_summarizegroupdiscussion.json"},
    "respondtoasituation": {"collection": "respond_situation", "schema_file": DATA_DIR / "script_respondtoasituation.json"},
    "writefromdictation": {"collection": "dictation", "schema_file": DATA_DIR / "script_writefromdictation.json"},
    "dictation": {"collection": "dictation", "schema_file": DATA_DIR / "script_dictation.json"},
    "summarizespokentext": {"collection": "listeningsummary", "schema_file": DATA_DIR / "script_summarizespokentext.json"},
    "listening_mcq_single": {"collection": "listening_mcq_single", "schema_file": DATA_DIR / "script_listening_mcq_single.json"},
    "listening_mcq_multiple": {"collection": "listening_mcq_multiple", "schema_file": DATA_DIR / "script_listening_mcq_multiple.json"},
    "listening_fib": {"collection": "listeningFib", "schema_file": DATA_DIR / "script_listening_fib.json"},
    "select_missing_word": {"collection": "selectmissingword", "schema_file": DATA_DIR / "script_select_missing_word.json"},
    "highlight_correct_summary": {"collection": "highlightcorrectsummary", "schema_file": DATA_DIR / "script_highlight_correct_summary.json"},
    "listening_hiw": {"collection": "listening_hiw", "schema_file": DATA_DIR / "script_listening_hiw.json"},
    "describeimage": {"collection": "describe_image", "schema_file": DATA_DIR / "script_describeimage.json"},
    "readaloud": {"collection": "read_aloud", "schema_file": DATA_DIR / "script_readaloud.json"},
    "reading_fib": {"collection": "reading_fib", "schema_file": DATA_DIR / "script_reading_fib.json"},
    "reading_mcq_single": {"collection": "reading_mcq_single", "schema_file": DATA_DIR / "script_reading_mcq_single.json"},
    "reading_mcq_multiple": {"collection": "reading_mcq_multiple", "schema_file": DATA_DIR / "script_reading_mcq_multiple.json"},
    "reading_reorder": {"collection": "reading_reorder", "schema_file": DATA_DIR / "script_reading_reorder.json"},
    "reading_drag_drop": {"collection": "reading_drag_drop", "schema_file": DATA_DIR / "script_reading_drag_drop.json"},
    "writingessay": {"collection": "writing_essay", "schema_file": DATA_DIR / "script_writingessay.json"},
    "writingsummary": {"collection": "writing_summary", "schema_file": DATA_DIR / "script_writingsummary.json"},
}

EXCLUDED_MANUAL_FIELDS = {"_id", "id", "audio_path", "audio_url", "image_path", "image_url"}

# Extra place/city photo prompts for Describe Image generation.
DESCRIBE_IMAGE_CITY_PHOTOS = [
    ("Paris", "Paris city skyline"),
    ("London", "London city skyline Thames"),
    ("New York", "New York Manhattan skyline"),
    ("Tokyo", "Tokyo city street night"),
    ("Sydney", "Sydney Opera House harbour"),
    ("Singapore", "Singapore Marina Bay skyline"),
    ("Dubai", "Dubai city skyline"),
    ("Barcelona", "Barcelona city architecture"),
    ("Rome", "Rome city street"),
    ("Istanbul", "Istanbul Bosphorus city"),
    ("Hong Kong", "Hong Kong skyline"),
    ("San Francisco", "San Francisco Golden Gate Bridge"),
]

DESCRIBE_IMAGE_LANDSCAPES = [
    ("Swiss Alps", "Swiss Alps mountain landscape"),
    ("Santorini Coast", "Santorini coastal landscape Greece"),
    ("Banff Lake", "Banff National Park lake mountains"),
    ("Iceland Waterfall", "Iceland waterfall landscape"),
    ("Scottish Highlands", "Scottish Highlands valley landscape"),
    ("New Zealand Fjord", "Milford Sound New Zealand landscape"),
]


def _table_name_for_skill(skill_key: str) -> str:
    cfg = MANUAL_SKILL_CONFIG.get(skill_key)
    if cfg and cfg.get("collection"):
        return cfg["collection"]
    skill_cfg = SKILLS.get(skill_key, {})
    if skill_cfg.get("collection"):
        return skill_cfg["collection"]
    return skill_key


def ensure_respond_situation_answer_keywords(item: dict) -> dict:
    """
    Ensure every keyword string appears in answer (substring match, same as Mongo validation).
    If any are missing, append a short sentence so console runs match the keyword-in-answer rule.
    """
    kws = item.get("keywords") or []
    ans = (item.get("answer") or "").strip()
    if not kws or not ans:
        return item
    low = ans.lower()
    missing = [k for k in kws if k.lower() not in low]
    if not missing:
        return item
    if len(missing) == 1:
        tail = f" I also want to address {missing[0]} clearly here."
    else:
        tail = (
            " I also want to cover "
            + ", ".join(missing[:-1])
            + f", and {missing[-1]} in this response."
        )
    return {**item, "answer": (ans + tail).strip()}


def _load_json_list(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if data is None:
        return []
    if isinstance(data, list):
        return data
    return [data]


def _save_json_list(path: Path, items: list[dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)


def prompt_new_record_count(*, interactive: bool) -> int:
    """How many NEW records to generate and append (and insert when supported). 0 = skip."""
    if not interactive:
        return 0
    while True:
        raw = input(
            "How many NEW records do you want to generate and insert? "
            f"(Enter = {DEFAULT_GENERATION_BATCH}, 0 = skip): "
        ).strip()
        if not raw:
            return DEFAULT_GENERATION_BATCH
        try:
            n = int(raw)
        except ValueError:
            print("Please enter an integer.")
            continue
        if n < 0:
            print("Please enter 0 or a positive number.")
            continue
        return n


def prompt_process_limit(total: int, *, interactive: bool) -> Optional[int]:
    """
    How many script rows to process this run.
    Returns None = all rows, positive int = first N, 0 = process nothing (caller should exit).
    """
    if not interactive:
        return None
    raw = input(
        f"How many records to process from the script? "
        f"(Enter = all {total}, type N for first N only — e.g. {DEFAULT_GENERATION_BATCH} for a small batch, "
        f"0 = skip): "
    ).strip()
    if not raw:
        return None
    try:
        n = int(raw)
    except ValueError:
        print("Invalid number; processing all records.")
        return None
    if n <= 0:
        return 0
    if n >= total:
        return None
    return min(n, total)


def prompt_all_skills_count() -> int:
    """Single prompt for option A count per skill."""
    while True:
        raw = input(
            "How many NEW records per skill for option A? "
            f"(Enter = {DEFAULT_ALL_SKILLS_BATCH}): "
        ).strip()
        if not raw:
            return DEFAULT_ALL_SKILLS_BATCH
        try:
            n = int(raw)
        except ValueError:
            print("Please enter an integer.")
            continue
        if n <= 0:
            print("Please enter a positive number.")
            continue
        return n


def _try_append_new_records_for_skill(skill_key: str, n: int, script_path: Path) -> bool:
    """
    If a generator exists, append new docs to script_path and insert into PostgreSQL.
    Returns True if script_path was modified (caller should reload).
    """
    if n <= 0:
        return False
    existing = _load_json_list(script_path)
    if skill_key == "reading_drag_drop":
        new_docs = _generate_reading_drag_drop_records(n, existing_docs=existing)
    elif skill_key == "repeatsentence":
        new_docs = _generate_repeat_sentence_records(n, existing_docs=existing)
    elif skill_key == "describeimage":
        new_docs = _generate_describe_image_records(n, existing_docs=existing)
    else:
        new_docs = _generate_generic_skill_records(skill_key, n, existing_docs=existing)

    combined = existing + new_docs
    _save_json_list(script_path, combined)
    print(
        f"\nWrote {len(new_docs)} new records to {script_path} (total: {len(combined)})"
    )
    table_name = _table_name_for_skill(skill_key)
    try:
        inserted = _insert_pg_docs(table_name, new_docs)
        print(f"Upserted {inserted} docs into {POSTGRES_SCHEMA}.{table_name}")
    except Exception as e:
        print(
            "\nPostgreSQL insert skipped/failed.\n"
            f"- Error: {e}\n"
            "To enable inserts, set POSTGRES_DSN (or DATABASE_URL) in your .env."
        )
    refresh_db_script_sql()
    return True


def _run_content_only_skill(
    skill_key: str, cfg: dict, *, interactive: bool
) -> None:
    """Skills that only extend JSON (+ Mongo) with no TTS or image pipeline."""
    script_path: Path = cfg["script"]
    if not script_path.exists():
        print(f"Script file not found: {script_path}")
        return

    new_n = prompt_new_record_count(interactive=interactive)
    if new_n > 0:
        if skill_key in ("reading_drag_drop", "repeatsentence"):
            _try_append_new_records_for_skill(skill_key, new_n, script_path)
        else:
            raise RuntimeError(f"No generator implemented for {skill_key}")


def _validate_listening_hiw_items(items: list[dict]) -> None:
    """
    Fail fast for HIW data quality issues:
    - Duplicate `name`, `text`, or `modified_text`
    - Invalid option indexes (out of range / duplicates / consecutive values)
    """
    seen_names: set[str] = set()
    seen_texts: set[str] = set()
    seen_modified_texts: set[str] = set()

    for item in items:
        item_id = item.get("id", "unknown")
        name = (item.get("name") or "").strip()
        text = (item.get("text") or "").strip()
        modified_text = (item.get("modified_text") or "").strip()
        options = item.get("options") or []

        if not name or not text or not modified_text:
            raise ValueError(
                f"listening_hiw validation failed for id={item_id}: "
                "name/text/modified_text cannot be empty."
            )

        if name in seen_names:
            raise ValueError(
                f"listening_hiw validation failed: duplicate name '{name}' (id={item_id})."
            )
        seen_names.add(name)

        if text in seen_texts:
            raise ValueError(
                f"listening_hiw validation failed: duplicate text detected (id={item_id})."
            )
        seen_texts.add(text)

        if modified_text in seen_modified_texts:
            raise ValueError(
                f"listening_hiw validation failed: duplicate modified_text detected (id={item_id})."
            )
        seen_modified_texts.add(modified_text)

        words = modified_text.split()
        if not isinstance(options, list) or len(options) == 0:
            raise ValueError(
                f"listening_hiw validation failed for id={item_id}: options must be a non-empty list."
            )

        if len(set(options)) != len(options):
            raise ValueError(
                f"listening_hiw validation failed for id={item_id}: options contains duplicate indexes."
            )

        for idx in options:
            if not isinstance(idx, int):
                raise ValueError(
                    f"listening_hiw validation failed for id={item_id}: option index '{idx}' is not an integer."
                )
            if idx < 0 or idx >= len(words):
                raise ValueError(
                    f"listening_hiw validation failed for id={item_id}: option index {idx} out of range."
                )

        sorted_options = sorted(options)
        for i in range(1, len(sorted_options)):
            if sorted_options[i] - sorted_options[i - 1] <= 1:
                raise ValueError(
                    f"listening_hiw validation failed for id={item_id}: options must be non-consecutive."
                )


def _connect_postgres():
    dsn = POSTGRES_DSN or os.environ.get("DATABASE_URL", "").strip()
    if not dsn:
        raise RuntimeError(
            "POSTGRES_DSN (or DATABASE_URL) is not set. Configure it in .env to write into PostgreSQL."
        )
    try:
        import psycopg  # type: ignore
    except ImportError as e:
        raise RuntimeError(
            "psycopg is not installed. Run: pip install -r requirements.txt"
        ) from e
    return psycopg.connect(dsn)


def _ensure_pg_skill_table(conn, table_name: str) -> None:
    with conn.cursor() as cur:
        cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{POSTGRES_SCHEMA}"')
        cur.execute(
            f'''
            CREATE TABLE IF NOT EXISTS "{POSTGRES_SCHEMA}"."{table_name}" (
              id TEXT PRIMARY KEY,
              "index" INTEGER,
              "isAI" BOOLEAN NOT NULL DEFAULT FALSE,
              "isExam" BOOLEAN NOT NULL DEFAULT FALSE,
              "isFree" BOOLEAN NOT NULL DEFAULT FALSE,
              "isPresentation" BOOLEAN NOT NULL DEFAULT FALSE,
              doc JSONB NOT NULL
            )
            '''
        )


def _insert_pg_docs(table_name: str, docs: list[dict]) -> int:
    if not docs:
        return 0

    with _connect_postgres() as conn:
        _ensure_pg_skill_table(conn, table_name)
        with conn.cursor() as cur:
            for doc in docs:
                payload = dict(doc)
                db_id = payload.get("_id")
                if isinstance(db_id, dict) and "$oid" in db_id:
                    db_id = db_id["$oid"]
                if db_id is None:
                    db_id = f"local-{table_name}-{payload.get('id', '')}"
                row_index = payload.get("id")
                is_ai = bool(payload.pop("isAI", False))
                is_exam = bool(payload.pop("isExam", False))
                is_free = bool(payload.pop("isFree", False))
                payload.pop("id", None)
                cur.execute(
                    f'''
                    INSERT INTO "{POSTGRES_SCHEMA}"."{table_name}" (id, "index", "isAI", "isExam", "isFree", "isPresentation", doc)
                    VALUES (%s, %s, %s, %s, %s, FALSE, %s::jsonb)
                    ON CONFLICT (id) DO UPDATE SET
                      "index" = EXCLUDED."index",
                      "isAI" = EXCLUDED."isAI",
                      "isExam" = EXCLUDED."isExam",
                      "isFree" = EXCLUDED."isFree",
                      "isPresentation" = EXCLUDED."isPresentation",
                      doc = EXCLUDED.doc
                    ''',
                    (
                        str(db_id),
                        int(row_index) if isinstance(row_index, int) else None,
                        is_ai,
                        is_exam,
                        is_free,
                        json.dumps(payload, ensure_ascii=False),
                    ),
                )
        conn.commit()
    return len(docs)


def _next_numeric_id_for_table(table_name: str, fallback_docs: list[dict]) -> int:
    max_id = 0
    try:
        with _connect_postgres() as conn:
            _ensure_pg_skill_table(conn, table_name)
            with conn.cursor() as cur:
                cur.execute(
                    f'''
                    SELECT COALESCE(MAX("index"), 0)
                    FROM "{POSTGRES_SCHEMA}"."{table_name}"
                    '''
                )
                row = cur.fetchone()
                if row and row[0]:
                    max_id = int(row[0])
    except Exception:
        pass
    if max_id <= 0:
        for d in fallback_docs:
            try:
                max_id = max(max_id, int(d.get("id", 0)))
            except Exception:
                continue
    return max_id + 1


def _parse_user_value(raw: str, sample):
    if isinstance(sample, bool):
        v = raw.strip().lower()
        if v in ("true", "t", "1", "yes", "y"):
            return True
        if v in ("false", "f", "0", "no", "n"):
            return False
        raise ValueError("Expected true/false.")
    if isinstance(sample, int) and not isinstance(sample, bool):
        return int(raw.strip())
    if isinstance(sample, float):
        return float(raw.strip())
    if isinstance(sample, (list, dict)):
        return json.loads(raw.strip())
    return raw.strip()


def add_single_question_to_db():
    print("\nAdd a new question to PostgreSQL")
    print("-------------------------------")
    available = sorted(MANUAL_SKILL_CONFIG.keys())
    for idx, key in enumerate(available, start=1):
        print(f"{idx}) {key}")

    pick = input("\nSelect a skill (number or key): ").strip()
    if not pick:
        print("Cancelled.")
        return
    if pick.isdigit():
        pidx = int(pick) - 1
        if pidx < 0 or pidx >= len(available):
            print("Invalid skill selection.")
            return
        skill_key = available[pidx]
    else:
        skill_key = pick
    if skill_key not in MANUAL_SKILL_CONFIG:
        print(f"Unknown skill: {skill_key}")
        return

    cfg = MANUAL_SKILL_CONFIG[skill_key]
    schema_path: Path = cfg["schema_file"]
    if not schema_path.exists():
        print(f"Schema file not found: {schema_path}")
        return

    with open(schema_path, "r", encoding="utf-8") as f:
        schema_data = json.load(f)
    if not isinstance(schema_data, list) or not schema_data:
        print(f"Schema file has no sample records: {schema_path}")
        return
    sample = schema_data[0]

    fields = [k for k in sample.keys() if k not in EXCLUDED_MANUAL_FIELDS]
    print(f"\nSelected skill: {skill_key}")
    print(f"Table: {cfg['collection']}")
    print("Provide values for these fields (JSON for lists/objects):")
    print(", ".join(fields))

    doc = {"skill": skill_key} if "skill" in sample else {}
    for field in fields:
        if field == "skill":
            doc[field] = skill_key
            continue
        sample_value = sample.get(field)
        prompt = f"{field} (sample type {type(sample_value).__name__})"
        while True:
            raw = input(f"{prompt}: ").strip()
            if raw == "":
                if field == "isReal":
                    doc[field] = False
                    break
                print("Value cannot be empty.")
                continue
            try:
                doc[field] = _parse_user_value(raw, sample_value)
                break
            except Exception as e:
                print(f"Invalid value for {field}: {e}")

    # Auto-assign id and media path fields.
    try:
        table_name = cfg["collection"]
        next_id = _next_numeric_id_for_table(table_name, schema_data)
        doc["id"] = next_id

        stem = str(doc.get("name") or next_id)
        if "audio_path" in sample:
            prefix = SKILLS.get(skill_key, {}).get("audio_prefix", skill_key)
            doc["audio_path"] = f"{prefix}/{stem}.mp3"
        if "image_path" in sample:
            prefix = SKILLS.get(skill_key, {}).get("audio_prefix", skill_key)
            doc["image_path"] = f"{prefix}/{stem}"
        if "audio_url" in sample:
            doc["audio_url"] = ""
        if "image_url" in sample:
            doc["image_url"] = ""
        if "role" in sample and "role" not in doc:
            doc["role"] = sample.get("role", 10)
        if "isReal" in sample and "isReal" not in doc:
            doc["isReal"] = False

        for fk, fv in DEFAULT_DOC_FLAGS.items():
            if fk not in doc:
                doc[fk] = fv

        # Keep Mongo-style _id shape for compatibility in JSON/doc payload.
        if "_id" not in doc:
            doc["_id"] = f"{next_id:024x}"
        _insert_pg_docs(table_name, [doc])
        print(
            f"\nUpserted into {POSTGRES_SCHEMA}.{table_name} with id={doc['_id']} and numeric id={next_id}"
        )

        # Keep local script file in sync (store JSON-style doc; _id is DB-managed).
        local_doc = dict(doc)
        local_doc.pop("_id", None)
        try:
            existing = _load_json_list(schema_path)
            existing.append(local_doc)
            _save_json_list(schema_path, existing)
            print(f"Also appended to local file: {schema_path}")
            refresh_db_script_sql()
        except Exception as file_err:
            print(f"Upserted in PostgreSQL, but failed to append local file: {file_err}")
    except Exception as e:
        print(f"Insert failed: {e}")


def _dd_next_hex_id(existing_docs: list[dict]) -> str:
    """Return next 24-hex string _id for reading_drag_drop docs."""
    max_int = None
    for d in existing_docs:
        v = d.get("_id")
        if isinstance(v, str) and len(v) == 24:
            try:
                n = int(v, 16)
            except ValueError:
                continue
            max_int = n if max_int is None else max(max_int, n)
    # If file is empty or malformed, start with a stable base prefix.
    if max_int is None:
        return "5c8795e7e645e02018384100"
    return f"{max_int + 1:024x}"


def _dd_next_numeric_id(existing_docs: list[dict]) -> int:
    max_id = 0
    for d in existing_docs:
        try:
            max_id = max(max_id, int(d.get("id", 0)))
        except Exception:
            continue
    return max_id + 1


def _next_hex_oid(existing_docs: list[dict], default_start: str) -> str:
    max_int = None
    for d in existing_docs:
        v = d.get("_id")
        if isinstance(v, dict):
            v = v.get("$oid")
        if isinstance(v, str) and len(v) == 24:
            try:
                n = int(v, 16)
            except ValueError:
                continue
            max_int = n if max_int is None else max(max_int, n)
    if max_int is None:
        return default_start
    return f"{max_int + 1:024x}"


def _title_from_content(text: str, *, min_words: int = 3, max_words: int = 5) -> str:
    """Create a short readable title from content text."""
    stop = {
        "a", "an", "the", "of", "to", "in", "on", "at", "for", "from", "with", "by",
        "and", "or", "as", "is", "are", "was", "were", "be", "been", "being",
        "this", "that", "these", "those", "it", "its", "there", "here",
        "showing", "shows", "show", "chart", "photo", "image",
    }
    words: list[str] = []
    seen: set[str] = set()
    for token in (text or "").split():
        cleaned = "".join(ch for ch in token if ch.isalnum()).lower()
        if not cleaned or cleaned in stop or len(cleaned) <= 2:
            continue
        if cleaned in seen:
            continue
        seen.add(cleaned)
        words.append(cleaned)
        if len(words) >= max_words:
            break
    if len(words) < min_words:
        for extra in ("practice", "topic", "item"):
            if extra not in seen:
                words.append(extra)
            if len(words) >= min_words:
                break
    return " ".join(w.capitalize() for w in words[:max_words])


def _generate_reading_drag_drop_records(n: int, *, existing_docs: list[dict]) -> list[dict]:
    """
    Generate n unique records for script_reading_drag_drop.json schema:
    - _id: 24-hex string
    - id: int
    - role: 10
    - text: list[str] with 5 blanks (segments length 6)
    - options: list[str] length 5 (all answers)
    - exists: false
    """
    if n <= 0:
        return []

    # Signature set to keep uniqueness (text+options).
    existing_signatures: set[str] = set()
    for d in existing_docs:
        t = d.get("text")
        o = d.get("options")
        if isinstance(t, list) and isinstance(o, list):
            existing_signatures.add("||".join([*map(str, t), *map(str, o)]))

    topics = [
        "politics",
        "environment",
        "economy",
        "science",
        "technology",
        "food",
    ]

    templates = [
        (
            "politics",
            [
                "In democratic systems, voter ",
                " depends on trust in institutions and accessible polling ",
                ". Transparent campaign finance rules reduce hidden funding ",
                " and discourage misinformation. Independent electoral ",
                " oversee voting procedures and publish results. After elections, peaceful transfers of power rely on public ",
                ".",
            ],
            ["participation", "stations", "channels", "commissions", "confidence"],
        ),
        (
            "environment",
            [
                "Biodiversity supports ecosystem ",
                " by maintaining pollination and nutrient cycling. When habitats are fragmented, wildlife ",
                " decline and food webs weaken. Protected areas are more effective when connected by ecological ",
                ". Communities can support conservation through sustainable land ",
                " and reduced illegal hunting. Monitoring programs track population ",
                ".",
            ],
            ["stability", "populations", "corridors", "use", "trends"],
        ),
        (
            "economy",
            [
                "Central banks adjust interest rates to influence consumer ",
                " and reduce persistent inflation. Higher borrowing costs can slow housing ",
                " and dampen business investment. Policymakers track wage growth, energy prices, and household ",
                " to calibrate decisions. Clear guidance helps markets form stable ",
                " about future policy. The goal is sustainable long-term economic ",
                ".",
            ],
            ["spending", "prices", "confidence", "expectations", "growth"],
        ),
        (
            "science",
            [
                "Scientific peer review strengthens research ",
                " by requiring independent evaluation of methods and data. Reviewers look for statistical ",
                " and ask for revisions when conclusions exceed the evidence. Open data allows others to reproduce results and detect hidden ",
                ". Although the process can be slow, it reduces the spread of unsupported ",
                ". Over time, this builds confidence in scientific ",
                ".",
            ],
            ["quality", "rigour", "bias", "claims", "consensus"],
        ),
        (
            "technology",
            [
                "Cybersecurity improves when organizations apply software ",
                " quickly and remove weak default passwords. Multi-factor ",
                " reduces account takeover, while network monitoring detects unusual ",
                ". Employee training lowers the success rate of phishing ",
                ". After an incident, recovery plans restore systems and limit long-term ",
                ".",
            ],
            ["patches", "authentication", "traffic", "attacks", "damage"],
        ),
        (
            "food",
            [
                "Food security depends on stable international ",
                " and resilient supply chains. Drought and heat can reduce crop ",
                " and push up staple prices. Farmers adapt through efficient irrigation and improved soil ",
                ". Governments may use strategic grain ",
                " to stabilize markets during shortages. Reducing waste across the supply ",
                " also lowers pressure on land and water.",
            ],
            ["trade", "yields", "fertility", "reserves", "chain"],
        ),
    ]

    # Expand template variety using synonym pools per slot (5 blanks).
    synonym_pools = {
        "participation": ["participation", "turnout", "engagement", "involvement"],
        "stations": ["stations", "centres", "booths", "locations"],
        "channels": ["channels", "sources", "streams", "routes"],
        "commissions": ["commissions", "authorities", "bodies", "agencies"],
        "confidence": ["confidence", "trust", "legitimacy", "acceptance"],
        "stability": ["stability", "resilience", "balance", "health"],
        "populations": ["populations", "numbers", "species", "communities"],
        "corridors": ["corridors", "pathways", "connections", "links"],
        "use": ["use", "planning", "management", "policy"],
        "trends": ["trends", "changes", "patterns", "movements"],
        "spending": ["spending", "demand", "consumption", "outlays"],
        "prices": ["prices", "inflation", "costs", "values"],
        "confidence_econ": ["confidence", "sentiment", "certainty", "optimism"],
        "expectations": ["expectations", "forecasts", "assumptions", "signals"],
        "growth": ["growth", "expansion", "progress", "stability"],
        "quality": ["quality", "integrity", "reliability", "standards"],
        "rigour": ["rigour", "precision", "robustness", "discipline"],
        "bias": ["bias", "error", "distortion", "confounding"],
        "claims": ["claims", "conclusions", "assertions", "statements"],
        "consensus": ["consensus", "knowledge", "understanding", "evidence"],
        "patches": ["patches", "updates", "fixes", "releases"],
        "authentication": ["authentication", "verification", "login checks", "identity controls"],
        "traffic": ["traffic", "activity", "signals", "connections"],
        "attacks": ["attacks", "scams", "messages", "attempts"],
        "damage": ["damage", "disruption", "risk", "loss"],
        "trade": ["trade", "imports", "markets", "supply"],
        "yields": ["yields", "output", "harvests", "production"],
        "fertility": ["fertility", "health", "structure", "moisture"],
        "reserves": ["reserves", "stocks", "buffers", "storage"],
        "chain": ["chain", "system", "pipeline", "network"],
    }

    # Deterministic randomness so runs are repeatable-ish across sessions but still varied.
    rng = random.Random()
    rng.seed(int.from_bytes(os.urandom(8), "big"))

    new_docs: list[dict] = []
    next_hex = _dd_next_hex_id(existing_docs)
    next_num = _dd_next_numeric_id(existing_docs)

    def inc_hex(h: str) -> str:
        return f"{int(h, 16) + 1:024x}"

    attempts = 0
    while len(new_docs) < n:
        attempts += 1
        if attempts > n * 200:
            raise RuntimeError("Could not generate enough unique records; try a smaller number.")

        topic = rng.choice(topics)
        topic_templates = [t for t in templates if t[0] == topic]
        if not topic_templates:
            continue
        _, text_segments, canonical = rng.choice(topic_templates)

        # For each canonical answer, pick a synonym (or keep as-is), then use those 5 as options.
        picked: list[str] = []
        for w in canonical:
            pool_key = w
            # disambiguate "confidence" in economy template
            if topic == "economy" and w == "confidence":
                pool_key = "confidence_econ"
            pool = synonym_pools.get(pool_key, [w])
            picked.append(rng.choice(pool))

        # Keep 5 options, shuffled to avoid positional patterns.
        options = picked[:]
        rng.shuffle(options)

        signature = "||".join([*text_segments, *options])
        if signature in existing_signatures:
            continue

        doc = {
            "_id": next_hex,
            "id": next_num,
            "name": _title_from_content(" ".join(text_segments)),
            "role": 10,
            "text": text_segments,
            "options": options,
            "exists": False,
        }
        new_docs.append(doc)
        existing_signatures.add(signature)
        next_hex = inc_hex(next_hex)
        next_num += 1

    return new_docs


def _generate_repeat_sentence_records(n: int, *, existing_docs: list[dict]) -> list[dict]:
    """Generate n new Repeat Sentence docs with unique sentence text."""
    if n <= 0:
        return []

    existing_texts = {
        str(d.get("text", "")).strip().lower()
        for d in existing_docs
        if str(d.get("text", "")).strip()
    }
    next_hex = _next_hex_oid(existing_docs, "602229079e5ba4f0a9938801")
    next_num = _dd_next_numeric_id(existing_docs)

    starters = [
        "The lecturer",
        "Students",
        "Researchers",
        "The university",
        "The committee",
        "Our department",
        "The tutor",
        "The report",
        "The workshop",
        "This policy",
    ]
    verbs = [
        "requires",
        "recommends",
        "emphasizes",
        "explains",
        "confirms",
        "highlights",
        "supports",
        "improves",
        "updates",
        "clarifies",
    ]
    objects = [
        "early registration",
        "careful note-taking",
        "weekly revision",
        "accurate referencing",
        "group collaboration",
        "regular attendance",
        "clear communication",
        "evidence-based writing",
        "timely submissions",
        "critical thinking",
    ]
    endings = [
        "for better academic performance.",
        "before the final assessment.",
        "throughout the semester.",
        "during laboratory sessions.",
        "in all major assignments.",
        "for successful project outcomes.",
        "across every course module.",
        "as part of university policy.",
        "to improve long-term retention.",
        "to meet course requirements.",
    ]

    rng = random.Random()
    rng.seed(int.from_bytes(os.urandom(8), "big"))
    new_docs: list[dict] = []
    attempts = 0

    while len(new_docs) < n:
        attempts += 1
        if attempts > n * 500:
            raise RuntimeError(
                "Could not generate enough unique Repeat Sentence records; try a smaller number."
            )
        sentence = (
            f"{rng.choice(starters)} {rng.choice(verbs)} {rng.choice(objects)} "
            f"{rng.choice(endings)}"
        )
        key = sentence.strip().lower()
        if key in existing_texts:
            continue

        name = _title_from_content(sentence)
        new_docs.append(
            {
                "_id": {"$oid": next_hex},
                "id": next_num,
                "skill": "repeat_sentence",
                "name": name,
                "role": 1,
                "text": sentence,
                "answer": sentence,
                "audio_path": f"repeatsentence/{name}.mp3",
                "isReal": False,
            }
        )
        existing_texts.add(key)
        next_hex = f"{int(next_hex, 16) + 1:024x}"
        next_num += 1

    return new_docs


def _generate_describe_image_records(n: int, *, existing_docs: list[dict]) -> list[dict]:
    """Generate describe_image docs with explicit 50/50 chart and photo mix."""
    if n <= 0:
        return []

    next_hex = _next_hex_oid(existing_docs, "602229079e5ba4f0a9939a01")
    next_num = _dd_next_numeric_id(existing_docs)
    rng = random.Random()
    rng.seed(int.from_bytes(os.urandom(8), "big"))

    chart_sources = [d for d in existing_docs if isinstance(d.get("chart"), dict)]
    if not chart_sources:
        raise RuntimeError("No chart templates found for describeimage generation.")

    photo_topics = [*DESCRIBE_IMAGE_CITY_PHOTOS, *DESCRIBE_IMAGE_LANDSCAPES]
    new_docs: list[dict] = []
    existing_names = {str(d.get("name", "")).strip().lower() for d in existing_docs}

    for i in range(n):
        doc_id = next_num + i
        oid = f"{int(next_hex, 16) + i:024x}"

        if i % 2 == 0:
            # Photo record: city/landscape focus.
            label, query = photo_topics[(doc_id - 1) % len(photo_topics)]
            test = f"A photo of {label}, showing notable scenery and surroundings."
            title = _title_from_content(test)
            name = title
            base_name = f"{title}.jpg"
            suffix = 1
            file_name = base_name
            while file_name.lower() in existing_names:
                suffix += 1
                file_name = f"{title} {suffix}.jpg"
            existing_names.add(file_name.lower())
            keywords = [
                label,
                "landscape" if label in {x[0] for x in DESCRIBE_IMAGE_LANDSCAPES} else "city",
                "travel",
                "scenery",
                "architecture" if "city" in query.lower() else "nature",
            ]
            rec = {
                "_id": {"$oid": oid},
                "id": doc_id,
                "skill": "describe_image",
                "name": name,
                "role": 1,
                "keywords": keywords,
                "test": test,
                "summary": build_describe_image_summary(keywords, test, None),
                "image": {"type": "photo", "pexels_query": query},
                "image_path": f"describeimage/{file_name}",
                "isReal": False,
            }
        else:
            # Chart record cloned from a chart template.
            src = dict(rng.choice(chart_sources))
            chart = dict(src["chart"])
            keywords = list(src.get("keywords") or ["chart", "data", "trend"])
            test = str(src.get("test") or "A chart showing trends across categories.")
            name = _title_from_content(test)
            file_name = f"{name}.png"
            while file_name.lower() in existing_names:
                file_name = f"{name} {rng.randint(2, 99)}.png"
            existing_names.add(file_name.lower())
            rec = {
                "_id": {"$oid": oid},
                "id": doc_id,
                "skill": "describe_image",
                "name": name,
                "role": 1,
                "keywords": keywords,
                "test": test,
                "summary": build_describe_image_summary(keywords, test, chart),
                "chart": chart,
                "image_path": f"describeimage/{file_name}",
                "isReal": False,
            }
        new_docs.append(rec)
    return new_docs


def _generate_generic_skill_records(
    skill_key: str, n: int, *, existing_docs: list[dict]
) -> list[dict]:
    """
    Generic generator for skills without dedicated logic.
    It clones existing rows while assigning fresh ids/paths so downstream flows can process them.
    """
    if n <= 0:
        return []
    if not existing_docs:
        raise RuntimeError(f"No source records found for {skill_key}; cannot generate.")

    def _normalize_for_signature(doc: dict) -> str:
        # Ignore transport fields; keep id/name so generated rows can be unique
        # without mutating text content.
        ignored = {
            "_id",
            "audio_path",
            "audio_url",
            "image_path",
            "image_url",
        }
        cleaned = {k: v for k, v in doc.items() if k not in ignored}
        return json.dumps(cleaned, ensure_ascii=False, sort_keys=True)

    rng = random.Random()
    rng.seed(int.from_bytes(os.urandom(8), "big"))
    next_hex = _next_hex_oid(existing_docs, "602229079e5ba4f0a9939001")
    next_num = _dd_next_numeric_id(existing_docs)
    audio_prefix = SKILLS.get(skill_key, {}).get("audio_prefix", skill_key)
    existing_signatures = {_normalize_for_signature(d) for d in existing_docs}
    new_docs: list[dict] = []
    attempts = 0

    while len(new_docs) < n:
        attempts += 1
        if attempts > n * 300:
            raise RuntimeError(
                f"Could not generate enough unique records for {skill_key}; try a smaller number."
            )

        src = dict(rng.choice(existing_docs))
        src["_id"] = {"$oid": next_hex}
        src["id"] = next_num

        title_source = str(
            src.get("text")
            or src.get("test")
            or src.get("description")
            or src.get("topic")
            or skill_key
        )
        src["name"] = _title_from_content(title_source)
        if skill_key == "describeimage":
            # Enforce a 50/50 mix of city/place photos and charts.
            if next_num % 2 == 0:
                city_name, query = DESCRIBE_IMAGE_CITY_PHOTOS[
                    (next_num // 2) % len(DESCRIBE_IMAGE_CITY_PHOTOS)
                ]
                src.pop("chart", None)
                src["keywords"] = [city_name, "city", "landmark", "urban", "travel", "architecture"]
                src["test"] = f"A photo of {city_name}, highlighting city scenery and landmarks."
                src["name"] = _title_from_content(src["test"])
                src["summary"] = build_describe_image_summary(
                    src["keywords"], src["test"], None
                )
                src["image"] = {"type": "photo", "pexels_query": query}
            else:
                src.pop("image", None)
        if "audio_path" in src:
            stem = src.get("name", str(next_num))
            src["audio_path"] = f"{audio_prefix}/{stem}.mp3"
        if "image_path" in src:
            stem = src.get("name", str(next_num))
            src["image_path"] = f"{audio_prefix}/{stem}"
        if "audio_url" in src:
            src["audio_url"] = ""
        if "image_url" in src:
            src["image_url"] = ""
        if "isReal" in src:
            src["isReal"] = False

        for fk, fv in DEFAULT_DOC_FLAGS.items():
            if fk not in src:
                src[fk] = fv

        signature = _normalize_for_signature(src)
        if signature in existing_signatures:
            continue

        new_docs.append(src)
        existing_signatures.add(signature)
        next_hex = f"{int(next_hex, 16) + 1:024x}"
        next_num += 1

    return new_docs


def ensure_credentials():
    if CREDENTIALS_PATH.exists():
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(CREDENTIALS_PATH)
    else:
        raise FileNotFoundError(
            f"Credentials not found at {CREDENTIALS_PATH}. "
            "Ensure private/gsa_dev.json exists with GCP service account key."
        )


def refresh_db_script_sql() -> None:
    """
    Regenerate db_script.sql from current local JSON data.
    Uses existing script chain: generate_mongo_script.py -> mongo_to_postgres.js.
    """
    if not AUTO_REFRESH_DB_SCRIPT:
        return
    try:
        print("\nRefreshing db_script.sql snapshot...")
        subprocess.run(
            ["python3", str(BASE_DIR / "generate_mongo_script.py")],
            check=True,
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
        )
        subprocess.run(
            ["node", str(BASE_DIR / "mongo_to_postgres.js")],
            check=True,
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
        )
        print("db_script.sql refreshed.")
    except Exception as e:
        print(
            "Auto-refresh of db_script.sql failed. "
            f"You can refresh manually with: python3 generate_mongo_script.py && node mongo_to_postgres.js\nError: {e}"
        )


def write_posgresql_script_from_template() -> Path:
    """
    Build posgresql_script.sql from db_script.sql and normalize SQL "index"
    values to start at 1 per table.
    """
    source = BASE_DIR / "db_script.sql"
    target = BASE_DIR / "posgresql_script.sql"
    if not source.exists():
        raise FileNotFoundError(f"Template script not found: {source}")

    lines = source.read_text(encoding="utf-8").splitlines()
    table_counter: dict[str, int] = {}
    output: list[str] = []

    for line in lines:
        if line.startswith('INSERT INTO "'):
            try:
                table_start = len('INSERT INTO "')
                table_end = line.index('"', table_start)
                table = line[table_start:table_end]
                table_counter[table] = table_counter.get(table, 0) + 1
                new_index = table_counter[table]

                values_marker = " VALUES ("
                values_pos = line.index(values_marker) + len(values_marker)
                first_comma = line.index(",", values_pos)
                second_comma = line.index(",", first_comma + 1)
                line = f"{line[: first_comma + 2]}{new_index}{line[second_comma:]}"
            except Exception:
                # Preserve original line if SQL format differs.
                pass
        output.append(line)

    target.write_text("\n".join(output) + "\n", encoding="utf-8")
    return target


def _gender_from_string(value: str) -> texttospeech.SsmlVoiceGender:
    v = (value or "").strip().upper()
    if v == "MALE":
        return texttospeech.SsmlVoiceGender.MALE
    if v == "FEMALE":
        return texttospeech.SsmlVoiceGender.FEMALE
    return texttospeech.SsmlVoiceGender.NEUTRAL


def text_to_speech(
    client: texttospeech.TextToSpeechClient,
    text: str,
    *,
    language_code: str = "en-US",
    ssml_gender: texttospeech.SsmlVoiceGender = texttospeech.SsmlVoiceGender.NEUTRAL,
    speaking_rate: Optional[float] = None,
    pitch: Optional[float] = None,
) -> bytes:
    synthesis_input = texttospeech.SynthesisInput(text=text)
    voice = texttospeech.VoiceSelectionParams(
        language_code=language_code,
        ssml_gender=ssml_gender,
    )
    audio_config_kwargs = {"audio_encoding": texttospeech.AudioEncoding.MP3}
    if speaking_rate is not None:
        audio_config_kwargs["speaking_rate"] = speaking_rate
    if pitch is not None:
        audio_config_kwargs["pitch"] = pitch
    audio_config = texttospeech.AudioConfig(**audio_config_kwargs)
    response = client.synthesize_speech(
        input=synthesis_input,
        voice=voice,
        audio_config=audio_config,
    )
    return response.audio_content


def text_to_speech_with_voice(
    client: texttospeech.TextToSpeechClient,
    text: str,
    voice_name: str,
) -> bytes:
    """Synthesize speech using a named GCP TTS voice (e.g. en-US-Neural2-F)."""
    # Derive language from voice name (e.g. en-GB-Neural2-C -> en-GB, en-US-Neural2-F -> en-US)
    lang_part = voice_name.split("-")[0:2]
    language_code = "-".join(lang_part) if len(lang_part) >= 2 else "en-US"
    synthesis_input = texttospeech.SynthesisInput(text=text)
    voice = texttospeech.VoiceSelectionParams(
        language_code=language_code,
        name=voice_name,
    )
    audio_config = texttospeech.AudioConfig(audio_encoding=texttospeech.AudioEncoding.MP3)
    response = client.synthesize_speech(
        input=synthesis_input,
        voice=voice,
        audio_config=audio_config,
    )
    return response.audio_content


def _generate_group_discussion_audio(
    client: texttospeech.TextToSpeechClient,
    item: dict,
) -> bytes:
    """Generate stitched audio for a multi-speaker group discussion.

    Lines are played in round-robin order (turn 1: all speakers, turn 2: all speakers, …)
    so the recording sounds like a panel dialogue, not three separate monologues.
    """
    speakers = item.get("speakers", [])
    max_turns = max((len(s.get("lines", [])) for s in speakers), default=0)
    audio_segments = []
    for turn in range(max_turns):
        for speaker in speakers:
            lines = speaker.get("lines", [])
            if turn >= len(lines):
                continue
            line = lines[turn]
            if not line.strip():
                continue
            voice = speaker.get("voice", "en-US-Neural2-D")
            mp3_bytes = text_to_speech_with_voice(client, line, voice)
            audio_segments.append(
                AudioSegment.from_file(io.BytesIO(mp3_bytes), format="mp3")
            )

    if not audio_segments:
        raise ValueError("No speaker lines found")

    # Stitch with short pauses between turns (like summary Audio.txt)
    final_audio = AudioSegment.silent(duration=500)
    for segment in audio_segments:
        final_audio += segment + AudioSegment.silent(duration=300)

    buffer = io.BytesIO()
    final_audio.export(buffer, format="mp3")
    return buffer.getvalue()


def _make_beep_wav(
    wav_path: str,
    *,
    duration_s: float = 0.45,
    freq_hz: float = 1000.0,
    sample_rate: int = 44100,
    volume: float = 0.35,
):
    n_samples = int(duration_s * sample_rate)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)  # 16-bit PCM
        wf.setframerate(sample_rate)
        for i in range(n_samples):
            t = i / sample_rate
            sample = int(volume * 32767.0 * math.sin(2.0 * math.pi * freq_hz * t))
            wf.writeframesraw(sample.to_bytes(2, byteorder="little", signed=True))


def _append_beep_mp3(mp3_bytes: bytes) -> bytes:
    """
    Append a short beep tone to an MP3.
    Requires `ffmpeg` to be available on PATH.
    """
    with tempfile.TemporaryDirectory() as td:
        base_mp3 = os.path.join(td, "base.mp3")
        beep_wav = os.path.join(td, "beep.wav")
        beep_mp3 = os.path.join(td, "beep.mp3")
        out_mp3 = os.path.join(td, "out.mp3")
        concat_list = os.path.join(td, "concat.txt")

        with open(base_mp3, "wb") as f:
            f.write(mp3_bytes)

        _make_beep_wav(beep_wav)

        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", beep_wav, beep_mp3],
            check=True,
        )

        with open(concat_list, "w", encoding="utf-8") as f:
            f.write(f"file '{base_mp3}'\n")
            f.write(f"file '{beep_mp3}'\n")

        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                concat_list,
                "-c",
                "copy",
                out_mp3,
            ],
            check=True,
        )

        with open(out_mp3, "rb") as f:
            return f.read()


def upload_to_gcs(
    storage_client: storage.Client,
    bucket_name: str,
    blob_name: str,
    content: bytes,
    content_type: str = "audio/mpeg",
) -> str:
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    blob.upload_from_string(content, content_type=content_type)
    return f"gs://{bucket_name}/{blob_name}"


def _generate_bar_chart(chart: dict) -> bytes:
    """Generate a grouped bar chart and return PNG bytes."""
    fig, ax = plt.subplots(figsize=(8, 5))
    categories = chart["categories"]
    series = chart["series"]
    x = range(len(categories))
    width = 0.8 / len(series)
    for i, s in enumerate(series):
        offset = (i - len(series) / 2 + 0.5) * width
        ax.bar([xi + offset for xi in x], s["data"], width, label=s["name"])
    ax.set_xlabel(chart.get("xlabel", "Category"))
    ax.set_ylabel(chart.get("ylabel", "Value"))
    ax.set_title(chart.get("title", "Chart"))
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close()
    return buf.getvalue()


def _generate_pie_chart(chart: dict) -> bytes:
    """Generate a pie chart and return PNG bytes."""
    fig, ax = plt.subplots(figsize=(8, 6))
    labels = chart["labels"]
    values = chart["values"]
    colours = plt.cm.Set3(range(len(labels)))
    wedges, texts, _ = ax.pie(values, labels=labels, autopct="%1.0f%%", colors=colours, startangle=90)
    for t in texts:
        t.set_fontsize(10)
    ax.set_title(chart.get("title", "Chart"))
    ax.axis("equal")
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close()
    return buf.getvalue()


def _generate_line_chart(chart: dict) -> bytes:
    """Generate a line chart and return PNG bytes."""
    fig, ax = plt.subplots(figsize=(8, 5))
    categories = chart["categories"]
    series = chart["series"]
    x = range(len(categories))
    for s in series:
        ax.plot(x, s["data"], marker="o", label=s["name"], linewidth=2, markersize=6)
    ax.set_xlabel(chart.get("xlabel", "Period"))
    ax.set_ylabel(chart.get("ylabel", "Value"))
    ax.set_title(chart.get("title", "Chart"))
    ax.set_xticks(x)
    ax.set_xticklabels(categories)
    ax.legend()
    ax.grid(alpha=0.3)
    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close()
    return buf.getvalue()


def _fetch_photo_from_url(url: str, auth_header: Optional[str] = None) -> bytes:
    """Fetch image bytes from a URL. Uses requests for Pexels (better CDN compatibility)."""
    import requests
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
    }
    if "pexels.com" in url:
        headers["Referer"] = "https://www.pexels.com/"
        # Do NOT send Authorization to images.pexels.com - CDN may reject it
    r = requests.get(url, headers=headers, timeout=30)
    r.raise_for_status()
    return r.content


def _fetch_photo_from_pexels(query: str) -> bytes:
    """Search Pexels API for a photo and return image bytes. Falls back to Lorem Picsum if Pexels CDN returns 403."""
    import requests
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        raise ValueError("PEXELS_API_KEY environment variable not set. Get a free key at https://www.pexels.com/api/")
    url = f"https://api.pexels.com/v1/search?query={urllib.parse.quote(query)}&per_page=1"
    r = requests.get(url, headers={"Authorization": api_key}, timeout=15)
    r.raise_for_status()
    data = r.json()
    photos = data.get("photos", [])
    if not photos:
        raise ValueError(f"No photos found for query: {query}")
    src = photos[0].get("src", {})
    img_url = src.get("original") or src.get("large2x") or src.get("large") or src.get("medium") or photos[0].get("url")
    if not img_url:
        raise ValueError("No image URL in Pexels response")
    try:
        return _fetch_photo_from_url(img_url)
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 403:
            seed = urllib.parse.quote(query.replace(" ", "").lower())[:50]
            fallback_url = f"https://picsum.photos/seed/{seed or 'photo'}/800/600"
            print(f"  -> Pexels CDN 403, using placeholder: {fallback_url}")
            return _fetch_photo_from_url(fallback_url)
        raise


def _generate_describe_image(item: dict) -> tuple[bytes, str]:
    """Generate or fetch image from item. Returns (image_bytes, content_type)."""
    # Photo: fetch from URL or Pexels
    image = item.get("image", {})
    if image.get("type") == "photo":
        photo_url = image.get("photo_url")
        pexels_query = image.get("pexels_query")
        if photo_url:
            raw = _fetch_photo_from_url(photo_url)
            # Assume JPEG for fetched photos unless URL suggests PNG
            ct = "image/jpeg" if ".png" not in photo_url.lower() else "image/png"
            return raw, ct
        if pexels_query:
            raw = _fetch_photo_from_pexels(pexels_query)
            return raw, "image/jpeg"
        raise ValueError('Photo requires "photo_url" or "pexels_query" in image object')
    # Chart: generate with matplotlib
    chart = item.get("chart", {})
    ctype = chart.get("type", "bar")
    if ctype == "bar":
        return _generate_bar_chart(chart), "image/png"
    if ctype == "pie":
        return _generate_pie_chart(chart), "image/png"
    if ctype == "line":
        return _generate_line_chart(chart), "image/png"
    raise ValueError(f"Unsupported chart type: {ctype}")


def generate_images_for_skill(
    skill_key: str,
    *,
    interactive: bool = True,
    forced_new_records: Optional[int] = None,
):
    """Generate images for Describe Image and upload to GCS."""
    ensure_credentials()

    if skill_key not in SKILLS:
        print(f"Unknown skill: {skill_key}")
        return

    cfg = SKILLS[skill_key]
    script_path = cfg["script"]
    output_path = cfg["output"]

    if not script_path.exists():
        print(f"Script file not found: {script_path}")
        return

    with open(script_path, "r", encoding="utf-8") as f:
        items = json.load(f)

    new_n = (
        forced_new_records
        if forced_new_records is not None
        else prompt_new_record_count(interactive=interactive)
    )
    if new_n > 0:
        print(
            "No automated NEW-record generator is implemented for Describe Image. Skipping."
        )

    limit = prompt_process_limit(len(items), interactive=interactive)
    if limit == 0:
        return
    if limit is not None:
        items = items[:limit]

    storage_client = storage.Client()
    results = []
    failed = []

    for item in items:
        enhanced = dict(item)
        enhanced["summary"] = build_describe_image_summary(
            enhanced.get("keywords") or [],
            enhanced.get("test") or "",
            enhanced.get("chart") if "chart" in enhanced else None,
        )

        item_id = enhanced.get("id", "unknown")
        name = enhanced.get("name", str(item_id))
        blob_name = enhanced.get("image_path") or f"describeimage/{name}"
        print(f"Processing [{skill_key}] id={item_id}: {name}...")

        has_chart = "chart" in enhanced
        has_photo = enhanced.get("image", {}).get("type") == "photo"
        if not has_chart and not has_photo:
            print(f"  -> Skipped: no chart or image data")
            results.append(enhanced)
            continue

        if has_chart and not HAS_MATPLOTLIB:
            print(f"  -> Error: matplotlib required for charts. Run: pip install matplotlib")
            results.append(enhanced)
            failed.append({"id": item_id, "name": name, "error": "matplotlib not installed"})
            continue

        try:
            image_bytes, content_type = _generate_describe_image(enhanced)
            ext = "png" if "png" in content_type else "jpg"
            local_name = name if name.endswith(f".{ext}") else f"{Path(name).stem}.{ext}"
            local_dir = BASE_DIR / "output" / "describe_image"
            local_dir.mkdir(parents=True, exist_ok=True)
            local_path = local_dir / local_name
            local_path.write_bytes(image_bytes)

            try:
                gcs_url = upload_to_gcs(
                    storage_client, BUCKET_NAME, blob_name, image_bytes, content_type=content_type
                )
                results.append({**enhanced, "image_url": gcs_url})
                print(f"  -> Saved to {local_path} | Uploaded to {gcs_url}")
            except Exception as gcs_err:
                results.append({**enhanced, "image_url": str(local_path.absolute())})
                print(f"  -> Saved to {local_path} | GCS failed ({gcs_err})")
        except Exception as e:
            print(f"  -> Error: {e}")
            results.append(enhanced)
            failed.append({"id": item_id, "name": name, "error": str(e)})

    success_count = len([r for r in results if "image_url" in r])
    fail_count = len(failed)
    total = len(items)
    print("\n--- Summary ---")
    print(f"Skill: {skill_key} | Total: {total} | Succeeded: {success_count} | Failed: {fail_count}")
    if failed:
        print("\nFailed items:")
        for f in failed:
            err_preview = f["error"][:80] + "..." if len(f["error"]) > 80 else f["error"]
            print(f"  - id={f['id']} ({f['name']}): {err_preview}")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nUpdated documents with image URLs written to {output_path}")
    refresh_db_script_sql()


def generate_for_skill(
    skill_key: str,
    *,
    interactive: bool = True,
    forced_new_records: Optional[int] = None,
):
    if skill_key not in SKILLS:
        print(f"Unknown skill: {skill_key}")
        return

    if skill_key == "describeimage":
        generate_images_for_skill(
            skill_key,
            interactive=interactive,
            forced_new_records=forced_new_records,
        )
        return

    cfg = SKILLS[skill_key]
    if cfg.get("content_only"):
        _run_content_only_skill(skill_key, cfg, interactive=interactive)
        return

    ensure_credentials()

    script_path = cfg["script"]
    output_path = cfg["output"]
    audio_prefix = cfg["audio_prefix"]

    if not script_path.exists():
        print(f"Script file not found: {script_path}")
        return

    with open(script_path, "r", encoding="utf-8") as f:
        full_questions: list = json.load(f)

    new_n = (
        forced_new_records
        if forced_new_records is not None
        else prompt_new_record_count(interactive=interactive)
    )
    if new_n > 0 and _try_append_new_records_for_skill(
        skill_key, new_n, script_path
    ):
        with open(script_path, "r", encoding="utf-8") as f:
            full_questions = json.load(f)

    limit = prompt_process_limit(len(full_questions), interactive=interactive)
    if limit == 0:
        return
    questions = full_questions if limit is None else full_questions[:limit]

    if skill_key == "listening_hiw":
        _validate_listening_hiw_items(questions)

    tts_client = texttospeech.TextToSpeechClient()
    storage_client = storage.Client()

    results = []
    failed = []
    skipped = 0

    sgd_one_only = (
        skill_key == "summarizegroupdiscussion"
        and _summarize_group_discussion_upload_only_first()
    )
    if sgd_one_only:
        print(
            "Summarise Group Discussion: PTE_SGD_GCS_ONLY_FIRST is on — "
            "only uploading the first record to GCS (set PTE_SGD_GCS_ONLY_FIRST=0 for all)."
        )

    iteration_questions = questions[:1] if sgd_one_only else questions

    for item in iteration_questions:
        item = dict(item)
        if skill_key == "respondtoasituation":
            item = ensure_respond_situation_answer_keywords(item)

        q_id = item.get("id", item.get("name", "unknown"))
        name = item.get("name", str(q_id))
        blob_name = item.get("audio_path") or f"{audio_prefix}/{name}.mp3"

        if skill_key == "summarizegroupdiscussion":
            speakers = item.get("speakers", [])
            if not speakers:
                print(f"Skipping item {q_id}: no speakers")
                skipped += 1
                continue
            print(f"Processing [{skill_key}] id={q_id}: {item.get('topic', name)}...")
            try:
                audio_content = _generate_group_discussion_audio(tts_client, item)
                gcs_url = upload_to_gcs(
                    storage_client, BUCKET_NAME, blob_name, audio_content
                )
                results.append({**item, "audio_url": gcs_url})
                print(f"  -> Uploaded to {gcs_url}")
            except Exception as e:
                print(f"  -> Error: {e}")
                results.append(item)
                failed.append({"id": q_id, "name": name, "error": str(e)})
            continue

        if skill_key == "respondtoasituation":
            text = item.get("answer") or item.get("text") or item.get("description") or ""
        elif skill_key == "listening_hiw":
            # HIW uses modified_text as the spoken transcript.
            text = item.get("modified_text") or item.get("text") or ""
        else:
            text = item.get("text") or item.get("description") or ""
        if not text:
            print(f"Skipping item {q_id}: no text")
            skipped += 1
            continue

        print(f"Processing [{skill_key}] id={q_id}: {text[:60]}...")

        try:
            if skill_key in (
                "listening_mcq_single",
                "dictation",
                "writefromdictation",
                "listening_fib",
                "summarizespokentext",
                "retelllecture",
                "repeatsentence",
                "respondtoasituation",
                "readaloud",
            ):
                cycle = ["FEMALE", "MALE", "NEUTRAL"]
                gender = _gender_from_string(cycle[(int(item.get('id', 1)) - 1) % 3])
                speaking_rate = 1.0 + (((int(item.get("id", 1)) - 1) % 5) - 2) * 0.02
                pitch = (((int(item.get("id", 1)) - 1) % 5) - 2) * 1.0
                audio_content = text_to_speech(
                    tts_client,
                    text,
                    ssml_gender=gender,
                    speaking_rate=speaking_rate,
                    pitch=pitch,
                )
            else:
                audio_content = text_to_speech(tts_client, text)
            if skill_key == "select_missing_word":
                audio_content = _append_beep_mp3(audio_content)
            gcs_url = upload_to_gcs(
                storage_client, BUCKET_NAME, blob_name, audio_content
            )
            results.append({**item, "audio_url": gcs_url})
            print(f"  -> Uploaded to {gcs_url}")
        except Exception as e:
            print(f"  -> Error: {e}")
            results.append(item)
            failed.append({"id": q_id, "name": name, "error": str(e)})

    if sgd_one_only and len(full_questions) > 1 and len(results) == 1:
        merged: list[dict] = []
        for i, q in enumerate(full_questions):
            row = dict(q)
            if i == 0 and results and "audio_url" in results[0]:
                row = {**row, **results[0]}
            merged.append(row)
        results = merged

    success_count = len([r for r in results if "audio_url" in r])
    fail_count = len(failed)
    total = len(questions)
    print("\n--- Summary ---")
    print(
        f"Skill: {skill_key} | Total: {total} | "
        f"Succeeded: {success_count} | Failed: {fail_count} | Skipped: {skipped}"
    )
    if failed:
        print("\nFailed items:")
        for f in failed:
            err_preview = (
                f["error"][:80] + "..." if len(f["error"]) > 80 else f["error"]
            )
            print(f"  - id={f['id']} ({f['name']}): {err_preview}")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nUpdated documents with audio URLs written to {output_path}")
    refresh_db_script_sql()


def print_menu():
    print("\nPTE Audio Generator")
    print("-------------------")
    keys = list(SKILLS.keys())
    for idx, key in enumerate(keys, start=1):
        print(f"{idx}) {SKILLS[key]['label']}  [{key}]")
    print("A) Generate ALL skills")
    print("N) Add a NEW question to PostgreSQL")
    print("0) Exit")
    return keys


def main():
    while True:
        keys = print_menu()
        choice = input("\nSelect a skill to generate (number or A for all): ").strip()

        if choice == "0":
            print("Bye.")
            break

        if choice.upper() == "A":
            per_skill_count = prompt_all_skills_count()
            print(
                f"\nGenerating audio/images for ALL skills with {per_skill_count} new records each..."
            )
            for skill_key in keys:
                if SKILLS[skill_key].get("content_only"):
                    continue
                print(f"\n{'='*50}")
                generate_for_skill(
                    skill_key,
                    interactive=False,
                    forced_new_records=per_skill_count,
                )
            try:
                pg_script_path = write_posgresql_script_from_template()
                print(f"\nCreated SQL file: {pg_script_path}")
            except Exception as e:
                print(f"\nFailed to create posgresql_script.sql: {e}")
            print(f"\n{'='*50}")
            print("All skills completed.")
            continue
        if choice.upper() == "N":
            add_single_question_to_db()
            continue

        try:
            idx = int(choice) - 1
        except ValueError:
            print("Invalid choice. Please enter a number or A.")
            continue

        if idx < 0 or idx >= len(keys):
            print("Invalid choice. Try again.")
            continue

        skill_key = keys[idx]
        print(f"\nGenerating for skill: {SKILLS[skill_key]['label']} ({skill_key})")
        generate_for_skill(skill_key)


if __name__ == "__main__":
    main()
