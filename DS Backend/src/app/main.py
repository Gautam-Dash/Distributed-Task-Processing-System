from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from uuid import uuid4
from datetime import datetime
import json
import logging

from .config import REDIS_URL, QUEUE_NAME
from .logging_config import setup_logging
from .redis_client import make_redis_client

setup_logging()
logger = logging.getLogger("api")

app = FastAPI(title="Distributed Task Processing - API")

# create a redis client (or fallback) at import time
redis_client = make_redis_client(REDIS_URL)


class SubmitRequest(BaseModel):
    type: str
    payload: dict = {}


@app.post("/jobs")
def submit_job(req: SubmitRequest):
    job_id = str(uuid4())
    now = datetime.utcnow().isoformat()
    job = {
        "id": job_id,
        "type": req.type,
        "payload": json.dumps(req.payload),
        "status": "PENDING",
        "attempts": "0",
        "created_at": now,
        "updated_at": now,
    }
    redis_client.hset(f"job:{job_id}", mapping=job)
    redis_client.lpush(QUEUE_NAME, job_id)
    logger.info("Job submitted", extra={"job_id": job_id, "type": req.type})
    return {"job_id": job_id}


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    key = f"job:{job_id}"
    if not redis_client.exists(key):
        raise HTTPException(status_code=404, detail="job not found")
    data = redis_client.hgetall(key)
    # decode payload
    try:
        data["payload"] = json.loads(data.get("payload", "{}"))
    except Exception:
        data["payload"] = data.get("payload")
    data["attempts"] = int(data.get("attempts", 0))
    return data
