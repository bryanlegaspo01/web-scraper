from pydantic import BaseModel, HttpUrl
from typing import Optional


class ScrapeRequest(BaseModel):
    webhook_url: Optional[HttpUrl] = None