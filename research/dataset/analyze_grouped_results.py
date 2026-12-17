import csv
from collections import defaultdict
from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)


ROOT = Path(__file__).resolve().parents[2]

PREDICTIONS_PATH = (
    ROOT / "research" / "dataset"
    / "grouped_cv_predictions.csv"
)

LABELS = ["bug", "feature", "question"]


def load_predictions():

    records = []

    with open(
        PREDICTIONS_PATH,
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            records.append(row)

    return records


def analyze_repository(records, experiment):

    repositories = defaultdict(list)

    for row in records:

        if row["experiment"] == experiment:
            repositories[row["repo"]].append(row)

    print("\n" + "=" * 75)
    print(f"REPOSITORY ANALYSIS: {experiment}")
    print("=" * 75)

    for repo, rows in sorted(repositories.items()):

        actual = [row["actual_label"] for row in rows]
        predicted = [row["predicted_label"] for row in rows]

        accuracy = accuracy_score(actual, predicted)

        macro_f1 = f1_score(
            actual,
            predicted,
            labels=LABELS,
            average="macro",
            zero_division=0,
        )

        print(f"\nRepository: {repo}")
        print(f"Records: {len(rows)}")
        print(f"Accuracy: {accuracy:.4f}")
        print(f"Macro F1: {macro_f1:.4f}")

        print("\nClass-wise performance:")

        print(
            classification_report(
                actual,
                predicted,
                labels=LABELS,
                zero_division=0,
            )
        )

        print("Confusion Matrix:")
        print("Label order:", LABELS)

        print(
            confusion_matrix(
                actual,
                predicted,
                labels=LABELS,
            )
        )


def main():

    records = load_predictions()

    print("=" * 75)
    print("GITSAGE - GROUPED VALIDATION ERROR ANALYSIS")
    print("=" * 75)

    print(f"\nPrediction records: {len(records)}")

    experiments = sorted({
        row["experiment"] for row in records
    })

    for experiment in experiments:
        analyze_repository(records, experiment)

    print("\n" + "=" * 75)
    print("ERROR ANALYSIS COMPLETED")
    print("=" * 75)


if __name__ == "__main__":
    main()