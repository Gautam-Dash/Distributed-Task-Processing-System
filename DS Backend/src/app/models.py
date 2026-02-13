from enum import Enum
from pydantic import BaseModel
from typing import Any, Dict, Optional
from datetime import datetime


class JobStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class Job(BaseModel):
    id: str
    type: str
    payload: Dict[str, Any]
    status: JobStatus
    attempts: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None
