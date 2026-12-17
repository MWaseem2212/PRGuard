from types import SimpleNamespace

import pytest

from prguard.workers import tasks


class FakeLock:
    def __init__(self, acquired=True):
        self.acquired = acquired
        self.released = False

    def acquire(self, blocking=False):
        return self.acquired

    def release(self):
        self.released = True


class FakeRedis:
    def __init__(self, completed=False, lock_acquired=True):
        self.completed = completed
        self.task_lock = FakeLock(lock_acquired)
        self.values = {}

    def exists(self, key):
        return self.completed or key in self.values

    def lock(self, name, timeout):
        return self.task_lock

    def set(self, key, value, ex=None):
        self.values[key] = value

    def close(self):
        pass


def test_parse_repository():
    owner, repo = tasks._parse_repository("octocat/hello-world")

    assert owner == "octocat"
    assert repo == "hello-world"


def test_parse_repository_rejects_invalid_format():
    with pytest.raises(ValueError):
        tasks._parse_repository("invalid-repository")


def test_retry_countdown_uses_retry_after():
    exception = SimpleNamespace(
        retry_after="120",
        rate_limit_reset=None,
    )

    countdown = tasks._get_retry_countdown(
        exception=exception,
        retries=0,
    )

    assert countdown == 120


def test_completed_task_is_skipped(monkeypatch):
    fake_redis = FakeRedis(completed=True)

    monkeypatch.setattr(
        tasks.redis.Redis,
        "from_url",
        lambda *args, **kwargs: fake_redis,
    )

    result = tasks.process_pull_request.run(
        delivery_id="delivery-123",
        repository="octocat/hello-world",
        pull_request_number=10,
        pull_request_title="Add feature",
        pull_request_url="https://github.com/octocat/hello-world/pull/10",
        action="opened",
        sender="octocat",
        head_sha="abc123",
        base_sha="def456",
    )

    assert result["status"] == "already_completed"


def test_task_skips_when_another_worker_has_lock(monkeypatch):
    fake_redis = FakeRedis(lock_acquired=False)

    monkeypatch.setattr(
        tasks.redis.Redis,
        "from_url",
        lambda *args, **kwargs: fake_redis,
    )

    result = tasks.process_pull_request.run(
        delivery_id="delivery-456",
        repository="octocat/hello-world",
        pull_request_number=10,
        pull_request_title="Add feature",
        pull_request_url="https://github.com/octocat/hello-world/pull/10",
        action="opened",
        sender="octocat",
        head_sha="abc123",
        base_sha="def456",
    )

    assert result["status"] == "already_processing"
