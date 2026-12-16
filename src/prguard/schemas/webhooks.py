from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GitHubBaseModel(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        str_strip_whitespace=True,
    )


class GitHubUser(GitHubBaseModel):
    login: str = Field(min_length=1)
    id: int = Field(gt=0)


class GitHubRepository(GitHubBaseModel):
    name: str = Field(min_length=1)
    full_name: str = Field(min_length=1)
    owner: GitHubUser


class GitHubBranch(GitHubBaseModel):
    ref: str = Field(min_length=1)
    sha: str = Field(min_length=1)


class GitHubPullRequest(GitHubBaseModel):
    title: str = Field(min_length=1)
    body: str | None = None
    state: Literal["open", "closed"]
    draft: bool
    html_url: str = Field(min_length=1)
    head: GitHubBranch
    base: GitHubBranch


class GitHubPullRequestWebhook(GitHubBaseModel):
    action: str = Field(min_length=1)
    number: int = Field(gt=0)
    repository: GitHubRepository
    pull_request: GitHubPullRequest
    sender: GitHubUser
