import pytest

from app.database.models import Issue
from app.schemas.issue import IssueCreate
from app.services.issue_service import sync_github_issues


@pytest.fixture
def sample_github_issue():
    return IssueCreate(
        github_issue_id=123456789,
        repository="GitSage/demo",
        issue_number=10,
        title="Dashboard fails to load",
        body="Dashboard displays an error.",
        state="open",
        html_url="https://github.com/GitSage/demo/issues/10",
        labels=["bug", "frontend"],
    )


def test_sync_creates_new_issue(test_db, sample_github_issue):

    result = sync_github_issues(
        test_db,
        [sample_github_issue],
    )

    stored_issue = test_db.query(Issue).first()

    assert result["created"] == 1
    assert result["updated"] == 0
    assert result["predicted"] == 1
    assert result["total_processed"] == 1

    assert stored_issue.predicted_category in {
        "bug", "feature", "question"
    }
    assert stored_issue.classification_confidence is not None
    assert stored_issue.prediction_model_version == "gitsage-e4-v1"

    assert test_db.query(Issue).count() == 1


def test_sync_does_not_create_duplicates(
    test_db,
    sample_github_issue,
):

    sync_github_issues(test_db, [sample_github_issue])

    result = sync_github_issues(
        test_db,
        [sample_github_issue],
    )

    assert result["created"] == 0
    assert result["updated"] == 1
    assert result["predicted"] == 0

    assert test_db.query(Issue).count() == 1


def test_sync_updates_existing_issue(
    test_db,
    sample_github_issue,
):

    sync_github_issues(test_db, [sample_github_issue])

    updated_issue = sample_github_issue.model_copy(
        update={
            "title": "Dashboard loading problem fixed",
            "state": "closed",
        }
    )

    result = sync_github_issues(
        test_db,
        [updated_issue],
    )

    stored_issue = test_db.query(Issue).first()

    assert result["updated"] == 1
    assert result["predicted"] == 1

    assert stored_issue.title == "Dashboard loading problem fixed"
    assert stored_issue.state == "closed"

    assert test_db.query(Issue).count() == 1


def test_sync_refreshes_prediction_when_content_changes(
    test_db,
    sample_github_issue,
):

    sync_github_issues(test_db, [sample_github_issue])

    stored_issue = test_db.query(Issue).first()

    stored_issue.predicted_category = "bug"
    stored_issue.predicted_priority = "high"
    stored_issue.classification_confidence = 0.94
    stored_issue.prediction_model_version = "test-model-v1"

    stored_issue.duplicate_of_issue_id = 999
    stored_issue.duplicate_similarity = 0.91

    test_db.commit()

    updated_issue = sample_github_issue.model_copy(
        update={
            "title": "Updated dashboard issue",
        }
    )

    result = sync_github_issues(test_db, [updated_issue])

    refreshed_issue = test_db.query(Issue).first()

    assert result["predicted"] == 1

    assert refreshed_issue.title == "Updated dashboard issue"

    # Classification should be refreshed.
    assert refreshed_issue.predicted_category in {
        "bug", "feature", "question"
    }
    assert refreshed_issue.prediction_model_version == "gitsage-e4-v1"
    assert 0.0 <= refreshed_issue.classification_confidence <= 1.0

    # Other ML fields must remain untouched.
    assert refreshed_issue.predicted_priority == "high"
    assert refreshed_issue.duplicate_of_issue_id == 999
    assert refreshed_issue.duplicate_similarity == 0.91


def test_sync_preserves_prediction_when_content_is_unchanged(
    test_db,
    sample_github_issue,
):

    sync_github_issues(test_db, [sample_github_issue])

    stored_issue = test_db.query(Issue).first()

    stored_issue.predicted_category = "bug"
    stored_issue.predicted_priority = "high"
    stored_issue.classification_confidence = 0.94
    stored_issue.prediction_model_version = "test-model-v1"

    test_db.commit()

    result = sync_github_issues(
        test_db,
        [sample_github_issue],
    )

    refreshed_issue = test_db.query(Issue).first()

    assert result["predicted"] == 0

    assert refreshed_issue.predicted_category == "bug"
    assert refreshed_issue.predicted_priority == "high"
    assert refreshed_issue.classification_confidence == 0.94
    assert refreshed_issue.prediction_model_version == "test-model-v1"


def test_sync_handles_multiple_issues(
    test_db,
    sample_github_issue,
):

    second_issue = sample_github_issue.model_copy(
        update={
            "github_issue_id": 987654321,
            "issue_number": 11,
            "title": "Login page error",
        }
    )

    result = sync_github_issues(
        test_db,
        [sample_github_issue, second_issue],
    )

    assert result["created"] == 2
    assert result["updated"] == 0
    assert result["predicted"] == 2
    assert result["total_processed"] == 2

    assert test_db.query(Issue).count() == 2