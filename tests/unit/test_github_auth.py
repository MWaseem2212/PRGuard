from datetime import UTC, datetime, timedelta

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from pydantic import SecretStr

from prguard.core.config import Settings
from prguard.integrations.github.auth import GitHubAppTokenProvider


def create_test_settings() -> Settings:
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )

    private_key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")

    return Settings(
        github_app_id=12345,
        github_app_installation_id=67890,
        github_app_private_key=SecretStr(private_key_pem),
    )


def test_github_app_jwt_is_generated_with_rs256() -> None:
    settings = create_test_settings()

    provider = GitHubAppTokenProvider(settings=settings)

    app_jwt = provider._create_jwt()

    header = jwt.get_unverified_header(app_jwt)

    claims = jwt.decode(
        app_jwt,
        options={"verify_signature": False},
        algorithms=["RS256"],
    )

    assert header["alg"] == "RS256"
    assert claims["iss"] == "12345"
    assert claims["exp"] - claims["iat"] == 600


@pytest.mark.asyncio
async def test_installation_token_is_generated_and_cached() -> None:
    settings = create_test_settings()

    request_count = 0

    def mock_github_api(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1

        assert request.method == "POST"
        assert request.url.path == ("/app/installations/67890/access_tokens")
        assert request.headers["Authorization"].startswith("Bearer ")
        assert request.headers["X-GitHub-Api-Version"] == (settings.github_api_version)

        expires_at = (datetime.now(UTC) + timedelta(hours=1)).isoformat()

        return httpx.Response(
            status_code=201,
            json={
                "token": "test-installation-token",
                "expires_at": expires_at,
            },
            request=request,
        )

    transport = httpx.MockTransport(mock_github_api)

    provider = GitHubAppTokenProvider(
        settings=settings,
        transport=transport,
    )

    first_token = await provider.get_installation_token()
    second_token = await provider.get_installation_token()

    assert first_token == "test-installation-token"
    assert second_token == first_token
    assert request_count == 1
