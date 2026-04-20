# PTE Skill Generation Guide

**Purpose:** Instructions for an LLM agent (or human) to generate and manage PTE skill records, including MongoDB collection structures, generation scripts, and pipeline usage.

---

## 1. Overview

This project is a **PTE Audio/Media Generator** that:

- **Reads** skill-specific JSON script files (MongoDB-style documents)
- **Generates** audio via Google Cloud Text-to-Speech (GCP TTS)
- **Generates** images for Describe Image (matplotlib bar/pie/line charts)
- **Uploads** assets to GCS bucket `mightyideas-pte-audio`
- **Writes** output JSON files with `audio_url` or `image_url` added

---

## 2. Skills Registry

All skills are defined in `main.py` under `SKILLS`. Each entry specifies:

| Key | Meaning |
|-----|---------|
| `script` | Input JSON path (e.g. `script_dictation.json`) |
| `output` | Output JSON path (e.g. `script_dictation_with_audio.json`) |
| `audio_prefix` | GCS path prefix (e.g. `dictation/`) |

| Skill Key | Label | Mongo Collection |
|-----------|-------|------------------|
| `answershortquestion` | Answer Short Question | `answer_short_question` (expand_to 100) |
| `repeatsentence` | Repeat Sentence | `repeat_sentence` |
| `retelllecture` | Retell Lecture | `retell_lecture` |
| `summarizegroupdiscussion` | Summarize Group Discussion | `summarise_group_discussion` |
| `respondtoasituation` | Respond to a Situation | `respond_situation` |
| `writefromdictation` | Write From Dictation | - |
| `dictation` | Dictation | `dictation` |
| `summarizespokentext` | Summarize Spoken Text | `listeningsummary` |
| `listening_mcq_single` | Listening MCQ Single Answer | - |
| `listening_mcq_multiple` | Listening MCQ Multiple Answer | - |
| `listening_fib` | Listening Fill in the Blanks | `listeningFib` |
| `select_missing_word` | Select Missing Word | `selectmissingword` |
| `highlight_correct_summary` | Highlight Correct Summary | `highlightcorrectsummary` |
| `describeimage` | Describe Image | `describe_image` |
| `readaloud` | Read Aloud | `read_aloud` |

**Reading & writing (JSON in repo; `mongo_insert.js` via `generate_mongo_script.py`):**

| Script file | Mongo collection |
|-------------|------------------|
| `script_reading_fib.json` | `reading_fib` |
| `script_reading_mcq_single.json` | `reading_mcq_single` |
| `script_reading_mcq_multiple.json` | `reading_mcq_multiple` |
| `script_reading_reorder.json` | `reading_reorder` |
| `script_reading_drag_drop.json` | `reading_drag_drop` |
| `script_readaloud.json` | `read_aloud` (TTS: menu **Read Aloud** → `script_readaloud_with_audio.json`) |
| `script_writingessay.json` | `writing_essay` |
| `script_writingsummary.json` | `writing_summary` |

---

## 3. MongoDB / JSON Document Structures

All documents use JSON Extended format compatible with MongoDB (`_id` with `$oid`, etc.). Each record should include at least: `_id`, `id`, `skill`, `name`, `role`, and skill-specific fields.

### 3.1 Common Fields (All Skills)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938721" },
  "id": 1,
  "skill": "<skill_name>",
  "name": "<unique_item_name>",
  "role": 10,
  "audio_path": "<prefix>/<name>.mp3",
  "isReal": false
}
```

- `_id`: 24-char hex ObjectId (MongoDB)
- `id`: Sequential integer per item
- `skill`: Skill identifier (snake_case)
- `name`: Unique name (used for audio/image filenames)
- `role`: Integer (1 or 10 typical)
- `audio_path` / `image_path`: GCS path for generated asset
- `isReal`: Boolean (false for generated content)

---

### 3.2 Dictation

**Collection:** `dictation`  
**Fields:** `text`, `answer` (same as `text`)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938721" },
  "id": 1,
  "skill": "dictation",
  "name": "dictation0001",
  "role": 10,
  "text": "Please submit your assignment before the deadline on Friday.",
  "answer": "Please submit your assignment before the deadline on Friday.",
  "audio_path": "dictation/dictation0001.mp3",
  "isReal": false
}
```

**Content rules:** One sentence, 10–25 words, academic/workplace topics. `text` is TTS input; `answer` is the correct transcription.

---

### 3.3 Listening Fill in the Blanks

**Collection:** `listeningFib`  
**Fields:** `text`, `answer` (full passage; user types entire passage)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938801" },
  "id": 1,
  "skill": "listening_fib",
  "name": "fib0001",
  "role": 10,
  "text": "Salt marshes and mangroves absorb storm surge energy and filter river runoff...",
  "answer": "Salt marshes and mangroves absorb storm surge energy and filter river runoff...",
  "audio_path": "listening_fib/fib0001.mp3",
  "isReal": false
}
```

**Content rules:** Paragraph 50–80 words. `text` = `answer`. Audio is spoken version of full text.

---

### 3.4 Summarize Spoken Text

**Collection:** `listeningsummary`  
**Fields:** `text`, `answer` (summary 50–70 words), `keywords`, `label` (optional)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938901" },
  "id": 1,
  "skill": "summarize_spoken_text",
  "name": "summary001",
  "role": 10,
  "label": "",
  "keywords": ["renewable", "battery", "grid", "solar", "wind", "storage", "demand"],
  "text": "Electricity grids are absorbing record shares of wind and solar...",
  "answer": "Wind and solar are cheap but variable, so grids need batteries...",
  "audio_path": "summarizespokentext/summary001.mp3",
  "isReal": false
}
```

**Content rules:** `text` = 150–250 words lecture/passage. `answer` = model summary 50–70 words. `keywords` = 5–10 topic terms.

---

### 3.5 Respond to a Situation

**Collection:** `respond_situation`  
**Fields:** `text` (scenario), `answer` (model response), `keywords`

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938b01" },
  "id": 1,
  "skill": "respond_situation",
  "name": "001",
  "role": 1,
  "keywords": ["hotel", "noise", "room", "guest", "change", "reception"],
  "text": "You work at a hotel reception. A guest approaches and says their room is too noisy because of construction next door. They ask if they can change to a quieter room.",
  "answer": "I apologise for the inconvenience. I will check availability right away...",
  "audio_path": "respondtoasituation/001.mp3",
  "isReal": false
}
```

**Content rules:** `text` = 2–4 sentence scenario. `answer` = 30–60 word polite, professional spoken response.

---

### 3.6 Repeat Sentence

**Collection:** `repeat_sentence`  
**Fields:** `text`, `answer` (same)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938801" },
  "id": 1,
  "skill": "repeat_sentence",
  "name": "repeat0001",
  "role": 1,
  "text": "The minimum mark for distinction is 75.",
  "answer": "The minimum mark for distinction is 75.",
  "audio_path": "repeatsentence/repeat0001.mp3",
  "isReal": false
}
```

**Content rules:** Single sentence, 8–15 words. Academic/formal tone.

---

### 3.7 Retell Lecture

**Collection:** `retell_lecture`  
**Fields:** `text`, `answer` (summary), `keywords`

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938a01" },
  "id": 1,
  "skill": "retell_lecture",
  "name": "001",
  "role": 10,
  "keywords": ["coral", "restoration", "reef", "bleaching", "larvae", "recovery"],
  "text": "Coral reefs support a quarter of marine species and protect coastlines...",
  "answer": "Coral reefs face bleaching from warming and acidification. Restoration uses nurseries...",
  "audio_path": "retelllecture/001.mp3",
  "isReal": false
}
```

**Content rules:** `text` = 120–180 words. `answer` = 50–70 word summary. `keywords` = 5–8 terms.

---

### 3.8 Summarize Group Discussion

**Collection:** `summarise_group_discussion`  
**Fields:** `topic`, `title`, `speakers`, `metadata`, `audio_path`

```json
{
  "_id": { "$oid": "602229079e5ba4f0a99393a1" },
  "id": 1,
  "skill": "summarise_group_discussion",
  "name": "Impact of Remote Work on Productivity",
  "role": 10,
  "title": "PTE Summarise Group Discussion - Impact of Remote Work on Productivity",
  "topic": "Impact of Remote Work on Productivity",
  "speakers": [
    {
      "id": "speaker_1",
      "name": "Alice",
      "voice": "en-US-Neural2-F",
      "lines": [
        "I think remote work has significantly improved productivity...",
        "However, it does require strong self-discipline...",
        "Employers should offer training on time management..."
      ]
    },
    {
      "id": "speaker_2",
      "name": "Brian",
      "voice": "en-US-Neural2-D",
      "lines": ["I agree that flexibility is a major advantage...", "..."]
    },
    {
      "id": "speaker_3",
      "name": "Clara",
      "voice": "en-GB-Neural2-C",
      "lines": ["That's true, but many companies have adopted...", "..."]
    }
  ],
  "metadata": {
    "task_type": "pte_group_discussion",
    "difficulty": "medium",
    "duration_seconds": 85,
    "intended_use": "PTE Summarise Group Discussion practice"
  },
  "audio_path": "summarizegroupdiscussion/001 - Impact of Remote Work on Productivity.mp3",
  "isReal": false
}
```

**Content rules:**
- 3 speakers, 3–4 lines each
- ~80+ seconds total (200+ words)
- Voices: GCP Neural2 (e.g. `en-US-Neural2-F`, `en-US-Neural2-D`, `en-GB-Neural2-C`)

---

### 3.9 Highlight Correct Summary

**Collection:** `highlightcorrectsummary`  
**Fields:** `text`, `question`, `options`, `correct_summary_index`, `answer`

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938691" },
  "id": 1,
  "skill": "highlight_correct_summary",
  "name": "Digital Reading",
  "role": 10,
  "text": "Over the past decade, digital reading has become a normal part of everyday life...",
  "question": "Which option best summarises the recording?",
  "options": [
    "Screens make reading convenient, but in the study people remembered detailed information better from printed pages than from tablets.",
    "Digital reading devices are always better than printed books for learning because they are faster and easier to search.",
    "How to design new tablet computers for university students who want to read electronic textbooks.",
    "Reading novels is more enjoyable than reading textbooks, so everyone should read more fiction."
  ],
  "correct_summary_index": 0,
  "answer": ["Screens make reading convenient, but in the study people remembered detailed information better from printed pages than from tablets."],
  "audio_path": "hcs/Digital Reading.mp3",
  "isReal": false
}
```

**Content rules:** 4 options. Exactly one correct (index 0–3). 2–3 plausible distractors.

---

### 3.10 Select Missing Word

**Collection:** `selectmissingword`  
**Fields:** `text` (ends with missing word), `question`, `options`, `correct_summary_index`, `answer`

```json
{
  "_id": { "$oid": "602229079e5ba4f0a99386b1" },
  "id": 1,
  "skill": "select_missing_word",
  "name": "Digital Reading",
  "role": 10,
  "text": "Over the past decade, digital reading has become a normal part of everyday life... so the main advantage of paper may be better long-term",
  "question": "What word best completes the recording?",
  "options": ["memory", "battery", "brightness", "speed"],
  "correct_summary_index": 0,
  "answer": ["memory"],
  "audio_path": "missingword/Digital Reading.mp3",
  "isReal": false
}
```

**Content rules:** `text` ends just before the missing word. 4 options: 1 correct + 3 phonetically/contextually similar distractors. **Audio gets a beep appended** (main.py `_append_beep_mp3`).

---

### 3.11 Listening MCQ Single Answer

**Fields:** `text`, `description`, `options`, `answer` (integer index)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a99386f1" },
  "id": 1,
  "skill": "listening_mcq_single",
  "name": "Workplace Burnout",
  "role": 10,
  "text": "Burnout is not the same as ordinary tiredness. It is long-term workplace stress...",
  "description": "What is the main point?",
  "options": [
    "Burnout is shaped by workplace conditions and requires both personal and organisational changes.",
    "Burnout is the same as laziness and can be fixed only by motivation.",
    "Burnout happens only to people who work from home.",
    "Burnout can always be prevented by drinking more coffee."
  ],
  "answer": 0,
  "audio_path": "listening_mcq_single/Workplace Burnout.mp3",
  "isReal": false
}
```

---

### 3.12 Listening MCQ Multiple Answer

**Fields:** `text`, `description`, `options`, `answers` (array of booleans)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a99386d1" },
  "id": 1,
  "skill": "listening_mcq_multiple",
  "name": "Remote Meetings",
  "role": 10,
  "text": "Over the last few years, remote meetings have become routine...",
  "description": "Which points about remote meetings are correct?",
  "options": [
    "They can reduce travel time and connect distributed teams.",
    "Too many video calls can lead to fatigue and unequal participation.",
    "They always improve creativity and never cause communication problems.",
    "Clear agendas and structured turns can make meetings more effective."
  ],
  "answers": [true, true, false, true],
  "audio_path": "listening_mcq_multiple/Remote Meetings.mp3",
  "isReal": false
}
```

---

### 3.13 Describe Image

**Collection:** `describe_image`  
**Fields:** `keywords`, `test`, `summary`, `chart` OR `image`, `image_path`, `isReal`

**Image types:** Charts (`bar`, `pie`, `line`) or **Photos** (cities, landmarks)

#### Bar chart

```json
{
  "_id": { "$oid": "602229079e5ba4f0a99394a1" },
  "id": 1,
  "skill": "describe_image",
  "name": "image1.png",
  "role": 1,
  "keywords": ["sales", "region", "quarter", "growth", "North", "East", "trend"],
  "test": "A bar chart showing quarterly sales figures in millions across four regions.",
  "summary": "Bar chart comparing quarterly sales across four regions, with North leading and upward growth.",
  "chart": {
    "type": "bar",
    "title": "Quarterly Sales by Region (millions)",
    "xlabel": "Quarter",
    "ylabel": "Sales (millions)",
    "categories": ["Q1", "Q2", "Q3", "Q4"],
    "series": [
      { "name": "North", "data": [35, 38, 42, 45] },
      { "name": "South", "data": [22, 24, 26, 28] },
      { "name": "East", "data": [28, 32, 35, 38] },
      { "name": "West", "data": [25, 26, 28, 30] }
    ]
  },
  "image_path": "describeimage/image1.png",
  "isReal": false
}
```

#### Pie chart

```json
"chart": {
  "type": "pie",
  "title": "Energy Sources Distribution (%)",
  "labels": ["Renewables", "Natural Gas", "Coal", "Nuclear", "Oil", "Other"],
  "values": [35, 28, 22, 10, 3, 2]
}
```

#### Line chart

```json
"chart": {
  "type": "line",
  "title": "Average Annual Temperature (°C)",
  "xlabel": "Year",
  "ylabel": "Temperature (°C)",
  "categories": ["2014", "2016", "2018", "2020", "2022", "2024"],
  "series": [
    { "name": "Temperature", "data": [14.2, 14.5, 14.8, 15.1, 15.4, 15.7] }
  ]
}
```

#### Photo (cities, landmarks)

Use `image` with `type: "photo"`. Requires either `photo_url` (direct URL) or `pexels_query` (Pexels API search). For Pexels, set `PEXELS_API_KEY` env var (free at https://www.pexels.com/api/).

```json
{
  "_id": { "$oid": "602229079e5ba4f0a99394b1" },
  "id": 31,
  "skill": "describe_image",
  "name": "image31.png",
  "role": 1,
  "keywords": ["Paris", "Eiffel Tower", "France", "landmark", "city", "tourism"],
  "test": "A photo of the Eiffel Tower in Paris, France.",
  "summary": "Photograph of the iconic Eiffel Tower in Paris, a famous landmark.",
  "image": {
    "type": "photo",
    "pexels_query": "Paris Eiffel Tower"
  },
  "image_path": "describeimage/image31.png",
  "isReal": false
}
```

**Alternative:** Direct URL (no API key):

```json
"image": {
  "type": "photo",
  "photo_url": "https://example.com/paris.jpg"
}
```

**Content rules:**
- `keywords`: 5–8 terms describing the image
- `test`: Short description of what the image shows
- `summary`: One-sentence summary
- `image_path`: `describeimage/image{N}.png` (N = 1..40 or more)
- **Photos:** Use `pexels_query` for cities/landmarks (e.g. "Paris Eiffel Tower", "London Bridge") or `photo_url` for any image URL

---

### 3.14 Read Aloud

**Fields:** `description` (text to read aloud)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938e01" },
  "id": 1,
  "role": 10,
  "description": "The coastal wetlands have environmental and economic importance..."
}
```

---

### 3.15 Reading Fill in the Blanks

**Fields:** `text` (array of segments with gaps), `options`, `answers`

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9939201" },
  "id": 1,
  "role": 10,
  "text": [
    "Coastal wetlands have both environmental and economic ",
    ". They provide natural wealth...",
    " they ",
    " excess nutrients..."
  ],
  "options": [
    ["value", "significance", "importance", "benefit"],
    ["capture", "retain", "release", "absorb"],
    ...
  ],
  "answers": ["importance", "retain", "sponges", "store", "groundwater"]
}
```

---

### 3.16 Writing Summary

**Fields:** `description`, `text`, `keywords`, `response` (model summary)

```json
{
  "_id": { "$oid": "602229079e5ba4f0a9938c01" },
  "id": 1,
  "role": 10,
  "description": "Voter turnout decline",
  "text": "Voter turnout in many democracies has declined over the past fifty years...",
  "keywords": ["voter turnout", "democracy", "registration", "participation", "compulsory voting", "polarisation", "trust"],
  "response": "Voter turnout has fallen in many democracies due to distrust..."
}
```

---

## 4. Generation Scripts

| Script | Purpose |
|--------|---------|
| `gen_describe_image.py` | Generate 40 Describe Image records (bar/pie/line charts) |
| `gen_group_discussion.py` | Generate Summarize Group Discussion dialogues |

### Running generators

```bash
python3 gen_describe_image.py   # Writes script_describeimage.json
python3 gen_group_discussion.py # Writes script_summarizegroupdiscussion.json
```

---

## 5. Pipeline Usage

### Prerequisites

- GCP credentials at `private/gsa_dev.json`
- `GOOGLE_APPLICATION_CREDENTIALS` set (or use default path)
- For Describe Image: `matplotlib`, `pip install matplotlib`
- For Select Missing Word: `ffmpeg` on PATH

### Generate audio/images

```bash
python3 main.py
```

- Choose skill by number or `A` for all
- Describe Image: runs `generate_images_for_skill` (charts → PNG → GCS)
- Other skills: run TTS on `text` (or speakers for group discussion), upload MP3 to GCS

### Output

- `*_with_audio.json` / `*_with_images.json`: same documents with `audio_url` or `image_url` added
- Assets stored in GCS bucket `mightyideas-pte-audio` under `{audio_prefix}/{name}.mp3` or `describeimage/image{N}.png`

### Generate MongoDB insert script

```bash
python3 generate_mongo_script.py
```

- Writes `mongo_insert.js` with `deleteMany({})` + `insertMany(...)` per collection.
- Includes spoken/listening collections, `describe_image`, reading collections, `read_aloud`, and writing collections.
- `read_aloud` source priority:
  1. `script_readaloud_with_audio.json` (when available)
  2. `script_readaloud.json` (fallback)
- Reading collections are sourced directly from:
  - `script_reading_fib.json`
  - `script_reading_mcq_single.json`
  - `script_reading_mcq_multiple.json`
  - `script_reading_reorder.json`
  - `script_reading_drag_drop.json`

---

## 6. Guidelines for LLM-Generated Content

1. **Topics:** Politics, environment, science, technology, economics, education, health, workplace, culture.
2. **Tone:** Academic, neutral, formal. Avoid slang and overly casual language.
3. **Length:** Follow word limits for each skill (e.g. dictation 10–25, summaries 50–70).
4. **Distractors:** For MCQ, use plausible, grammatically correct options; avoid obviously wrong ones.
5. **OID:** Use sequential hex ObjectIds; base `0x602229079e5ba4f0a99394a1` + offset.
6. **Names:** Unique per item (e.g. `dictation0001`, `summary001`, `image1.png`).
7. **Describe Image mix:** ~20 bar, ~10 pie, ~10 line charts.

---

## 7. File Naming Convention

| Skill | Script | Output |
|-------|--------|--------|
| Dictation | `script_dictation.json` | `script_dictation_with_audio.json` |
| Describe Image | `script_describeimage.json` | `script_describeimage_with_images.json` |
| Summarize Group Discussion | `script_summarizegroupdiscussion.json` | `script_summarizegroupdiscussion_with_audio.json` |
| etc. | `script_<skillkey>.json` | `script_<skillkey>_with_audio.json` or `_with_images.json` |

---

## 8. Quick Reference: What to Generate for Each Skill

| Skill | Main content | Count target |
|-------|--------------|--------------|
| Dictation | One sentence per item | 20+ |
| Listening FIB | Paragraph (50–80 words) | 20+ |
| Summarize Spoken Text | Lecture + 50–70 word summary | 20+ |
| Respond to Situation | Scenario + response | 20+ |
| Repeat Sentence | One sentence | 50+ |
| Retell Lecture | Lecture + summary | 20+ |
| Summarize Group Discussion | 3-speaker dialogue (~80s) | 40 |
| Highlight Correct Summary | Passage + 4 options | 20+ |
| Select Missing Word | Passage (cloze) + 4 options | 20+ |
| Listening MCQ Single | Passage + 4 options | 20+ |
| Listening MCQ Multiple | Passage + 4 options (multi-select) | 20+ |
| Describe Image | Bar/pie/line charts + photos (cities, landmarks) | 40 (30 charts + 10 photos) |

---

*Last updated: March 2026*
