import csv
import json
import re

from collections import Counter, defaultdict
from pathlib import Path


# ==================================================
# CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = (
    ROOT / "datasets" / "processed" / "nlbse2024"
)

TRAIN_PATH = DATASET_DIR / "issues_train_cleaned.csv"
TEST_PATH = DATASET_DIR / "issues_test_cleaned.csv"

OUTPUT_CSV = (
    ROOT / "research" / "dataset"
    / "structured_fields_audit.csv"
)

OUTPUT_JSON = (
    ROOT / "models"
    / "structured_fields_audit.json"
)

LABELS = {"bug", "feature", "question"}


# ==================================================
# PATTERNS
# ==================================================

# TensorFlow:
# ### Issue type
#
# Bug

ISSUE_TYPE_HEADING = re.compile(
    r"(?im)^\s{0,3}"
    r"(?:#{1,6}\s*)?"
    r"\**\s*issue\s*type\s*\**"
    r"\s*:?\s*$"
)

# Inline format:
# Issue type: Bug

ISSUE_TYPE_INLINE = re.compile(
    r"(?im)^\s*"
    r"(?:[-*]\s*)?"
    r"\**\s*issue\s*type\s*\**"
    r"\s*[:：]\s*(.+?)\s*$"
)

# React:
# **Do you want to request a *feature* or report a *bug*?**
REACT_TYPE_PROMPT = re.compile(
    r"(?im)^\s*\**\s*"
    r"do you want to request a\s+\*?feature\*?"
    r"\s+or report a\s+\*?bug\*?"
    r"\?\s*\**\s*$"
)


# ==================================================
# TEXT NORMALIZATION
# ==================================================

def clean_value(value):

    if not value:
        return None

    value = re.sub(
        r"<[^>]+>",
        "",
        value
    )

    value = value.strip()

    value = value.strip("*_` ")

    value = re.sub(
        r"\s+",
        " ",
        value
    )

    return value or None


def next_nonempty_line(text, position):

    remaining = text[position:]

    for line in remaining.splitlines():

        value = line.strip()

        if not value:
            continue

        # Don't accidentally extract the next heading.
        if value.startswith("#"):
            return None

        if value.startswith("**What is"):
            return None

        return clean_value(value)

    return None


# ==================================================
# STRUCTURED FIELD EXTRACTION
# ==================================================

def extract_structured_field(body):

    if not body:
        return None, None

    # 1. Inline Issue type field.
    inline = ISSUE_TYPE_INLINE.search(body)

    if inline:

        value = clean_value(
            inline.group(1)
        )

        if value:
            return value, "issue_type_inline"

    # 2. Markdown heading followed by value.
    heading = ISSUE_TYPE_HEADING.search(body)

    if heading:

        value = next_nonempty_line(
            body,
            heading.end()
        )

        if value:
            return value, "issue_type_heading"

    # 3. React feature/bug question template.
    react = REACT_TYPE_PROMPT.search(body)

    if react:

        value = next_nonempty_line(
            body,
            react.end()
        )

        if value:
            return value, "react_type_prompt"

    return None, None


# ==================================================
# CONSERVATIVE CATEGORY MAPPING
# ==================================================

def map_issue_type(value):

    if not value:
        return None

    normalized = value.lower().strip()

    normalized = re.sub(
        r"[^a-z]+",
        " ",
        normalized
    ).strip()

    # Bug
    if normalized in {
        "bug",
        "bug report",
        "documentation bug",
        "defect",
    }:
        return "bug"

    # Feature
    if normalized in {
        "feature",
        "feature request",
        "documentation feature request",
        "enhancement",
    }:
        return "feature"

    # Question
    if normalized in {
        "question",
        "ask a question",
        "usage question",
    }:
        return "question"

    # Support, Build/Install and uncertain values
    # deliberately remain unmapped.
    return None


# ==================================================
# DATASET LOADING
# ==================================================

def load_records(path, split_name):

    csv.field_size_limit(
        10 * 1024 * 1024
    )

    records = []

    with open(
        path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        required = {
            "repo",
            "label",
            "body_clean",
        }

        missing = (
            required -
            set(reader.fieldnames or [])
        )

        if missing:
            raise ValueError(
                f"Missing columns: {sorted(missing)}"
            )

        for index, row in enumerate(reader):

            label = row["label"].strip().lower()

            if label not in LABELS:
                raise ValueError(
                    f"Unexpected label: {label}"
                )

            body = row["body_clean"] or ""

            extracted, extraction_method = (
                extract_structured_field(body)
            )

            mapped = map_issue_type(extracted)

            records.append({

                "split": split_name,

                "source_index": index,

                "repo": row["repo"],

                "title": row.get(
                    "title",
                    ""
                ),

                "actual_label": label,

                "extracted_type": extracted,

                "extraction_method": (
                    extraction_method
                ),

                "mapped_type": mapped,

            })

    return records


# ==================================================
# ANALYSIS
# ==================================================

def analyze(records):

    total = len(records)

    extracted = [
        row for row in records
        if row["extracted_type"]
    ]

    mapped = [
        row for row in extracted
        if row["mapped_type"]
    ]

    agreement = sum(
        row["actual_label"] == row["mapped_type"]
        for row in mapped
    )

    repository_stats = defaultdict(
        lambda: {
            "total": 0,
            "extracted": 0,
        }
    )

    for row in records:

        repo = row["repo"]

        repository_stats[repo]["total"] += 1

        if row["extracted_type"]:
            repository_stats[repo]["extracted"] += 1

    return {

        "total_records": total,

        "records_with_structured_field": len(
            extracted
        ),

        "records_without_structured_field": (
            total - len(extracted)
        ),

        "coverage": (
            len(extracted) / total
            if total else 0
        ),

        "raw_values": dict(
            Counter(
                row["extracted_type"]
                for row in extracted
            )
        ),

        "extraction_methods": dict(
            Counter(
                row["extraction_method"]
                for row in extracted
            )
        ),

        "mapped_values": dict(
            Counter(
                row["mapped_type"]
                for row in mapped
            )
        ),

        "mappable_records": len(mapped),

        "agreement": agreement,

        "disagreement": (
            len(mapped) - agreement
        ),

        "agreement_rate": (
            agreement / len(mapped)
            if mapped else 0
        ),

        "repository_statistics": dict(
            repository_stats
        ),

    }


# ==================================================
# REPORTING
# ==================================================

def print_report(name, report):

    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)

    print(
        "Total records:",
        report["total_records"]
    )

    print(
        "Structured fields:",
        report["records_with_structured_field"]
    )

    print(
        "Coverage:",
        f"{report['coverage']:.2%}"
    )

    print("\nExtraction methods:")

    for key, value in report[
        "extraction_methods"
    ].items():

        print(f"  {key}: {value}")

    print("\nRaw extracted values:")

    for key, value in sorted(
        report["raw_values"].items(),
        key=lambda item: item[1],
        reverse=True
    ):

        print(f"  {key!r}: {value}")

    print("\nMapped categories:")

    for key, value in report[
        "mapped_values"
    ].items():

        print(f"  {key}: {value}")

    print("\nLabel agreement:")

    print(
        "  Mappable:",
        report["mappable_records"]
    )

    print(
        "  Agreement:",
        report["agreement"]
    )

    print(
        "  Disagreement:",
        report["disagreement"]
    )

    print(
        "  Agreement rate:",
        f"{report['agreement_rate']:.2%}"
    )

    print("\nRepository statistics:")

    for repo, stats in sorted(
        report["repository_statistics"].items()
    ):

        print(
            f"  {repo}: "
            f"{stats['extracted']}/"
            f"{stats['total']}"
        )


# ==================================================
# MAIN
# ==================================================

def main():

    print("=" * 65)
    print("GITSAGE - STRUCTURED FIELD AUDIT V2")
    print("=" * 65)

    train = load_records(
        TRAIN_PATH,
        "train"
    )

    test = load_records(
        TEST_PATH,
        "test"
    )

    train_report = analyze(train)

    test_report = analyze(test)

    print_report(
        "TRAINING DATASET",
        train_report
    )

    print_report(
        "TEST DATASET - DESCRIPTIVE ONLY",
        test_report
    )

    # Export extracted records.
    OUTPUT_CSV.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_CSV,
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        fields = [
            "split",
            "source_index",
            "repo",
            "title",
            "actual_label",
            "extracted_type",
            "extraction_method",
            "mapped_type",
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        for row in train + test:

            if row["extracted_type"]:

                writer.writerow({
                    key: row[key]
                    for key in fields
                })

    # Export aggregate report.
    OUTPUT_JSON.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_JSON,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            {
                "train": train_report,
                "test_descriptive_only": test_report,
                "mapping_policy": (
                    "Conservative exact-category mapping. "
                    "Ambiguous values remain unmapped."
                )
            },
            file,
            indent=4
        )

    print("\n" + "=" * 65)
    print("AUDIT COMPLETE")
    print("=" * 65)

    print("CSV:", OUTPUT_CSV)
    print("JSON:", OUTPUT_JSON)


if __name__ == "__main__":
    main()