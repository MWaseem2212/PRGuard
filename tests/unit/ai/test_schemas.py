
import pytest
from pydantic import ValidationError

from prguard.ai.schemas import (
    PRChangedFile,
    PullRequestContext,
    ReviewFinding,
    TriageOutput,
)


def test_pull_request_context_accepts_valid_data():
    context = PullRequestContext(
        repository="owner/repository",
        pull_request_number=12,
        title="Improve authentication",
        description="Update authentication handling",
        url="https://github.com/owner/repository/pull/12",
        base_sha="abc123",
        head_sha="def456",
        changed_files=[
            PRChangedFile(
                filename="src/auth.py",
                status="modified",
                additions=10,
                deletions=3,
                patch="@@ -1,3 +1,10 @@",
                changes=13,
            )
        ],
        commits=[],
    )

    assert context.pull_request_number == 12
    assert context.changed_files[0].filename == "src/auth.py"


def test_changed_file_rejects_negative_additions():
    with pytest.raises(ValidationError):
        PRChangedFile(
            filename="src/auth.py",
            status="modified",
            additions=-1,
            deletions=0,
        )


def test_triage_rejects_invalid_risk_level():
    with pytest.raises(ValidationError):
        TriageOutput(
            summary="Authentication changes",
            risk_level="urgent",
            review_required=True,
            selected_reviewers=["security"],
            reasoning="Authentication code was modified",
        )


def test_review_finding_rejects_invalid_confidence():
    with pytest.raises(ValidationError):
        ReviewFinding(
            category="security",
            title="Hardcoded secret",
            description="A secret appears in source code",
            severity="high",
            confidence=1.5,
            file_path="src/settings.py",
            start_line=10,
            end_line=10,
            recommendation="Move the secret to environment variables",
            evidence="The source contains a hardcoded credential",
        )


def test_triage_accepts_multiple_reviewers():
    triage = TriageOutput(
        summary="Authentication and database changes",
        risk_level="high",
        review_required=True,
        selected_reviewers=["security", "quality", "context"],
        reasoning="Changes affect multiple application components",
    )

    assert len(triage.selected_reviewers) == 3
