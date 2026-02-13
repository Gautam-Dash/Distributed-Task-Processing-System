import threading
import time
import json
from fastapi.testclient import TestClient

from src.app import main as main_app
from src.app import worker as worker_mod


class FakeRedisBlocking:
    def __init__(self):
        self.store = {}
        self.lists = {}
        self.lock = threading.Condition()

    def hset(self, name, mapping=None, **kwargs):
        mapping = mapping or kwargs
        cur = self.store.get(name, {})
        for k, v in mapping.items():
            cur[k] = str(v)
        self.store[name] = cur

    def lpush(self, list_name, value):
        with self.lock:
            self.lists.setdefault(list_name, []).insert(0, value)
            self.lock.notify_all()

    def brpop(self, list_name, timeout=0):
        deadline = time.time() + timeout
        with self.lock:
            while True:
                arr = self.lists.get(list_name, [])
                if arr:
                    val = arr.pop()
                    return (list_name, val)
                now = time.time()
                if timeout and now >= deadline:
                    return None
                self.lock.wait(timeout=0.1)

    def hgetall(self, name):
        return dict(self.store.get(name, {}))

    def exists(self, name):
        return 1 if name in self.store else 0

    def hget(self, name, key):
        return self.store.get(name, {}).get(key)


def run_demo():
    fake = FakeRedisBlocking()
    # patch both main and worker to use the fake redis
    main_app.redis_client = fake
    worker_mod.redis_client = fake

    # start worker in background thread
    w = worker_mod.Worker(concurrency=2)
    t = threading.Thread(target=w.start, daemon=True)
    t.start()

    client = TestClient(main_app.app)
    print("Submitting job...")
    r = client.post("/jobs", json={"type": "sleep", "payload": {"seconds": 1}})
    job_id = r.json().get("job_id")
    print("Submitted", job_id)

    # poll the job until not pending/running
    for _ in range(20):
        resp = client.get(f"/jobs/{job_id}")
        data = resp.json()
        print("status=", data.get("status"))
        if data.get("status") in ("SUCCESS", "FAILED"):
            print("Final job data:", json.dumps(data, indent=2))
            break
        time.sleep(0.5)

    w.stop()
    t.join(timeout=2)


if __name__ == "__main__":
    run_demo()
