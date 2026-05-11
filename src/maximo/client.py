import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from src.config import settings

# Maximo OSLC object for PO lines destined for AMFG
_OSLC_OBJECT = "os/CXPOAMFG"

# Business filters translated from the source SQL query.
# Sites and vendors that supply 3D-print parts to AMFG.
_SITE_IDS = ["VCT", "VCG"]
_VENDORS  = ["121574", "777776"]


def _oslc_list(values: list[str]) -> str:
    """Format a Python list as an OSLC in-clause string, e.g. '["VCT","VCG"]'."""
    return '["' + '","'.join(values) + '"]'


# NOTE: 'receiptscomplete' is exposed on poline in the response but cannot be
# used in oslc.where (Maximo limitation: child attributes are not filterable at
# the parent level). It is filtered in Python by SyncHandler after fetching.
_BASE_WHERE = (
    f'siteid in {_oslc_list(_SITE_IDS)}'
    f' and vendor in {_oslc_list(_VENDORS)}'
    f' and status="APPR"'
)


class MaximoClient:
    """HTTP client for the Maximo REST API."""

    def __init__(self):
        self._client = httpx.Client(
            base_url=settings.maximo_base_url,
            headers={"apikey": settings.maximo_api_key, "Accept": "application/json"},
            timeout=30,
        )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_po_lines(self, page_size: int = 100, since: str | None = None) -> list[dict]:
        """Fetch approved, incomplete CXPOAMFG PO lines from Maximo.

        Applies the business filters from the source SQL query:
          - siteid  IN ('VCT', 'VCG')
          - vendor  IN ('121574', '777776')
          - status  = 'APPR'          (pending Maximo object-structure update)
          - receiptscomplete = 0      (pending Maximo object-structure update)

        Args:
            page_size: Max records per page (lean=1 returns flat JSON).
            since:     ISO-8601 timestamp; when set, adds a changedate >= filter.
        """
        where = _BASE_WHERE
        if since:
            where += f' and changedate>="{since}"'

        params = {
            "oslc.select":   "*",
            "oslc.pageSize": str(page_size),
            "oslc.where":    where,
            "lean":          "1",
        }

        logger.debug(f"GET {_OSLC_OBJECT} where={where!r}")
        response = self._client.get(f"/api/{_OSLC_OBJECT}", params=params)
        response.raise_for_status()

        data = response.json()
        # lean=1 returns {"member": [...]} instead of {"rdfs:member": [...]}
        return data.get("member", data.get("rdfs:member", []))

    def close(self):
        self._client.close()

