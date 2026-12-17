import asyncio
from datetime import UTC, datetime, timedelta

import httpx
import jwt

from prguard.core.config import Settings, get_settings


class GitHubAppTokenProvider:
    def __init__(
        self,
        settings: Settings | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._transport = transport

        self._token_cache: dict[int, tuple[str, datetime]] = {}
        self._lock = asyncio.Lock()

    def _create_jwt(self) -> str:
        app_id = self._settings.github_app_id
        private_key_secret = self._settings.github_app_private_key

        if app_id is None or private_key_secret is None:
            raise RuntimeError("GitHub App ID and private key must be configured.")

        private_key = private_key_secret.get_secret_value().replace("\\n", "\n")

        now = datetime.now(UTC)

        payload = {
            "iat": int((now - timedelta(seconds=60)).timestamp()),
            "exp": int((now + timedelta(minutes=9)).timestamp()),
            "iss": str(app_id),
        }

        return jwt.encode(
            payload,
            private_key,
            algorithm="RS256",
        )

    async def get_installation_token(
        self,
        installation_id: int | None = None,
    ) -> str:
        resolved_installation_id = (
            installation_id or self._settings.github_app_installation_id
        )

        if resolved_installation_id is None:
            raise RuntimeError("GitHub App installation ID is not configured.")

        if resolved_installation_id <= 0:
            raise ValueError("Installation ID must be greater than zero.")

        now = datetime.now(UTC)

        cached_token = self._token_cache.get(resolved_installation_id)

        if cached_token is not None:
            token, expires_at = cached_token

            if expires_at > now + timedelta(minutes=5):
                return token

        async with self._lock:
            now = datetime.now(UTC)

            cached_token = self._token_cache.get(resolved_installation_id)

            if cached_token is not None:
                token, expires_at = cached_token

                if expires_at > now + timedelta(minutes=5):
                    return token

            app_jwt = self._create_jwt()

            url = (
                f"{self._settings.github_api_url.rstrip('/')}"
                f"/app/installations/{resolved_installation_id}"
                "/access_tokens"
            )

            headers = {
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {app_jwt}",
                "X-GitHub-Api-Version": (self._settings.github_api_version),
            }

            async with httpx.AsyncClient(
                transport=self._transport,
                timeout=15.0,
            ) as client:
                response = await client.post(
                    url,
                    headers=headers,
                )

            response.raise_for_status()

            token_data = response.json()

            access_token = token_data.get("token")
            expires_at_value = token_data.get("expires_at")

            if not access_token or not expires_at_value:
                raise RuntimeError(
                    "GitHub returned an invalid installation token response."
                )

            expires_at = datetime.fromisoformat(expires_at_value)

            if expires_at.tzinfo is None:
                raise RuntimeError("GitHub returned an invalid token expiration time.")

            self._token_cache[resolved_installation_id] = (
                access_token,
                expires_at,
            )

            return access_token
