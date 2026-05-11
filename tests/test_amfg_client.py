import pytest
import httpx
import respx

from src.amfg.client import AmfgClient


AMFG_BASE = "https://amfg.test"
EXECUTE_PATH = "/management-service/partner-api/v1/engine/1700652512703/execute/"

ITEMS = [
    {
        "PO": "351968",
        "Site": "VCG",
        "Vendor": "777776",
        "PO_line": 1,
        "Item": "6600362919",
        "Description": "OR 3D print Cover Type F EABC15-900",
        "Amount": 1,
        "Unit": "PCE",
        "PO_Date": "2025-11-05T07:54:50",
    }
]


class TestAmfgClient:
    @respx.mock
    def test_push_po_lines_posts_correct_envelope(self):
        route = respx.post(f"{AMFG_BASE}{EXECUTE_PATH}").mock(
            return_value=httpx.Response(200, json={"status": "ok"})
        )
        AmfgClient().push_po_lines(ITEMS)
        sent = route.calls[0].request
        import json
        body = json.loads(sent.content)
        assert body == {"items": ITEMS}

    @respx.mock
    def test_push_po_lines_sends_authorization_header(self):
        route = respx.post(f"{AMFG_BASE}{EXECUTE_PATH}").mock(
            return_value=httpx.Response(200, json={"status": "ok"})
        )
        AmfgClient().push_po_lines(ITEMS)
        assert route.calls[0].request.headers["Authorization"] == "test-amfg-key"

    @respx.mock
    def test_push_po_lines_returns_response_json(self):
        respx.post(f"{AMFG_BASE}{EXECUTE_PATH}").mock(
            return_value=httpx.Response(200, json={"status": "ok", "accepted": 1})
        )
        result = AmfgClient().push_po_lines(ITEMS)
        assert result == {"status": "ok", "accepted": 1}

    @respx.mock
    def test_push_po_lines_raises_on_http_error(self):
        respx.post(f"{AMFG_BASE}{EXECUTE_PATH}").mock(
            return_value=httpx.Response(403)
        )
        with pytest.raises(Exception):
            AmfgClient().push_po_lines(ITEMS)
