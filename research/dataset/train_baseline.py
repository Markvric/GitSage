import csv
import json
import pickle

from pathlib import Path
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.pipeline import Pipeline


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = ROOT / "datasets" / "processed" / "nlbse2024"
MODEL_DIR = ROOT / "models"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_FILE = DATASET_DIR / "issues_train_cleaned.csv"
TEST_FILE = DATASET_DIR / "issues_test_cleaned.csv"

MODEL_FILE = MODEL_DIR / "nlbse2024_baseline.pkl"
METRICS_FILE = MODEL_DIR / "nlbse2024_baseline_metrics.json"

LABELS = ["bug", "feature", "question"]

csv.field_size_limit(10 * 1024 * 1024)


# ============================================================
# DATA LOADING
# ============================================================

def load_dataset(filepath):

    with open(
        filepath,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


def prepare_data(rows, mode):

    texts = []
    labels = []

    for row in rows:

        if mode == "title":
            text = row["title_clean"]

        elif mode == "title_body":
            text = row["text"]

        else:
            raise ValueError(f"Unknown mode: {mode}")

        texts.append(text)
        labels.append(row["label_normalized"])

    return texts, labels


# ============================================================
# MODEL
# ============================================================

def build_model():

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
            )
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=2000,
                class_weight=None,
                random_state=42,
            )
        ),
    ])


# ============================================================
# TRAIN AND EVALUATE
# ============================================================

def evaluate_experiment(train_rows, test_rows, mode):

    print("\n" + "=" * 70)
    print(f"EXPERIMENT: {mode.upper()}")
    print("=" * 70)

    X_train, y_train = prepare_data(train_rows, mode)
    X_test, y_test = prepare_data(test_rows, mode)

    model = build_model()

    print("\nTraining model...")

    model.fit(X_train, y_train)

    print("Training completed.")

    predictions = model.predict(X_test)

    accuracy = accuracy_score(y_test, predictions)

    macro_f1 = f1_score(
        y_test,
        predictions,
        average="macro"
    )

    weighted_f1 = f1_score(
        y_test,
        predictions,
        average="weighted"
    )

    matrix = confusion_matrix(
        y_test,
        predictions,
        labels=LABELS
    )

    print("\nAccuracy:", round(accuracy, 4))
    print("Macro F1:", round(macro_f1, 4))
    print("Weighted F1:", round(weighted_f1, 4))

    print("\nClassification report:")

    print(
        classification_report(
            y_test,
            predictions,
            labels=LABELS,
            zero_division=0
        )
    )

    print("Confusion matrix:")
    print("Label order:", LABELS)
    print(matrix)

    return {
        "mode": mode,
        "accuracy": accuracy,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
        "confusion_matrix": matrix.tolist(),
        "classification_report": classification_report(
            y_test,
            predictions,
            labels=LABELS,
            output_dict=True,
            zero_division=0
        ),
        "model": model,
    }


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 70)
    print("GITSAGE - NLBSE 2024 BASELINE CLASSIFIER")
    print("=" * 70)

    train_rows = load_dataset(TRAIN_FILE)
    test_rows = load_dataset(TEST_FILE)

    print("\nTraining records:", len(train_rows))
    print("Testing records:", len(test_rows))

    print("\nTraining labels:", Counter(
        row["label_normalized"] for row in train_rows
    ))

    print("Testing labels:", Counter(
        row["label_normalized"] for row in test_rows
    ))

    results = []

    # Experiment 1: Title only
    results.append(
        evaluate_experiment(
            train_rows,
            test_rows,
            "title"
        )
    )

    # Experiment 2: Title + body
    results.append(
        evaluate_experiment(
            train_rows,
            test_rows,
            "title_body"
        )
    )

    # Select the model with higher macro-F1
    best = max(
        results,
        key=lambda result: result["macro_f1"]
    )

    print("\n" + "=" * 70)
    print("BEST BASELINE MODEL")
    print("=" * 70)

    print("Selected input:", best["mode"])
    print("Accuracy:", round(best["accuracy"], 4))
    print("Macro F1:", round(best["macro_f1"], 4))

    # Save selected model
    with open(MODEL_FILE, "wb") as file:
        pickle.dump(best["model"], file)

    # Save metrics
    metrics = {
        key: value
        for key, value in best.items()
        if key != "model"
    }

    with open(
        METRICS_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(metrics, file, indent=4)

    print("\nModel saved:", MODEL_FILE)
    print("Metrics saved:", METRICS_FILE)


if __name__ == "__main__":
    main()