from prguard.ai.graph import build_review_graph
from prguard.ai.schemas import (
    ContextReviewOutput,
    FinalReview,
    PullRequestContext,
    QualityReviewOutput,
    ReviewFinding,
    SecurityReviewOutput,
    TriageOutput,
)


def create_context():
    return PullRequestContext(
        repository="test-owner/test-repo",
        pull_request_number=10,
        title="Update authentication",
        description="Authentication changes.",
        url="https://github.com/test-owner/test-repo/pull/10",
        base_sha="base123",
        head_sha="head456",
        changed_files=[],
        commits=[],
    )


def create_triage(selected_reviewers, review_required=True):
    return TriageOutput(
        summary="Authentication changes require review.",
        risk_level="medium",
        review_required=review_required,
        selected_reviewers=selected_reviewers,
        reasoning="Authentication code was modified.",
    )


def create_finding(category, title):
    return ReviewFinding(
        category=category,
        title=title,
        description=f"Test finding for {category}.",
        severity="medium",
        confidence=0.9,
        file_path="src/auth.py",
        start_line=10,
        end_line=12,
        recommendation="Review this implementation.",
        evidence="Test evidence.",
    )


def test_graph_runs_all_selected_reviewers(monkeypatch):
    security_finding = create_finding(
        "security",
        "Security issue",
    )
    quality_finding = create_finding(
        "quality",
        "Quality issue",
    )
    context_finding = create_finding(
        "context",
        "Context issue",
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_triage_agent",
        lambda context: create_triage(
            ["security", "quality", "context"]
        ),
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_security_reviewer",
        lambda context: SecurityReviewOutput(
            summary="Security review completed.",
            findings=[security_finding],
        ),
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_quality_reviewer",
        lambda context: QualityReviewOutput(
            summary="Quality review completed.",
            findings=[quality_finding],
        ),
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_context_reviewer",
        lambda context: ContextReviewOutput(
            summary="Context review completed.",
            findings=[context_finding],
        ),
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_synthesizer",
        lambda synthesizer_input, findings: FinalReview(
            summary="Final review completed.",
            overall_assessment="request_changes",
            risk_level="medium",
            findings=findings,
        ),
    )

    graph = build_review_graph()

    result = graph.invoke(
        {
            "context": create_context(),
            "findings": [],
        }
    )

    assert result["security_review"].findings == [security_finding]
    assert result["quality_review"].findings == [quality_finding]
    assert result["context_review"].findings == [context_finding]

    assert len(result["findings"]) == 3
    assert len(result["final_review"].findings) == 3


def test_graph_runs_only_selected_reviewer(monkeypatch):
    security_finding = create_finding(
        "security",
        "Security issue",
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_triage_agent",
        lambda context: create_triage(["security"]),
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_security_reviewer",
        lambda context: SecurityReviewOutput(
            summary="Security review completed.",
            findings=[security_finding],
        ),
    )

    def unexpected_reviewer(context):
        raise AssertionError("Unselected reviewer was executed.")

    monkeypatch.setattr(
        "prguard.ai.graph.run_quality_reviewer",
        unexpected_reviewer,
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_context_reviewer",
        unexpected_reviewer,
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_synthesizer",
        lambda synthesizer_input, findings: FinalReview(
            summary="Final review completed.",
            overall_assessment="comment",
            risk_level="medium",
            findings=findings,
        ),
    )

    graph = build_review_graph()

    result = graph.invoke(
        {
            "context": create_context(),
            "findings": [],
        }
    )

    assert result["security_review"].findings == [security_finding]
    assert "quality_review" not in result
    assert "context_review" not in result
    assert len(result["final_review"].findings) == 1


def test_graph_skips_reviewers_when_not_required(monkeypatch):
    monkeypatch.setattr(
        "prguard.ai.graph.run_triage_agent",
        lambda context: create_triage(
            [],
            review_required=False,
        ),
    )

    def unexpected_reviewer(context):
        raise AssertionError("Reviewer should not execute.")

    monkeypatch.setattr(
        "prguard.ai.graph.run_security_reviewer",
        unexpected_reviewer,
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_quality_reviewer",
        unexpected_reviewer,
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_context_reviewer",
        unexpected_reviewer,
    )

    monkeypatch.setattr(
        "prguard.ai.graph.run_synthesizer",
        lambda synthesizer_input, findings: FinalReview(
            summary="No review was required.",
            overall_assessment="approve",
            risk_level="low",
            findings=findings,
        ),
    )

    graph = build_review_graph()

    result = graph.invoke(
        {
            "context": create_context(),
            "findings": [],
        }
    )

    assert result["final_review"].overall_assessment == "approve"
    assert result["final_review"].findings == []
    assert "security_review" not in result