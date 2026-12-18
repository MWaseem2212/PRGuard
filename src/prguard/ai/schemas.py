from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PRChangedFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filename: str = Field(min_length=1)
    status: str
    additions: int = Field(ge=0)
    deletions: int = Field(ge=0)
    changes: int = Field(ge=0)
    patch: str | None = None
    patch_truncated: bool = False



class PRCommit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sha: str = Field(min_length=1)
    message: str = Field(min_length=1)
    author: str | None = None


class PullRequestContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    repository: str = Field(min_length=1)
    pull_request_number: int = Field(gt=0)
    title: str = Field(min_length=1)
    description: str | None = None
    url: str
    base_sha: str = Field(min_length=1)
    head_sha: str = Field(min_length=1)
    changed_files: list[PRChangedFile]
    commits: list[PRCommit]


class TriageOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)
    risk_level: Literal["low", "medium", "high", "critical"]
    review_required: bool
    selected_reviewers: list[
        Literal["security", "quality", "context"]
    ]
    reasoning: str = Field(min_length=1)


class ReviewFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["security", "quality", "context"]
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    severity: Literal["critical", "high", "medium", "low", "info"]
    confidence: float = Field(ge=0.0, le=1.0)
    file_path: str = Field(min_length=1)
    start_line: int | None = Field(default=None, ge=1)
    end_line: int | None = Field(default=None, ge=1)
    recommendation: str = Field(min_length=1)
    evidence: str = Field(min_length=1)


class SecurityReviewOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)
    findings: list[ReviewFinding]


class QualityReviewOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)
    findings: list[ReviewFinding]


class ContextReviewOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)
    findings: list[ReviewFinding]


class SynthesizerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    triage: TriageOutput
    security_review: SecurityReviewOutput | None = None
    quality_review: QualityReviewOutput | None = None
    context_review: ContextReviewOutput | None = None


class FinalReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=1)
    overall_assessment: Literal[
        "approve",
        "request_changes",
        "comment",
    ]
    risk_level: Literal["low", "medium", "high", "critical"]
    findings: list[ReviewFinding]
