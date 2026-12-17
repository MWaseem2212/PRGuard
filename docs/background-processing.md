# Background Processing Infrastructure

## Architecture

PRGuard uses Celery and Redis to process GitHub Pull Request webhook events asynchronously.

### Components

- **FastAPI:** Receives and validates GitHub webhook events.
- **Redis:** Acts as the Celery message broker and provides task idempotency locks.
- **Celery:** Dispatches and executes background tasks.
- **GitHub Integration:** Retrieves Pull Request metadata, changed files and commits.

## Task Contract

| Property | Value |
|---|---|
| Task | `prguard.workers.tasks.process_pull_request` |
| Queue | `pr_reviews` |
| Task ID | `github-webhook-{delivery_id}` |
| Broker | Redis |

The task receives the delivery ID, repository, Pull Request number, title, URL, action, sender, head SHA and base SHA.

## Processing Workflow

1. FastAPI validates the webhook signature.
2. Redis prevents duplicate webhook deliveries.
3. FastAPI publishes a Celery task.
4. Celery worker receives the task from `pr_reviews`.
5. Redis lock prevents concurrent processing of the same delivery.
6. Existing GitHub integration functions retrieve PR data.
7. Temporary GitHub failures are retried using Celery.
8. Successful processing is recorded with a Redis completion marker.

## Start Services

Build and start Redis and the worker:

```bash
docker compose up -d --build redis worker
```

Check worker logs:

```bash
docker compose logs -f worker
```

Stop the worker:

```bash
docker compose stop worker
```

## Reliability

- Late task acknowledgement.
- Worker-loss redelivery support.
- Redis-based task lock.
- Completion marker for duplicate protection.
- GitHub API retry handling.
- Delayed retries for rate limits.
- Task execution time limits.

## Current Scope

This module retrieves Pull Request data and prepares the background-processing infrastructure.

AI review agents, review persistence, GitHub review publishing, dashboard APIs and multi-user installation mapping are implemented in later modules.