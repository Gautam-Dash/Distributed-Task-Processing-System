import time
import json
import src.app.worker as worker_mod
import src.app.tasks as tasks_mod
from src.app.config import QUEUE_NAME, MAX_RETRIES


class FakeRedis:
    def __init__(self):
        self.store = {}
        self.lists = {}

    def hset(self, name, mapping=None, **kwargs):
        mapping = mapping or kwargs
        cur = self.store.get(name, {})
        for k, v in mapping.items():
            cur[k] = str(v)
        self.store[name] = cur

    def lpush(self, list_name, value):
        self.lists.setdefault(list_name, []).insert(0, value)

    def hgetall(self, name):
        return dict(self.store.get(name, {}))

    def exists(self, name):
        return 1 if name in self.store else 0

    def hget(self, name, key):
        return self.store.get(name, {}).get(key)


def make_job(redis, job_id, job_type, payload, attempts=0):
    now = time.time()
    key = f"job:{job_id}"
    redis.hset(key, mapping={
        "id": job_id,
        "type": job_type,
        "payload": json.dumps(payload),
        "status": "PENDING",
        "attempts": str(attempts),
        "created_at": str(now),
        "updated_at": str(now),
    })
    return key


def test_worker_success(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(worker_mod, "redis_client", fake)
    # use real execute_task for echo
    job_id = "job-success-1"
    make_job(fake, job_id, "echo", {"msg": "hi"})

    w = worker_mod.Worker(concurrency=1)
    # call handler directly
    w.handle_job(job_id)

    key = f"job:{job_id}"
    data = fake.hgetall(key)
    assert data["status"] == "SUCCESS"
    assert "result" in data


def test_worker_retry_and_requeue(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(worker_mod, "redis_client", fake)

    # monkeypatch task to raise first time, then succeed second
    calls = {"n": 0}

    def flaky_execute(job_type, payload):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("boom")
        return {"ok": True}

    # worker module imported `execute_task` directly, patch that
    monkeypatch.setattr(worker_mod, "execute_task", flaky_execute)

    job_id = "job-retry-1"
    make_job(fake, job_id, "any", {"x": 1}, attempts=0)

    w = worker_mod.Worker(concurrency=1)
    w.handle_job(job_id)

    # after first failure, attempts should be 1 and job requeued
    key = f"job:{job_id}"
    data = fake.hgetall(key)
    assert data["status"] in ("PENDING",)
    assert data.get("attempts") == "1"
    # job should be in the queue
    assert fake.lists.get(QUEUE_NAME) and fake.lists[QUEUE_NAME][0] == job_id

    # process again -> should succeed
    w.handle_job(job_id)
    data2 = fake.hgetall(key)
    assert data2["status"] == "SUCCESS"


def test_worker_final_failure(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(worker_mod, "redis_client", fake)

    def always_fail(job_type, payload):
        raise RuntimeError("always")

    # patch the function used by worker
    monkeypatch.setattr(worker_mod, "execute_task", always_fail)

    job_id = "job-fail-1"
    # set attempts to MAX_RETRIES so next failure marks FAILED
    make_job(fake, job_id, "any", {}, attempts=MAX_RETRIES)

    w = worker_mod.Worker(concurrency=1)
    w.handle_job(job_id)

    key = f"job:{job_id}"
    data = fake.hgetall(key)
    assert data["status"] == "FAILED"
    assert int(data.get("attempts", "0")) >= MAX_RETRIES
