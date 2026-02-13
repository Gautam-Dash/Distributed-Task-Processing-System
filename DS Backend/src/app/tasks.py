import time
import logging

logger = logging.getLogger("tasks")


def execute_task(job_type: str, payload: dict):
    logger.info("Executing task", extra={"type": job_type, "payload": payload})
    # Example task implementations
    if job_type == "echo":
        # simply return payload back
        return {"echo": payload}
    if job_type == "sleep":
        secs = int(payload.get("seconds", 1))
        time.sleep(secs)
        return {"slept": secs}
    if job_type == "fail":
        raise RuntimeError("Intentional failure triggered by task")

    # default: return payload
    return {"result": payload}
