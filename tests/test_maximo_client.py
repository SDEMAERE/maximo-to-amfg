import pytest
import httpx
import respx

from src.maximo.client import MaximoClient, _oslc_list


MAXIMO_BASE = "https://maximo.test"

MEMBER_RESPONSE = {
    "member": [
        {
            "ponum": "351968",
            "siteid": "VCG",
            "vendor": "777776",
            "poline": [
                {
                    "polinenum": 1,
                    "itemnum": "6600362919",
                    "description": "OR 3D print Cover Type F",
                    "orderqty": 1,
                    "orderunit": "PCE",
                    "enterdate": "2025-11-05T07:54:50+02:00",
                }
            ],
        }
    ]
}


class TestOslcList:
    def test_single_value(self):
        assert _oslc_list(["VCG"]) == '["VCG"]'

    def test_multiple_values(self):
        assert _oslc_list(["VCT", "VCG"]) == '["VCT","VCG"]'


class TestMaximoClient:
    @respx.mock
    def test_get_po_lines_returns_member_list(self):
        respx.get(f"{MAXIMO_BASE}/api/os/CXPOAMFG").mock(
            return_value=httpx.Response(200, json=MEMBER_RESPONSE)
        )
        result = MaximoClient().get_po_lines()
        assert len(result) == 1
        assert result[0]["ponum"] == "351968"

    @respx.mock
    def test_get_po_lines_fallback_to_rdfs_member(self):
        respx.get(f"{MAXIMO_BASE}/api/os/CXPOAMFG").mock(
            return_value=httpx.Response(200, json={"rdfs:member": MEMBER_RESPONSE["member"]})
        )
        assert len(MaximoClient().get_po_lines()) == 1

    @respx.mock
    def test_get_po_lines_sends_apikey_header(self):
        route = respx.get(f"{MAXIMO_BASE}/api/os/CXPOAMFG").mock(
            return_value=httpx.Response(200, json=MEMBER_RESPONSE)
        )
        MaximoClient().get_po_lines()
        assert route.calls[0].request.headers["apikey"] == "test-maximo-key"

    @respx.mock
    def test_get_po_lines_applies_siteid_and_vendor_filters(self):
        route = respx.get(f"{MAXIMO_BASE}/api/os/CXPOAMFG").mock(
            return_value=httpx.Response(200, json=MEMBER_RESPONSE)
        )
        MaximoClient().get_po_lines()
        where = route.calls[0].request.url.params["oslc.where"]
        assert 'siteid in' in where
        assert 'VCT' in where
        assert 'VCG' in where
        assert 'vendor in' in where
        assert '777776' in where
        assert 'status="APPR"' in where

    @respx.mock
    def test_get_po_lines_appends_since_filter(self):
        route = respx.get(f"{MAXIMO_BASE}/api/os/CXPOAMFG").mock(
            return_value=httpx.Response(200, json=MEMBER_RESPONSE)
        )
        MaximoClient().get_po_lines(since="2025-01-01T00:00:00")
        where = route.calls[0].request.url.params["oslc.where"]
        assert 'changedate>="2025-01-01T00:00:00"' in where

    @respx.mock
    def test_get_po_lines_empty_response(self):
        respx.get(f"{MAXIMO_BASE}/api/os/CXPOAMFG").mock(
            return_value=httpx.Response(200, json={})
        )
        assert MaximoClient().get_po_lines() == []

    @respx.mock
    def test_get_po_lines_raises_on_http_error(self):
        respx.get(f"{MAXIMO_BASE}/api/os/CXPOAMFG").mock(
            return_value=httpx.Response(401)
        )
        with pytest.raises(Exception):
            MaximoClient().get_po_lines()
