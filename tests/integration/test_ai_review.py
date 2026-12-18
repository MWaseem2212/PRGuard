import os

import pytest

from prguard.ai.graph import build_review_graph
from prguard.ai.schemas import (
    FinalReview,
    PRChangedFile,
    PRCommit,
    PullRequestContext,
)
from prguard.ai.validation import validate_final_review
from prguard.core.config import get_settings

RUN_AI_INTEGRATION_TESTS = (
    os.getenv("RUN_AI_INTEGRATION_TESTS") == "1"
)


def create_sample_context():
    return PullRequestContext(
        repository="prguard-ai-validation/sample-repo",
        pull_request_number=1,
        title="Add account lookup functionality",
        description=(
            "Adds an account lookup function to the API. "
            "Review the database query and its error handling."
        ),
        url="https://github.com/prguard-ai-validation/sample-repo/pull/1",
        base_sha="base123",
        head_sha="head456",
        changed_files=[
            PRChangedFile(
                filename="src/api/accounts.py",
                status="added",
                additions=8,
                deletions=0,
                changes=8,
                patch="""@@ -0,0 +1,8 @@
+def get_account(cursor, account_id):
+    query = (
+        f"SELECT * FROM accounts WHERE id = '{account_id}'"
+    )
+    cursor.execute(query)
+    return cursor.fetchone()
""",
            )
        ],
        commits=[
            PRCommit(
                sha="head456",
                message="Add account lookup functionality",
                author="PRGuard Test",
            )
        ],
    )


@pytest.mark.skipif(
    not RUN_AI_INTEGRATION_TESTS,
    reason="Set RUN_AI_INTEGRATION_TESTS=1 to run real Groq tests.",
)
def test_real_groq_pull_request_review():
    settings = get_settings()

    assert settings.groq_api_key, (
        "GROQ_API_KEY is missing. Configure it in your local .env."
    )

    graph = build_review_graph()
    context = create_sample_context()

    result = graph.invoke(
        {
            "context": context,
            "findings": [],
        }
    )

    assert isinstance(result["final_review"], FinalReview)

    assert "triage" in result
    assert "final_review" in result

    validation_issues = validate_final_review(
        context,
        result["triage"],
        result["final_review"],
    )

    print("\n========== TRIAGE RESULT ==========")
    print(result["triage"].model_dump_json(indent=2))

    print("\n========== FINAL AI REVIEW ==========")
    print(result["final_review"].model_dump_json(indent=2))

    print("\n========== VALIDATION ISSUES ==========")
    if validation_issues:
        for issue in validation_issues:
            print(f"- {issue}")
    else:
        print("No deterministic validation issues detected.")

    assert isinstance(validation_issues, list)