import csv
from pathlib import Path

csv.field_size_limit(10 * 1024 * 1024)

ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = ROOT / "datasets" / "processed" / "nlbse2024"

FILES = {
    "TRAIN": DATASET_DIR / "issues_train_cleaned.csv",
    "TEST": DATASET_DIR / "issues_test_cleaned.csv",
}


def inspect(split, filepath):

    print("\n" + "=" * 75)
    print(f"{split} SUSPICIOUS RECORDS")
    print("=" * 75)

    with open(
        filepath,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    suspicious = [
        row for row in rows
        if int(row["text_length"]) < 50
        or int(row["body_length"]) == 0
    ]

    print("Records found:", len(suspicious))

    for index, row in enumerate(suspicious, 1):

        print("\n" + "-" * 60)
        print("Record:", index)
        print("Repository:", row["repo"])
        print("Label:", row["label"])
        print("Title:", repr(row["title"]))
        print("Body:", repr(row["body_clean"][:500]))
        print("Text length:", row["text_length"])


def main():

    for split, filepath in FILES.items():

        inspect(split, filepath)


if __name__ == "__main__":
    main()