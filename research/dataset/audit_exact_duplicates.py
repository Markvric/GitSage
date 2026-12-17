import csv
import hashlib
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(10 * 1024 * 1024)

TRAIN_FILE = Path("datasets/raw/nlbse2024/issues_train.csv")
TEST_FILE = Path("datasets/raw/nlbse2024/issues_test.csv")

OUTPUT_FILE = Path("research/dataset/exact_duplicate_audit.csv")


def load_records(filepath, split):
    records = []

    with filepath.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            body = (row["body"] or "").replace("\r\n", "\n").replace("\r", "\n").strip()

            if not body:
                continue

            body_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()

            records.append({
                "split": split,
                "repo": row["repo"],
                "title": row["title"],
                "label": row["label"],
                "created_at": row["created_at"],
                "body": body,
                "body_hash": body_hash,
            })

    return records


def main():
    train_records = load_records(TRAIN_FILE, "TRAIN")
    test_records = load_records(TEST_FILE, "TEST")

    train_hashes = defaultdict(list)
    test_hashes = defaultdict(list)

    for record in train_records:
        train_hashes[record["body_hash"]].append(record)

    for record in test_records:
        test_hashes[record["body_hash"]].append(record)

    matching_hashes = set(train_hashes) & set(test_hashes)

    print("=" * 60)
    print("CROSS-SPLIT EXACT BODY DUPLICATE AUDIT")
    print("=" * 60)

    print(f"TRAIN non-empty bodies: {len(train_records)}")
    print(f"TEST non-empty bodies: {len(test_records)}")
    print(f"Matching unique body hashes: {len(matching_hashes)}")

    audit_rows = []

    for body_hash in sorted(matching_hashes):
        train_matches = train_hashes[body_hash]
        test_matches = test_hashes[body_hash]

        for train in train_matches:
            for test in test_matches:
                same_repo = train["repo"] == test["repo"]
                same_title = train["title"] == test["title"]
                same_label = train["label"] == test["label"]

                audit_rows.append({
                    "body_hash": body_hash,
                    "train_repo": train["repo"],
                    "test_repo": test["repo"],
                    "train_title": train["title"],
                    "test_title": test["title"],
                    "train_label": train["label"],
                    "test_label": test["label"],
                    "train_created_at": train["created_at"],
                    "test_created_at": test["created_at"],
                    "same_repository": same_repo,
                    "same_title": same_title,
                    "same_label": same_label,
                    "body_length": len(train["body"]),
                })

    if audit_rows:
        fieldnames = list(audit_rows[0].keys())

        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

        with OUTPUT_FILE.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(audit_rows)

        print(f"\nDetailed audit saved to: {OUTPUT_FILE}")

        print("\nMatching records:")

        for index, row in enumerate(audit_rows, start=1):
            print(f"\nMatch {index}")
            print(f"  Repository: TRAIN={row['train_repo']} | TEST={row['test_repo']}")
            print(f"  Title identical: {row['same_title']}")
            print(f"  Label identical: {row['same_label']}")
            print(f"  Same repository: {row['same_repository']}")
            print(f"  Body length: {row['body_length']}")
    else:
        print("\nNo exact non-empty body matches found.")

    print("\nAudit completed.")


if __name__ == "__main__":
    main()