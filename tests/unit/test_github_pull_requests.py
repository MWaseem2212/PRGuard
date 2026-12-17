from unittest.mock import AsyncMock

import pytest

from prguard.integrations.github.pull_requests import get_pull_request


@pytest.mark.asyncio
async def test_get_pull_request_returns_metadata():
    expected_data = {
        "number": 1,
        "title": "Add webhook API gateway",
        "state": "closed",
        "draft": False,
    }

    github_client = AsyncMock()
    github_client.request.return_value = expected_data

    result = await get_pull_request(
        github_client=github_client,
        owner="MWaseem2212",
        repo="PRGuard",
        pull_number=1,
    )

    assert result == expected_data

    github_client.request.assert_awaited_once_with(
        method="GET",
        endpoint="/repos/MWaseem2212/PRGuard/pulls/1",
    )


@pytest.mark.asyncio
async def test_get_pull_request_rejects_empty_owner():
    github_client = AsyncMock()

    with pytest.raises(ValueError, match="Owner and repository"):
        await get_pull_request(
            github_client=github_client,
            owner=" ",
            repo="PRGuard",
            pull_number=1,
        )

    github_client.request.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_pull_request_rejects_invalid_number():
    github_client = AsyncMock()

    with pytest.raises(ValueError, match="Pull request number"):
        await get_pull_request(
            github_client=github_client,
            owner="MWaseem2212",
            repo="PRGuard",
            pull_number=0,
        )

    github_client.request.assert_not_awaited()
