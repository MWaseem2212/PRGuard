from prguard.ai.schemas import (
    FinalReview,
    PRChangedFile,
    PullRequestContext,
    ReviewFinding,
    TriageOutput,
)
from prguard.ai.validation import validate_final_review


def create_context():
    return PullRequestContext(
        repository="test-owner/test-repo",
        pull_request_number=10,
        title="Update authentication",
        description="Authentication changes.",
        url="https://github.com/test-owner/test-repo/pull/10",
        base_sha="base123",
        head_sha="head456",
        changed_files=[
            PRChangedFile(
                filename="src/auth.py",
                status="modified",
                additions=5,
                deletions=2,
                changes=7,
                patch="@@ -1,2 +1,5 @@",
            )
        ],
        commits=[],
    )


def create_triage():
    return TriageOutput(
        summary="Security review required.",
        risk_level="high",
        review_required=True,
        selected_reviewers=["security"],
        reasoning="Authentication code changed.",
    )


def create_finding(
    file_path="src/auth.py",
    category="security",
    severity="high",
    start_line=2,
    end_line=4,
):
    return ReviewFinding(
        category=category,
        title="Potential security issue",
        description="Test finding.",
        severity=severity,
        confidence=0.95,
        file_path=file_path,
        start_line=start_line,
        end_line=end_line,
        recommendation="Review this code.",
        evidence="Test evidence.",
    )


def create_final_review(
    findings,
    risk_level="high",
    assessment="request_changes",
):
    return FinalReview(
        summary="Final review.",
        overall_assessment=assessment,
        risk_level=risk_level,
        findings=findings,
    )


def test_valid_review_has_no_validation_issues():
    issues = validate_final_review(
        create_context(),
        create_triage(),
        create_final_review([create_finding()]),
    )

    assert issues == []


def test_review_rejects_finding_outside_changed_files():
    issues = validate_final_review(
        create_context(),
        create_triage(),
        create_final_review(
            [create_finding(file_path="src/unknown.py")]
        ),
    )

    assert any("outside the PR diff" in issue for issue in issues)


def test_review_rejects_unselected_reviewer_category():
    issues = validate_final_review(
        create_context(),
        create_triage(),
        create_final_review(
            [create_finding(category="quality")]
        ),
    )

    assert any("not selected by triage" in issue for issue in issues)


def test_review_rejects_invalid_line_range():
    issues = validate_final_review(
        create_context(),
        create_triage(),
        create_final_review(
            [create_finding(start_line=10, end_line=5)]
        ),
    )

    assert any("Invalid line range" in issue for issue in issues)


def test_review_flags_risk_lower_than_finding_severity():
    issues = validate_final_review(
        create_context(),
        create_triage(),
        create_final_review(
            [create_finding(severity="critical")],
            risk_level="medium",
        ),
    )

    assert any("lower than the highest finding severity" in issue for issue in issues)


def test_review_flags_approve_with_high_severity_finding():
    issues = validate_final_review(
        create_context(),
        create_triage(),
        create_final_review(
            [create_finding(severity="high")],
            assessment="approve",
        ),
    )

    assert any("require request_changes" in issue for issue in issues)


def test_empty_findings_are_valid():
    issues = validate_final_review(
        create_context(),
        create_triage(),
        create_final_review(
            [],
            risk_level="low",
            assessment="approve",
        ),
    )

    assert issues == []