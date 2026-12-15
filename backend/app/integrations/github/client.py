import httpx

from app.config import settings


class GitHubAPIError(Exception):
    """Raised when the GitHub API returns an unsuccessful response."""

    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message

        super().__init__(message)


class GitHubClient:
    """Synchronous client for the GitHub REST API."""

    def __init__(self):
        self.base_url = settings.GITHUB_API_BASE_URL.rstrip("/")

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": settings.GITHUB_API_VERSION,
            "User-Agent": "GitSage",
        }

        if settings.GITHUB_TOKEN:
            headers["Authorization"] = (
                f"Bearer {settings.GITHUB_TOKEN}"
            )

        self.client = httpx.Client(
            base_url=self.base_url,
            headers=headers,
            timeout=settings.GITHUB_TIMEOUT_SECONDS,
            follow_redirects=True,
        )

    def close(self):
        """Close the HTTP client."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()

    def _handle_response(self, response: httpx.Response):
        """Validate GitHub API responses."""

        if response.is_success:
            return response

        status_code = response.status_code

        error_messages = {
            401: "GitHub authentication failed.",
            403: "GitHub access forbidden or API rate limit exceeded.",
            404: "GitHub resource not found or inaccessible.",
            409: "GitHub API conflict.",
            422: "GitHub rejected the request.",
            429: "GitHub API rate limit exceeded.",
        }

        message = error_messages.get(
            status_code,
            "GitHub API request failed.",
        )

        raise GitHubAPIError(
            status_code=status_code,
            message=message,
        )

    def get_repository(self, owner: str, repo: str) -> dict:
        """Retrieve repository information."""

        response = self.client.get(
            f"/repos/{owner}/{repo}"
        )

        self._handle_response(response)

        return response.json()

    def get_repository_issues(
        self,
        owner: str,
        repo: str,
        state: str = "all",
        per_page: int = 100,
        max_pages: int = 10,
    ) -> list[dict]:
        """
        Retrieve repository issues using pagination.

        max_pages limits the number of pages fetched in one sync.
        """

        if state not in {"open", "closed", "all"}:
            raise ValueError("Invalid issue state.")

        if not 1 <= per_page <= 100:
            raise ValueError("per_page must be between 1 and 100.")

        if max_pages < 1:
            raise ValueError("max_pages must be at least 1.")

        all_issues = []

        for page in range(1, max_pages + 1):

            response = self.client.get(
                f"/repos/{owner}/{repo}/issues",
                params={
                    "state": state,
                    "per_page": per_page,
                    "page": page,
                    "sort": "created",
                    "direction": "desc",
                },
            )

            self._handle_response(response)

            page_data = response.json()

            if not isinstance(page_data, list):
                raise GitHubAPIError(
                    status_code=response.status_code,
                    message="Unexpected GitHub API response format.",
                )

            if not page_data:
                break

            all_issues.extend(page_data)

            if len(page_data) < per_page:
                break

        return all_issues