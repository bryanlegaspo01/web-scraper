# api/jobs.py

import sqlite3
from uuid import uuid4
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Job(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    state: str
    county: str
    status: str = "queued"
    webhook_url: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    result: Optional[str] = None
    error: Optional[str] = None


class JobStore:
    def __init__(self, db_path: str = "jobs.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    state TEXT,
                    county TEXT,
                    status TEXT,
                    webhook_url TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    result TEXT,
                    error TEXT
                )
            """)

    def create_job(
        self, state: str, county: str, webhook_url: Optional[str] = None
    ) -> Job:
        job = Job(state=state, county=county, webhook_url=webhook_url)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO jobs (id, state, county, status, webhook_url, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    job.id,
                    job.state,
                    job.county,
                    job.status,
                    str(job.webhook_url),
                    job.created_at.isoformat(),
                    job.updated_at.isoformat(),
                ),
            )
        return job

    def get_job(self, job_id: str) -> Optional[Job]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            res = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            if res:
                return Job(**dict(res))
        return None

    def update_status(self, job_id: str, status: str):
        now = datetime.utcnow().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE jobs SET status = ?, updated_at = ? WHERE id = ?",
                (status, now, job_id),
            )

    def update_webhook_url(self, job_id: str, webhook_url: str):
        now = datetime.utcnow().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE jobs SET webhook_url = ?, updated_at = ? WHERE id = ?",
                (webhook_url, now, job_id),
            )

    def complete_job(self, job_id: str, result: str):
        now = datetime.utcnow().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE jobs SET status = 'completed', result = ?, updated_at = ? WHERE id = ?",
                (result, now, job_id),
            )

    def fail_job(self, job_id: str, error: str):
        now = datetime.utcnow().isoformat()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE jobs SET status = 'failed', error = ?, updated_at = ? WHERE id = ?",
                (error, now, job_id),
            )


# Global store
job_store = JobStore()
