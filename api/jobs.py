# api/jobs.py

from uuid import uuid4
from datetime import datetime
from typing import Dict, Optional, Any
from pydantic import BaseModel, Field


class Job(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    state: str
    county: str
    status: str = "queued"
    webhook_url: Optional[str] = None  # ← ADD THIS
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    result: Optional[str] = None
    error: Optional[str] = None


class JobStore:
    def __init__(self):
        self._jobs: Dict[str, Job] = {}

    def create_job(self, state: str, county: str, webhook_url: Optional[str] = None) -> Job:
        job = Job(state=state, county=county, webhook_url=webhook_url)
        self._jobs[job.id] = job
        return job

    def get_job(self, job_id: str) -> Optional[Job]:
        return self._jobs.get(job_id)

    def update_status(self, job_id: str, status: str):
        job = self._jobs.get(job_id)
        if job:
            job.status = status
            job.updated_at = datetime.utcnow()

    def complete_job(self, job_id: str, result: str):
        job = self._jobs.get(job_id)
        if job:
            job.status = "completed"
            job.result = result
            job.updated_at = datetime.utcnow()

    def fail_job(self, job_id: str, error: str):
        job = self._jobs.get(job_id)
        if job:
            job.status = "failed"
            job.error = error
            job.updated_at = datetime.utcnow()


# Global store (in-memory)
job_store = JobStore()
