import time
import threading
import logging
from concurrent.futures import ThreadPoolExecutor
import json

from .config import REDIS_URL, QUEUE_NAME, WORKER_CONCURRENCY, MAX_RETRIES, WORKER_POLL_TIMEOUT
from .logging_config import setup_logging
from .tasks import execute_task
from .redis_client import make_redis_client

setup_logging()
logger = logging.getLogger("worker")

# use resilient redis client (falls back to in-memory implementation)
redis_client = make_redis_client(REDIS_URL)


class Worker:
    def __init__(self, concurrency: int = WORKER_CONCURRENCY):
        self.concurrency = concurrency
        self.executor = ThreadPoolExecutor(max_workers=concurrency)
        self.should_stop = threading.Event()

    def start(self):
        logger.info("Starting worker", extra={"concurrency": self.concurrency})
        try:
            while not self.should_stop.is_set():
                item = redis_client.brpop(QUEUE_NAME, timeout=WORKER_POLL_TIMEOUT)
                if not item:
                    continue
                _, job_id = item
                self.executor.submit(self.handle_job, job_id)
        finally:
            self.executor.shutdown(wait=True)

    def stop(self):
        self.should_stop.set()

    def handle_job(self, job_id: str):
        key = f"job:{job_id}"
        try:
            job = redis_client.hgetall(key)
            if not job:
                logger.warning("Job metadata missing", extra={"job_id": job_id})
                return

            # update status -> RUNNING
            redis_client.hset(key, mapping={"status": "RUNNING", "updated_at": time.time()})
            attempts = int(job.get("attempts", "0"))
            payload = json.loads(job.get("payload", "{}"))
            job_type = job.get("type")

            logger.info("Processing job", extra={"job_id": job_id, "type": job_type})
            result = execute_task(job_type, payload)

            # success
            redis_client.hset(key, mapping={"status": "SUCCESS", "result": json.dumps(result), "updated_at": time.time()})
            logger.info("Job succeeded", extra={"job_id": job_id})
        except Exception as exc:
            attempts = int(redis_client.hget(key, "attempts") or 0) + 1
            logger.exception("Job failed", extra={"job_id": job_id, "attempts": attempts})
            if attempts <= MAX_RETRIES:
                # increment attempts and requeue
                redis_client.hset(key, mapping={"status": "PENDING", "attempts": attempts, "updated_at": time.time()})
                redis_client.lpush(QUEUE_NAME, job_id)
                logger.info("Requeued job for retry", extra={"job_id": job_id, "attempts": attempts})
            else:
                redis_client.hset(key, mapping={"status": "FAILED", "attempts": attempts, "error": str(exc), "updated_at": time.time()})


if __name__ == "__main__":
    w = Worker()
    try:
        w.start()
    except KeyboardInterrupt:
        w.stop()
