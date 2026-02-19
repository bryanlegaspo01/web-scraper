from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from .auth import require_api_key
from .jobs import job_store
from .runner import run_scraper
import asyncio
from pydantic import BaseModel, HttpUrl
from typing import Optional
from .validators import validate_scraper_path
from .schemas import ScrapeRequest
from core.logger import get_logger

app = FastAPI(title="Surplus Scraper API", version="1.0.0")
logger = get_logger(__name__, log_file="logs/api.log")


# 🔹 Health Check
@app.get("/health")
async def health():
    return {"status": "ok"}


# 🔹 Create Scrape Job
@app.post("/api/v1/scrape/{state}/{county}")
async def create_scrape_job(
    state: str,
    county: str,
    request: ScrapeRequest,
    api_key=Depends(require_api_key)
):
    logger.info(f"Received scrape request: {state}/{county}, webhook: {request.webhook_url}")
    # 🔐 Validate scraper exists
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
    
    logger.info(f"Job {job.id} created and queued")

    asyncio.create_task(run_scraper(job.id, state, county))

    return JSONResponse(
        status_code=status.HTTP_202_ACCEPTED,
        content={
            "job_id": job.id,
            "status": job.status,
            "message": "Job queued"
        }
    )



# 🔹 Poll Job Status
@app.get("/api/v1/jobs/{job_id}")
async def get_job_status(
    job_id: str, 
    api_key=Depends(require_api_key)
):
    job = job_store.get_job(job_id)
    
    if not job:
        logger.warning(f"Job {job_id} not found")
        raise HTTPException(status_code=404, detail="Job not found")

    logger.info(f"Job {job_id} status requested: {job.status}")
    return job.dict()