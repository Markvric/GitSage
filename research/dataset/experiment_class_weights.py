import csv
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import GroupKFold
from scipy.sparse import hstack


# ============================================================
# CONFIGURATION
# ============================================================

DATASET_PATH = Path(
    "datasets/processed/nlbse2024/issues_train_cleaned.csv"
)

OUTPUT_PATH = Path("models/class_weights_metrics.json")

CLASS_WEIGHT_CONFIGS = [
    ("none", None),
    ("balanced", "balanced"),
    ("bug_1.25", {"bug": 1.25, "feature": 1.0, "question": 1.0}),
    ("bug_1.5", {"bug": 1.5, "feature": 1.0, "question": 1.0}),
    ("bug_2.0", {"bug": 2.0, "feature": 1.0, "question": 1.0}),
]

BODY_WEIGHT = 2.0
RANDOM_STATE = 42


# ============================================================
# DATA LOADING
# ============================================================

def load_dataset():
    csv.field_size_limit(10 * 1024 * 1024)

    records = []

    with open(DATASET_PATH, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        required = {"repo", "label_normalized", "title_clean", "body_clean"}

        if not required.issubset(reader.fieldnames):
            raise ValueError(
                f"Missing columns: {required - set(reader.fieldnames)}"
            )

        for row in reader:
            records.append(row)

    titles = [row["title_clean"] or "" for row in records]
    bodies = [row["body_clean"] or "" for row in records]
    labels = [row["label_normalized"] for row in records]
    groups = [row["repo"] for row in records]

    return titles, bodies, labels, groups


# ============================================================
# FEATURE EXTRACTION
# ============================================================

def create_features(train_titles, train_bodies, test_titles, test_bodies):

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

    title_train = title_vectorizer.fit_transform(train_titles)
    body_train = body_vectorizer.fit_transform(train_bodies)

    title_test = title_vectorizer.transform(test_titles)
    body_test = body_vectorizer.transform(test_bodies)

    X_train = hstack([title_train, body_train * BODY_WEIGHT]).tocsr()
    X_test = hstack([title_test, body_test * BODY_WEIGHT]).tocsr()

    return X_train, X_test


# ============================================================
# EXPERIMENT
# ============================================================

def run_experiment(titles, bodies, labels, groups, config_name, class_weight):

    splitter = GroupKFold(n_splits=5)

    all_actual = []
    all_predicted = []
    fold_results = []

    for fold, (train_idx, test_idx) in enumerate(
        splitter.split(titles, labels, groups), start=1
    ):

        train_titles = [titles[i] for i in train_idx]
        train_bodies = [bodies[i] for i in train_idx]
        test_titles = [titles[i] for i in test_idx]
        test_bodies = [bodies[i] for i in test_idx]

        y_train = [labels[i] for i in train_idx]
        y_test = [labels[i] for i in test_idx]

        train_repos = {groups[i] for i in train_idx}
        test_repos = {groups[i] for i in test_idx}

        assert train_repos.isdisjoint(test_repos)

        X_train, X_test = create_features(
            train_titles,
            train_bodies,
            test_titles,
            test_bodies,
        )

        model = LogisticRegression(
            max_iter=2000,
            class_weight=class_weight,
            random_state=RANDOM_STATE,
        )

        model.fit(X_train, y_train)

        predictions = model.predict(X_test)

        all_actual.extend(y_test)
        all_predicted.extend(predictions)

        fold_results.append({
            "fold": fold,
            "repository": list(test_repos)[0],
            "accuracy": accuracy_score(y_test, predictions),
            "macro_f1": f1_score(
                y_test, predictions, average="macro", zero_division=0
            ),
        })

        print(
            f"  Fold {fold}: "
            f"{list(test_repos)[0]} | "
            f"Accuracy: {fold_results[-1]['accuracy']:.4f} | "
            f"Macro-F1: {fold_results[-1]['macro_f1']:.4f}"
        )

    report = classification_report(
        all_actual,
        all_predicted,
        labels=["bug", "feature", "question"],
        output_dict=True,
        zero_division=0,
    )

    return {
        "configuration": config_name,
        "accuracy": accuracy_score(all_actual, all_predicted),
        "macro_f1": f1_score(
            all_actual, all_predicted, average="macro", zero_division=0
        ),
        "weighted_f1": f1_score(
            all_actual, all_predicted, average="weighted", zero_division=0
        ),
        "classification_report": report,
        "confusion_matrix": confusion_matrix(
            all_actual,
            all_predicted,
            labels=["bug", "feature", "question"],
        ).tolist(),
        "fold_results": fold_results,
    }


# ============================================================
# MAIN
# ============================================================

def main():

    print("=" * 65)
    print("GITSAGE - E4 CLASS WEIGHT EXPERIMENT")
    print("=" * 65)

    titles, bodies, labels, groups = load_dataset()

    print(f"Records: {len(labels)}")
    print(f"Repositories: {len(set(groups))}")
    print()

    results = []

    for config_name, class_weight in CLASS_WEIGHT_CONFIGS:

        print("-" * 65)
        print(f"Testing configuration: {config_name}")
        print("-" * 65)

        result = run_experiment(
            titles,
            bodies,
            labels,
            groups,
            config_name,
            class_weight,
        )

        results.append(result)

        print(f"Accuracy: {result['accuracy']:.4f}")
        print(f"Macro-F1: {result['macro_f1']:.4f}")
        print(
            f"Bug recall: "
            f"{result['classification_report']['bug']['recall']:.4f}"
        )
        print()

    results.sort(key=lambda item: item["macro_f1"], reverse=True)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=4)

    print("=" * 65)
    print("FINAL COMPARISON")
    print("=" * 65)

    for result in results:
        bug_recall = result["classification_report"]["bug"]["recall"]

        print(
            f"{result['configuration']:12} | "
            f"Accuracy: {result['accuracy']:.4f} | "
            f"Macro-F1: {result['macro_f1']:.4f} | "
            f"Bug Recall: {bug_recall:.4f}"
        )

    print(f"\nResults saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()