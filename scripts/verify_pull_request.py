import argparse
import asyncio

from prguard.core.config import get_settings
from prguard.integrations.github.auth import GitHubAppTokenProvider
from prguard.integrations.github.client import GitHubClient
from prguard.integrations.github.pull_requests import get_pull_request


async def main(owner: str, repo: str, pull_number: int) -> None:
    settings = get_settings()

    token_provider = GitHubAppTokenProvider(settings=settings)

    async with GitHubClient(
        token_provider=token_provider,
        settings=settings,
    ) as github_client:
        pull_request = await get_pull_request(
            github_client=github_client,
            owner=owner,
            repo=repo,
            pull_number=pull_number,
        )

    print("\nGitHub Pull Request retrieved successfully!")
    print(f"PR Number: {pull_request['number']}")
    print(f"Title: {pull_request['title']}")
    print(f"State: {pull_request['state']}")
    print(f"Draft: {pull_request['draft']}")
    print(f"Author: {pull_request['user']['login']}")
    print(f"Base branch: {pull_request['base']['ref']}")
    print(f"Head branch: {pull_request['head']['ref']}")
    print(f"Changed files: {pull_request['changed_files']}")
    print(f"Additions: {pull_request['additions']}")
    print(f"Deletions: {pull_request['deletions']}")
    print(f"URL: {pull_request['html_url']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Verify GitHub Pull Request metadata retrieval."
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
