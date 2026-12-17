import asyncio

from prguard.core.config import get_settings
from prguard.integrations.github.auth import GitHubAppTokenProvider


async def main() -> None:
    settings = get_settings()

    token_provider = GitHubAppTokenProvider(
        settings=settings,
    )

    token = await token_provider.get_installation_token()

    if not token:
        raise RuntimeError("GitHub installation authentication failed.")

    print("GitHub App authentication successful!")
    print("Installation access token generated successfully.")
    print("Token value is intentionally not displayed.")


if __name__ == "__main__":
    asyncio.run(main())
