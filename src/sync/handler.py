import json
from loguru import logger

from src.config import settings
from src.maximo.client import MaximoClient
from src.amfg.client import AmfgClient


def _strip_tz(dt_str: str | None) -> str | None:
    """Remove timezone offset from an ISO-8601 string to match AMFG's expected format.

    "2025-11-05T07:54:50+02:00" → "2025-11-05T07:54:50"
    """
    if not dt_str:
        return None
    return dt_str[:19] if len(dt_str) >= 19 else dt_str


def transform(po_header: dict, poline: dict) -> dict:
    """Map a Maximo CXPOAMFG PO header + poline to one AMFG item.

    Maximo source          →  AMFG field
    -----------------------------------------------
    po_header.ponum        →  PO
    po_header.siteid       →  Site
    po_header.vendor       →  Vendor
    poline.polinenum       →  PO_line
    poline.itemnum         →  Item
    poline.description     →  Description
    poline.orderqty        →  Amount
    poline.orderunit       →  Unit
    poline.enterdate       →  PO_Date  (timezone stripped)
    """
    return {
        "PO":          po_header.get("ponum"),
        "Site":        po_header.get("siteid"),
        "Vendor":      po_header.get("vendor"),
        "PO_line":     poline.get("polinenum"),
        "Item":        poline.get("itemnum"),
        "Description": poline.get("description"),
        "Amount":      poline.get("orderqty"),
        "Unit":        poline.get("orderunit"),
        "PO_Date":     _strip_tz(poline.get("enterdate")),
    }


class SyncHandler:
    def __init__(self, maximo: MaximoClient, amfg: AmfgClient):
        self._maximo = maximo
        self._amfg = amfg

    def run(self, since: str | None = None) -> int:
        """Fetch PO headers from Maximo, flatten poline entries, transform, and push to AMFG."""
        po_headers = self._maximo.get_po_lines(since=since)
        logger.info(f"Retrieved {len(po_headers)} PO header(s) from Maximo [{settings.environment}]")

        items: list[dict] = []
        for header in po_headers:
            for poline in header.get("poline", []):
                # receiptscomplete cannot be filtered via oslc.where (Maximo limitation),
                # so we filter it here: skip lines where receipts are already complete.
                if poline.get("receiptscomplete") is True:
                    continue
                try:
                    items.append(transform(header, poline))
                except Exception as exc:
                    logger.error(f"Transform failed for PO {header.get('ponum')}/{poline.get('polinenum')}: {exc}")

        if settings.dry_run:
            logger.info(
                f"[DRY RUN] Would POST {len(items)} item(s) to AMFG:\n"
                + json.dumps({"items": items}, indent=2, default=str)
            )
            return 0

        if not items:
            logger.info("Nothing to push")
            return 0

        try:
            self._amfg.push_po_lines(items)
            logger.info(f"Sync complete — {len(items)} item(s) pushed to AMFG")
            return len(items)
        except Exception as exc:
            logger.error(f"AMFG push failed: {exc}")
            return 0

