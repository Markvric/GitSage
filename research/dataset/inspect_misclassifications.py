
import csv
from pathlib import Path
from collections import Counter

from sklearn.model_selection import GroupKFold


ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    ROOT / "datasets" / "processed" / "nlbse2024"
    / "issues_train_cleaned.csv"
)

PREDICTIONS_PATH = (
    ROOT / "research" / "dataset"
    / "grouped_cv_predictions.csv"
)

OUTPUT_PATH = (
    ROOT / "research" / "dataset"
    / "misclassified_issues.csv"
)

LABELS = ["bug", "feature", "question"]
N_SPLITS = 5


def load_csv(path):

    csv.field_size_limit(10 * 1024 * 1024)

    with open(
        path,
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        return list(csv.DictReader(file))


def reconstruct_predictions(dataset, prediction_rows, experiment):

    groups = [row["repo"] for row in dataset]

    indices_in_fold_order = []

    splitter = GroupKFold(n_splits=N_SPLITS)

    dummy_x = list(range(len(dataset)))
    dummy_y = [row["label_normalized"] for row in dataset]

    for _, test_indices in splitter.split(
        dummy_x,
        dummy_y,
        groups,
    ):
        indices_in_fold_order.extend(test_indices)

    experiment_rows = [
        row for row in prediction_rows
        if row["experiment"] == experiment
    ]

    if len(experiment_rows) != len(indices_in_fold_order):
        raise ValueError(
            f"Prediction count mismatch for {experiment}"
        )

    reconstructed = []

    for source_index, prediction in zip(
        indices_in_fold_order,
        experiment_rows,
    ):

        source = dataset[source_index]

        if source["repo"] != prediction["repo"]:
            raise ValueError(
                "Repository mismatch while reconstructing "
                f"prediction at source index {source_index}"
            )

        if source["label_normalized"] != prediction["actual_label"]:
            raise ValueError(
                "Actual label mismatch while reconstructing "
                f"prediction at source index {source_index}"
            )

        reconstructed.append({
            "source_index": source_index,
            "repo": source["repo"],
            "title": source["title"],
            "body": source["body_clean"],
            "actual_label": prediction["actual_label"],
            "predicted_label": prediction["predicted_label"],
            "correct": prediction["correct"],
            "body_length": len(source["body_clean"]),
        })

    return reconstructed


def main():

    print("=" * 70)
    print("GITSAGE - MISCLASSIFICATION INSPECTION")
    print("=" * 70)

    dataset = load_csv(DATASET_PATH)
    predictions = load_csv(PREDICTIONS_PATH)

    all_errors = []

    for experiment in ["TITLE + BODY", "TITLE ONLY"]:

        reconstructed = reconstruct_predictions(
            dataset,
            predictions,
            experiment,
        )

        errors = [
            row for row in reconstructed
            if row["correct"].lower() != "true"
        ]

        all_errors.extend([
            {"experiment": experiment, **row}
            for row in errors
        ])

        print(f"\nExperiment: {experiment}")
        print(f"Total errors: {len(errors)}")

        error_patterns = Counter(
            (
                row["actual_label"],
                row["predicted_label"],
            )
            for row in errors
        )

        print("\nMost frequent error patterns:")

        for (actual, predicted), count in error_patterns.most_common():
            print(f"  {actual} -> {predicted}: {count}")

    # Save all misclassified examples.

    with open(
        OUTPUT_PATH,
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        fieldnames = [
            "experiment",
            "source_index",
            "repo",
            "title",
            "body",
            "actual_label",
            "predicted_label",
            "correct",
            "body_length",
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(all_errors)

    print("\n" + "=" * 70)
    print("MISCLASSIFICATION EXPORT COMPLETED")
    print("=" * 70)

    print(f"Total misclassified records: {len(all_errors)}")
    print(f"Saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
