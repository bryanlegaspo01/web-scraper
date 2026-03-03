from pathlib import Path
from fastapi import HTTPException


BASE_SITES_PATH = Path("sites/states").resolve()


def validate_scraper_path(state: str, county: str) -> None:
    """
    Ensures the scraper exists at:
    sites/states/{state}/{county}

    Prevents path traversal and arbitrary execution.
    """

    # Basic sanitation
    if ".." in state or ".." in county:
        raise HTTPException(status_code=404, detail="Scraper not found")

    target_path = (BASE_SITES_PATH / state / county).resolve()

    # Ensure resolved path is inside allowed directory
    if not str(target_path).startswith(str(BASE_SITES_PATH)):
        raise HTTPException(status_code=404, detail="Scraper not found")

    # Must exist and be a directory
    if not target_path.exists() or not target_path.is_dir():
        raise HTTPException(status_code=404, detail="Scraper not found")
