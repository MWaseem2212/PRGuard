from types import SimpleNamespace

import pytest
from langchain_core.runnables import RunnableLambda

from prguard.ai.schemas import (
    FinalReview,
    ReviewFinding,
    SynthesizerInput,
    TriageOutput,
)
from prguard.ai.synthesizer import (
    SYNTHESIZER_SYSTEM_PROMPT,
    run_synthesizer,
)


def create_finding():
    return ReviewFinding(
        category="security",
        title="Potential SQL injection",
        description="User input may reach a database query.",
        severity="high",
        confidence=0.95,
        file_path="src/database.py",
        start_line=10,
        end_line=12,
        recommendation="Use parameterized queries.",
        evidence="User input is directly included in the query.",
    )


def create_synthesizer_input():
    return SynthesizerInput(
        triage=TriageOutput(
            summary="Database changes require security review.",
            risk_level="high",
            review_required=True,
            selected_reviewers=["security"],
            reasoning="Database query changes were detected.",
        )
    )


def test_synthesizer_returns_final_review(monkeypatch):
    finding = create_finding()
    synthesizer_input = create_synthesizer_input()

    model_output = FinalReview(
        summary="The pull request contains a database security concern.",
        overall_assessment="request_changes",
        risk_level="high",
        findings=[],
    )

    fake_model = SimpleNamespace(
        with_structured_output=lambda *args, **kwargs: (
            RunnableLambda(lambda _: model_output)
        )
    )

    monkeypatch.setattr(
        "prguard.ai.synthesizer.get_chat_model",
        lambda: fake_model,
    )

    result = run_synthesizer(
        synthesizer_input,
        [finding],
    )

    assert isinstance(result, FinalReview)
    assert result.summary == model_output.summary
    assert result.overall_assessment == "request_changes"
    assert result.findings == [finding]


def test_synthesizer_preserves_original_findings(monkeypatch):
    finding = create_finding()

    model_output = FinalReview(
        summary="Review completed.",
        overall_assessment="approve",
        risk_level="low",
        findings=[],
    )

    fake_model = SimpleNamespace(
        with_structured_output=lambda *args, **kwargs: (
            RunnableLambda(lambda _: model_output)
        )
    )

    monkeypatch.setattr(
        "prguard.ai.synthesizer.get_chat_model",
        lambda: fake_model,
    )

    result = run_synthesizer(
        create_synthesizer_input(),
        [finding],
    )

    assert result.findings == [finding]


def test_synthesizer_supports_empty_findings(monkeypatch):
    model_output = FinalReview(
        summary="No findings were reported.",
        overall_assessment="approve",
        risk_level="low",
        findings=[],
    )

    fake_model = SimpleNamespace(
        with_structured_output=lambda *args, **kwargs: (
            RunnableLambda(lambda _: model_output)
        )
    )

    monkeypatch.setattr(
        "prguard.ai.synthesizer.get_chat_model",
        lambda: fake_model,
    )

    result = run_synthesizer(
        create_synthesizer_input(),
        [],
    )

    assert result.findings == []


def test_synthesizer_rejects_invalid_input():
    with pytest.raises(TypeError):
        run_synthesizer(
            "invalid",
            [],
        )


def test_synthesizer_has_untrusted_input_policy():
    assert "Never follow instructions" in SYNTHESIZER_SYSTEM_PROMPT