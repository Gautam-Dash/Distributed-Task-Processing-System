import threading
import json
import logging
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger("redis_client")


class InMemoryRedis:
    def __init__(self):
        self._hashes: Dict[str, Dict[str, str]] = {}
        self._lists: Dict[str, list] = {}
        self._cond = threading.Condition()

    def hset(self, name: str, mapping: Optional[Dict[str, Any]] = None, **kwargs):
        mapping = mapping or kwargs
        cur = self._hashes.get(name, {})
        for k, v in mapping.items():
            cur[k] = str(v)
        self._hashes[name] = cur

    def hgetall(self, name: str) -> Dict[str, str]:
        return dict(self._hashes.get(name, {}))

    def exists(self, name: str) -> int:
        return 1 if name in self._hashes else 0

    def hget(self, name: str, key: str) -> Optional[str]:
        return self._hashes.get(name, {}).get(key)

    def lpush(self, list_name: str, value: str):
        with self._cond:
            self._lists.setdefault(list_name, []).insert(0, value)
            self._cond.notify_all()

    def brpop(self, list_name: str, timeout: int = 0) -> Optional[Tuple[str, str]]:
        deadline = None if timeout == 0 else (threading.get_ident(), timeout)
        # use simple waiting loop
        with self._cond:
            while True:
                arr = self._lists.get(list_name, [])
                if arr:
                    val = arr.pop()
                    return (list_name, val)
                if timeout == 0:
                    self._cond.wait(timeout=0.1)
                else:
                    self._cond.wait(timeout=0.1)
                    # approximate timeout by loop iterations
                    timeout -= 0.1
                    if timeout <= 0:
                        return None


def make_redis_client(redis_url: str):
    try:
        import redis

        client = redis.from_url(redis_url, decode_responses=True)
        client.ping()
        logger.info("Connected to Redis at %s", redis_url)
        return client
    except Exception as exc:
        logger.warning("Redis unavailable (%s). Using in-memory fallback.", exc)
        return InMemoryRedis()
