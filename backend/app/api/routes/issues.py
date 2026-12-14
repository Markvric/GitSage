from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.issue import IssueCreate, IssueList, IssueRead
from app.services.issue_service import (
    create_issue,
    delete_issue,
    get_issue,
    get_issues,
)


router = APIRouter(
    prefix="/issues",
    tags=["Issues"],
)


@router.post(
    "/",
    response_model=IssueRead,
    status_code=status.HTTP_201_CREATED,
)
def create_new_issue(
    issue_data: IssueCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_issue(db, issue_data)

    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This GitHub issue already exists.",
        )


@router.get(
    "/",
    response_model=IssueList,
)
def list_issues(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    issues, total = get_issues(
        db,
        skip=skip,
        limit=limit,
    )

    return {
        "total": total,
        "issues": issues,
    }


@router.get(
    "/{issue_id}",
    response_model=IssueRead,
)
def retrieve_issue(
    issue_id: int,
    db: Session = Depends(get_db),
):
    issue = get_issue(db, issue_id)

    if issue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found.",
        )

    return issue


@router.delete(
    "/{issue_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_issue(
    issue_id: int,
    db: Session = Depends(get_db),
):
    deleted = delete_issue(db, issue_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found.",
        )

    return None