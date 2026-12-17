import csv
import json
from collections import Counter
from pathlib import Path

import joblib

from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    ROOT
    / "datasets"
    / "processed"
    / "nlbse2024"
    / "issues_train_cleaned.csv"
)

MODEL_PATH = ROOT / "models" / "gitsage_issue_classifier_e4.joblib"

METADATA_PATH = ROOT / "models" / "gitsage_model_metadata.json"

LABELS = ["bug", "feature", "question"]

MODEL_VERSION = "gitsage-e4-v1"

TITLE_WEIGHT = 1.0
BODY_WEIGHT = 2.0

CLASS_WEIGHT = {
    "bug": 2.0,
    "feature": 1.0,
    "question": 1.0,
}


# ============================================================
# DATASET LOADING
# ============================================================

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
            "title_clean",
            "body_clean",
        }

        available_columns = set(reader.fieldnames or [])

        missing = required_columns - available_columns

        if missing:
            raise ValueError(
                f"Missing required columns: {sorted(missing)}"
            )

        label_column = (
            "label_normalized"
            if "label_normalized" in available_columns
            else "label"
        )

        for row in reader:

            label = (row[label_column] or "").strip().lower()

            if label not in LABELS:
                raise ValueError(
                    f"Unexpected label: {label}"
                )

            records.append({
                "repo": row["repo"].strip(),
                "title": row["title_clean"] or "",
                "body": row["body_clean"] or "",
                "label": label,
            })

    if not records:
        raise ValueError("Dataset is empty.")

    return records


# ============================================================
# VECTORIZER
# ============================================================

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


# ============================================================
# MODEL TRAINING
# ============================================================

def train_model(records):

    titles = [row["title"] for row in records]
    bodies = [row["body"] for row in records]
    labels = [row["label"] for row in records]

    print("\nCreating title vectorizer...")

    title_vectorizer = create_vectorizer()

    X_title = title_vectorizer.fit_transform(titles)

    print(
        f"Title vocabulary size: "
        f"{len(title_vectorizer.vocabulary_)}"
    )

    print("\nCreating body vectorizer...")

    body_vectorizer = create_vectorizer()

    X_body = body_vectorizer.fit_transform(bodies)

    print(
        f"Body vocabulary size: "
        f"{len(body_vectorizer.vocabulary_)}"
    )

    print("\nCombining title and body features...")

    X_train = hstack([
        X_title * TITLE_WEIGHT,
        X_body * BODY_WEIGHT,
    ]).tocsr()

    print(f"Feature matrix shape: {X_train.shape}")

    print("\nTraining Logistic Regression...")

    model = LogisticRegression(
        max_iter=2000,
        class_weight=CLASS_WEIGHT,
        random_state=42,
    )

    model.fit(X_train, labels)

    return {
        "model": model,
        "title_vectorizer": title_vectorizer,
        "body_vectorizer": body_vectorizer,
        "model_version": MODEL_VERSION,
        "labels": LABELS,
        "title_weight": TITLE_WEIGHT,
        "body_weight": BODY_WEIGHT,
        "class_weight": CLASS_WEIGHT,
    }


# ============================================================
# SAVE MODEL
# ============================================================

def save_model(artifact):

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(
        artifact,
        MODEL_PATH,
        compress=3,
    )

    metadata = {
        "model_version": MODEL_VERSION,
        "algorithm": "LogisticRegression",
        "dataset": "NLBSE 2024",
        "training_records": artifact["training_records"],
        "repositories": artifact["repositories"],
        "labels": LABELS,
        "title_weight": TITLE_WEIGHT,
        "body_weight": BODY_WEIGHT,
        "class_weight": CLASS_WEIGHT,
        "vectorizer": {
            "type": "TF-IDF",
            "ngram_range": [1, 2],
            "min_df": 2,
            "max_df": 0.95,
            "sublinear_tf": True,
            "max_features": 50000,
        },
        "validation": {
            "method": "5-fold GroupKFold by repository",
            "accuracy": 0.6107,
            "macro_f1": 0.6093,
            "bug_recall": 0.6240,
        },
        "validation_note": (
            "Metrics are exploratory cross-validation results. "
            "They are not independent final test-set metrics."
        ),
    }

    with open(
        METADATA_PATH,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            metadata,
            file,
            indent=4,
        )

    print("\nModel saved successfully.")
    print(f"Model: {MODEL_PATH}")
    print(f"Metadata: {METADATA_PATH}")


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 65)
    print("GITSAGE - PRODUCTION MODEL TRAINING")
    print("M5.2 | E4 CONFIGURATION")
    print("=" * 65)

    records = load_dataset()

    distribution = Counter(
        row["label"] for row in records
    )

    repositories = sorted({
        row["repo"] for row in records
    })

    print(f"\nTraining records: {len(records)}")

    print("\nClass distribution:")

    for label in LABELS:
        print(f"  {label}: {distribution[label]}")

    print("\nRepositories:")

    for repository in repositories:
        print(f"  {repository}")

    artifact = train_model(records)

    artifact["training_records"] = len(records)
    artifact["repositories"] = repositories

    save_model(artifact)

    print("\n" + "=" * 65)
    print("TRAINING COMPLETED")
    print("=" * 65)

    print("Model version:", MODEL_VERSION)
    print("Training records:", len(records))
    print("Classes:", ", ".join(LABELS))


if __name__ == "__main__":
    main()