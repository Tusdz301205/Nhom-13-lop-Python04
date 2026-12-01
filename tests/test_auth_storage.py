import json
import tempfile
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from auth import Session
from demo import load_demo
from storage import JsonStore, StorageError


def insert_record(path, index):
    store = JsonStore(path, ("events",))
    store.update(lambda state: state["events"].update({str(index): {"index": index}}))


class AccountStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.session = Session(self.path / "accounts.json")
        self.store = JsonStore(self.path / "tours.json")

    def test_login_change_password_logout(self):
        self.assertTrue(self.session.needs_setup())
        self.session.setup_admin("Mai", "matkhau-demo")
        self.assertEqual(self.session.login("mai", "matkhau-demo"), "Admin")
        self.session.create_user("Lan", "thu-nghiem")
        self.session.login("lan", "thu-nghiem")
        with self.assertRaises(PermissionError):
            self.session.create_user("new", "thu-nghiem")
        self.session.change_password("thu-nghiem", "doi-mat-khau")
        self.session.logout()
        with self.assertRaises(PermissionError):
            self.session.require("User")
        with self.assertRaises(ValueError):
            self.session.login("LAN", "thu-nghiem")
        other = Session(self.path / "accounts.json")
        self.assertEqual(other.login("Lan", "doi-mat-khau"), "User")
        self.assertNotIn("doi-mat-khau", other.accounts.path.read_text(encoding="utf8"))

    def test_bootstrap_and_duplicate(self):
        self.session.setup_admin("Mai", "matkhau-demo")
        with self.assertRaises(ValueError):
            self.session.setup_admin("Lan", "thu-nghiem")
        self.session.login("Mai", "matkhau-demo")
        with self.assertRaises(ValueError):
            self.session.create_user(" MAI ", "thu-nghiem")

    def test_missing_empty_invalid_and_schema(self):
        self.assertEqual(self.store.read()["bookings"], {})
        for content in ("", "{", "[]", '{"tours":[],"departures":{},"bookings":{}}'):
            with self.subTest(content=content):
                self.store.path.write_text(content, encoding="utf8")
                with self.assertRaises(StorageError):
                    self.store.update(lambda s: s.clear())
                self.assertEqual(self.store.path.read_text(encoding="utf8"), content)

    def test_permission_error(self):
        with patch.object(Path, "open", side_effect=PermissionError("Truy cập bị từ chối")):
            with self.assertRaises(StorageError):
                self.store.read()

    def test_failed_replace_preserves_file(self):
        load_demo(self.path)
        original = self.store.path.read_bytes()
        with patch("storage.os.replace", side_effect=OSError("Thiếu dung lượng")):
            with self.assertRaises(StorageError):
                self.store.update(lambda s: s["tours"].clear())
        self.assertEqual(self.store.path.read_bytes(), original)

    def test_concurrent_writers(self):
        events = JsonStore(self.path / "events.json", ("events",))
        with ProcessPoolExecutor(max_workers=3) as pool:
            list(pool.map(insert_record, [events.path] * 3, range(3)))
        self.assertEqual(len(events.read()["events"]), 3)
        backup = events.path.with_suffix(".json.bak")
        self.assertEqual(len(json.loads(backup.read_text(encoding="utf8"))["events"]), 2)

    def test_demo_import_only_once(self):
        load_demo(self.path)
        self.assertEqual(self.store.read()["departures"]["HUE01"]["tour_code"], "T-HUE")
        with self.assertRaises(ValueError):
            load_demo(self.path)

    def test_account_directory_hides_passwords_and_checks_role(self):
        self.session.setup_admin("Mai", "matkhau-demo")
        self.session.login("Mai", "matkhau-demo")
        self.session.create_user("Lan", "thu-nghiem")
        self.assertEqual(self.session.list_users(), [
            {"username": "Mai", "role": "Admin"}, {"username": "Lan", "role": "User"}])
        self.session.login("Lan", "thu-nghiem")
        with self.assertRaises(PermissionError):
            self.session.list_users()

    def test_restore_retains_original_and_backup(self):
        load_demo(self.path)
        self.store.update(lambda state: state["departures"]["HUE01"].update(capacity=13))
        self.store.path.write_bytes(b"broken")
        original = self.store.restore_backup()
        self.assertEqual(original.read_bytes(), b"broken")
        self.assertEqual(self.store.read()["departures"]["HUE01"]["capacity"], 12)
        self.assertEqual(json.loads(self.store.backup_path.read_text("utf8")), self.store.read())

    def test_restore_refuses_broken_reference(self):
        load_demo(self.path)
        state = self.store.read()
        state["departures"]["HUE01"]["tour_code"] = "MISSING"
        self.store.backup_path.write_text(json.dumps(state), encoding="utf8")
        before = self.store.path.read_bytes()
        with self.assertRaises(StorageError):
            self.store.restore_backup()
        self.assertEqual(self.store.path.read_bytes(), before)

    def test_missing_backup(self):
        with self.assertRaises(StorageError):
            self.store.restore_backup()
        self.assertFalse(self.store.path.exists())

    def test_damaged_itinerary_reports_storage_error(self):
        load_demo(self.path)
        state = self.store.read()
        del state["tours"]["T-HUE"]["itinerary"][0]["activities"][0]["start"]
        self.store.path.write_text(json.dumps(state), encoding="utf8")
        with self.assertRaisesRegex(StorageError, "start"):
            self.store.read()
