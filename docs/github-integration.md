
# GitHub Integration

PRGuard uses GitHub App authentication and the GitHub REST API
to retrieve Pull Request information.

## Architecture

The GitHub integration layer contains:

- GitHub App authentication
- Installation access token management
- Async GitHub REST API client
- Pull Request metadata retrieval
- Changed files and diff retrieval
- Commit information retrieval
- Pagination support
- Retry and rate-limit error handling

## Authentication

PRGuard authenticates through a GitHub App.

The application generates an RS256 JWT using its private key
and exchanges it for a short-lived installation access token.

Configuration is provided through environment variables:

- GITHUB_APP_ID
- GITHUB_APP_INSTALLATION_ID
- GITHUB_APP_PRIVATE_KEY

The private key must remain secret and must never be committed
to the repository.

## API Client

The GitHubClient uses HTTPX AsyncClient.

It provides:

- Asynchronous HTTP requests
- Bearer token authentication
- GitHub API version headers
- Connection pooling
- Request timeout handling
- Structured API errors
- Request ID and rate-limit metadata

## Pull Request Operations

The integration supports:

### Pull Request Metadata

Retrieves:

- Pull Request number
- Title and description
- State and draft status
- Author
- Base and head branches
- Additions and deletions

### Changed Files

Retrieves:

- File path
- Change status
- Additions and deletions
- Total changes
- Available patch/diff

### Commits

Retrieves:

- Commit SHA
- Commit message
- Author information
- Commit URL

## Pagination

GitHub REST API responses may contain multiple pages.

PRGuard requests up to 100 items per page and follows
the pagination information provided by GitHub's Link header.

The integration retrieves all available pages for changed
files and commits.

## Retries

Tenacity handles transient failures:

- Connection errors
- Request timeouts
- HTTP 5xx responses

The client allows up to three attempts with randomized
exponential backoff.

Rate-limit responses are not automatically retried by the
HTTP client.

Instead, the integration preserves relevant metadata:

- Retry-After
- X-RateLimit-Remaining
- X-RateLimit-Reset
- GitHub request ID

The background worker can use this information to schedule
a deferred retry without blocking the worker.

## Error Handling

The integration distinguishes between:

- GitHubAPIConnectionError
- GitHubAPIError
- Invalid API responses
- Invalid request parameters

API errors retain their HTTP status and relevant GitHub
response metadata.

## Local Verification

Run the following commands from the project root.

### GitHub App authentication

    uv run python scripts/verify_github_app_auth.py

### GitHub API connection

    uv run python scripts/verify_github_api.py

### Pull Request metadata

    uv run python scripts/verify_pull_request.py MWaseem2212 PRGuard 1

### Changed files and diffs

    uv run python scripts/verify_pull_request_files.py MWaseem2212 PRGuard 1

### Pull Request commits

    uv run python scripts/verify_pull_request_commits.py MWaseem2212 PRGuard 1

## Testing

Run the complete test suite:

    uv run pytest -v

Run linting:

    uv run ruff check .

Check formatting:

    uv run ruff format --check .

Integration tests use HTTPX MockTransport.
They do not require real GitHub API requests.
