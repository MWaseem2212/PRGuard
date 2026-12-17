from unittest.mock import AsyncMock

import pytest

from prguard.integrations.github.pull_requests import (
    get_pull_request_commits,
    get_pull_request_files,
)


@pytest.mark.asyncio
async def test_get_pull_request_files_retrieves_all_pages():
    github_client = AsyncMock()

    first_page = [
        {"filename": "file_1.py"},
        {"filename": "file_2.py"},
    ]

    second_page = [
        {"filename": "file_3.py"},
    ]

    github_client.request.side_effect = [
        (
            first_page,
            {
                "next": {
                    "url": (
                        "https://api.github.com/repos/owner/repo/"
                        "pulls/1/files?per_page=100&page=2"
                    )
                }
            },
        ),
        (second_page, {}),
    ]

    result = await get_pull_request_files(
        github_client=github_client,
        owner="owner",
        repo="repo",
        pull_number=1,
    )

    assert len(result) == 3
    assert [item["filename"] for item in result] == [
        "file_1.py",
        "file_2.py",
        "file_3.py",
    ]
    assert github_client.request.await_count == 2


@pytest.mark.asyncio
async def test_get_pull_request_commits_retrieves_all_pages():
    github_client = AsyncMock()

    first_page = [{"sha": "commit_1"}]
    second_page = [{"sha": "commit_2"}]

    github_client.request.side_effect = [
        (
            first_page,
            {
                "next": {
                    "url": (
                        "https://api.github.com/repos/owner/repo/"
                        "pulls/1/commits?per_page=100&page=2"
                    )
                }
            },
        ),
        (second_page, {}),
    ]

    result = await get_pull_request_commits(
        github_client=github_client,
        owner="owner",
        repo="repo",
        pull_number=1,
    )

    assert len(result) == 2
    assert [item["sha"] for item in result] == [
        "commit_1",
        "commit_2",
    ]
    assert github_client.request.await_count == 2


@pytest.mark.asyncio
async def test_pagination_stops_when_next_link_is_missing():
    github_client = AsyncMock()

    github_client.request.return_value = (
        [{"filename": "only_file.py"}],
        {},
    )

    result = await get_pull_request_files(
        github_client=github_client,
        owner="owner",
        repo="repo",
        pull_number=1,
    )

    assert len(result) == 1
    assert github_client.request.await_count == 1
