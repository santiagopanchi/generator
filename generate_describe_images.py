"""
Generate images for PTE Describe Image task.

- Reads script_describeimage.json.
- Generates charts from chart data using matplotlib.
- Uploads to GCS (describeimage/ directory).
- Writes script_describeimage_with_images.json with image_url added.
"""

import io
import json
import os
from pathlib import Path

from google.cloud import storage

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

BASE_DIR = Path(__file__).parent
SCRIPT_PATH = BASE_DIR / "script_describeimage.json"
OUTPUT_PATH = BASE_DIR / "script_describeimage_with_images.json"
BUCKET_NAME = os.environ.get("GCS_BUCKET", "mightyideas-pte-audio")
CREDENTIALS_PATH = BASE_DIR / "private" / "gsa_dev.json"


def ensure_credentials():
    if CREDENTIALS_PATH.exists():
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(CREDENTIALS_PATH)
    else:
        raise FileNotFoundError(
            f"Credentials not found at {CREDENTIALS_PATH}. "
            "Ensure private/gsa_dev.json exists with GCP service account key."
        )


def generate_bar_chart(chart: dict) -> bytes:
    """Generate a grouped bar chart and return PNG bytes."""
    fig, ax = plt.subplots(figsize=(8, 5))
    categories = chart["categories"]
    series = chart["series"]
    x = range(len(categories))
    width = 0.8 / len(series)

    for i, s in enumerate(series):
        offset = (i - len(series) / 2 + 0.5) * width
        bars = ax.bar(
            [xi + offset for xi in x],
            s["data"],
            width,
            label=s["name"],
        )

    ax.set_xlabel("Quarter")
    ax.set_ylabel("Sales (millions)")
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


def generate_pie_chart(chart: dict) -> bytes:
    """Generate a pie chart and return PNG bytes."""
    fig, ax = plt.subplots(figsize=(8, 6))
    labels = chart["labels"]
    values = chart["values"]
    colours = plt.cm.Set3(range(len(labels)))

    wedges, texts, autotexts = ax.pie(
        values,
        labels=labels,
        autopct="%1.0f%%",
        colors=colours,
        startangle=90,
    )
    for t in texts:
        t.set_fontsize(10)
    ax.set_title(chart.get("title", "Chart"))
    ax.axis("equal")

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close()
    return buf.getvalue()


def generate_image(item: dict) -> bytes:
    """Generate image from item's chart data."""
    chart = item.get("chart", {})
    ctype = chart.get("type", "bar")
    if ctype == "bar":
        return generate_bar_chart(chart)
    if ctype == "pie":
        return generate_pie_chart(chart)
    raise ValueError(f"Unsupported chart type: {ctype}")


def upload_to_gcs(
    storage_client: storage.Client,
    bucket_name: str,
    blob_name: str,
    content: bytes,
    content_type: str = "image/png",
) -> str:
    bucket = storage_client.bucket(bucket_name)
    blob = bucket.blob(blob_name)
    blob.upload_from_string(content, content_type=content_type)
    return f"gs://{bucket_name}/{blob_name}"


def main():
    if not HAS_MATPLOTLIB:
        print("Error: matplotlib is required. Run: pip install matplotlib")
        return

    ensure_credentials()

    if not SCRIPT_PATH.exists():
        print(f"Script not found: {SCRIPT_PATH}")
        return

    with open(SCRIPT_PATH, "r", encoding="utf-8") as f:
        items = json.load(f)

    storage_client = storage.Client()
    results = []
    failed = []

    for item in items:
        item_id = item.get("id", "unknown")
        name = item.get("name", str(item_id))
        blob_name = item.get("image_path") or f"describeimage/{name}"
        print(f"Processing [describe_image] id={item_id}: {name}...")

        if "chart" not in item:
            print(f"  -> Skipped: no chart data")
            results.append(item)
            continue

        try:
            image_bytes = generate_image(item)
            gcs_url = upload_to_gcs(
                storage_client, BUCKET_NAME, blob_name, image_bytes
            )
            results.append({**item, "image_url": gcs_url})
            print(f"  -> Uploaded to {gcs_url}")
        except Exception as e:
            print(f"  -> Error: {e}")
            results.append(item)
            failed.append({"id": item_id, "name": name, "error": str(e)})

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n--- Summary ---")
    print(f"Total: {len(items)} | Succeeded: {len([r for r in results if 'image_url' in r])} | Failed: {len(failed)}")
    print(f"Output: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
