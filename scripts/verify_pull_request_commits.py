import argparse
import asyncio

from prguard.core.config import get_settings
from prguard.integrations.github.auth import GitHubAppTokenProvider
from prguard.integrations.github.client import GitHubClient
from prguard.integrations.github.pull_requests import (
    get_pull_request_commits,
)


async def main(owner: str, repo: str, pull_number: int) -> None:
    settings = get_settings()

    token_provider = GitHubAppTokenProvider(settings=settings)

    async with GitHubClient(
        token_provider=token_provider,
        settings=settings,
    ) as github_client:
        commits = await get_pull_request_commits(
            github_client=github_client,
            owner=owner,
            repo=repo,
            pull_number=pull_number,
        )

    print("\nGitHub Pull Request commits retrieved successfully!")
    print(f"Total commits retrieved: {len(commits)}")

    for commit in commits:
        commit_data = commit.get("commit", {})
        author = commit_data.get("author") or {}

        print("\n-----------------------------------")
        print(f"Commit SHA: {commit.get('sha')}")
        print(f"Message: {commit_data.get('message')}")
        print(f"Author: {author.get('name', 'Unknown')}")
        print(f"Date: {author.get('date', 'Unknown')}")
        print(f"URL: {commit.get('html_url')}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify GitHub Pull Request commits.")

    parser.add_argument("owner", help="GitHub repository owner")
    parser.add_argument("repo", help="GitHub repository name")
    parser.add_argument("pull_number", type=int, help="Pull request number")

    args = parser.parse_args()

    asyncio.run(
        main(
            owner=args.owner,
            repo=args.repo,
            pull_number=args.pull_number,
        )
    )
