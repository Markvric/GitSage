import re
from pathlib import Path

import joblib
from scipy.sparse import hstack


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = (
    ROOT
    / "models"
    / "gitsage_issue_classifier_e4.joblib"
)


class IssuePredictor:
    """Loads the trained GitSage model and predicts issue categories."""

    def __init__(self, model_path: Path = MODEL_PATH):

        if not model_path.exists():
            raise FileNotFoundError(
                f"GitSage model not found: {model_path}"
            )

        artifact = joblib.load(model_path)

        self.model = artifact["model"]
        self.title_vectorizer = artifact["title_vectorizer"]
        self.body_vectorizer = artifact["body_vectorizer"]

        self.model_version = artifact["model_version"]
        self.labels = artifact["labels"]

        self.title_weight = artifact["title_weight"]
        self.body_weight = artifact["body_weight"]

    @staticmethod
    def clean_text(text: str | None) -> str:
        """Apply basic input normalization."""

        if not text:
            return ""

        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def predict(
        self,
        title: str,
        body: str | None = None,
    ) -> dict:

        title = self.clean_text(title)
        body = self.clean_text(body)

        if not title:
            raise ValueError("Issue title cannot be empty.")

        title_features = self.title_vectorizer.transform([title])
        body_features = self.body_vectorizer.transform([body])

        features = hstack([
            title_features * self.title_weight,
            body_features * self.body_weight,
        ]).tocsr()

        predicted_category = str(self.model.predict(features)[0])

        probabilities = self.model.predict_proba(features)[0]

        class_probabilities = {
            str(label): float(probability)
            for label, probability in zip(
                self.model.classes_,
                probabilities,
            )
        }

        confidence = class_probabilities[predicted_category]

        return {
            "predicted_category": predicted_category,
            "classification_confidence": float(confidence),
            "class_probabilities": class_probabilities,
            "prediction_model_version": self.model_version,
        }


# ============================================================
# SINGLETON MODEL INSTANCE
# ============================================================

_predictor = None


def get_predictor() -> IssuePredictor:
    """Load the model once and reuse it."""

    global _predictor

    if _predictor is None:
        _predictor = IssuePredictor()

    return _predictor