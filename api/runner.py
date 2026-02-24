import asyncio
from .jobs import job_store
from .webhooks import send_webhook
from core.logger import get_logger

SCRAPER_TIMEOUT = 600  # 10 minutes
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
                process.communicate(),
                timeout=SCRAPER_TIMEOUT
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.communicate()
            job_store.fail_job(job_id, "Scraper timed out after 10 minutes")
            logger.error(f"Job {job_id} failed: Timeout after 10 minutes")

            if job.webhook_url:
                await send_webhook(
                    job.webhook_url, job_id, "failed", None, "Scraper timed out after 10 minutes"
                )
            return

        if process.returncode == 0:
            result = stdout.decode()
            job_store.complete_job(job_id, result)
            logger.info(f"Job {job_id} completed successfully")

            if job.webhook_url:
                await send_webhook(job.webhook_url, job_id, "completed", result, None)
        else:
            error = stderr.decode().strip()
            # If stderr is empty, we grab the return code to see what happened
            if not error:
                error = f"Subprocess exited with code {process.returncode} but no stderr message."
            
            job_store.fail_job(job_id, error)
            logger.error(f"Job {job_id} failed: {error}")

            if job.webhook_url:
                await send_webhook(job.webhook_url, job_id, "failed", None, error)

    except Exception as e:
        job_store.fail_job(job_id, str(e))
        logger.exception(f"Job {job_id} encountered exception")

        if job.webhook_url:
            await send_webhook(job.webhook_url, job_id, "failed", None, str(e))
