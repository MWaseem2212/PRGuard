import operator
from typing import Annotated, Literal, NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from prguard.ai.reviewers.context import run_context_reviewer
from prguard.ai.reviewers.quality import run_quality_reviewer
from prguard.ai.reviewers.security import run_security_reviewer
from prguard.ai.schemas import (
    ContextReviewOutput,
    FinalReview,
    PullRequestContext,
    QualityReviewOutput,
    ReviewFinding,
    SecurityReviewOutput,
    SynthesizerInput,
    TriageOutput,
)
from prguard.ai.synthesizer import run_synthesizer
from prguard.ai.triage import run_triage_agent

ReviewerName = Literal["security", "quality", "context"]


class PRReviewState(TypedDict):
    context: PullRequestContext

    triage: NotRequired[TriageOutput]

    reviewer: NotRequired[ReviewerName]

    security_review: NotRequired[SecurityReviewOutput]
    quality_review: NotRequired[QualityReviewOutput]
    context_review: NotRequired[ContextReviewOutput]

    findings: Annotated[list[ReviewFinding], operator.add]

    final_review: NotRequired[FinalReview]


def _triage_node(
    state: PRReviewState,
) -> dict:
    result = run_triage_agent(state["context"])

    return {"triage": result}


def _route_reviewers(
    state: PRReviewState,
) -> list[Send] | str:
    triage = state["triage"]

    if not triage.review_required or not triage.selected_reviewers:
        return "synthesizer"

    return [
        Send(
            "reviewer",
            {
                "context": state["context"],
                "reviewer": reviewer,
            },
        )
        for reviewer in triage.selected_reviewers
    ]


def _reviewer_node(
    state: PRReviewState,
) -> dict:
    reviewer = state["reviewer"]
    context = state["context"]

    if reviewer == "security":
        result = run_security_reviewer(context)

        return {
            "security_review": result,
            "findings": result.findings,
        }

    if reviewer == "quality":
        result = run_quality_reviewer(context)

        return {
            "quality_review": result,
            "findings": result.findings,
        }

    if reviewer == "context":
        result = run_context_reviewer(context)

        return {
            "context_review": result,
            "findings": result.findings,
        }

    raise ValueError(
        f"Unsupported reviewer: {reviewer}"
    )


def _synthesizer_node(
    state: PRReviewState,
) -> dict:
    synthesizer_input = SynthesizerInput(
        triage=state["triage"],
        security_review=state.get("security_review"),
        quality_review=state.get("quality_review"),
        context_review=state.get("context_review"),
    )

    final_review = run_synthesizer(
        synthesizer_input=synthesizer_input,
        findings=state.get("findings", []),
    )

    return {"final_review": final_review}


def build_review_graph():
    workflow = StateGraph(PRReviewState)

    workflow.add_node("triage", _triage_node)
    workflow.add_node("reviewer", _reviewer_node)
    workflow.add_node("synthesizer", _synthesizer_node)

    workflow.add_edge(START, "triage")

    workflow.add_conditional_edges(
        "triage",
        _route_reviewers,
    )

    workflow.add_edge("reviewer", "synthesizer")

    workflow.add_edge("synthesizer", END)

    return workflow.compile()


review_graph = build_review_graph()