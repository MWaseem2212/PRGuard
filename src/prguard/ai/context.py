from typing import Any

from prguard.ai.schemas import (
    PRChangedFile,
    PRCommit,
    PullRequestContext,
)

MAX_PATCH_CHARS_PER_FILE = 12_000
MAX_TOTAL_PATCH_CHARS = 60_000


def _get_nested_value(
    data: dict[str, Any],
    *keys: str,
) -> Any:
    value: Any = data

    for key in keys:
        if not isinstance(value, dict):
            return None

        value = value.get(key)

    return value


def _prepare_changed_files(
    files: list[dict[str, Any]],
) -> list[PRChangedFile]:
    prepared_files = []
    remaining_chars = MAX_TOTAL_PATCH_CHARS

    for file_data in files:
        patch = file_data.get("patch")
        patch_truncated = False

        if isinstance(patch, str):
            allowed_chars = min(
                MAX_PATCH_CHARS_PER_FILE,
                remaining_chars,
            )

            if len(patch) > allowed_chars:
                patch = (
                    patch[:allowed_chars]
                    + "\n\n[DIFF TRUNCATED: CONTEXT SIZE LIMIT]"
                )
                patch_truncated = True

            remaining_chars -= min(
                len(file_data.get("patch", "")),
                allowed_chars,
            )

        prepared_files.append(
            PRChangedFile(
                filename=file_data["filename"],
                status=file_data["status"],
                additions=file_data["additions"],
                deletions=file_data["deletions"],
                changes=file_data["changes"],
                patch=patch,
                patch_truncated=patch_truncated,
            )
        )

    return prepared_files


def _prepare_commits(
    commits: list[dict[str, Any]],
) -> list[PRCommit]:
    prepared_commits = []

    for commit_data in commits:
        prepared_commits.append(
            PRCommit(
                sha=commit_data["sha"],
                message=_get_nested_value(
                    commit_data,
                    "commit",
                    "message",
                ),
                author=_get_nested_value(
                    commit_data,
                    "commit",
                    "author",
                    "name",
                ),
            )
        )

    return prepared_commits


def prepare_pull_request_context(
    repository: str,
    pull_request: dict[str, Any],
    files: list[dict[str, Any]],
    commits: list[dict[str, Any]],
) -> PullRequestContext:
    if not isinstance(pull_request, dict):
        raise TypeError("Pull request metadata must be a dictionary.")

    if not isinstance(files, list):
        raise TypeError("Pull request files must be a list.")

    if not isinstance(commits, list):
        raise TypeError("Pull request commits must be a list.")

    prepared_files = _prepare_changed_files(files)
    prepared_commits = _prepare_commits(commits)

    return PullRequestContext(
        repository=repository,
        pull_request_number=pull_request["number"],
        title=pull_request["title"],
        description=pull_request.get("body"),
        url=pull_request["html_url"],
        base_sha=_get_nested_value(
            pull_request,
            "base",
            "sha",
        ),
        head_sha=_get_nested_value(
            pull_request,
            "head",
            "sha",
        ),
        changed_files=prepared_files,
        commits=prepared_commits,
    )
