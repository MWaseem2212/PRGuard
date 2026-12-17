from unittest.mock import AsyncMock

import pytest

from prguard.integrations.github.pull_requests import (
    get_pull_request_commits,
)


@pytest.mark.asyncio
async def test_get_commits():
    expected_commits = [
        {
            "sha": "abc123",
            "commit": {
                "message": "Add webhook implementation",
                "author": {
                    "name": "Muhammad",
                    "date": "2026-12-17T10:00:00Z",
                },
            },
            "html_url": "https://github.com/MWaseem2212/PRGuard/commit/abc123",
        },
        {
            "sha": "def456",
            "commit": {
                "message": "Add integration tests",
                "author": {
                    "name": "Muhammad",
                    "date": "2026-12-17T11:00:00Z",
                },
            },
            "html_url": "https://github.com/MWaseem2212/PRGuard/commit/def456",
        },
    ]

    github_client = AsyncMock()
    github_client.request.return_value = (
        expected_commits,
        {},
    )

    result = await get_pull_request_commits(
        github_client=github_client,
        owner="MWaseem2212",
        repo="PRGuard",
        pull_number=1,
    )

    assert result == expected_commits
    assert result[0]["sha"] == "abc123"
    assert result[1]["commit"]["message"] == "Add integration tests"

    github_client.request.assert_awaited_once_with(
        method="GET",
        endpoint="/repos/MWaseem2212/PRGuard/pulls/1/commits",
        params={
            "per_page": 100,
            "page": 1,
        },
        include_links=True,
    )


@pytest.mark.asyncio
async def test_invalid_number():
    github_client = AsyncMock()

    with pytest.raises(ValueError, match="Pull request number"):
        await get_pull_request_commits(
            github_client=github_client,
            owner="MWaseem2212",
            repo="PRGuard",
            pull_number=0,
        )

    github_client.request.assert_not_awaited()


@pytest.mark.asyncio
async def test_invalid_response():
    github_client = AsyncMock()
    github_client.request.return_value = (
        {"message": "Not a list"},
        {},
    )

    with pytest.raises(TypeError, match="invalid commit response"):
        await get_pull_request_commits(
            github_client=github_client,
            owner="MWaseem2212",
            repo="PRGuard",
            pull_number=1,
        )
