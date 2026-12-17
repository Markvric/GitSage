import csv
import json
from collections import Counter
from pathlib import Path

from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import GroupKFold


# --------------------------------------------------
# Configuration
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    ROOT
    / "datasets"
    / "processed"
    / "nlbse2024"
    / "issues_train_cleaned.csv"
)

OUTPUT_PATH = (
    ROOT
    / "models"
    / "separate_features_metrics.json"
)

LABELS = ["bug", "feature", "question"]

N_SPLITS = 5

# Keep title weight fixed and experiment with body weight.
TITLE_WEIGHT = 1.0

BODY_WEIGHTS = [
    0.25,
    0.50,
    0.75,
    1.00,
    1.25,
    1.50,
    2.00,
]


# --------------------------------------------------
# Dataset loading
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
            "label",
            "title_clean",
            "body_clean",
        }

        missing = required_columns - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"Missing required columns: {sorted(missing)}"
            )

        for row in reader:
            label = row["label"].strip().lower()

            if label not in LABELS:
                raise ValueError(f"Unexpected label: {label}")

            records.append({
                "repo": row["repo"].strip(),
                "label": label,
                "title": row["title_clean"] or "",
                "body": row["body_clean"] or "",
            })

    if not records:
        raise ValueError("Dataset is empty.")

    return records


# --------------------------------------------------
# TF-IDF vectorizer
# --------------------------------------------------

def create_vectorizer():
    return TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
        max_features=50000,
    )


# --------------------------------------------------
# Feature extraction
# --------------------------------------------------

def build_features(train_records, validation_records, body_weight):
    """
    Fit separate title and body vectorizers using only
    training records.

    Apply the same fitted vectorizers to validation data.
    """

    title_vectorizer = create_vectorizer()
    body_vectorizer = create_vectorizer()

    train_titles = [row["title"] for row in train_records]
    train_bodies = [row["body"] for row in train_records]

    validation_titles = [
        row["title"] for row in validation_records
    ]

    validation_bodies = [
        row["body"] for row in validation_records
    ]

    # Fit only on the training fold.
    X_title_train = title_vectorizer.fit_transform(train_titles)
    X_body_train = body_vectorizer.fit_transform(train_bodies)

    X_title_validation = title_vectorizer.transform(
        validation_titles
    )

    X_body_validation = body_vectorizer.transform(
        validation_bodies
    )

    # Apply independent feature weights.
    X_train = hstack([
        X_title_train * TITLE_WEIGHT,
        X_body_train * body_weight,
    ]).tocsr()

    X_validation = hstack([
        X_title_validation * TITLE_WEIGHT,
        X_body_validation * body_weight,
    ]).tocsr()

    return X_train, X_validation


# --------------------------------------------------
# Cross-validation experiment
# --------------------------------------------------

def run_experiment(records, body_weight):

    labels = [row["label"] for row in records]
    groups = [row["repo"] for row in records]

    splitter = GroupKFold(n_splits=N_SPLITS)

    all_actual = []
    all_predictions = []

    fold_results = []

    for fold_number, (train_indices, validation_indices) in enumerate(
        splitter.split(records, labels, groups),
        start=1,
    ):

        train_records = [
            records[index] for index in train_indices
        ]

        validation_records = [
            records[index] for index in validation_indices
        ]

        train_repositories = {
            row["repo"] for row in train_records
        }

        validation_repositories = {
            row["repo"] for row in validation_records
        }

        # Prevent repository leakage.
        assert train_repositories.isdisjoint(
            validation_repositories
        )

        X_train, X_validation = build_features(
            train_records,
            validation_records,
            body_weight,
        )

        y_train = [row["label"] for row in train_records]
        y_validation = [
            row["label"] for row in validation_records
        ]

        model = LogisticRegression(
            max_iter=2000,
            class_weight=None,
            random_state=42,
        )

        model.fit(X_train, y_train)

        predictions = model.predict(X_validation)

        fold_accuracy = accuracy_score(
            y_validation,
            predictions,
        )

        fold_macro_f1 = f1_score(
            y_validation,
            predictions,
            labels=LABELS,
            average="macro",
            zero_division=0,
        )

        fold_results.append({
            "fold": fold_number,
            "validation_repository": list(
                validation_repositories
            )[0],
            "accuracy": fold_accuracy,
            "macro_f1": fold_macro_f1,
        })

        all_actual.extend(y_validation)
        all_predictions.extend(predictions)

        print(
            f"  Fold {fold_number}: "
            f"{list(validation_repositories)[0]:15s} "
            f"Accuracy={fold_accuracy:.4f} "
            f"Macro-F1={fold_macro_f1:.4f}"
        )

    # Aggregate all out-of-fold predictions.
    accuracy = accuracy_score(
        all_actual,
        all_predictions,
    )

    macro_f1 = f1_score(
        all_actual,
        all_predictions,
        labels=LABELS,
        average="macro",
        zero_division=0,
    )

    weighted_f1 = f1_score(
        all_actual,
        all_predictions,
        labels=LABELS,
        average="weighted",
        zero_division=0,
    )

    report = classification_report(
        all_actual,
        all_predictions,
        labels=LABELS,
        output_dict=True,
        zero_division=0,
    )

    matrix = confusion_matrix(
        all_actual,
        all_predictions,
        labels=LABELS,
    )

    return {
        "title_weight": TITLE_WEIGHT,
        "body_weight": body_weight,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "classification_report": report,
        "confusion_matrix": matrix.tolist(),
        "fold_results": fold_results,
    }


# --------------------------------------------------
# Main
# --------------------------------------------------

def main():

    print("=" * 65)
    print("GITSAGE - M4.8 E1: SEPARATE TITLE/BODY FEATURES")
    print("=" * 65)

    records = load_dataset()

    print(f"\nLoaded records: {len(records)}")

    print("\nClass distribution:")
    print(dict(Counter(row["label"] for row in records)))

    print("\nRepository distribution:")
    print(dict(Counter(row["repo"] for row in records)))

    results = []

    for body_weight in BODY_WEIGHTS:

        print("\n" + "-" * 65)
        print(f"BODY WEIGHT: {body_weight}")
        print("-" * 65)

        result = run_experiment(
            records,
            body_weight,
        )

        results.append(result)

        print(
            f"\nAggregate Accuracy: "
            f"{result['accuracy']:.4f}"
        )

        print(
            f"Aggregate Macro-F1: "
            f"{result['macro_f1']:.4f}"
        )

        print(
            f"Aggregate Weighted-F1: "
            f"{result['weighted_f1']:.4f}"
        )

        bug_recall = result[
            "classification_report"
        ]["bug"]["recall"]

        print(f"Bug Recall: {bug_recall:.4f}")

    # Sort only after all experiments have completed.
    # This is exploratory validation, not final test evaluation.
    results.sort(
        key=lambda item: item["macro_f1"],
        reverse=True,
    )

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output = {
        "experiment": "separate_title_body_tfidf",
        "validation": "5-fold GroupKFold by repository",
        "primary_metric": "macro_f1",
        "results": results,
    }

    with open(
        OUTPUT_PATH,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
        )

    print("\n" + "=" * 65)
    print("EXPERIMENT RANKING")
    print("=" * 65)

    for index, result in enumerate(results, start=1):

        print(
            f"{index}. Body weight={result['body_weight']:.2f} "
            f"| Macro-F1={result['macro_f1']:.4f} "
            f"| Accuracy={result['accuracy']:.4f} "
            f"| Bug Recall="
            f"{result['classification_report']['bug']['recall']:.4f}"
        )

    print(f"\nMetrics saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()