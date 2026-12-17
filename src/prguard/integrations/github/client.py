from types import TracebackType
from typing import Any, Self

import httpx
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_random_exponential,
)

from prguard.core.config import Settings, get_settings
from prguard.integrations.github.auth import GitHubAppTokenProvider
from prguard.integrations.github.exceptions import (
    GitHubAPIConnectionError,
    GitHubAPIError,
)


def _should_retry(exception: BaseException) -> bool:
    if isinstance(exception, GitHubAPIConnectionError):
        return True

    return isinstance(exception, GitHubAPIError) and 500 <= exception.status_code < 600


class GitHubClient:
    def __init__(
        self,
        token_provider: GitHubAppTokenProvider,
        settings: Settings | None = None,
        timeout: float = 20.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._token_provider = token_provider
        self._settings = settings or get_settings()

        self._client = httpx.AsyncClient(
            base_url=self._settings.github_api_url.rstrip("/"),
            timeout=timeout,
            transport=transport,
            follow_redirects=False,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": self._settings.github_api_version,
                "User-Agent": "PRGuard/0.1.0",
            },
        )

    @retry(
        retry=retry_if_exception(_should_retry),
        stop=stop_after_attempt(3),
        wait=wait_random_exponential(multiplier=1, max=10),
        reraise=True,
    )
    async def request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        include_links: bool = False,
    ) -> Any:
        if not endpoint.startswith("/") or endpoint.startswith("//"):
            raise ValueError(
                "GitHub API endpoint must be a relative path starting with '/'."
            )

        access_token = await self._token_provider.get_installation_token()

        try:
            response = await self._client.request(
                method=method.upper(),
                url=endpoint,
                headers={
                    "Authorization": f"Bearer {access_token}",
                },
                params=params,
                json=json,
            )

        except httpx.TimeoutException as exc:
            raise GitHubAPIConnectionError("GitHub API request timed out.") from exc

        except httpx.RequestError as exc:
            raise GitHubAPIConnectionError("Could not connect to GitHub API.") from exc

        if not response.is_success:
            try:
                error_data = response.json()
            except ValueError:
                error_data = {}

            message = (
                error_data.get("message", response.reason_phrase)
                if isinstance(error_data, dict)
                else response.reason_phrase
            )

            raise GitHubAPIError(
                message=message,
                status_code=response.status_code,
                request_id=response.headers.get("x-github-request-id"),
                rate_limit_remaining=response.headers.get("x-ratelimit-remaining"),
                rate_limit_reset=response.headers.get("x-ratelimit-reset"),
                retry_after=response.headers.get("retry-after"),
            )

        if response.status_code == 204 or not response.content:
            if include_links:
                return None, response.links
            return None

        try:
            response_data = response.json()
        except ValueError as exc:
            raise GitHubAPIError(
                message="GitHub returned an invalid JSON response.",
                status_code=response.status_code,
                request_id=response.headers.get("x-github-request-id"),
            ) from exc

        if include_links:
            return response_data, response.links

        return response_data

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.aclose()
