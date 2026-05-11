import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from src.config import settings

# AMFG partner-API engine endpoint (engine ID is baked into the URL)
_EXECUTE_PATH = "/management-service/partner-api/v1/engine/1700652512703/execute/"


class AmfgClient:
    """HTTP client for the AMFG Partner API."""

    def __init__(self):
        self._client = httpx.Client(
            base_url=settings.amfg_base_url,
            headers={"Authorization": settings.amfg_api_key, "Content-Type": "application/json"},
            timeout=30,
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def push_po_lines(self, items: list[dict]) -> dict:
        """POST a batch of PO lines to the AMFG engine endpoint.

        Wraps the list in the envelope expected by the API:
            {"items": [...]}
        """
        payload = {"items": items}
        logger.debug(f"POST {_EXECUTE_PATH} — {len(items)} item(s)")
        response = self._client.post(_EXECUTE_PATH, json=payload)
        response.raise_for_status()
        return response.json()

    def close(self):
        self._client.close()

