from app.schemas.issue import IssueCreate
from app.integrations.github.schemas import GitHubIssuePayload


def normalize_github_issue(
    payload: dict,
    repository: str,
) -> IssueCreate | None:
    """
    Convert a GitHub API response into GitSage's IssueCreate schema.

    Returns None when the response represents a pull request.
    """

    github_issue = GitHubIssuePayload.model_validate(payload)

    # GitHub's Issues API also returns pull requests.
    if github_issue.pull_request is not None:
        return None

    return IssueCreate(
        github_issue_id=github_issue.id,
        repository=repository,
        issue_number=github_issue.number,
        title=github_issue.title,
        body=github_issue.body,
        state=github_issue.state,
        html_url=github_issue.html_url,
        labels=[
            label.name
            for label in github_issue.labels
        ],
        github_created_at=github_issue.created_at,
        github_updated_at=github_issue.updated_at,
    )