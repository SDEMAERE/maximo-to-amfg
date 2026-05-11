import pytest
from src.sync.handler import transform, _strip_tz


PO_HEADER = {
    "ponum": "351968",
    "siteid": "VCG",
    "vendor": "777776",
}

POLINE = {
    "polinenum": 1,
    "itemnum": "6600362919",
    "description": "OR 3D print Cover Type F EABC15-900",
    "orderqty": 1,
    "orderunit": "PCE",
    "enterdate": "2025-11-05T07:54:50+02:00",
}


class TestStripTz:
    def test_removes_positive_offset(self):
        assert _strip_tz("2025-11-05T07:54:50+02:00") == "2025-11-05T07:54:50"

    def test_removes_negative_offset(self):
        assert _strip_tz("2025-11-05T07:54:50-05:00") == "2025-11-05T07:54:50"

    def test_removes_utc_z(self):
        # Z is a single char — strip at position 19 leaves the datetime intact
        assert _strip_tz("2025-11-05T07:54:50Z") == "2025-11-05T07:54:50"

    def test_no_offset_unchanged(self):
        assert _strip_tz("2025-11-05T07:54:50") == "2025-11-05T07:54:50"

    def test_none_returns_none(self):
        assert _strip_tz(None) is None

    def test_empty_string_returns_none(self):
        assert _strip_tz("") is None


class TestTransform:
    def test_maps_all_fields_correctly(self):
        result = transform(PO_HEADER, POLINE)

        assert result == {
            "PO":          "351968",
            "Site":        "VCG",
            "Vendor":      "777776",
            "PO_line":     1,
            "Item":        "6600362919",
            "Description": "OR 3D print Cover Type F EABC15-900",
            "Amount":      1,
            "Unit":        "PCE",
            "PO_Date":     "2025-11-05T07:54:50",
        }

    def test_po_date_timezone_stripped(self):
        result = transform(PO_HEADER, {**POLINE, "enterdate": "2025-01-15T09:00:00+01:00"})
        assert result["PO_Date"] == "2025-01-15T09:00:00"

    def test_missing_header_fields_return_none(self):
        result = transform({}, POLINE)
        assert result["PO"] is None
        assert result["Site"] is None
        assert result["Vendor"] is None

    def test_missing_poline_fields_return_none(self):
        result = transform(PO_HEADER, {})
        assert result["PO_line"] is None
        assert result["Item"] is None
        assert result["Description"] is None
        assert result["Amount"] is None
        assert result["Unit"] is None
        assert result["PO_Date"] is None

    def test_amount_uses_orderqty_not_quantity(self):
        """Regression: old code read 'quantity' which doesn't exist in Maximo."""
        poline = {**POLINE, "orderqty": 42.5}
        result = transform(PO_HEADER, poline)
        assert result["Amount"] == 42.5

    def test_fractional_amount(self):
        result = transform(PO_HEADER, {**POLINE, "orderqty": 1.67})
        assert result["Amount"] == 1.67
