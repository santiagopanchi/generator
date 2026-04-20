# PTE Audio & Media Generator

Generates audio and images for PTE (Pearson Test of English) practice skills. Reads JSON script files, generates audio via Google Cloud Text-to-Speech, creates charts and fetches photos for Describe Image, and uploads assets to Google Cloud Storage.

## Prerequisites

- **Python 3.9+**
- **Google Cloud** account with:
  - Cloud Text-to-Speech API enabled
  - Cloud Storage API enabled
- **ffmpeg** (for Select Missing Word skill – appends beep to audio)

## Installation

1. Clone or download this project.

2. Create a virtual environment (recommended):

   ```bash
   python3 -m venv myenv
   source myenv/bin/activate   # On Windows: myenv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Place your GCP service account key at:

   ```
   private/gsa_dev.json
   ```

   Ensure the service account has:
   - Text-to-Speech Synthesizer
   - Storage Object Creator (for the target bucket)

## Configuration

| Variable / File | Purpose |
|-----------------|---------|
| `private/gsa_dev.json` | GCP service account credentials (required) |
| `GCS_BUCKET` | Target bucket name (default: `mightyideas-pte-audio`) |
| `PEXELS_API_KEY` | For Describe Image photos (optional, free at [pexels.com/api](https://www.pexels.com/api/)) |

Use a `.env` file in the project root (loaded automatically):

```bash
cp .env.example .env
# Edit .env and add your values:
# PEXELS_API_KEY=your_pexels_api_key
# GCS_BUCKET=my-pte-bucket   # optional
```

## How to Start the Project

Activate the virtual environment first (important – avoids `ModuleNotFoundError` for pydub):

```bash
source myenv/bin/activate   # On Windows: myenv\Scripts\activate
```

If you don’t have a venv yet, create one: `python3 -m venv myenv` then activate it and run `pip install -r requirements.txt`.

Then run the interactive menu:

```bash
python main.py
```

Or run without activating: `./myenv/bin/python main.py`

You’ll see a numbered list of skills. Choose:

- A number (e.g. `1`) to generate a single skill
- `A` to generate all skills
- `0` to exit

### Example

```
PTE Audio Generator
-------------------
1) Answer Short Question  [answershortquestion]
2) Repeat Sentence  [repeatsentence]
3) Retell Lecture  [retelllecture]
...
14) Describe Image  [describeimage]
A) Generate ALL skills
0) Exit

Select a skill to generate (number or A for all): 14
```

## Output

- **Audio skills:** Output written to `script_<skill>_with_audio.json` with `audio_url` added to each item.
- **Describe Image:** Output written to `script_describeimage_with_images.json` with `image_url` added.

Assets are uploaded to GCS under `gs://<bucket>/<audio_prefix>/<name>.mp3` or `describeimage/image<N>.png`.

## Generator Scripts

To regenerate script data before running `main.py`:

| Script | Purpose |
|--------|---------|
| `python gen_answer_short_question.py` | Writes `script.json` with 100 unique Answer Short Question items (no recycled duplicates) |
| `python gen_describe_image.py` | Generates 40 Describe Image records (30 charts, 10 photos) |
| `python gen_group_discussion.py` | Generates Summarize Group Discussion dialogues |
| `python generate_mongo_script.py` | Regenerates `mongo_insert.js` for NoSQL Booster |

## Project Structure

```
audio/
├── main.py              # Entry point – run this
├── requirements.txt
├── gen_answer_short_question.py
├── gen_describe_image.py
├── gen_group_discussion.py
├── generate_mongo_script.py
├── PTE_SKILL_GENERATION_GUIDE.md   # Schema and generation details
├── private/
│   └── gsa_dev.json     # GCP credentials (create this)
├── script_*.json        # Input scripts per skill
├── script_*_with_audio.json   # Output with URLs
└── output/describe_image/    # Generated images (charts + Pexels photos), always saved locally
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `ModuleNotFoundError: No module named 'pydub'` | Activate the venv first: `source myenv/bin/activate` (or use `./myenv/bin/python main.py`). Ensure `pip install -r requirements.txt` was run inside the venv. |
| `Credentials not found` | Add `private/gsa_dev.json` with a valid GCP service account key |
| `matplotlib required` | `pip install matplotlib` (needed for Describe Image charts) |
| `ffmpeg` not found | Install ffmpeg (e.g. `brew install ffmpeg` on macOS) |
| Describe Image photos fail | Set `PEXELS_API_KEY` for photo items; chart-only items work without it |
| `HTTP Error 403: Forbidden` on Describe Image | GCS may block the `describeimage/` prefix or image uploads. Images are always saved to `output/describe_image/`; check bucket IAM if you need GCS upload. |
