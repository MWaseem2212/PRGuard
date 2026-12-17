from unittest.mock import AsyncMock

import pytest

from prguard.integrations.github.pull_requests import (
    get_pull_request_files,
)


@pytest.mark.asyncio
async def test_get_files():
    expected_files = [
        {
            "filename": "src/prguard/api/main.py",
            "status": "modified",
            "additions": 10,
            "deletions": 2,
            "changes": 12,
            "patch": "@@ -1,2 +1,10 @@",
        },
        {
            "filename": "src/prguard/new_file.py",
            "status": "added",
            "additions": 20,
            "deletions": 0,
            "changes": 20,
            "patch": "@@ -0,0 +1,20 @@",
        },
    ]

    github_client = AsyncMock()
    github_client.request.return_value = (
        expected_files,
        {},
    )

    result = await get_pull_request_files(
        github_client=github_client,
        owner="MWaseem2212",
        repo="PRGuard",
        pull_number=1,
    )

    assert result == expected_files
    assert result[0]["status"] == "modified"
    assert result[1]["status"] == "added"

    github_client.request.assert_awaited_once_with(
        method="GET",
        endpoint="/repos/MWaseem2212/PRGuard/pulls/1/files",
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
        await get_pull_request_files(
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

    with pytest.raises(TypeError, match="invalid changed-files"):
        await get_pull_request_files(
            github_client=github_client,
            owner="MWaseem2212",
            repo="PRGuard",
            pull_number=1,
        )
