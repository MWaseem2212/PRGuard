from prguard.ai.schemas import (
    FinalReview,
    PullRequestContext,
    TriageOutput,
)

SEVERITY_RANK = {
    "info": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}

RISK_RANK = {
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


def validate_final_review(
    context: PullRequestContext,
    triage: TriageOutput,
    final_review: FinalReview,
) -> list[str]:
    validation_issues = []

    changed_files = {
        file.filename
        for file in context.changed_files
    }

    selected_reviewers = set(triage.selected_reviewers)

    for finding in final_review.findings:
        if finding.file_path not in changed_files:
            validation_issues.append(
                f"Finding references a file outside the PR diff: "
                f"{finding.file_path}"
            )

        if finding.category not in selected_reviewers:
            validation_issues.append(
                f"Finding category was not selected by triage: "
                f"{finding.category}"
            )

        if (
            finding.start_line is not None
            and finding.end_line is not None
            and finding.start_line > finding.end_line
        ):
            validation_issues.append(
                f"Invalid line range in {finding.file_path}: "
                f"{finding.start_line}-{finding.end_line}"
            )

    if final_review.findings:
        highest_severity = max(
            SEVERITY_RANK[finding.severity]
            for finding in final_review.findings
        )

        final_risk = RISK_RANK[final_review.risk_level]

        if final_risk < highest_severity:
            validation_issues.append(
                "Final risk level is lower than the highest "
                "finding severity."
            )

        if (
            highest_severity >= SEVERITY_RANK["high"]
            and final_review.overall_assessment != "request_changes"
        ):
            validation_issues.append(
                "High or critical findings require request_changes."
            )

    return validation_issues