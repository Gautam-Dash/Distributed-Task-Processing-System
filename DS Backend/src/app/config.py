from os import getenv

REDIS_URL = getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE_NAME = getenv("QUEUE_NAME", "task_queue")
WORKER_CONCURRENCY = int(getenv("WORKER_CONCURRENCY", "4"))
MAX_RETRIES = int(getenv("MAX_RETRIES", "3"))
WORKER_POLL_TIMEOUT = int(getenv("WORKER_POLL_TIMEOUT", "5"))
