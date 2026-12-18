import pytest
from pydantic import ValidationError

from prguard.ai.context import (
    MAX_PATCH_CHARS_PER_FILE,
    MAX_TOTAL_PATCH_CHARS,
    prepare_pull_request_context,
)


def create_pull_request():
    return {
        "number": 12,
        "title": "Improve authentication",
        "body": "Update authentication handling",
        "html_url": "https://github.com/owner/repository/pull/12",
        "base": {"sha": "base123"},
        "head": {"sha": "head456"},
    }


def create_file(filename="src/auth.py", patch="diff --git"):
    return {
        "filename": filename,
        "status": "modified",
        "additions": 10,
        "deletions": 3,
        "changes": 13,
        "patch": patch,
    }


def create_commit():
    return {
        "sha": "commit123",
        "commit": {
            "message": "Improve authentication",
            "author": {
                "name": "Developer",
            },
        },
    }


def test_prepare_pull_request_context():
    context = prepare_pull_request_context(
        repository="owner/repository",
        pull_request=create_pull_request(),
        files=[create_file()],
        commits=[create_commit()],
    )

    assert context.repository == "owner/repository"
    assert context.pull_request_number == 12
    assert context.head_sha == "head456"
    assert context.changed_files[0].filename == "src/auth.py"
    assert context.commits[0].message == "Improve authentication"
    assert context.commits[0].author == "Developer"


def test_prepare_context_handles_missing_description():
    pull_request = create_pull_request()
    pull_request["body"] = None

    context = prepare_pull_request_context(
        repository="owner/repository",
        pull_request=pull_request,
        files=[],
        commits=[],
    )

    assert context.description is None


def test_prepare_context_rejects_invalid_files_type():
    with pytest.raises(TypeError):
        prepare_pull_request_context(
            repository="owner/repository",
            pull_request=create_pull_request(),
            files={},
            commits=[],
        )


def test_prepare_context_rejects_invalid_file_data():
    file_data = create_file()
    file_data["additions"] = -1

    with pytest.raises(ValidationError):
        prepare_pull_request_context(
            repository="owner/repository",
            pull_request=create_pull_request(),
            files=[file_data],
            commits=[],
        )


def test_prepare_context_truncates_large_file_patch():
    file_data = create_file(
        patch="A" * (MAX_PATCH_CHARS_PER_FILE + 100)
    )

    context = prepare_pull_request_context(
        repository="owner/repository",
        pull_request=create_pull_request(),
        files=[file_data],
        commits=[],
    )

    changed_file = context.changed_files[0]

    assert changed_file.patch_truncated is True
    assert "[DIFF TRUNCATED" in changed_file.patch
    assert len(changed_file.patch) < (
        MAX_PATCH_CHARS_PER_FILE + 100
    )


def test_prepare_context_respects_total_patch_limit():
    files = [
        create_file(
            filename=f"src/file_{index}.py",
            patch="A" * MAX_PATCH_CHARS_PER_FILE,
        )
        for index in range(10)
    ]

    context = prepare_pull_request_context(
        repository="owner/repository",
        pull_request=create_pull_request(),
        files=files,
        commits=[],
    )

    total_patch_chars = sum(
        len(file.patch or "")
        for file in context.changed_files
    )

    assert total_patch_chars <= (
        MAX_TOTAL_PATCH_CHARS
        + len(files) * len(
            "\n\n[DIFF TRUNCATED: CONTEXT SIZE LIMIT]"
        )
    )

    assert any(
        file.patch_truncated
        for file in context.changed_files
    )


def test_prepare_context_preserves_files_without_patch():
    file_data = create_file()
    file_data["patch"] = None

    context = prepare_pull_request_context(
        repository="owner/repository",
        pull_request=create_pull_request(),
        files=[file_data],
        commits=[],
    )

    assert context.changed_files[0].patch is None
    assert context.changed_files[0].patch_truncated is False
