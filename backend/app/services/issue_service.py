from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models import Issue
from app.schemas.issue import IssueCreate
from app.ml.predictor import get_predictor


def apply_prediction(issue: Issue) -> None:
    """Generate and assign an ML prediction to an issue."""

    predictor = get_predictor()

    prediction = predictor.predict(
        title=issue.title,
        body=issue.body,
    )

    issue.predicted_category = prediction["predicted_category"]

    issue.classification_confidence = (
        prediction["classification_confidence"]
    )

    issue.prediction_model_version = (
        prediction["prediction_model_version"]
    )

    issue.prediction_explanation = (
        f"Predicted category: {prediction['predicted_category']}. "
        f"Model score: "
        f"{prediction['classification_confidence']:.4f}. "
        f"Model: {prediction['prediction_model_version']}."
    )


def create_issue(db: Session, issue_data: IssueCreate) -> Issue:
    """Create an issue and generate its ML prediction."""

    issue = Issue(**issue_data.model_dump())

    try:
        apply_prediction(issue)

        db.add(issue)
        db.commit()
        db.refresh(issue)

        return issue

    except Exception:
        db.rollback()
        raise


def get_issue(db: Session, issue_id: int) -> Issue | None:
    """Retrieve an issue using its internal database ID."""

    return db.query(Issue).filter(Issue.id == issue_id).first()


def get_issues(
    db: Session,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[Issue], int]:
    """Retrieve issues with pagination."""

    query = db.query(Issue)

    total = query.count()

    issues = (
        query
        .order_by(Issue.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return issues, total


def delete_issue(db: Session, issue_id: int) -> bool:
    """Delete an issue using its internal database ID."""

    issue = get_issue(db, issue_id)

    if issue is None:
        return False

    db.delete(issue)
    db.commit()

    return True


def sync_github_issues(
    db: Session,
    issue_data_list: list[IssueCreate],
) -> dict[str, int]:
    """
    Insert new GitHub issues or update existing ones.

    New issues receive predictions automatically.

    Existing predictions are preserved unless the issue's
    title or body changes or no previous prediction exists.
    """

    created = 0
    updated = 0
    predicted = 0

    source_fields = [
        "github_issue_id",
        "repository",
        "issue_number",
        "title",
        "body",
        "state",
        "html_url",
        "labels",
        "github_created_at",
        "github_updated_at",
    ]

    try:
        for issue_data in issue_data_list:

            issue = (
                db.query(Issue)
                .filter(
                    Issue.github_issue_id == issue_data.github_issue_id
                )
                .first()
            )

            if issue is None:
                issue = (
                    db.query(Issue)
                    .filter(
                        Issue.repository == issue_data.repository,
                        Issue.issue_number == issue_data.issue_number,
                    )
                    .first()
                )

            issue_values = issue_data.model_dump(
                include=set(source_fields)
            )

            if issue is None:
                issue = Issue(**issue_values)

                apply_prediction(issue)
                predicted += 1

                db.add(issue)
                created += 1

            else:
                old_title = issue.title
                old_body = issue.body

                for field, value in issue_values.items():
                    setattr(issue, field, value)

                content_changed = (
                    old_title != issue.title
                    or old_body != issue.body
                )

                prediction_missing = (
                    issue.predicted_category is None
                )

                if content_changed or prediction_missing:
                    apply_prediction(issue)
                    predicted += 1

                updated += 1

        db.commit()

        return {
            "created": created,
            "updated": updated,
            "predicted": predicted,
            "total_processed": len(issue_data_list),
        }

    except Exception:
        db.rollback()
        raise