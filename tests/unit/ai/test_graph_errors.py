import pytest

from prguard.ai.graph import build_review_graph
from prguard.ai.schemas import PullRequestContext


def create_context():
    return PullRequestContext(
        repository="test-owner/test-repo",
        pull_request_number=10,
        title="Test PR",
        description="Test description.",
        url="https://github.com/test-owner/test-repo/pull/10",
        base_sha="base123",
        head_sha="head456",
        changed_files=[],
        commits=[],
    )


def test_graph_propagates_triage_failure(monkeypatch):
    def raise_provider_error(context):
        raise RuntimeError("Groq API request failed.")

    monkeypatch.setattr(
        "prguard.ai.graph.run_triage_agent",
        raise_provider_error,
    )

    graph = build_review_graph()

    with pytest.raises(
        RuntimeError,
        match="Groq API request failed",
    ):
        graph.invoke(
            {
                "context": create_context(),
                "findings": [],
            }
        )