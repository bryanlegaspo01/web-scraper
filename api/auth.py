from fastapi import Header, HTTPException, status, Depends
from typing import Optional, Dict, Any
from .key_store import get_key_context


async def require_api_key(x_api_key: Optional[str] = Header(None)) -> Dict[str, Any]:
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-API-Key header"
        )

    key_context = get_key_context(x_api_key)

    if not key_context:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or revoked API key"
        )

    return key_context
