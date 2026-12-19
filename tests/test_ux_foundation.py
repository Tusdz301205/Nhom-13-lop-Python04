"""Điều hướng và hộp thoại dùng chung trên kho tạm."""
import unittest
from unittest.mock import patch

from gui.widgets import Dialog, field
from tests import test_task_navigation as fixtures


class WorkspaceTests(unittest.TestCase):
    setUp = fixtures.TaskNavigationTests.setUp
    login = fixtures.TaskNavigationTests.login

    def test_focus_reveals_field_and_alt_left_returns_to_overview(self):
        self.root.geometry("940x600")
        self.login("DemoAdmin")
        page = self.app.show("Tài khoản")
        self.root.update()
        page.hours.focus_force()
        self.root.update()
        view = self.app.viewport
        self.assertGreater(view.yview()[0], 0)
        self.assertLessEqual(page.hours.winfo_rooty() + page.hours.winfo_height(),
                             view.winfo_rooty() + view.winfo_height())
        page.hours.event_generate("<Alt-Left>")
        self.root.update()
        self.assertEqual(self.app.current, "Tổng quan")
        self.assertFalse(self.app.previous)

    def test_dialog_escape_keeps_changed_fields_when_declining(self):
        self.login("DemoAdmin")
        popup = Dialog(self.app, "Tên điểm đến")
        name = field(popup.body, "Tên")
        popup.watch_changes(name)
        self.root.update()
        name.focus_force()
        name.insert(0, "Đại Nội")
        with patch("gui.widgets.messagebox.askyesno", return_value=False) as ask:
            name.event_generate("<Escape>")
            self.root.update()
            ask.assert_called_once()
            self.assertEqual(name.get(), "Đại Nội")
            name.delete(0, "end")
            popup.request_close()
            self.assertFalse(popup.winfo_exists())
            ask.assert_called_once()
