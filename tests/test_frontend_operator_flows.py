"""Đối chiếu các lối tắt tác nghiệp với Tk thật và kho dữ liệu giả lập."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from gui.booking_wizard import BookingWizard
from gui.bookings import BookingView
from gui.reports import ReportView
from tests import test_service as base
from tests.tk_workspace import create_window


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class OperatorFlowTests(TestCase):
    def setUp(self):
        base.ServiceTests.setUp(self)
        self.root = create_window()
        self.addCleanup(self.root.destroy)
        self.app = SimpleNamespace(root=self.root, service=self.service, session=self.session,
                                   show_booking=lambda: None, guard=lambda fn: fn())

    def test_contact_switch_asks_only_when_discarding_draft(self):
        self.service.book("OLD", "D1", self.contact, self.people[:1], save_profile=True)
        w = BookingWizard(self.root, self.app, "D1")
        w.pack()
        self.root.update()
        original = self.store.read()
        button = next(x for x in descendants(w) if x.winfo_class() == "TButton" and x.cget("text") == "Nhập khách mới")
        # Bản nháp rỗng không cần xác nhận; không ghi đơn khi chuyển liên hệ.
        with patch("gui.booking_wizard.messagebox.askyesno") as ask:
            button.invoke()
            w.customer_picker.current(0)
            w.customer_picker.event_generate("<<ComboboxSelected>>")
            self.root.update()
            self.assertEqual(w.entries["email"].get(), self.contact["email"])
            button.invoke()
            ask.assert_not_called()
        w.entries["name"].insert(0, "Bản nháp")
        w.passengers[:] = [dict(name="Con đi cùng", birth_date="2018-03-01")]
        with patch("gui.booking_wizard.messagebox.askyesno", return_value=False) as ask:
            w.customer_picker.current(0)
            w.customer_picker.event_generate("<<ComboboxSelected>>")
            self.root.update()
            self.assertEqual(w.customer_picker.get(), "")
            self.assertIsNone(w.customer_id)
            button.invoke()
            self.assertEqual(ask.call_count, 2)
            self.assertEqual(w.entries["name"].get(), "Bản nháp")
            self.assertEqual(len(w.passengers), 1)
        with patch("gui.booking_wizard.messagebox.askyesno", return_value=True):
            w.customer_picker.current(0)
            w.customer_picker.event_generate("<<ComboboxSelected>>")
            self.root.update()
        self.assertEqual(w.entries["name"].get(), self.contact["name"])
        self.assertEqual(len(w.passengers), 1)
        self.assertEqual(self.store.read(), original)

    def test_scoped_order_filter_reports_empty_and_can_be_cleared(self):
        self.service.book("ORDER", "D1", self.contact, self.people[:1])
        page = BookingView(self.root, self.app)
        page.select_departure("D1")
        self.assertIn("Đợt D1 · 1 đơn", page.scope_note.cget("text"))
        page.query.insert(0, "không khớp")
        page.refresh()
        self.assertIn("0 đơn", page.scope_note.cget("text"))
        self.assertIn("để bỏ lọc", page.scope_note.cget("text"))
        page.show_all_orders()
        self.assertEqual(page.scope_note.cget("text"), "Tất cả đợt · 1 đơn")
        self.assertIn("ORDER", page.records)

    def test_finance_shortcut_passes_selected_code_and_clears_stale_selection(self):
        self.service.create_departure("D2", "T1", "2027-01-02T08:00", 8, 20, 3)
        original = self.store.read()
        view = ReportView(self.root, self.app)
        view.pack()
        view.notebook.select(1)
        self.root.update()
        self.assertTrue(view.row_finance.instate(["disabled"]))
        view.table.tree.selection_set("D2")
        self.root.update()
        self.assertFalse(view.row_finance.instate(["disabled"]))
        with patch.object(self.service, "finances", wraps=self.service.finances) as calculate:
            view.row_finance.invoke()
            calculate.assert_called_once_with("D2", None)
        for item in self.root.winfo_children():
            if item.winfo_class() == "Toplevel":
                item.destroy()
        view.query.insert(0, "không khớp")
        view.filter_rows()
        self.assertTrue(view.row_finance.instate(["disabled"]))
        self.assertEqual(original, self.store.read())
        self.session.role = "User"
        with self.assertRaises(PermissionError):
            ReportView(self.root, self.app)
