import asyncio

from prguard.core.config import get_settings
from prguard.integrations.github.auth import GitHubAppTokenProvider
from prguard.integrations.github.client import GitHubClient


async def main() -> None:
    settings = get_settings()

    token_provider = GitHubAppTokenProvider(settings=settings)

    async with GitHubClient(
        token_provider=token_provider,
        settings=settings,
    ) as github_client:
        result = await github_client.request(
            "GET",
            "/installation/repositories",
            params={"per_page": 1},
        )

    total_count = result["total_count"]

    print("GitHub REST API connection successful!")
    print("Installation token authentication verified.")
    print(f"Repositories accessible to this installation: {total_count}")


if __name__ == "__main__":
    asyncio.run(main())
