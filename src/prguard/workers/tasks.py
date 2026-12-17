import asyncio
import logging
import time
from typing import Any

import redis
from celery.exceptions import SoftTimeLimitExceeded

from prguard.core.config import get_settings
from prguard.integrations.github.auth import GitHubAppTokenProvider
from prguard.integrations.github.client import GitHubClient
from prguard.integrations.github.exceptions import (
    GitHubAPIConnectionError,
    GitHubAPIError,
)
from prguard.integrations.github.pull_requests import (
    get_pull_request,
    get_pull_request_commits,
    get_pull_request_files,
)
from prguard.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

settings = get_settings()


def _parse_repository(repository: str) -> tuple[str, str]:
    """Validate and extract GitHub owner and repository name."""

    parts = repository.split("/")

    if len(parts) != 2:
        raise ValueError("Repository must use the owner/repository format.")

    owner, repo = (part.strip() for part in parts)

    if not owner or not repo:
        raise ValueError("Repository owner and name are required.")

    return owner, repo


async def _fetch_pull_request(
    owner: str,
    repo: str,
    pull_request_number: int,
) -> dict[str, Any]:
    """Fetch pull request metadata, changed files and commits."""

    token_provider = GitHubAppTokenProvider()

    async with GitHubClient(token_provider) as github_client:
        pull_request = await get_pull_request(
            github_client=github_client,
            owner=owner,
            repo=repo,
            pull_number=pull_request_number,
        )

        changed_files = await get_pull_request_files(
            github_client=github_client,
            owner=owner,
            repo=repo,
            pull_number=pull_request_number,
        )

        commits = await get_pull_request_commits(
            github_client=github_client,
            owner=owner,
            repo=repo,
            pull_number=pull_request_number,
        )

    return {
        "pull_request": pull_request,
        "changed_files": changed_files,
        "commits": commits,
    }


def _is_retryable(exception: Exception) -> bool:
    """Identify temporary GitHub API failures."""

    if isinstance(exception, GitHubAPIConnectionError):
        return True

    if not isinstance(exception, GitHubAPIError):
        return False

    if exception.status_code in (429, 500, 502, 503, 504):
        return True

    return exception.status_code == 403 and exception.rate_limit_remaining == "0"


def _get_retry_countdown(
    exception: GitHubAPIError,
    retries: int,
) -> int:
    """Calculate a retry delay using GitHub rate-limit information."""

    if exception.retry_after:
        try:
            return max(1, min(int(float(exception.retry_after)), 3600))
        except (TypeError, ValueError):
            pass

    if exception.rate_limit_reset:
        try:
            reset_timestamp = float(exception.rate_limit_reset)
            return max(1, min(int(reset_timestamp - time.time()), 3600))
        except (TypeError, ValueError):
            pass

    return min(60 * (2**retries), 900)


@celery_app.task(
    bind=True,
    name="prguard.workers.tasks.process_pull_request",
    max_retries=3,
)
def process_pull_request(
    self,
    delivery_id: str,
    repository: str,
    pull_request_number: int,
    pull_request_title: str,
    pull_request_url: str,
    action: str,
    sender: str,
    head_sha: str,
    base_sha: str,
) -> dict[str, Any]:
    """Process a GitHub pull request webhook in the background."""

    if not delivery_id.strip():
        raise ValueError("GitHub delivery ID is required.")

    if pull_request_number < 1:
        raise ValueError("Pull request number must be greater than zero.")

    owner, repo = _parse_repository(repository)

    redis_client = redis.Redis.from_url(
        settings.redis_url,
        decode_responses=True,
    )

    lock_key = f"prguard:task:lock:{delivery_id}"
    completed_key = f"prguard:task:completed:{delivery_id}"

    task_lock = redis_client.lock(lock_key, timeout=1200)
    lock_acquired = False

    retry_exception = None
    retry_countdown = None
    started_at = time.monotonic()

    try:
        if redis_client.exists(completed_key):
            logger.info(
                "Skipping completed task. Delivery ID: %s",
                delivery_id,
            )
            return {"status": "already_completed"}

        if not task_lock.acquire(blocking=False):
            logger.info(
                "Skipping task already being processed. Delivery ID: %s",
                delivery_id,
            )
            return {"status": "already_processing"}

        lock_acquired = True

        logger.info(
            "Starting pull request processing. Task ID: %s Repository: %s PR: %s",
            self.request.id,
            repository,
            pull_request_number,
        )

        result = asyncio.run(
            _fetch_pull_request(
                owner=owner,
                repo=repo,
                pull_request_number=pull_request_number,
            )
        )

        redis_client.set(
            completed_key,
            "completed",
            ex=2592000,
        )

        duration = round(time.monotonic() - started_at, 2)

        logger.info(
            "Pull request data fetched successfully. "
            "Repository: %s PR: %s Files: %s Commits: %s Duration: %s seconds",
            repository,
            pull_request_number,
            len(result["changed_files"]),
            len(result["commits"]),
            duration,
        )

        return {
            "status": "completed",
            "delivery_id": delivery_id,
            "repository": repository,
            "pull_request_number": pull_request_number,
            "changed_files_count": len(result["changed_files"]),
            "commits_count": len(result["commits"]),
            "duration_seconds": duration,
        }

    except (GitHubAPIConnectionError, GitHubAPIError) as exc:
        if not _is_retryable(exc):
            logger.exception(
                "Permanent GitHub API failure. Repository: %s PR: %s",
                repository,
                pull_request_number,
            )
            raise

        retry_exception = exc

        if isinstance(exc, GitHubAPIError):
            retry_countdown = _get_retry_countdown(
                exception=exc,
                retries=self.request.retries,
            )
        else:
            retry_countdown = min(
                30 * (2**self.request.retries),
                300,
            )

    except SoftTimeLimitExceeded:
        logger.exception(
            "Pull request task exceeded its soft time limit. Repository: %s PR: %s",
            repository,
            pull_request_number,
        )
        raise

    finally:
        if lock_acquired:
            try:
                task_lock.release()
            except redis.exceptions.RedisError:
                logger.warning(
                    "Could not release task lock. Delivery ID: %s",
                    delivery_id,
                    exc_info=True,
                )

        redis_client.close()

    if retry_exception is not None:
        logger.warning(
            "Retrying pull request task. Delivery ID: %s Countdown: %s",
            delivery_id,
            retry_countdown,
        )

        raise self.retry(
            exc=retry_exception,
            countdown=retry_countdown,
            max_retries=3,
        )
