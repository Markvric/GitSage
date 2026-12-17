import csv
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

csv.field_size_limit(10 * 1024 * 1024)

ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = ROOT / "datasets" / "processed" / "nlbse2024"

FILES = {
    "train": DATASET_DIR / "issues_train_cleaned.csv",
    "test": DATASET_DIR / "issues_test_cleaned.csv",
}

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were",
    "to", "of", "in", "on", "for", "with", "and",
    "or", "but", "this", "that", "it", "be", "as",
    "by", "from", "at", "i", "we", "you", "my",
    "our", "your", "not", "have", "has", "had",
    "can", "could", "would", "should", "if", "when",
    "what", "how", "why", "which", "who", "will",
    "do", "does", "did", "there", "their", "they",
    "them", "then", "than", "so", "no", "yes",
    "all", "any", "some", "more", "also", "into",
    "using", "use", "used", "get", "got", "one",
    "two", "after", "before", "up", "down",
}


def load_records(filepath):

    with open(
        filepath,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def describe(values):

    if not values:
        return "No data"

    return (
        f"count={len(values)}, "
        f"mean={statistics.mean(values):.2f}, "
        f"median={statistics.median(values):.2f}, "
        f"min={min(values)}, "
        f"max={max(values)}"
    )


def tokenize(text):

    words = re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9_+#.-]*\b",
        text.lower()
    )

    return [
        word for word in words
        if word not in STOPWORDS and len(word) > 2
    ]


def analyze_split(split, filepath):

    rows = load_records(filepath)

    print("\n" + "=" * 70)
    print(f"{split.upper()} EXPLORATORY DATA ANALYSIS")
    print("=" * 70)

    print("\n1. DATASET OVERVIEW")
    print("-" * 50)

    print("Total records:", len(rows))

    labels = Counter(row["label_normalized"] for row in rows)

    for label, count in sorted(labels.items()):
        print(f"{label:12}: {count}")

    print("\n2. TEXT LENGTH BY LABEL")
    print("-" * 50)

    grouped = defaultdict(lambda: {
        "title": [],
        "body": [],
        "text": [],
    })

    for row in rows:

        label = row["label_normalized"]

        grouped[label]["title"].append(int(row["title_length"]))
        grouped[label]["body"].append(int(row["body_length"]))
        grouped[label]["text"].append(int(row["text_length"]))

    for label, values in sorted(grouped.items()):

        print(f"\n{label.upper()}")

        for field, lengths in values.items():
            print(f"{field:8}: {describe(lengths)}")

    print("\n3. TEXT LENGTH BY REPOSITORY")
    print("-" * 50)

    repositories = defaultdict(list)

    for row in rows:
        repositories[row["repo"]].append(int(row["text_length"]))

    for repo, lengths in sorted(repositories.items()):

        print(f"{repo:25}: {describe(lengths)}")

    print("\n4. DATA QUALITY")
    print("-" * 50)

    missing = sum(
        row["body_missing"].lower() == "true"
        for row in rows
    )

    low_information = sum(
        row["low_information"].lower() == "true"
        for row in rows
    )

    print("Missing bodies:", missing)
    print("Low-information bodies:", low_information)

    print("\n5. TOP WORDS BY CLASS")
    print("-" * 50)

    for label in sorted(grouped):

        word_counts = Counter()

        for row in rows:

            if row["label_normalized"] == label:

                combined = (
                    row["title_clean"] + " " + row["body_clean"]
                )

                word_counts.update(tokenize(combined))

        print(f"\n{label.upper()}")

        for word, count in word_counts.most_common(15):
            print(f"  {word:20} {count}")

    print("\n6. EMPTY OR VERY SHORT TEXT RECORDS")
    print("-" * 50)

    suspicious = [
        row for row in rows
        if int(row["text_length"]) < 50
    ]

    print("Records with combined text under 50 characters:",
          len(suspicious))

    for row in suspicious[:10]:

        print(
            f"  [{row['label_normalized']}] "
            f"{row['repo']} | {row['title'][:80]}"
        )


def main():

    for split, filepath in FILES.items():

        if not filepath.exists():
            raise FileNotFoundError(filepath)

        analyze_split(split, filepath)


if __name__ == "__main__":
    main()