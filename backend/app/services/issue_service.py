from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models import Issue
from app.schemas.issue import IssueCreate


def create_issue(db: Session, issue_data: IssueCreate) -> Issue:
    """Create and persist a new GitHub issue."""

    issue = Issue(**issue_data.model_dump())

    try:
        db.add(issue)
        db.commit()
        db.refresh(issue)

        return issue

    except IntegrityError:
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

    Existing ML predictions and duplicate-detection results
    are deliberately preserved during synchronization.
    """

    created = 0
    updated = 0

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
                db.add(issue)
                created += 1

            else:
                for field, value in issue_values.items():
                    setattr(issue, field, value)

                updated += 1

        db.commit()

        return {
            "created": created,
            "updated": updated,
            "total_processed": len(issue_data_list),
        }

    except Exception:
        db.rollback()
        raise