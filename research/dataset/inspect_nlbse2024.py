
import csv
from collections import Counter
from pathlib import Path

# Allow large GitHub issue descriptions.
csv.field_size_limit(10 * 1024 * 1024)

DATASET_DIR = Path("datasets/raw/nlbse2024")

FILES = {
    "TRAIN": DATASET_DIR / "issues_train.csv",
    "TEST": DATASET_DIR / "issues_test.csv",
}

LABEL_CANDIDATES = {
    "label", "labels", "category", "class",
    "issue_type", "type",
}

REPOSITORY_CANDIDATES = {
    "repository", "repo", "project",
}


def inspect_file(path: Path, name: str):

    print(f"\n{'=' * 60}")
    print(f"{name} DATASET")
    print("=" * 60)

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)
        columns = reader.fieldnames

        if not columns:
            print("ERROR: No columns detected.")
            return None

        print("\nColumns:")
        for column in columns:
            print(f"  - {column}")

        normalized = {
            column.lower().strip(): column
            for column in columns
        }

        label_column = next(
            (
                normalized[c]
                for c in LABEL_CANDIDATES
                if c in normalized
            ),
            None,
        )

        repository_column = next(
            (
                normalized[c]
                for c in REPOSITORY_CANDIDATES
                if c in normalized
            ),
            None,
        )

        title_column = normalized.get("title")
        body_column = normalized.get("body")
        date_column = normalized.get("created_at")

        if not all([
            label_column,
            repository_column,
            title_column,
            body_column,
            date_column,
        ]):
            print("ERROR: Required dataset columns are missing.")
            return None

        row_count = 0
        missing = Counter()
        labels = Counter()
        repositories = Counter()
        seen_rows = set()
        duplicate_rows = 0

        issue_records = {}

        for row in reader:

            row_count += 1

            for column, value in row.items():
                if value is None or not value.strip():
                    missing[column] += 1

            label = row[label_column].strip()
            if label:
                labels[label] += 1

            repository = row[repository_column].strip()
            if repository:
                repositories[repository] += 1

            row_signature = tuple(
                (value or "").strip()
                for value in row.values()
            )

            if row_signature in seen_rows:
                duplicate_rows += 1
            else:
                seen_rows.add(row_signature)

            key = (
                row[repository_column].strip(),
                row[title_column].strip(),
            )

            issue_records.setdefault(key, []).append(row)

    print(f"\nTotal records: {row_count}")

    print("\nMissing values:")
    for column in columns:
        print(f"  {column}: {missing[column]}")

    print(f"\nExact duplicate rows: {duplicate_rows}")

    print("\nLabel distribution:")
    for label, count in labels.most_common():
        percentage = count / row_count * 100
        print(f"  {label}: {count} ({percentage:.2f}%)")

    print(f"\nUnique repositories: {len(repositories)}")
    for repository, count in repositories.most_common():
        print(f"  {repository}: {count}")

    return {
        "rows": row_count,
        "records": issue_records,
        "labels": labels,
        "columns": columns,
        "body_column": body_column,
        "date_column": date_column,
        "label_column": label_column,
    }


def investigate_overlap(train, test):

    train_records = train["records"]
    test_records = test["records"]

    overlap = set(train_records).intersection(test_records)

    print(f"\n{'=' * 60}")
    print("TRAIN/TEST OVERLAP AUDIT")
    print("=" * 60)

    print(f"Matching repository/title keys: {len(overlap)}")

    exact_body_matches = 0
    exact_record_matches = 0

    for key in sorted(overlap):

        train_rows = train_records[key]
        test_rows = test_records[key]

        train_body_column = train["body_column"]
        test_body_column = test["body_column"]

        train_date_column = train["date_column"]
        test_date_column = test["date_column"]

        train_label_column = train["label_column"]
        test_label_column = test["label_column"]

        # Normalize body text and exclude empty bodies.
        train_bodies = {
            (row[train_body_column] or "").strip()
            for row in train_rows
            if (row[train_body_column] or "").strip()
        }

        test_bodies = {
            (row[test_body_column] or "").strip()
            for row in test_rows
            if (row[test_body_column] or "").strip()
        }

        common_bodies = train_bodies.intersection(test_bodies)

        # Compare normalized body, date and label combinations.
        train_signatures = {
            (
                (row[train_body_column] or "").strip(),
                (row[train_date_column] or "").strip(),
                (row[train_label_column] or "").strip(),
            )
            for row in train_rows
        }

        test_signatures = {
            (
                (row[test_body_column] or "").strip(),
                (row[test_date_column] or "").strip(),
                (row[test_label_column] or "").strip(),
            )
            for row in test_rows
        }

        common_records = train_signatures.intersection(test_signatures)

        exact_body_matches += len(common_bodies)
        exact_record_matches += len(common_records)

        print(f"\nRepository: {key[0]}")
        print(f"Title: {key[1]}")
        print(f"Training records: {len(train_rows)}")
        print(f"Testing records: {len(test_rows)}")
        print(f"Unique training bodies: {len(train_bodies)}")
        print(f"Unique testing bodies: {len(test_bodies)}")
        print(f"Identical unique bodies: {len(common_bodies)}")

        for body in sorted(common_bodies):

            print("\n  Matching body details:")
            print(f"  Body length: {len(body)}")
            print(f"  Body preview: {repr(body[:300])}")

            for split_name, rows, body_column, date_column, label_column in [
                (
                    "TRAIN",
                    train_rows,
                    train_body_column,
                    train_date_column,
                    train_label_column,
                ),
                (
                    "TEST",
                    test_rows,
                    test_body_column,
                    test_date_column,
                    test_label_column,
                ),
            ]:

                for row in rows:

                    current_body = (
                        row[body_column] or ""
                    ).strip()

                    if current_body == body:
                        print(
                            f"  {split_name}: "
                            f"date={row[date_column]}, "
                            f"label={row[label_column]}"
                        )

        print(
            "Identical body/date/label combinations: "
            f"{len(common_records)}"
        )

    print("\n" + "=" * 60)
    print("FINAL SUMMARY")
    print("=" * 60)

    print(f"Matching repository/title keys: {len(overlap)}")
    print(f"Identical non-empty unique bodies: {exact_body_matches}")
    print(
        "Identical body/date/label combinations: "
        f"{exact_record_matches}"
    )

    print("\nNote:")
    print("Matching titles alone do not prove duplicate issues.")
    print("Identical bodies require contextual investigation.")
    print("Empty bodies are excluded from body-match comparisons.")
    print("Issue IDs are unavailable in this dataset.")


def main():

    results = {}

    for name, path in FILES.items():

        if not path.exists():
            print(f"ERROR: Missing file: {path}")
            return

        results[name] = inspect_file(path, name)

        if results[name] is None:
            return

    investigate_overlap(
        results["TRAIN"],
        results["TEST"],
    )

    print("\nInspection completed.")


if __name__ == "__main__":
    main()