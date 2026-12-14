def sample_issue_payload():
    return {
        "github_issue_id": 123456789,
        "repository": "GitSage/demo",
        "issue_number": 10,
        "title": "Dashboard fails to load",
        "body": "The dashboard displays an error after login.",
        "state": "open",
        "html_url": "https://github.com/GitSage/demo/issues/10",
        "labels": ["bug", "frontend"],
    }


def test_create_issue_api(client):
    response = client.post(
        "/api/v1/issues/",
        json=sample_issue_payload(),
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Dashboard fails to load"
    assert data["repository"] == "GitSage/demo"
    assert data["labels"] == ["bug", "frontend"]


def test_list_issues_api(client):
    client.post(
        "/api/v1/issues/",
        json=sample_issue_payload(),
    )

    response = client.get("/api/v1/issues/")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["issues"]) == 1


def test_get_issue_api(client):
    create_response = client.post(
        "/api/v1/issues/",
        json=sample_issue_payload(),
    )

    issue_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/issues/{issue_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == issue_id


def test_get_nonexistent_issue_api(client):
    response = client.get("/api/v1/issues/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Issue not found."


def test_duplicate_issue_api(client):
    payload = sample_issue_payload()

    first_response = client.post(
        "/api/v1/issues/",
        json=payload,
    )

    second_response = client.post(
        "/api/v1/issues/",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_delete_issue_api(client):
    create_response = client.post(
        "/api/v1/issues/",
        json=sample_issue_payload(),
    )

    issue_id = create_response.json()["id"]

    response = client.delete(
        f"/api/v1/issues/{issue_id}"
    )

    assert response.status_code == 204

    get_response = client.get(
        f"/api/v1/issues/{issue_id}"
    )

    assert get_response.status_code == 404


def test_delete_nonexistent_issue_api(client):
    response = client.delete("/api/v1/issues/999")

    assert response.status_code == 404


def test_create_issue_with_missing_title(client):
    payload = sample_issue_payload()
    del payload["title"]

    response = client.post(
        "/api/v1/issues/",
        json=payload,
    )

    assert response.status_code == 422


def test_create_issue_with_invalid_state(client):
    payload = sample_issue_payload()
    payload["state"] = "pending"

    response = client.post(
        "/api/v1/issues/",
        json=payload,
    )

    assert response.status_code == 422


def test_create_issue_with_invalid_github_id(client):
    payload = sample_issue_payload()
    payload["github_issue_id"] = -10

    response = client.post(
        "/api/v1/issues/",
        json=payload,
    )

    assert response.status_code == 422


def test_list_issues_with_negative_skip(client):
    response = client.get(
        "/api/v1/issues/?skip=-1"
    )

    assert response.status_code == 422


def test_list_issues_with_excessive_limit(client):
    response = client.get(
        "/api/v1/issues/?limit=101"
    )

    assert response.status_code == 422


def test_list_issues_with_valid_pagination(client):
    for number in range(3):
        payload = sample_issue_payload()
        payload["github_issue_id"] += number
        payload["issue_number"] += number

        client.post(
            "/api/v1/issues/",
            json=payload,
        )

    response = client.get(
        "/api/v1/issues/?skip=1&limit=1"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 3
    assert len(data["issues"]) == 1


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"