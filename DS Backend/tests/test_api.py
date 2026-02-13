import pytest
from fastapi.testclient import TestClient
import src.app.main as main


class FakeRedis:
    def __init__(self):
        self.store = {}
        self.lists = {}

    def hset(self, name, mapping=None, **kwargs):
        mapping = mapping or kwargs
        self.store[name] = {**self.store.get(name, {}), **{k: str(v) for k, v in mapping.items()}}

    def lpush(self, list_name, value):
        self.lists.setdefault(list_name, []).insert(0, value)

    def hgetall(self, name):
        return self.store.get(name, {})

    def exists(self, name):
        return 1 if name in self.store else 0

    def hget(self, name, key):
        return self.store.get(name, {}).get(key)


def test_submit_and_get(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(main, "redis_client", fake)

    client = TestClient(main.app)
    resp = client.post("/jobs", json={"type": "echo", "payload": {"x": 1}})
    assert resp.status_code == 200
    job_id = resp.json().get("job_id")
    assert job_id

    # initial status should be PENDING
    resp2 = client.get(f"/jobs/{job_id}")
    assert resp2.status_code == 200
    data = resp2.json()
    assert data.get("status") in ("PENDING", "RUNNING")
