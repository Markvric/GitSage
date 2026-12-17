import csv
from collections import Counter, defaultdict
from pathlib import Path

csv.field_size_limit(10 * 1024 * 1024)

ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = ROOT / "datasets" / "processed" / "nlbse2024"

FILES = {
    "train": DATASET_DIR / "issues_train_cleaned.csv",
    "test": DATASET_DIR / "issues_test_cleaned.csv",
}

EXPECTED_LABELS = {
    "bug",
    "feature",
    "question",
}


def audit_dataset(split, filepath):

    print(f"\n{'=' * 60}")
    print(f"{split.upper()} LABEL AUDIT")
    print("=" * 60)

    with open(
        filepath,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    labels = Counter()
    repository_labels = defaultdict(Counter)
    invalid_records = []

    for index, row in enumerate(rows, start=1):

        label = (row.get("label_normalized") or "").strip()

        labels[label] += 1
        repository_labels[row["repo"]][label] += 1

        if label not in EXPECTED_LABELS:
            invalid_records.append((index, label, row["title"]))

    print("Total records:", len(rows))

    print("\nOverall label distribution:")

    for label in sorted(EXPECTED_LABELS):
        count = labels[label]
        percentage = count / len(rows) * 100 if rows else 0

        print(
            f"{label:15} {count:5} "
            f"({percentage:.2f}%)"
        )

    print("\nRepository-wise distribution:")

    for repo, distribution in sorted(repository_labels.items()):

        print(f"\n{repo}")

        for label in sorted(EXPECTED_LABELS):
            print(f"  {label:12}: {distribution[label]}")

    print("\nInvalid labels:", len(invalid_records))

    for index, label, title in invalid_records:
        print(f"  Row {index}: {label!r} | {title[:100]}")

    return {
        "total": len(rows),
        "labels": labels,
        "invalid": invalid_records,
    }


def main():

    results = {}

    for split, filepath in FILES.items():

        if not filepath.exists():
            raise FileNotFoundError(filepath)

        results[split] = audit_dataset(split, filepath)

    print("\n" + "=" * 60)
    print("FINAL LABEL VALIDATION")
    print("=" * 60)

    for split, result in results.items():

        valid = (
            len(result["invalid"]) == 0
            and set(result["labels"]).issubset(EXPECTED_LABELS)
            and set(result["labels"]) == EXPECTED_LABELS
        )

        print(f"{split.upper()}: {'PASS' if valid else 'FAIL'}")

    if any(
        len(result["invalid"]) > 0
        for result in results.values()
    ):
        raise ValueError("Unexpected labels detected.")


if __name__ == "__main__":
    main()