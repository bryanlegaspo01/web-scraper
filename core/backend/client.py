<<<<<<< backend_integration
"""Backend API client."""
import time
from typing import Any, Dict, List, Optional

import requests
=======
"""Backend API client"""

>>>>>>> main


class BackendClient:
    """Client for backend API."""

    def __init__(self, config: Dict[str, Any]):
        self.endpoint = (config.get("endpoint") or "").rstrip("/")
        self.api_key = config.get("api_key") or ""
        self.api_key_header = config.get("api_key_header") or "x-api-key"
        self.timeout = int(config.get("timeout", 30))
        self.retry_attempts = int(config.get("retry_attempts", 3))
        self.retry_delay = float(config.get("retry_delay", 5))
        self.session = requests.Session()

    def find_all(self) -> List[Dict[str, Any]]:
        """Fetch all leads for preflight/smoke checks."""
        result = self._request("GET", "/leads")
        if result["ok"]:
            payload = result.get("data")
            if isinstance(payload, list):
                return payload
            if isinstance(payload, dict):
                leads = payload.get("data")
                if isinstance(leads, list):
                    return leads
        return []

    def send_one(self, lead: Dict[str, Any]) -> Dict[str, Any]:
        """Submit a single lead payload."""
        return self._request("POST", "/leads", payload=lead)

    def send_batch(self, leads: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Submit a batch of lead payloads."""
        return self._request("POST", "/leads/batch", payload=leads)

    def _request(self, method: str, path: str, payload: Optional[Any] = None) -> Dict[str, Any]:
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers[self.api_key_header] = self.api_key
        if payload is not None:
            headers["Content-Type"] = "application/json"

        url = f"{self.endpoint}{path}"
        last_error: Optional[str] = None
        for attempt in range(1, max(self.retry_attempts, 1) + 1):
            try:
                response = self.session.request(
                    method=method.upper(),
                    url=url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout,
                )
                return self._normalize_response(response)
            except requests.RequestException as exc:
                last_error = str(exc)
                if attempt < self.retry_attempts:
                    time.sleep(self.retry_delay)

        return {
            "ok": False,
            "status_code": None,
            "data": None,
            "error": last_error or "request failed",
            "transport_error": True,
            "auth_error": False,
        }

    def _normalize_response(self, response: requests.Response) -> Dict[str, Any]:
        payload: Any = None
        try:
            payload = response.json()
        except ValueError:
            payload = response.text

<<<<<<< backend_integration
        ok = 200 <= response.status_code < 300
        error: Optional[str] = None
        if not ok:
            if isinstance(payload, dict):
                error = payload.get("message") or payload.get("error") or str(payload)
            else:
                error = str(payload)
=======
    def __init__(self, config):
        self.endpoint = config["endpoint"]
        self.api_key = config["api_key"]
>>>>>>> main

        return {
            "ok": ok,
            "status_code": response.status_code,
            "data": payload if ok else None,
            "error": error,
            "transport_error": False,
            "auth_error": response.status_code in (401, 403),
        }
