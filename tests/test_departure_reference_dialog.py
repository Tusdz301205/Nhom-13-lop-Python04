"""Kiểm thử hộp tham khảo nguồn và lịch sử trên Tk thật."""
import unittest
from tkinter import ttk
from unittest.mock import patch

from published_catalog import load_published_references
from tests import test_stage3_gui as views


def descendants(w):
    for child in w.winfo_children():
        yield child
        yield from descendants(child)


class PublishedDialogTests(unittest.TestCase):
    setUp = views.AdvancedViewTests.setUp

    def test_provider_preserves_source_and_footer_at_narrow_width(self):
        view = self.app.show("Đợt khởi hành")
        data = load_published_references()
        codes = ("HN-XB2T", "PQ-2DAO", "SG-CC", "HL-AMB")
        with patch.object(view.app.service, "list_tours", return_value=[
                dict(code=code, name=code) for code in codes]):
            dialog = view.published_schedule()
        self.addCleanup(dialog.destroy)
        dialog.geometry("560x430")
        self.root.update()
        picker = next(w for w in descendants(dialog) if isinstance(w, ttk.Combobox))

        def labels(index):
            picker.current(index)
            picker.event_generate("<<ComboboxSelected>>")
            self.root.update()
            return "\n".join(str(w.cget("text")) for w in descendants(dialog)
                             if isinstance(w, ttk.Label))

        self.assertIn("1,3 m", labels(0))
        islands = labels(1)
        self.assertIn("Chưa công bố", islands)
        self.assertIn("Trẻ 4–9 tuổi 890.000 đ", islands)
        self.assertIn("Miễn phí dưới 4 tuổi", islands)
        self.assertNotIn("1–4 tuổi", islands)
        self.assertNotIn("cùng gồm trẻ 4 tuổi", islands)
        current = labels(2)
        self.assertIn("15 khách", current)
        self.assertNotIn("Trẻ 4–9 tuổi 890.000 đ", current)
        self.assertNotIn("cùng gồm trẻ 4 tuổi", current)
        self.assertIn("Liên hệ nhà cung cấp.", labels(3))
        with patch("gui.departures.webbrowser.open_new_tab", return_value=True) as open_link:
            dialog.save_button.invoke()
            open_link.assert_called_once_with(data["HL-AMB"]["url"])
        self.assertTrue(dialog.winfo_exists())
        dialog.canvas.yview_moveto(1)
        dialog.update()
        self.assertTrue(dialog.save_button.winfo_viewable())
        self.assertGreaterEqual(dialog.canvas.yview()[1], 0.99)

    def test_departure_history_keeps_zero_cost_reason_and_order(self):
        view = self.app.show("Đợt khởi hành")
        dialog = view.history({"code": "TEST", "history": [
            dict(action="settings", at="2026-12-10T09:00:00", actor="QA",
                 before={"fixed_cost": 0}, after={"fixed_cost": 100000},
                 reason="Lý do thử", orders=["TEST-ORDER"]),
        ]})
        self.addCleanup(dialog.destroy)
        texts = [str(w.cget("text")) for w in descendants(dialog) if isinstance(w, ttk.Label)]
        for content in ("Trước", "Sau", "0 đ", "100.000 đ", "Lý do: Lý do thử", "Đơn cần liên hệ: TEST-ORDER"):
            self.assertIn(content, texts)
