from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from prguard.ai.config import get_chat_model
from prguard.ai.schemas import PullRequestContext


def run_review_agent(
    prompt: ChatPromptTemplate,
    output_schema: type[BaseModel],
    expected_category: str,
    context: PullRequestContext,
) -> BaseModel:
    if not isinstance(context, PullRequestContext):
        raise TypeError(
            "context must be a PullRequestContext instance."
        )

    structured_model = get_chat_model().with_structured_output(
        output_schema,
        method="json_schema",
        strict=True,
    )

    review_chain = prompt | structured_model

    result = review_chain.invoke(
        {
            "pull_request_context": context.model_dump_json(
                indent=2
            )
        }
    )

    if any(
        finding.category != expected_category
        for finding in result.findings
    ):
        raise ValueError(
            f"{expected_category} reviewer returned a finding "
            "with an unexpected category."
        )

    return result
