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