"""Định dạng API, lỗi mạng, phân quyền và lưu JSON có xác nhận."""
from io import BytesIO
import json
from pathlib import Path
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

from destination_api import TIMEOUT, search_destinations
from gui.destination_api import OnlineDestinationDialog
from storage import JsonStore
from tests import test_stage3_gui as views


def feature(**changes):
    return dict({"country_code": "VN", "id": 103,
                 "name": "  Địa   danh thử ", "admin1": "  Tỉnh mẫu  ",
                 "latitude": 16.123456, "longitude": 107.123456}, **changes)


def reply(payload):
    return BytesIO(json.dumps(payload, ensure_ascii=False).encode("utf-8"))


class ApiResponseTests(unittest.TestCase):
    @patch("destination_api.urlopen")
    def test_valid_rows_and_incomplete_rows(self, get):
        get.return_value = reply(dict(results=[
            feature(), feature(name="Trùng mã"), feature(id=104, admin1=""),
            feature(id=105, country_code="FR"), feature(id=106, latitude=None),
            feature(id=107, longitude="x"), feature(id=108, latitude=0),
            feature(id=None), "not-an-object",
        ]))
        rows, skipped = search_destinations("  Huế   ")
        self.assertEqual(skipped, 7)
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[0]["code"], rows[0]["name"], rows[0]["province"]), ("GEO-103", "Địa danh thử", "Tỉnh mẫu"))
        self.assertIn("GeoNames (ID 103) qua Open-Meteo", rows[0]["description"])
        self.assertIn("0.00000", rows[1]["description"])
        req = get.call_args.args[0]
        query = parse_qs(urlsplit(req.full_url).query)
        self.assertEqual(query["name"], ["Huế"])
        self.assertEqual(query["countryCode"], ["VN"])
        self.assertNotIn("apikey", query)
        self.assertEqual(get.call_args.kwargs["timeout"], TIMEOUT)

    def test_empty_partial_or_invalid_responses(self):
        with patch("destination_api.urlopen", return_value=reply({})):
            self.assertEqual(search_destinations("Huế"), ([], 0))
        with patch("destination_api.urlopen", return_value=reply({"results": None})):
            with self.assertRaisesRegex(ValueError, "Danh sách"):
                search_destinations("Huế")
        with patch("destination_api.urlopen", return_value=BytesIO(b"<html>")):
            with self.assertRaisesRegex(ValueError, "JSON"):
                search_destinations("Huế")
        with patch("destination_api.urlopen") as get:
            with self.assertRaisesRegex(ValueError, "2 đến 100"):
                search_destinations("h")
            get.assert_not_called()

    def test_network_and_rate_limit_are_clear(self):
        for exc, message in (
            (TimeoutError(), "thời gian chờ"),
            (URLError(TimeoutError()), "thời gian chờ"),
            (URLError("offline"), "Không kết nối"),
            (HTTPError("", 429, "", {}, None), "giới hạn"),
            (HTTPError("", 503, "", {}, None), "HTTP 503"),
        ):
            with self.subTest(message=message), patch("destination_api.urlopen", side_effect=exc):
                with self.assertRaisesRegex(ValueError, message):
                    search_destinations("Huế")


class ApiWindowsGuiTests(unittest.TestCase):
    setUp = views.AdvancedViewTests.setUp

    def test_preview_cancel_confirm_reopen_without_duplicate(self):
        view = self.app.show("Quản lý Tour")
        dialog = OnlineDestinationDialog(view, lambda: None)
        self.addCleanup(dialog.destroy)
        old = self.service.store.path.read_bytes()
        with patch("destination_api.urlopen", return_value=reply(dict(results=[feature(), feature(id=104, admin1="")]))):
            dialog.query.insert(0, "Huế")
            dialog.search_button.invoke()
            deadline = time.monotonic() + 10
            while dialog.searching and time.monotonic() < deadline:
                self.root.update()
                time.sleep(0.01)
        self.assertFalse(dialog.searching)
        self.assertEqual(self.service.store.path.read_bytes(), old)
        self.assertIn("Bỏ qua 1", dialog.summary.cget("text"))
        dialog.table.tree.selection_set("GEO-103")
        self.root.update()
        with patch("gui.destination_api.messagebox.askyesno", return_value=False):
            dialog.save_button.invoke()
        self.assertEqual(self.service.store.path.read_bytes(), old)
        with patch("gui.destination_api.messagebox.askyesno", return_value=True):
            dialog.save_button.invoke()
        reopened = JsonStore(Path(self.service.store.path)).read()
        row = reopened["destinations"]["GEO-103"]
        self.assertEqual(row["name"], "Địa danh thử")
        self.assertIn("GeoNames", row["description"])
        before = self.service.store.path.read_bytes()
        with self.assertRaisesRegex(ValueError, "đã tồn tại"):
            self.service.save_destination(**row)
        self.assertEqual(self.service.store.path.read_bytes(), before)

    def test_staff_cannot_use_api_at_service_or_ui(self):
        self.session.create_user("Staff", "private-test-123")
        self.session.login("Staff", "private-test-123")
        self.app.home()
        with patch("services.catalog.search_destinations") as call:
            with self.assertRaises(PermissionError):
                self.service.search_online_destinations("Huế")
            call.assert_not_called()
        view = self.app.show("Quản lý Tour")
        with self.assertRaises(PermissionError):
            OnlineDestinationDialog(view, lambda: None)
