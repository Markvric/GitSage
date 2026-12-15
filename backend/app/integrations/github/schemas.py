from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GitHubLabel(BaseModel):
    name: str


class GitHubIssuePayload(BaseModel):
    """Validated subset of a GitHub issue response."""

    model_config = ConfigDict(extra="ignore")

    id: int
    number: int
    title: str
    body: str | None = None
    state: str

    html_url: str
    labels: list[GitHubLabel] = Field(default_factory=list)

    created_at: datetime
    updated_at: datetime

    # Pull requests also appear in GitHub's Issues API.
    pull_request: dict | None = None