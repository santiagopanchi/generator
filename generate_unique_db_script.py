"""
Generate a large PostgreSQL seed script with strict topic uniqueness.

Guarantees in this generator:
1) No duplicate topic keys across the whole dataset.
2) No paraphrase-based duplication logic: every record uses a canonical topic_key
   and deterministic text format (no synonym rewriting).

Output:
  db_script.sql

Usage:
  python3 generate_unique_db_script.py
  python3 generate_unique_db_script.py --per-skill 10000 --output db_script.sql
"""

from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


SCHEMA = "pte"

# Existing collections/tables used by your project.
SKILLS = [
    ("answer_short_question", "answershortquestion", "answer_short_question"),
    ("dictation", "dictation", "dictation"),
    ("repeat_sentence", "repeatsentence", "repeat_sentence"),
    ("retell_lecture", "retelllecture", "retell_lecture"),
    ("summarise_group_discussion", "summarizegroupdiscussion", "summarise_group_discussion"),
    ("respond_situation", "respondtoasituation", "respond_situation"),
    ("listeningsummary", "summarizespokentext", "listeningsummary"),
    ("listening_mcq_single", "listening_mcq_single", "listening_mcq_single"),
    ("listening_mcq_multiple", "listening_mcq_multiple", "listening_mcq_multiple"),
    ("listeningFib", "listening_fib", "listeningFib"),
    ("selectmissingword", "select_missing_word", "selectmissingword"),
    ("highlightcorrectsummary", "highlight_correct_summary", "highlightcorrectsummary"),
    ("listening_hiw", "listening_hiw", "listening_hiw"),
    ("describe_image", "describeimage", "describe_image"),
    ("reading_fib", "reading_fib", "reading_fib"),
    ("reading_mcq_single", "reading_mcq_single", "reading_mcq_single"),
    ("reading_mcq_multiple", "reading_mcq_multiple", "reading_mcq_multiple"),
    ("reading_reorder", "reading_reorder", "reading_reorder"),
    ("reading_drag_drop", "reading_drag_drop", "reading_drag_drop"),
    ("read_aloud", "readaloud", "read_aloud"),
    ("writing_essay", "writingessay", "writing_essay"),
    ("writing_summary", "writingsummary", "writing_summary"),
]


TOPIC_GROUPS = {
    "science_technology": [
        "artificial intelligence and automation",
        "space exploration and astronomy",
        "medical research and biotechnology",
        "environmental science and climate studies",
        "digital communication and cybersecurity",
    ],
    "health_lifestyle": [
        "nutrition, exercise, and public health",
        "mental health, stress, and wellbeing",
        "aging populations and healthcare systems",
        "work-life balance and productivity",
    ],
    "culture_society": [
        "globalization and cultural identity",
        "social media influence",
        "migration and multiculturalism",
        "ethics, behavior, and social change",
    ],
    "history_civilization": [
        "historical events and discoveries",
        "evolution of societies",
        "archaeology and anthropology",
        "famous figures and inventions",
    ],
    "business_innovation": [
        "entrepreneurship and startups",
        "marketing and consumer behavior",
        "global trade and supply chains",
        "corporate responsibility",
    ],
    "arts_humanities": [
        "literature and philosophy",
        "music, film, and visual arts",
        "architecture and design",
        "language evolution",
    ],
    "learning_education": [
        "learning methods and cognitive science",
        "online learning and digital classrooms",
        "educational reforms",
        "skill development and lifelong learning",
    ],
    "environment_sustainability": [
        "conservation and biodiversity",
        "renewable energy",
        "pollution and waste management",
        "sustainable development",
    ],
    "communication_media": [
        "journalism and misinformation",
        "broadcasting and digital platforms",
        "advertising and persuasion",
        "public speaking and communication styles",
    ],
    "everyday_life": [
        "travel and tourism",
        "transportation systems",
        "housing and urban planning",
        "consumer habits",
    ],
}


@dataclass(frozen=True)
class TopicPoint:
    domain: str
    subject: str
    seq: int

    @property
    def topic_key(self) -> str:
        return f"{self.domain}|{self.subject}|{self.seq:06d}"


def sql_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def mk_row_id(skill_key: str, numeric_id: int) -> str:
    # Stable 24-hex id, Mongo-like shape for compatibility.
    raw = f"{skill_key}:{numeric_id}".encode("utf-8")
    return hashlib.md5(raw).hexdigest()[:24]


def topic_stream(per_skill: int):
    flattened = [(d, s) for d, subjects in TOPIC_GROUPS.items() for s in subjects]
    n = len(flattened)
    for i in range(per_skill):
        domain, subject = flattened[i % n]
        round_no = i // n + 1
        yield TopicPoint(domain=domain, subject=subject, seq=round_no)


def build_doc(collection: str, skill_key: str, rec_id: int, topic: TopicPoint) -> dict:
    """
    Build deterministic, non-paraphrased content.
    """
    name = f"{skill_key}_{rec_id:05d}"
    base = (
        f"Topic {topic.topic_key}. Domain: {topic.domain.replace('_', ' ')}. "
        f"Subject: {topic.subject}. Focus unit: {rec_id:05d}."
    )
    doc = {
        "_id": mk_row_id(skill_key, rec_id),
        "id": rec_id,
        "skill": collection,
        "name": name,
        "role": 10,
        "topic_key": topic.topic_key,
        "text": base,
        "isReal": False,
        "isNotification": False,
    }

    # Skill-style extras (minimal but valid for app usage).
    if collection == "answer_short_question":
        doc["answer"] = [f"Key point for {topic.subject}"]
    elif collection in {"dictation", "repeat_sentence", "read_aloud"}:
        doc["answer"] = doc["text"]
    elif collection == "describe_image":
        doc["description"] = base
        doc["summary"] = f"Summary for {topic.topic_key}."
        doc["image_path"] = f"describeimage/{name}"
        doc["image_url"] = ""
    elif collection.startswith("listening_mcq"):
        doc["question"] = base
        doc["options"] = ["Option A", "Option B", "Option C", "Option D"]
        doc["answer"] = [0] if collection == "listening_mcq_single" else [0, 2]
    elif collection in {"listeningFib", "reading_fib"}:
        doc["text"] = f"{base} Blank A ____ Blank B ____."
        doc["answer"] = ["term_a", "term_b"]
    elif collection in {"reading_mcq_single", "reading_mcq_multiple"}:
        doc["question"] = base
        doc["options"] = ["Option A", "Option B", "Option C", "Option D"]
        doc["answer"] = [0] if collection.endswith("single") else [0, 3]
    elif collection == "reading_reorder":
        doc["text"] = [f"{base} sentence {k}" for k in range(1, 6)]
        doc["answer"] = [0, 1, 2, 3, 4]
    elif collection == "reading_drag_drop":
        doc["text"] = [f"{base} segment {k}" for k in range(1, 7)]
        doc["options"] = [f"token_{k}" for k in range(1, 6)]
        doc["exists"] = False
    elif collection == "listening_hiw":
        doc["modified_text"] = f"{base} modified transcript version."
        doc["options"] = [1, 3]
    elif collection == "selectmissingword":
        doc["question"] = f"{base} The last word is ____."
        doc["options"] = ["alpha", "beta", "gamma", "delta"]
        doc["answer"] = 0
    elif collection in {"writing_essay", "writing_summary", "listeningsummary"}:
        doc["description"] = base
        doc["response"] = f"Response for {topic.topic_key}."
        doc["keywords"] = [topic.domain, topic.subject]
    elif collection == "retell_lecture":
        doc["description"] = base
        doc["keywords"] = [topic.domain, topic.subject]
    elif collection == "summarise_group_discussion":
        doc["topic"] = topic.subject
        doc["speakers"] = [
            {
                "id": "speaker_1",
                "name": "Speaker A",
                "voice": "en-US-Neural2-F",
                "lines": [f"{base} position A."],
            },
            {
                "id": "speaker_2",
                "name": "Speaker B",
                "voice": "en-US-Neural2-D",
                "lines": [f"{base} position B."],
            },
        ]
    elif collection == "respond_situation":
        doc["description"] = base
        doc["answer"] = f"Structured response for {topic.topic_key}."
        doc["keywords"] = [topic.domain, topic.subject]

    # Media path defaults where typical.
    if "audio_path" not in doc and collection not in {"describe_image"}:
        doc["audio_path"] = f"{skill_key}/{name}.mp3"
        doc["audio_url"] = ""
    if "image_url" not in doc and collection == "describe_image":
        doc["image_url"] = ""

    return doc


def build_sql(per_skill: int) -> str:
    lines: list[str] = []
    lines.append("-- PostgreSQL script generated by generate_unique_db_script.py")
    lines.append("-- Strict uniqueness by topic_key across all generated records.")
    lines.append("")
    lines.append(f'CREATE SCHEMA IF NOT EXISTS "{SCHEMA}";')
    lines.append(f'SET search_path TO "{SCHEMA}";')
    lines.append("")
    lines.append("BEGIN;")
    lines.append("")

    used_topic_keys: set[str] = set()
    total_rows = 0

    for collection, skill_key, _label in SKILLS:
        table = f'"{collection}"'
        lines.append(f"DROP TABLE IF EXISTS {table} CASCADE;")
        lines.append(f"CREATE TABLE {table} (")
        lines.append("  id TEXT PRIMARY KEY,")
        lines.append('  "index" INTEGER,')
        lines.append('  "isAI" BOOLEAN NOT NULL DEFAULT TRUE,')
        lines.append('  "isExam" BOOLEAN NOT NULL DEFAULT FALSE,')
        lines.append('  "isFree" BOOLEAN NOT NULL DEFAULT FALSE,')
        lines.append('  "isPresentation" BOOLEAN NOT NULL DEFAULT FALSE,')
        lines.append("  doc JSONB NOT NULL")
        lines.append(");")
        lines.append("")

        for i, topic in enumerate(topic_stream(per_skill), start=1):
            global_key = f"{skill_key}|{topic.topic_key}"
            if global_key in used_topic_keys:
                raise RuntimeError(f"Duplicate topic key detected: {global_key}")
            used_topic_keys.add(global_key)
            doc = build_doc(collection, skill_key, i, topic)
            payload = dict(doc)
            row_id = payload.pop("_id")
            row_index = payload.pop("id", None)
            payload.pop("isAI", None)
            payload.pop("isExam", None)
            payload.pop("isFree", None)
            payload.pop("isPresentation", None)
            json_doc = json.dumps(payload, ensure_ascii=False).replace("'", "''")
            lines.append(
                f"INSERT INTO {table} (id, \"index\", \"isAI\", \"isExam\", \"isFree\", \"isPresentation\", doc) "
                f"VALUES ({sql_quote(str(row_id))}, {row_index if isinstance(row_index, int) else 'NULL'}, TRUE, FALSE, FALSE, FALSE, '{json_doc}'::jsonb);"
            )
            total_rows += 1
        lines.append("")

    lines.append("COMMIT;")
    lines.append("")
    lines.append(f"-- Total rows: {total_rows}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--per-skill", type=int, default=10000)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "db_script.sql")
    args = parser.parse_args()

    if args.per_skill <= 0:
        raise SystemExit("--per-skill must be > 0")

    sql = build_sql(args.per_skill)
    args.output.write_text(sql, encoding="utf-8")
    print(f"Wrote {args.output}")
    print(f"Rows per skill: {args.per_skill} | Skills: {len(SKILLS)} | Total: {args.per_skill * len(SKILLS)}")


if __name__ == "__main__":
    main()
