from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime

# Request body for /scrape
class ScrapeRequest(BaseModel):
    webhook_url: Optional[HttpUrl] = None

# Response model for GET /jobs/{job_id}
class JobStatusResponse(BaseModel):
    job_id: str
    state: str
    county: str
    status: str
    webhook_url: Optional[HttpUrl] = None
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime