import asyncio
import httpx
from core.logger import get_logger

MAX_RETRIES = 3
BASE_DELAY = 1  # seconds

logger = get_logger(__name__, log_file="logs/webhooks.log")


async def send_webhook(
    webhook_url: str, job_id: str, status: str, data: str | None, error: str | None
):
    payload = {
        "job_id": job_id,
        "status": status,
        "data": data,
        "error": error,
    }

    async with httpx.AsyncClient(timeout=10) as client:
        for attempt in range(MAX_RETRIES):
            try:
                response = await client.post(webhook_url, json=payload)
                if response.status_code < 300:
                    logger.info(
                        f"Webhook sent successfully for job {job_id} on attempt {attempt + 1}"
                    )
                    return
                else:
                    logger.warning(
                        f"Webhook failed with status {response.status_code} for job {job_id}"
                    )
            except Exception as e:
                logger.error(
                    f"Webhook attempt {attempt + 1} failed for job {job_id}: {e}"
                )

            # Exponential backoff
            delay = BASE_DELAY * (2**attempt)
            await asyncio.sleep(delay)
