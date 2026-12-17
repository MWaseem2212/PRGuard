from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from prguard.integrations.github.client import GitHubClient
from prguard.integrations.github.exceptions import GitHubAPIError


@pytest.mark.asyncio
async def test_github_client_retries_server_error():
    request_count = 0

    async def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        if request_count < 3:
            return httpx.Response(
                500,
                json={"message": "Internal Server Error"},
                request=request,
            )

        return httpx.Response(
            200,
            json={"message": "success"},
            request=request,
        )

    token_provider = AsyncMock()
    token_provider.get_installation_token.return_value = "test-token"

    settings = SimpleNamespace(
        github_api_url="https://api.github.com",
        github_api_version="2026-03-10",
    )

    client = GitHubClient(
        token_provider=token_provider,
        settings=settings,
        transport=httpx.MockTransport(mock_handler),
    )

    try:
        result = await client.request(
            method="GET",
            endpoint="/test",
        )

        assert result == {"message": "success"}
        assert request_count == 3
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_github_client_does_not_retry_rate_limit_error():
    request_count = 0

    async def mock_handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        return httpx.Response(
            429,
            json={"message": "API rate limit exceeded"},
            headers={
                "Retry-After": "60",
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": "1890000000",
            },
            request=request,
        )

    token_provider = AsyncMock()
    token_provider.get_installation_token.return_value = "test-token"

    settings = SimpleNamespace(
        github_api_url="https://api.github.com",
        github_api_version="2026-03-10",
    )

    client = GitHubClient(
        token_provider=token_provider,
        settings=settings,
        transport=httpx.MockTransport(mock_handler),
    )

    try:
        with pytest.raises(GitHubAPIError) as error:
            await client.request(
                method="GET",
                endpoint="/test",
            )

        assert error.value.status_code == 429
        assert error.value.retry_after == "60"
        assert error.value.rate_limit_remaining == "0"
        assert error.value.rate_limit_reset == "1890000000"
        assert request_count == 1
    finally:
        await client.aclose()
