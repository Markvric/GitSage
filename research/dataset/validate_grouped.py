import csv
import json
from pathlib import Path
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix,
)
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline


# --------------------------------------------------
# PATHS AND CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    ROOT / "datasets" / "processed" / "nlbse2024"
    / "issues_train_cleaned.csv"
)

OUTPUT_DIR = ROOT / "research" / "dataset"
MODEL_DIR = ROOT / "models"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

LABELS = ["bug", "feature", "question"]

N_SPLITS = 5
RANDOM_STATE = 42


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

def load_dataset():

    csv.field_size_limit(10 * 1024 * 1024)

    records = []

    with open(
        DATASET_PATH,
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        required_columns = {
            "repo",
            "label_normalized",
            "title_clean",
            "text",
        }

        available_columns = set(reader.fieldnames or [])
        missing_columns = required_columns - available_columns

        if missing_columns:
            raise ValueError(
                f"Missing required CSV columns: {sorted(missing_columns)}\n"
                f"Available columns: {reader.fieldnames}"
            )

        for row in reader:
            records.append(row)

    if not records:
        raise ValueError("Dataset is empty.")

    return records


# --------------------------------------------------
# MODEL PIPELINE
# --------------------------------------------------

def build_pipeline():

    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                ngram_range=(1, 2),
                min_df=2,
                max_df=0.95,
                sublinear_tf=True,
                max_features=50000,
            ),
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=2000,
                class_weight=None,
                random_state=RANDOM_STATE,
            ),
        ),
    ])


# --------------------------------------------------
# GROUPED VALIDATION
# --------------------------------------------------

def run_experiment(records, input_column, experiment_name):

    print("\n" + "=" * 70)
    print(f"EXPERIMENT: {experiment_name}")
    print("=" * 70)

    X = [row[input_column] for row in records]
    y = [row["label_normalized"].strip().lower() for row in records]
    groups = [row["repo"].strip() for row in records]

    invalid_labels = set(y) - set(LABELS)

    if invalid_labels:
        raise ValueError(
            f"Unexpected labels found: {sorted(invalid_labels)}"
        )

    group_counts = Counter(groups)

    if len(group_counts) < N_SPLITS:
        raise ValueError(
            f"Need at least {N_SPLITS} repositories, "
            f"but found {len(group_counts)}."
        )

    print("\nRepository distribution:")

    for repo, count in sorted(group_counts.items()):
        print(f"  {repo}: {count}")

    group_kfold = GroupKFold(n_splits=N_SPLITS)

    all_true = []
    all_predictions = []
    all_indices = []
    fold_results = []

    for fold_number, (train_indices, test_indices) in enumerate(
        group_kfold.split(X, y, groups),
        start=1,
    ):

        X_train = [X[i] for i in train_indices]
        X_test = [X[i] for i in test_indices]

        y_train = [y[i] for i in train_indices]
        y_test = [y[i] for i in test_indices]

        test_repositories = sorted({
            groups[i] for i in test_indices
        })

        print(f"\nFold {fold_number}/{N_SPLITS}")
        print(f"Held-out repository: {test_repositories}")
        print(f"Training records: {len(train_indices)}")
        print(f"Testing records: {len(test_indices)}")

        # Confirm that the held-out repository
        # does not appear in the training data.

        train_repositories = {
            groups[i] for i in train_indices
        }

        assert not (
            set(test_repositories) & train_repositories
        ), "Repository leakage detected!"

        model = build_pipeline()

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)

        accuracy = accuracy_score(y_test, predictions)

        macro_f1 = f1_score(
            y_test,
            predictions,
            labels=LABELS,
            average="macro",
            zero_division=0,
        )

        print(f"Accuracy: {accuracy:.4f}")
        print(f"Macro F1: {macro_f1:.4f}")

        fold_results.append({
            "fold": fold_number,
            "held_out_repositories": test_repositories,
            "training_records": len(train_indices),
            "testing_records": len(test_indices),
            "accuracy": accuracy,
            "macro_f1": macro_f1,
        })

        # Preserve the original dataset indices.
        all_indices.extend(test_indices)

        all_true.extend(y_test)
        all_predictions.extend(predictions)

    # --------------------------------------------------
    # AGGREGATED OUT-OF-FOLD METRICS
    # --------------------------------------------------

    overall_accuracy = accuracy_score(
        all_true,
        all_predictions,
    )

    overall_macro_f1 = f1_score(
        all_true,
        all_predictions,
        labels=LABELS,
        average="macro",
        zero_division=0,
    )

    overall_weighted_f1 = f1_score(
        all_true,
        all_predictions,
        labels=LABELS,
        average="weighted",
        zero_division=0,
    )

    print("\n" + "-" * 70)
    print("AGGREGATED OUT-OF-FOLD RESULTS")
    print("-" * 70)

    print(f"Accuracy: {overall_accuracy:.4f}")
    print(f"Macro F1: {overall_macro_f1:.4f}")
    print(f"Weighted F1: {overall_weighted_f1:.4f}")

    report = classification_report(
        all_true,
        all_predictions,
        labels=LABELS,
        zero_division=0,
    )

    print("\nClassification Report:")
    print(report)

    matrix = confusion_matrix(
        all_true,
        all_predictions,
        labels=LABELS,
    )

    print("Confusion Matrix:")
    print("Label order:", LABELS)
    print(matrix)

    return {
        "experiment": experiment_name,
        "input_column": input_column,
        "accuracy": overall_accuracy,
        "macro_f1": overall_macro_f1,
        "weighted_f1": overall_weighted_f1,

        "classification_report": classification_report(
            all_true,
            all_predictions,
            labels=LABELS,
            output_dict=True,
            zero_division=0,
        ),

        "confusion_matrix": matrix.tolist(),
        "fold_results": fold_results,

        "predictions": all_predictions,
        "actual": all_true,
        "indices": all_indices,
    }


# --------------------------------------------------
# MAIN
# --------------------------------------------------

def main():

    print("=" * 70)
    print("GITSAGE - REPOSITORY-HELD-OUT VALIDATION")
    print("=" * 70)

    records = load_dataset()

    print(f"\nTotal records: {len(records)}")

    print("Labels:", Counter(
        row["label_normalized"] for row in records
    ))

    print("Repositories:", Counter(
        row["repo"] for row in records
    ))

    results = []

    experiments = [
        ("title_clean", "TITLE ONLY"),
        ("text", "TITLE + BODY"),
    ]

    for column, name in experiments:

        result = run_experiment(
            records,
            column,
            name,
        )

        results.append(result)

    # --------------------------------------------------
    # SAVE METRICS
    # --------------------------------------------------

    metrics_output = []

    for result in results:

        metrics_output.append({
            key: value
            for key, value in result.items()
            if key not in (
                "predictions",
                "actual",
                "indices",
            )
        })

    metrics_path = (
        MODEL_DIR / "nlbse2024_grouped_cv_metrics.json"
    )

    with open(
        metrics_path,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            metrics_output,
            file,
            indent=4,
        )

    # --------------------------------------------------
    # SAVE OUT-OF-FOLD PREDICTIONS
    # --------------------------------------------------

    predictions_path = (
        OUTPUT_DIR / "grouped_cv_predictions.csv"
    )

    with open(
        predictions_path,
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "experiment",
            "repo",
            "actual_label",
            "predicted_label",
            "correct",
        ])

        for result in results:

            for index, actual, predicted in zip(
                result["indices"],
                result["actual"],
                result["predictions"],
            ):

                writer.writerow([
                    result["experiment"],
                    records[index]["repo"],
                    actual,
                    predicted,
                    actual == predicted,
                ])

    # --------------------------------------------------
    # COMPLETION
    # --------------------------------------------------

    print("\n" + "=" * 70)
    print("VALIDATION COMPLETED")
    print("=" * 70)

    print(f"Metrics saved: {metrics_path}")
    print(f"Predictions saved: {predictions_path}")


if __name__ == "__main__":
    main()