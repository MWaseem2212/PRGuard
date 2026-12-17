from typing import Any
from urllib.parse import quote

import httpx

from prguard.integrations.github.client import GitHubClient


async def _get_all_pull_request_pages(
    github_client: GitHubClient,
    endpoint: str,
    error_message: str,
) -> list[dict[str, Any]]:
    all_items: list[dict[str, Any]] = []
    page = 1

    while True:
        response_data, links = await github_client.request(
            method="GET",
            endpoint=endpoint,
            params={
                "per_page": 100,
                "page": page,
            },
            include_links=True,
        )

        if not isinstance(response_data, list):
            raise TypeError(error_message)

        all_items.extend(response_data)

        next_link = links.get("next")

        if next_link is None:
            break

        next_url = next_link.get("url")

        if not next_url:
            raise ValueError("GitHub returned an invalid pagination link.")

        next_page = httpx.URL(next_url).params.get("page")

        if next_page is None:
            raise ValueError("GitHub pagination link is missing the page number.")

        next_page_number = int(next_page)

        if next_page_number <= page:
            raise ValueError("GitHub returned an invalid next page number.")

        page = next_page_number

    return all_items


async def get_pull_request(
    github_client: GitHubClient,
    owner: str,
    repo: str,
    pull_number: int,
) -> dict[str, Any]:
    if not owner.strip() or not repo.strip():
        raise ValueError("Owner and repository name are required.")

    if pull_number < 1:
        raise ValueError("Pull request number must be greater than zero.")

    safe_owner = quote(owner, safe="")
    safe_repo = quote(repo, safe="")

    endpoint = f"/repos/{safe_owner}/{safe_repo}/pulls/{pull_number}"

    pull_request = await github_client.request(
        method="GET",
        endpoint=endpoint,
    )

    return pull_request


async def get_pull_request_files(
    github_client: GitHubClient,
    owner: str,
    repo: str,
    pull_number: int,
) -> list[dict[str, Any]]:
    if not owner.strip() or not repo.strip():
        raise ValueError("Owner and repository name are required.")

    if pull_number < 1:
        raise ValueError("Pull request number must be greater than zero.")

    safe_owner = quote(owner, safe="")
    safe_repo = quote(repo, safe="")

    endpoint = f"/repos/{safe_owner}/{safe_repo}/pulls/{pull_number}/files"

    return await _get_all_pull_request_pages(
        github_client=github_client,
        endpoint=endpoint,
        error_message="GitHub returned an invalid changed-files response.",
    )


async def get_pull_request_commits(
    github_client: GitHubClient,
    owner: str,
    repo: str,
    pull_number: int,
) -> list[dict[str, Any]]:
    if not owner.strip() or not repo.strip():
        raise ValueError("Owner and repository name are required.")

    if pull_number < 1:
        raise ValueError("Pull request number must be greater than zero.")

    safe_owner = quote(owner, safe="")
    safe_repo = quote(repo, safe="")

    endpoint = f"/repos/{safe_owner}/{safe_repo}/pulls/{pull_number}/commits"

    return await _get_all_pull_request_pages(
        github_client=github_client,
        endpoint=endpoint,
        error_message="GitHub returned an invalid commit response.",
    )
