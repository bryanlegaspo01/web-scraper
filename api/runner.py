import asyncio
from .jobs import job_store
from .webhooks import send_webhook
from core.logger import get_logger
from datetime import datetime

SCRAPER_TIMEOUT = 1800  # 30 minutes
logger = get_logger(__name__, log_file="logs/api.log")


async def run_scraper(job_id: str, state: str, county: str):
    job = job_store.get_job(job_id)
    if not job:
        logger.warning(f"Job {job_id} not found in store")
        return

    job_store.update_status(job_id, "running")
    logger.info(f"Job {job.id} running: {state}/{county}")

    try:
        process = await asyncio.create_subprocess_exec(
            "python",
            "-m",
            "cli.main",
            "run",
            f"{state}/{county}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=SCRAPER_TIMEOUT
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.communicate()
            error_msg = "Scraper timed out after 10 minutes"
            job_store.fail_job(job_id, error_msg)
            logger.error(f"Job {job_id} failed: {error_msg}")

            if job.webhook_url:
                await send_webhook_with_logging(
                    job.webhook_url, job_id, "failed", None, error_msg
                )
            return

        if process.returncode == 0:
            result = stdout.decode()
            job_store.complete_job(job_id, result)
            logger.info(f"Job {job_id} completed successfully")

            if job.webhook_url:
                await send_webhook_with_logging(
                    job.webhook_url, job_id, "completed", result, None
                )
        else:
            error = stderr.decode().strip()
            if not error:
                error = f"Subprocess exited with code {process.returncode} but no stderr message."

            job_store.fail_job(job_id, error)
            logger.error(f"Job {job_id} failed: {error}")

            if job.webhook_url:
                await send_webhook_with_logging(
                    job.webhook_url, job_id, "failed", None, error
                )

    except Exception as e:
        job_store.fail_job(job_id, str(e))
        logger.exception(f"Job {job_id} encountered exception")

        if job.webhook_url:
            await send_webhook_with_logging(
                job.webhook_url, job_id, "failed", None, str(e)
            )


# Wrapper to log every webhook attempt with timestamp and response status
async def send_webhook_with_logging(
    webhook_url: str, job_id: str, status: str, data: str | None, error: str | None
):
    attempt = 0
    success = False
    while attempt < 3 and not success:
        attempt += 1
        timestamp = datetime.utcnow().isoformat()
        try:
            await send_webhook(webhook_url, job_id, status, data, error)
            logger.info(
                f"[{timestamp}] Webhook attempt {attempt} SUCCESS for job {job_id} -> {webhook_url}"
            )
            success = True
        except Exception as e:
            logger.warning(
                f"[{timestamp}] Webhook attempt {attempt} FAILED for job {job_id} -> {webhook_url}: {e}"
            )
            await asyncio.sleep(2**attempt)  # exponential backoff
