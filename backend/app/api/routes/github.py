from typing import Literal

import httpx

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.integrations.github.client import (
    GitHubAPIError,
    GitHubClient,
)
from app.integrations.github.issues import normalize_github_issue
from app.services.issue_service import sync_github_issues


router = APIRouter(
    prefix="/github",
    tags=["GitHub Integration"],
)


@router.post("/{owner}/{repo}/sync")
def synchronize_repository(
    owner: str,
    repo: str,
    state: Literal["open", "closed", "all"] = Query(default="all"),
    max_pages: int = Query(default=10, ge=1, le=10),
    db: Session = Depends(get_db),
):
    """
    Synchronize GitHub repository issues into GitSage.

    Pull requests are excluded during normalization.
    Existing issues are updated instead of duplicated.
    ML predictions are generated for new or changed issues.
    """

    repository = f"{owner}/{repo}"

    try:
        with GitHubClient() as github:

            # Verify repository access.
            repository_data = github.get_repository(
                owner,
                repo,
            )

            # Retrieve repository issues.
            github_issues = github.get_repository_issues(
                owner=owner,
                repo=repo,
                state=state,
                per_page=100,
                max_pages=max_pages,
            )

        normalized_issues = []
        pull_requests_filtered = 0

        for github_issue in github_issues:

            issue = normalize_github_issue(
                github_issue,
                repository,
            )

            if issue is None:
                pull_requests_filtered += 1
                continue

            normalized_issues.append(issue)

        # Persist issues and generate ML predictions.
        sync_result = sync_github_issues(
            db,
            normalized_issues,
        )

        return {
            "status": "success",
            "repository": repository_data["full_name"],
            "state": state,
            "fetched": len(github_issues),
            "issues_processed": len(normalized_issues),
            "pull_requests_filtered": pull_requests_filtered,
            "created": sync_result["created"],
            "updated": sync_result["updated"],
            "predicted": sync_result["predicted"],
            "total_processed": sync_result["total_processed"],
        }

    except GitHubAPIError as exc:

        status_code = exc.status_code

        if status_code == 404:
            response_status = 404
        elif status_code in {401, 403, 429}:
            response_status = 502
        elif status_code == 422:
            response_status = 502
        else:
            response_status = 502

        raise HTTPException(
            status_code=response_status,
            detail=exc.message,
        ) from exc

    except httpx.RequestError as exc:

        raise HTTPException(
            status_code=502,
            detail="Unable to communicate with GitHub.",
        ) from exc

    except ValidationError as exc:

        raise HTTPException(
            status_code=502,
            detail="GitHub returned an unexpected issue format.",
        ) from exc