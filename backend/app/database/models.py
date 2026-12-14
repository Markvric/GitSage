from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Issue(Base):
    __tablename__ = "issues"

    __table_args__ = (
        UniqueConstraint(
            "repository",
            "issue_number",
            name="uq_repository_issue_number",
        ),
    )

    # Primary identification
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    github_issue_id: Mapped[int] = mapped_column(
        Integer,
        unique=True,
        nullable=False,
        index=True,
    )

    repository: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )

    issue_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # Original GitHub information
    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )

    body: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    state: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    html_url: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    labels: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    # ML predictions
    predicted_category: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    predicted_priority: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    classification_confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    prediction_model_version: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    prediction_explanation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Duplicate detection
    duplicate_of_issue_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    duplicate_similarity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )

    # Timestamps
    github_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    github_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )