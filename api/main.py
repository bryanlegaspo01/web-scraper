from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from .auth import require_api_key
from .jobs import job_store
from .runner import run_scraper
import asyncio
from typing import Optional
from .validators import validate_scraper_path
from .schemas import ScrapeRequest, JobStatusResponse
from core.logger import get_logger
import os

app = FastAPI(title="Surplus Scraper API", version="1.0.0")
logger = get_logger(__name__, log_file="logs/api.log")

API_HOST = os.getenv("API_HOST", "http://localhost:8000")

# Health check
@app.get("/health")
async def health():
    return {"status": "ok"}

# Create scrape job
@app.post("/api/v1/scrape/{state}/{county}")
async def create_scrape_job(
    state: str,
    county: str,
    request: ScrapeRequest,
    api_key=Depends(require_api_key)
):
    logger.info(f"Received scrape request: {state}/{county}, webhook: {request.webhook_url}")

    try:
        validate_scraper_path(state, county)
    except HTTPException as e:
        logger.warning(f"Scraper path invalid for {state}/{county}: {e.detail}")
        raise

    job = job_store.create_job(
        state=state,
        county=county,
        webhook_url=str(request.webhook_url) if request.webhook_url else None
    )

    # Generate webhook URL if none provided
    if not job.webhook_url:
        job.webhook_url = f"{API_HOST}/api/v1/webhooks/{job.id}"
        job_store.update_webhook_url(job.id, job.webhook_url)

    logger.info(f"Job {job.id} created and queued with webhook {job.webhook_url}")

    asyncio.create_task(run_scraper(job.id, state, county))

    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content={
            "job_id": job.id,
            "status": job.status,
            "webhook_url": job.webhook_url,
            "message": "Job queued"
        }
    )

# Get job status
@app.get("/api/v1/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str, api_key=Depends(require_api_key)):
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

# Internal webhook receiver for testing
@app.post("/api/v1/webhooks/{job_id}")
async def webhook_receiver(job_id: str):
    job = job_store.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    logger.info(f"Webhook triggered for job {job_id}, current status: {job.status}")
    return {"status": "received", "job_id": job_id, "job_status": job.status}