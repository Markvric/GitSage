import csv
import hashlib
import re
import unicodedata

from collections import defaultdict
from pathlib import Path


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "datasets" / "raw" / "nlbse2024"
OUTPUT_DIR = PROJECT_ROOT / "datasets" / "processed" / "nlbse2024"

FILES = {
    "train": RAW_DIR / "issues_train.csv",
    "test": RAW_DIR / "issues_test.csv",
}

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

csv.field_size_limit(10 * 1024 * 1024)


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_text(text):
    """
    Normalize Unicode, line endings and whitespace.
    Preserve meaningful paragraph structure.
    """

    if not text:
        return ""

    text = unicodedata.normalize("NFC", text)

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    lines = []

    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line)
        lines.append(line.strip())

    text = "\n".join(lines)

    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# ============================================================
# HTML COMMENT REMOVAL
# ============================================================

def remove_html_comments(text):
    """
    Remove HTML comments, which often contain issue templates.
    """

    return re.sub(
        r"<!--.*?-->",
        " ",
        text,
        flags=re.DOTALL
    )


# ============================================================
# CLEANING
# ============================================================

def clean_text(text):
    """
    Conservative cleaning.

    We intentionally preserve:
    - URLs
    - Markdown
    - Code snippets
    - Technical terminology
    - Error messages
    """

    text = remove_html_comments(text)

    text = normalize_text(text)

    return text


# ============================================================
# HASHING
# ============================================================

def generate_hash(text):

    if not text:
        return ""

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


# ============================================================
# DATASET PROCESSING
# ============================================================

def process_dataset(split, filepath):

    print(f"\nProcessing {split.upper()} dataset...")

    processed_rows = []

    with open(
        filepath,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:

            original_title = row.get("title") or ""
            original_body = row.get("body") or ""

            # Normalized version
            title_normalized = normalize_text(original_title)
            body_normalized = normalize_text(original_body)

            # Cleaned version
            title_clean = clean_text(title_normalized)
            body_clean = clean_text(body_normalized)

            # Combine title and body
            combined_text = (
                title_clean + "\n\n" + body_clean
            ).strip()

            # Preserve original label, add normalized label
            label_normalized = (
                row.get("label") or ""
            ).strip().lower()

            # Quality indicators
            body_missing = not body_normalized

            low_information = (
                len(body_clean) < 30
            )

            # Hash cleaned body
            body_hash = generate_hash(body_clean)

            processed_row = {
                **row,

                "title_normalized": title_normalized,
                "body_normalized": body_normalized,

                "title_clean": title_clean,
                "body_clean": body_clean,

                "text": combined_text,

                "label_normalized": label_normalized,

                "body_missing": body_missing,
                "low_information": low_information,

                "body_clean_sha256": body_hash,

                "title_length": len(title_clean),
                "body_length": len(body_clean),
                "text_length": len(combined_text),
            }

            processed_rows.append(processed_row)

    print(f"Records processed: {len(processed_rows)}")

    return processed_rows


# ============================================================
# CSV EXPORT
# ============================================================

def save_csv(rows, output_path):

    if not rows:
        print(f"WARNING: No records to save: {output_path}")
        return

    fieldnames = list(rows[0].keys())

    with open(
        output_path,
        "w",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved: {output_path}")


# ============================================================
# DUPLICATE BODY AUDIT
# ============================================================

def generate_duplicate_audit(all_datasets):

    print("\nGenerating duplicate-body audit...")

    groups = defaultdict(list)

    for split, rows in all_datasets.items():

        for row in rows:

            body_hash = row["body_clean_sha256"]

            if not body_hash:
                continue

            groups[body_hash].append({
                "split": split,
                "repo": row["repo"],
                "title": row["title"],
                "label": row["label"],
                "body_length": row["body_length"],
            })

    audit_rows = []

    for body_hash, records in groups.items():

        if len(records) < 2:
            continue

        splits = {record["split"] for record in records}

        for record in records:

            audit_rows.append({
                "body_sha256": body_hash,
                "split": record["split"],
                "repo": record["repo"],
                "title": record["title"],
                "label": record["label"],
                "body_length": record["body_length"],
                "record_count": len(records),
                "cross_split_match": len(splits) > 1,
            })

    output_path = OUTPUT_DIR / "duplicate_body_audit.csv"

    if audit_rows:
        save_csv(audit_rows, output_path)
    else:
        print("No repeated non-empty bodies found.")

    cross_split_hashes = sum(
        1
        for records in groups.values()
        if len({r["split"] for r in records}) > 1
    )

    print(f"Repeated body groups: {sum(len(r) > 1 for r in groups.values())}")
    print(f"Cross-split matching body groups: {cross_split_hashes}")


# ============================================================
# MAIN
# ============================================================

def main():

    all_datasets = {}

    print("=" * 65)
    print("GITSAGE - NLBSE 2024 PREPROCESSING")
    print("=" * 65)

    for split, filepath in FILES.items():

        if not filepath.exists():
            raise FileNotFoundError(filepath)

        rows = process_dataset(split, filepath)

        all_datasets[split] = rows

        # Normalized output
        normalized_path = (
            OUTPUT_DIR / f"issues_{split}_normalized.csv"
        )

        normalized_rows = []

        for row in rows:

            normalized_rows.append({
                **row,
                "title": row["title_normalized"],
                "body": row["body_normalized"],
            })

        save_csv(normalized_rows, normalized_path)

        # Cleaned output
        cleaned_path = (
            OUTPUT_DIR / f"issues_{split}_cleaned.csv"
        )

        save_csv(rows, cleaned_path)

        # Quality statistics
        missing_count = sum(
            row["body_missing"] for row in rows
        )

        low_info_count = sum(
            row["low_information"] for row in rows
        )

        print(f"\n{split.upper()} QUALITY REPORT")
        print("-" * 40)
        print(f"Total records: {len(rows)}")
        print(f"Missing bodies: {missing_count}")
        print(f"Low-information bodies: {low_info_count}")

    generate_duplicate_audit(all_datasets)

    print("\n" + "=" * 65)
    print("PREPROCESSING COMPLETED")
    print("=" * 65)


if __name__ == "__main__":
    main()