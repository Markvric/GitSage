import pytest

from app.schemas.issue import IssueCreate
from app.services.issue_service import (
    create_issue,
    get_issue,
    get_issues,
    delete_issue,
)


@pytest.fixture
def sample_issue():
    return IssueCreate(
        github_issue_id=123456789,
        repository="GitSage/demo",
        issue_number=10,
        title="Dashboard fails to load",
        body="The dashboard displays an error after login.",
        state="open",
        html_url="https://github.com/GitSage/demo/issues/10",
        labels=["bug", "frontend"],
    )


def test_create_issue(test_db, sample_issue):
    issue = create_issue(test_db, sample_issue)

    assert issue.id is not None
    assert issue.github_issue_id == 123456789
    assert issue.repository == "GitSage/demo"
    assert issue.title == "Dashboard fails to load"


def test_get_issue(test_db, sample_issue):
    created_issue = create_issue(test_db, sample_issue)

    issue = get_issue(test_db, created_issue.id)

    assert issue is not None
    assert issue.id == created_issue.id


def test_get_nonexistent_issue(test_db):
    issue = get_issue(test_db, 999)

    assert issue is None


def test_get_issues(test_db, sample_issue):
    create_issue(test_db, sample_issue)

    issues, total = get_issues(test_db)

    assert total == 1
    assert len(issues) == 1
    assert issues[0].title == "Dashboard fails to load"


def test_delete_issue(test_db, sample_issue):
    created_issue = create_issue(test_db, sample_issue)

    result = delete_issue(test_db, created_issue.id)

    assert result is True
    assert get_issue(test_db, created_issue.id) is None


def test_delete_nonexistent_issue(test_db):
    result = delete_issue(test_db, 999)

    assert result is False