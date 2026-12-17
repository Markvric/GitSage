import csv
import json
from pathlib import Path

import numpy as np

from scipy.sparse import hstack

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_recall_fscore_support,
    confusion_matrix,
)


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

OUTPUT_PATH = ROOT / "models" / "word_char_features_metrics.json"

LABELS = ["bug", "feature", "question"]

BODY_WEIGHT = 2.0

CHAR_WEIGHTS = [0.25, 0.50, 0.75, 1.0]


# ============================================================
# DATA LOADING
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
            "label",
            "title_clean",
            "body_clean",
        }

        missing = required_columns - set(reader.fieldnames or [])

        if missing:
            raise ValueError(
                f"Missing required columns: {missing}"
            )

        for row in reader:

            label = row["label"].strip().lower()

            if label not in LABELS:
                raise ValueError(
                    f"Unexpected label: {label}"
                )

            records.append({
                "repo": row["repo"].strip(),
                "label": label,
                "title": row["title_clean"] or "",
                "body": row["body_clean"] or "",
            })

    return records


# ============================================================
# FEATURE EXTRACTION
# ============================================================

def create_word_features(train_records, test_records):

    train_titles = [r["title"] for r in train_records]
    test_titles = [r["title"] for r in test_records]

    train_bodies = [r["body"] for r in train_records]
    test_bodies = [r["body"] for r in test_records]

    title_vectorizer = TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
        max_features=50000,
    )

    body_vectorizer = TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
        max_features=50000,
    )

    X_train_title = title_vectorizer.fit_transform(train_titles)
    X_test_title = title_vectorizer.transform(test_titles)

    X_train_body = body_vectorizer.fit_transform(train_bodies)
    X_test_body = body_vectorizer.transform(test_bodies)

    X_train = hstack([
        X_train_title,
        X_train_body * BODY_WEIGHT,
    ]).tocsr()

    X_test = hstack([
        X_test_title,
        X_test_body * BODY_WEIGHT,
    ]).tocsr()

    return X_train, X_test


def create_char_features(train_records, test_records):

    train_titles = [r["title"] for r in train_records]
    test_titles = [r["title"] for r in test_records]

    train_bodies = [r["body"] for r in train_records]
    test_bodies = [r["body"] for r in test_records]

    title_vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
        max_features=50000,
    )

    body_vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        min_df=2,
        max_df=0.95,
        sublinear_tf=True,
        max_features=50000,
    )

    X_train_title = title_vectorizer.fit_transform(train_titles)
    X_test_title = title_vectorizer.transform(test_titles)

    X_train_body = body_vectorizer.fit_transform(train_bodies)
    X_test_body = body_vectorizer.transform(test_bodies)

    return (
        X_train_title,
        X_test_title,
        X_train_body,
        X_test_body,
    )


# ============================================================
# MODEL EVALUATION
# ============================================================

def evaluate_model(
    X_train,
    X_test,
    y_train,
    y_test,
):

    model = LogisticRegression(
        max_iter=2000,
        class_weight=None,
        random_state=42,
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    precision, recall, f1, support = (
        precision_recall_fscore_support(
            y_test,
            predictions,
            labels=LABELS,
            average=None,
            zero_division=0,
        )
    )

    return {
        "accuracy": float(
            accuracy_score(y_test, predictions)
        ),

        "macro_f1": float(
            f1_score(
                y_test,
                predictions,
                labels=LABELS,
                average="macro",
                zero_division=0,
            )
        ),

        "weighted_f1": float(
            f1_score(
                y_test,
                predictions,
                labels=LABELS,
                average="weighted",
                zero_division=0,
            )
        ),

        "class_metrics": {
            label: {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(support[i]),
            }
            for i, label in enumerate(LABELS)
        },

        "confusion_matrix": confusion_matrix(
            y_test,
            predictions,
            labels=LABELS,
        ).tolist(),

        "predictions": predictions.tolist(),
    }


# ============================================================
# EXPERIMENT
# ============================================================

def run_experiment(records, char_weight):

    y_all = np.array([
        r["label"] for r in records
    ])

    groups = np.array([
        r["repo"] for r in records
    ])

    splitter = GroupKFold(n_splits=5)

    fold_results = []

    all_y_true = []
    all_y_pred = []

    for fold_number, (train_idx, test_idx) in enumerate(
        splitter.split(
            np.zeros(len(records)),
            y_all,
            groups,
        ),
        start=1,
    ):

        train_records = [
            records[i] for i in train_idx
        ]

        test_records = [
            records[i] for i in test_idx
        ]

        train_repos = {
            r["repo"] for r in train_records
        }

        test_repos = {
            r["repo"] for r in test_records
        }

        if train_repos.intersection(test_repos):
            raise RuntimeError(
                "Repository leakage detected!"
            )

        y_train = y_all[train_idx]
        y_test = y_all[test_idx]

        # Word-level features
        X_train_word, X_test_word = create_word_features(
            train_records,
            test_records,
        )

        # Character-level features
        (
            X_train_char_title,
            X_test_char_title,
            X_train_char_body,
            X_test_char_body,
        ) = create_char_features(
            train_records,
            test_records,
        )

        X_train_char = hstack([
            X_train_char_title,
            X_train_char_body * BODY_WEIGHT,
        ]).tocsr()

        X_test_char = hstack([
            X_test_char_title,
            X_test_char_body * BODY_WEIGHT,
        ]).tocsr()

        # Combine word and character features
        X_train = hstack([
            X_train_word,
            X_train_char * char_weight,
        ]).tocsr()

        X_test = hstack([
            X_test_word,
            X_test_char * char_weight,
        ]).tocsr()

        result = evaluate_model(
            X_train,
            X_test,
            y_train,
            y_test,
        )

        all_y_true.extend(y_test.tolist())
        all_y_pred.extend(result["predictions"])

        result.pop("predictions")

        result["fold"] = fold_number
        result["held_out_repository"] = list(test_repos)[0]

        fold_results.append(result)

        print(
            f"Fold {fold_number} | "
            f"{result['held_out_repository']} | "
            f"Accuracy: {result['accuracy']:.4f} | "
            f"Macro-F1: {result['macro_f1']:.4f}"
        )

    # ========================================================
    # POOLED OUT-OF-FOLD METRICS
    # ========================================================

    pooled_precision, pooled_recall, pooled_f1, pooled_support = (
        precision_recall_fscore_support(
            all_y_true,
            all_y_pred,
            labels=LABELS,
            average=None,
            zero_division=0,
        )
    )

    pooled_accuracy = accuracy_score(
        all_y_true,
        all_y_pred,
    )

    pooled_macro_f1 = f1_score(
        all_y_true,
        all_y_pred,
        labels=LABELS,
        average="macro",
        zero_division=0,
    )

    pooled_weighted_f1 = f1_score(
        all_y_true,
        all_y_pred,
        labels=LABELS,
        average="weighted",
        zero_division=0,
    )

    pooled_class_metrics = {
        label: {
            "precision": float(pooled_precision[i]),
            "recall": float(pooled_recall[i]),
            "f1": float(pooled_f1[i]),
            "support": int(pooled_support[i]),
        }
        for i, label in enumerate(LABELS)
    }

    pooled_confusion_matrix = confusion_matrix(
        all_y_true,
        all_y_pred,
        labels=LABELS,
    ).tolist()

    return {
        "char_weight": char_weight,
        "body_weight": BODY_WEIGHT,

        "pooled_accuracy": float(pooled_accuracy),
        "pooled_macro_f1": float(pooled_macro_f1),
        "pooled_weighted_f1": float(pooled_weighted_f1),

        "mean_fold_macro_f1": float(np.mean([
            fold["macro_f1"] for fold in fold_results
        ])),

        "pooled_class_metrics": pooled_class_metrics,
        "pooled_confusion_matrix": pooled_confusion_matrix,

        "folds": fold_results,
    }


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 65)
    print("GITSAGE - E3 WORD + CHARACTER TF-IDF")
    print("=" * 65)

    records = load_dataset()

    print(f"Dataset records: {len(records)}")
    print(f"Repositories: {len(set(r['repo'] for r in records))}")
    print(f"Body weight: {BODY_WEIGHT}")

    results = []

    for char_weight in CHAR_WEIGHTS:

        print("\n" + "=" * 65)
        print(f"CHARACTER FEATURE WEIGHT: {char_weight}")
        print("=" * 65)

        result = run_experiment(
            records,
            char_weight,
        )

        results.append(result)

        print(
            f"\nPooled accuracy: "
            f"{result['pooled_accuracy']:.4f}"
        )

        print(
            f"Pooled Macro-F1: "
            f"{result['pooled_macro_f1']:.4f}"
        )

        print(
            f"Pooled Weighted-F1: "
            f"{result['pooled_weighted_f1']:.4f}"
        )

        print(
            f"Pooled bug recall: "
            f"{result['pooled_class_metrics']['bug']['recall']:.4f}"
        )

    results.sort(
        key=lambda item: item["pooled_macro_f1"],
        reverse=True,
    )

    output = {
        "experiment": "E3_word_char_tfidf",
        "dataset": "NLBSE2024",
        "validation": "5-fold GroupKFold by repository",

        "baseline_reference": {
            "E1_macro_f1": 0.5915,
            "E1_accuracy": 0.5960,
            "E1_bug_recall": 0.4320,
            "note": (
                "E1 values are historical reference metrics. "
                "Verify pooled evaluation comparability "
                "before direct comparison."
            ),
        },

        "results": results,
    }

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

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
    print("E3 RESULTS SUMMARY")
    print("=" * 65)

    for result in results:

        print(
            f"Character weight {result['char_weight']:.2f} | "
            f"Accuracy {result['pooled_accuracy']:.4f} | "
            f"Macro-F1 {result['pooled_macro_f1']:.4f} | "
            f"Bug Recall "
            f"{result['pooled_class_metrics']['bug']['recall']:.4f}"
        )

    print("\nResults saved to:")
    print(OUTPUT_PATH)


if __name__ == "__main__":
    main()