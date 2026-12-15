from fastapi.testclient import TestClient

from app.main import app
from app.integrations.github.client import GitHubAPIError
from app.api.routes import github as github_route_module


class FakeGitHubClient:

    def __init__(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        pass

    def get_repository(self, owner, repo):
        return {
            "full_name": f"{owner}/{repo}",
        }

    def get_repository_issues(
        self,
        owner,
        repo,
        state="all",
        per_page=100,
        max_pages=10,
    ):
        return [
            {
                "id": 123456789,
                "number": 10,
                "title": "Dashboard fails to load",
                "body": "Dashboard displays an error.",
                "state": "open",
                "html_url": "https://github.com/demo/repo/issues/10",
                "labels": [{"name": "bug"}],
                "created_at": "2026-12-14T10:00:00Z",
                "updated_at": "2026-12-14T12:00:00Z",
            },
            {
                "id": 987654321,
                "number": 11,
                "title": "Pull request example",
                "body": "This is a pull request.",
                "state": "open",
                "html_url": "https://github.com/demo/repo/pull/11",
                "labels": [],
                "created_at": "2026-12-14T10:00:00Z",
                "updated_at": "2026-12-14T12:00:00Z",
                "pull_request": {
                    "url": "https://api.github.com/repos/demo/repo/pulls/11"
                },
            },
        ]


def test_github_sync_api(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        github_route_module,
        "GitHubClient",
        FakeGitHubClient,
)
    

    response = client.post(
        "/api/v1/github/demo/repo/sync"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["repository"] == "demo/repo"
    assert data["fetched"] == 2
    assert data["issues_processed"] == 1
    assert data["pull_requests_filtered"] == 1
    assert data["created"] == 1
    assert data["updated"] == 0


def test_github_sync_is_idempotent(
    client,
    monkeypatch,
):

    monkeypatch.setattr(
        github_route_module,
        "GitHubClient",
        FakeGitHubClient,
    )

    first_response = client.post(
        "/api/v1/github/demo/repo/sync"
    )

    second_response = client.post(
        "/api/v1/github/demo/repo/sync"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    assert first_response.json()["created"] == 1
    assert second_response.json()["created"] == 0
    assert second_response.json()["updated"] == 1


def test_github_sync_invalid_max_pages(client):

    response = client.post(
        "/api/v1/github/demo/repo/sync?max_pages=20"
    )

    assert response.status_code == 422


def test_github_sync_handles_github_404(
    client,
    monkeypatch,
):

    class MissingRepositoryClient(FakeGitHubClient):

        def get_repository(self, owner, repo):
            raise GitHubAPIError(
                404,
                "GitHub resource not found or inaccessible.",
            )

    monkeypatch.setattr(
        github_route_module,
        "GitHubClient",
        MissingRepositoryClient,
    )

    response = client.post(
        "/api/v1/github/unknown/repository/sync"
    )

    assert response.status_code == 404
