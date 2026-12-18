from unittest.mock import MagicMock

import pytest
from langchain_core.runnables import RunnableLambda

from prguard.ai.reviewers.context import run_context_reviewer
from prguard.ai.reviewers.quality import run_quality_reviewer
from prguard.ai.reviewers.security import run_security_reviewer
from prguard.ai.schemas import (
    ContextReviewOutput,
    QualityReviewOutput,
    ReviewFinding,
    SecurityReviewOutput,
)


def create_test_context():
    from prguard.ai.schemas import PullRequestContext

    return PullRequestContext(
        repository="test-owner/test-repo",
        pull_request_number=42,
        title="Add user authentication",
        description="Implement login and token validation.",
        url="https://github.com/test-owner/test-repo/pull/42",
        base_sha="base123",
        head_sha="head456",
        changed_files=[
            {
                "filename": "src/auth.py",
                "status": "modified",
                "additions": 25,
                "deletions": 5,
                "changes": 30,
                "patch": (
                    "@@ -1,5 +1,25 @@\n"
                    "+def authenticate_user(token):\n"
                    "+    return validate_token(token)\n"
                ),
                "patch_truncated": False,
            }
        ],
        commits=[
            {
                "sha": "commit123",
                "message": "Add authentication logic",
                "author": "Test Developer",
            }
        ],
    )


def create_test_output(output_schema, category):
    finding = ReviewFinding(
        category=category,
        title="Test review finding",
        description="A test issue supported by the supplied code.",
        severity="medium",
        confidence=0.95,
        file_path="src/auth.py",
        start_line=10,
        end_line=12,
        recommendation="Review and correct the affected code.",
        evidence="The changed authentication logic requires review.",
    )

    return output_schema(
        summary="The pull request was reviewed successfully.",
        findings=[finding],
    )


REVIEWER_CASES = [
    (
        run_security_reviewer,
        SecurityReviewOutput,
        "security",
    ),
    (
        run_quality_reviewer,
        QualityReviewOutput,
        "quality",
    ),
    (
        run_context_reviewer,
        ContextReviewOutput,
        "context",
    ),
]


@pytest.mark.parametrize(
    "reviewer_function,output_schema,category",
    REVIEWER_CASES,
)
def test_reviewer_returns_correct_structured_output(
    monkeypatch,
    reviewer_function,
    output_schema,
    category,
):
    expected_output = create_test_output(
        output_schema,
        category,
    )
    captured_messages = []

    def capture_prompt(prompt_value):
        captured_messages.extend(prompt_value.to_messages())
        return expected_output

    mock_model = MagicMock()
    mock_model.with_structured_output.return_value = RunnableLambda(
        capture_prompt
    )

    monkeypatch.setattr(
        "prguard.ai.reviewers.common.get_chat_model",
        lambda: mock_model,
    )

    result = reviewer_function(create_test_context())

    assert isinstance(result, output_schema)
    assert result == expected_output
    assert result.findings[0].category == category

    mock_model.with_structured_output.assert_called_once_with(
        output_schema,
        method="json_schema",
        strict=True,
    )

    assert len(captured_messages) == 2

    system_message = captured_messages[0].content
    human_message = captured_messages[1].content

    assert f'category set to "{category}"' in system_message
    assert "Add user authentication" in human_message
    assert "src/auth.py" in human_message


@pytest.mark.parametrize(
    "reviewer_function,output_schema,category",
    REVIEWER_CASES,
)
def test_reviewer_rejects_invalid_context(
    monkeypatch,
    reviewer_function,
    output_schema,
    category,
):
    mock_model = MagicMock()

    monkeypatch.setattr(
        "prguard.ai.reviewers.common.get_chat_model",
        lambda: mock_model,
    )

    with pytest.raises(
        TypeError,
        match="context must be a PullRequestContext instance",
    ):
        reviewer_function({"title": "Invalid context"})

    mock_model.with_structured_output.assert_not_called()



def test_security_reviewer_rejects_wrong_finding_category(monkeypatch):
    wrong_output = create_test_output(
        SecurityReviewOutput,
        "quality",
    )

    mock_model = MagicMock()
    mock_model.with_structured_output.return_value = RunnableLambda(
        lambda _: wrong_output
    )

    monkeypatch.setattr(
        "prguard.ai.reviewers.common.get_chat_model",
        lambda: mock_model,
    )

    with pytest.raises(
        ValueError,
        match="security reviewer returned a finding",
    ):
        run_security_reviewer(create_test_context())
