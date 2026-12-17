import argparse
import asyncio

from prguard.core.config import get_settings
from prguard.integrations.github.auth import GitHubAppTokenProvider
from prguard.integrations.github.client import GitHubClient
from prguard.integrations.github.pull_requests import (
    get_pull_request_files,
)


async def main(owner: str, repo: str, pull_number: int) -> None:
    settings = get_settings()

    token_provider = GitHubAppTokenProvider(settings=settings)

    async with GitHubClient(
        token_provider=token_provider,
        settings=settings,
    ) as github_client:
        files = await get_pull_request_files(
            github_client=github_client,
            owner=owner,
            repo=repo,
            pull_number=pull_number,
        )

    print("\nGitHub Pull Request files retrieved successfully!")
    print(f"Total files retrieved: {len(files)}")

    for file in files:
        print("\n-----------------------------------")
        print(f"Filename: {file['filename']}")
        print(f"Status: {file['status']}")
        print(f"Additions: {file['additions']}")
        print(f"Deletions: {file['deletions']}")
        print(f"Changes: {file['changes']}")

        patch = file.get("patch")

        if patch:
            print("\nCode Diff:")
            print(patch)
        else:
            print("\nCode Diff: Not available from GitHub API.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Verify GitHub Pull Request changed files."
    )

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
