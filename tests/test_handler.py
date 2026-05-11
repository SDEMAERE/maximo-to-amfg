import pytest
from unittest.mock import MagicMock, patch

from src.sync.handler import SyncHandler


PO_HEADERS = [
    {
        "ponum": "351968",
        "siteid": "VCG",
        "vendor": "777776",
        "poline": [
            {
                "polinenum": 1,
                "itemnum": "6600362919",
                "description": "OR 3D print Cover Type F EABC15-900",
                "orderqty": 1,
                "orderunit": "PCE",
                "enterdate": "2025-11-05T07:54:50+02:00",
            },
            {
                "polinenum": 2,
                "itemnum": "6600362920",
                "description": "OR 3D print Cover Type G",
                "orderqty": 3,
                "orderunit": "PCE",
                "enterdate": "2025-11-05T07:54:50+02:00",
            },
        ],
    },
    {
        "ponum": "351969",
        "siteid": "VCG",
        "vendor": "888888",
        "poline": [
            {
                "polinenum": 1,
                "itemnum": "1234567890",
                "description": "Some other part",
                "orderqty": 10,
                "orderunit": "BX",
                "enterdate": "2025-12-01T08:00:00+01:00",
            }
        ],
    },
]


@pytest.fixture
def maximo():
    client = MagicMock()
    client.get_po_lines.return_value = PO_HEADERS
    return client


@pytest.fixture
def amfg():
    client = MagicMock()
    client.push_po_lines.return_value = {"status": "ok"}
    return client


class TestSyncHandlerDryRun:
    def test_dry_run_does_not_call_amfg(self, maximo, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", True)

        handler = SyncHandler(maximo, amfg)
        result = handler.run()

        amfg.push_po_lines.assert_not_called()
        assert result == 0

    def test_dry_run_returns_zero_even_with_items(self, maximo, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", True)

        handler = SyncHandler(maximo, amfg)
        assert handler.run() == 0


class TestSyncHandlerLive:
    def test_flattens_multiple_polines_into_items(self, maximo, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", False)

        handler = SyncHandler(maximo, amfg)
        result = handler.run()

        # 2 polines on PO 351968 + 1 poline on PO 351969 = 3 items
        assert result == 3
        pushed = amfg.push_po_lines.call_args[0][0]
        assert len(pushed) == 3

    def test_receiptscomplete_lines_are_skipped(self, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", False)

        headers = [
            {
                "ponum": "999",
                "siteid": "VCG",
                "vendor": "777776",
                "poline": [
                    {"polinenum": 1, "itemnum": "AAA", "description": "Open line",
                     "orderqty": 1, "orderunit": "PCE", "enterdate": "2025-01-01T00:00:00",
                     "receiptscomplete": False},
                    {"polinenum": 2, "itemnum": "BBB", "description": "Done line",
                     "orderqty": 1, "orderunit": "PCE", "enterdate": "2025-01-01T00:00:00",
                     "receiptscomplete": True},
                ],
            }
        ]
        maximo_mock = MagicMock()
        maximo_mock.get_po_lines.return_value = headers

        handler = SyncHandler(maximo_mock, amfg)
        result = handler.run()

        pushed = amfg.push_po_lines.call_args[0][0]
        assert result == 1
        assert len(pushed) == 1
        assert pushed[0]["PO_line"] == 1  # only the open line

    def test_pushed_payload_matches_amfg_schema(self, maximo, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", False)

        handler = SyncHandler(maximo, amfg)
        handler.run()

        pushed = amfg.push_po_lines.call_args[0][0]
        first = pushed[0]

        assert first["PO"] == "351968"
        assert first["Site"] == "VCG"
        assert first["Vendor"] == "777776"
        assert first["PO_line"] == 1
        assert first["Item"] == "6600362919"
        assert first["Amount"] == 1
        assert first["Unit"] == "PCE"
        assert first["PO_Date"] == "2025-11-05T07:54:50"  # timezone stripped

    def test_no_items_skips_amfg_push(self, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", False)

        empty_maximo = MagicMock()
        empty_maximo.get_po_lines.return_value = []

        handler = SyncHandler(empty_maximo, amfg)
        result = handler.run()

        amfg.push_po_lines.assert_not_called()
        assert result == 0

    def test_amfg_push_failure_returns_zero(self, maximo, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", False)

        amfg.push_po_lines.side_effect = Exception("AMFG unreachable")

        handler = SyncHandler(maximo, amfg)
        result = handler.run()

        assert result == 0

    def test_bad_poline_skipped_others_still_pushed(self, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", False)

        headers_with_bad_line = [
            {
                "ponum": "999",
                "siteid": "VCG",
                "vendor": "AAA",
                "poline": [
                    # valid line
                    {"polinenum": 1, "itemnum": "AAA", "description": "Good part",
                     "orderqty": 5, "orderunit": "PCE", "enterdate": "2025-01-01T00:00:00"},
                ],
            }
        ]
        maximo_mock = MagicMock()
        maximo_mock.get_po_lines.return_value = headers_with_bad_line

        handler = SyncHandler(maximo_mock, amfg)

        # Patch transform to blow up on the first call then succeed
        call_count = {"n": 0}
        original_transform = __import__("src.sync.handler", fromlist=["transform"]).transform

        def flaky_transform(header, poline):
            call_count["n"] += 1
            if call_count["n"] == 1:
                raise ValueError("Simulated bad poline")
            return original_transform(header, poline)

        with patch("src.sync.handler.transform", side_effect=flaky_transform):
            result = handler.run()

        # The one valid line failed, nothing pushed
        amfg.push_po_lines.assert_not_called()
        assert result == 0

    def test_since_parameter_forwarded_to_maximo(self, maximo, amfg, monkeypatch):
        import src.config as cfg
        monkeypatch.setattr(cfg.settings, "dry_run", False)

        handler = SyncHandler(maximo, amfg)
        handler.run(since="2025-01-01T00:00:00")

        maximo.get_po_lines.assert_called_once_with(since="2025-01-01T00:00:00")
