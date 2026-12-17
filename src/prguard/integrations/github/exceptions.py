class GitHubAPIError(Exception):
    """Raised when GitHub REST API returns an unsuccessful response."""

    def __init__(
        self,
        message: str,
        status_code: int,
        request_id: str | None = None,
        rate_limit_remaining: str | None = None,
        rate_limit_reset: str | None = None,
        retry_after: str | None = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.request_id = request_id
        self.rate_limit_remaining = rate_limit_remaining
        self.rate_limit_reset = rate_limit_reset
        self.retry_after = retry_after

        super().__init__(f"GitHub API error ({status_code}): {message}")


class GitHubAPIConnectionError(Exception):
    """Raised when a request cannot reach the GitHub REST API."""
