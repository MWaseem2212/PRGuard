SUPPORTED_GITHUB_EVENTS = frozenset(
    {
        "pull_request",
    }
)

SUPPORTED_PULL_REQUEST_ACTIONS = frozenset(
    {
        "opened",
        "reopened",
        "synchronize",
        "ready_for_review",
    }
)
