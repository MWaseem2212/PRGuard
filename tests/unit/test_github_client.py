import httpx
import pytest

from prguard.core.config import Settings
from prguard.integrations.github.client import GitHubClient
from prguard.integrations.github.exceptions import (
    GitHubAPIConnectionError,
    GitHubAPIError,
)


class FakeTokenProvider:
    async def get_installation_token(self) -> str:
        return "test-installation-token"


def create_test_client(
    transport: httpx.AsyncBaseTransport,
) -> GitHubClient:
    settings = Settings(
        github_api_url="https://api.github.test",
        github_api_version="2026-03-10",
    )

    return GitHubClient(
        token_provider=FakeTokenProvider(),
        settings=settings,
        transport=transport,
    )


@pytest.mark.asyncio
async def test_github_client_sends_authenticated_request():
    def mock_github_api(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/installation/repositories"
        assert request.headers["Authorization"] == "Bearer test-installation-token"
        assert request.headers["Accept"] == "application/vnd.github+json"
        assert request.headers["X-GitHub-Api-Version"] == "2026-03-10"
        assert request.headers["User-Agent"] == "PRGuard/0.1.0"

        return httpx.Response(
            status_code=200,
            json={"total_count": 1, "repositories": []},
            request=request,
        )

    transport = httpx.MockTransport(mock_github_api)
    client = create_test_client(transport)

    async with client:
        result = await client.request(
            "GET",
            "/installation/repositories",
        )

    assert result["total_count"] == 1
    assert result["repositories"] == []


@pytest.mark.asyncio
async def test_github_client_raises_api_error():
    def mock_github_api(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=403,
            json={"message": "Resource not accessible by integration"},
            headers={
                "x-github-request-id": "TEST123",
                "x-ratelimit-remaining": "0",
            },
            request=request,
        )

    transport = httpx.MockTransport(mock_github_api)
    client = create_test_client(transport)

    async with client:
        with pytest.raises(GitHubAPIError) as error:
            await client.request("GET", "/installation/repositories")

    assert error.value.status_code == 403
    assert error.value.message == "Resource not accessible by integration"
    assert error.value.request_id == "TEST123"
    assert error.value.rate_limit_remaining == "0"


@pytest.mark.asyncio
async def test_github_client_rejects_invalid_endpoint():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, request=request)
    )
    client = create_test_client(transport)

    async with client:
        with pytest.raises(ValueError):
            await client.request(
                "GET",
                "https://example.com/untrusted",
            )


@pytest.mark.asyncio
async def test_github_client_handles_connection_error():
    def mock_github_api(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(
            "Connection failed",
            request=request,
        )

    transport = httpx.MockTransport(mock_github_api)
    client = create_test_client(transport)

    async with client:
        with pytest.raises(GitHubAPIConnectionError):
            await client.request(
                "GET",
                "/installation/repositories",
            )
