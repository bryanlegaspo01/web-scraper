from pydantic import BaseModel, HttpUrl, Field
from typing import Optional
from datetime import datetime


# Request body for /scrape
class ScrapeRequest(BaseModel):
    webhook_url: Optional[HttpUrl] = None


# Response model for GET /jobs/{job_id}
class JobStatusResponse(BaseModel):
    job_id: str = Field(..., alias="id")  # alias maps `Job.id` → `job_id`
    state: str
    county: str
    status: str
    webhook_url: Optional[HttpUrl] = None
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        allow_population_by_field_name = True
