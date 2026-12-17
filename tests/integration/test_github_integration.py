from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from prguard.integrations.github.client import GitHubClient
from prguard.integrations.github.pull_requests import (
    get_pull_request,
    get_pull_request_commits,
    get_pull_request_files,
)


@pytest.mark.asyncio
async def test_github_flow():
    requests = []

    async def mock_handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)

        if request.url.path.endswith("/pulls/1"):
            return httpx.Response(
                200,
                json={
                    "number": 1,
                    "title": "Test PR",
                    "state": "open",
                },
                request=request,
            )

        if request.url.path.endswith("/pulls/1/files"):
            page = request.url.params.get("page")

            if page == "1":
                return httpx.Response(
                    200,
                    json=[
                        {"filename": "main.py"},
                    ],
                    headers={
                        "Link": (
                            "<https://api.github.com/repos/owner/repo/"
                            'pulls/1/files?per_page=100&page=2>; rel="next"'
                        )
                    },
                    request=request,
                )

            return httpx.Response(
                200,
                json=[
                    {"filename": "tests.py"},
                ],
                request=request,
            )

        if request.url.path.endswith("/pulls/1/commits"):
            return httpx.Response(
                200,
                json=[
                    {"sha": "abc123"},
                ],
                request=request,
            )

        return httpx.Response(
            404,
            json={"message": "Not Found"},
            request=request,
        )

    token_provider = AsyncMock()
    token_provider.get_installation_token.return_value = "test-token"

    settings = SimpleNamespace(
        github_api_url="https://api.github.com",
        github_api_version="2026-03-10",
    )

    github_client = GitHubClient(
        token_provider=token_provider,
        settings=settings,
        transport=httpx.MockTransport(mock_handler),
    )

    async with github_client:
        pull_request = await get_pull_request(
            github_client=github_client,
            owner="owner",
            repo="repo",
            pull_number=1,
        )

        files = await get_pull_request_files(
            github_client=github_client,
            owner="owner",
            repo="repo",
            pull_number=1,
        )

        commits = await get_pull_request_commits(
            github_client=github_client,
            owner="owner",
            repo="repo",
            pull_number=1,
        )

    assert pull_request["number"] == 1
    assert pull_request["title"] == "Test PR"

    assert len(files) == 2
    assert files[0]["filename"] == "main.py"
    assert files[1]["filename"] == "tests.py"

    assert len(commits) == 1
    assert commits[0]["sha"] == "abc123"

    assert len(requests) == 4
    assert token_provider.get_installation_token.await_count == 4

    for request in requests:
        assert request.headers["Authorization"] == "Bearer test-token"
        assert request.headers["X-GitHub-Api-Version"] == "2026-03-10"
