from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class IssueCreate(BaseModel):
    """Schema for creating an issue from GitHub data."""

    github_created_at: datetime | None = None
    github_updated_at: datetime | None = None

    github_issue_id: int = Field(gt=0)
    repository: str = Field(min_length=1, max_length=255)
    issue_number: int = Field(gt=0)

    title: str = Field(min_length=1, max_length=500)
    body: str | None = None

    state: Literal["open", "closed"]

    html_url: str | None = None
    labels: list[str] = Field(default_factory=list)


class IssueRead(BaseModel):
    """Schema for returning an issue through the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    github_issue_id: int
    repository: str
    issue_number: int

    title: str
    body: str | None
    state: str

    html_url: str | None
    labels: list[str]

    # ML predictions
    predicted_category: str | None
    predicted_priority: str | None
    classification_confidence: float | None
    prediction_model_version: str | None
    prediction_explanation: str | None

    # Duplicate detection
    duplicate_of_issue_id: int | None
    duplicate_similarity: float | None

    # Timestamps
    github_created_at: datetime | None
    github_updated_at: datetime | None
    created_at: datetime
    updated_at: datetime


class IssueList(BaseModel):
    """Schema for returning multiple issues."""

    total: int
    issues: list[IssueRead]