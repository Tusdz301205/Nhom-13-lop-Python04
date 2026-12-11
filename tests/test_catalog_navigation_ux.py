"""Bảo toàn bản nháp Tour và bộ lọc đợt trong các luồng điều hướng Tk."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from auth import Session
from demo import load_demo
from gui.catalog import InlineEditor, TourView
from gui.departures import DepartureView
from gui.design import install_theme
from service import TourService
from storage import JsonStore
from tests.tk_workspace import create_window


class CatalogNavigationTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name)
        load_demo(path)
        session = Session(path / "accounts.json")
        session.setup_admin("UXTour", "test-password")
        session.login("UXTour", "test-password")
        self.store = JsonStore(path / "tours.json")
        self.original = self.store.path.read_bytes()
        self.root = create_window()
        self.addCleanup(self.root.destroy)
        install_theme(self.root)
        self.app = SimpleNamespace(root=self.root, session=session, service=TourService(self.store, session),
                                   guard=lambda action: action())

    def test_tour_editor_is_single_and_survives_resize_or_declined_cancel(self):
        view = TourView(self.root, self.app)
        view.pack(fill="both", expand=True)
        errors = []
        with patch.object(self.root._root(), "report_callback_exception",
                          side_effect=lambda _e, msg, _tb: errors.append(str(msg))):
            self.root.geometry("1100x700")
            self.root.update()
            editor = view.edit(True)
            editor.entries["name"].delete(0, "end")
            editor.entries["name"].insert(0, "Nháp chưa lưu")
            self.assertIs(view.edit(False), editor)
            self.assertEqual(sum(isinstance(w, InlineEditor) for w in view.winfo_children()), 1)
            for width in (760, 1100, 760):
                self.root.geometry(f"{width}x600")
                self.root.update()
                self.assertFalse(view.list_header.winfo_manager())
                self.assertFalse(view.workspace.winfo_manager())
                self.assertFalse(view.panel_button.winfo_manager())
                self.assertEqual(editor.entries["name"].get(), "Nháp chưa lưu")
            with patch("gui.catalog.messagebox.askyesno", return_value=False) as ask:
                editor.cancel()
                ask.assert_called_once()
            self.assertIs(view.editor, editor)
            with patch("gui.catalog.messagebox.askyesno", return_value=True):
                editor.cancel()
            self.root.update()
            self.assertIsNone(view.editor)
            self.assertTrue(view.workspace.winfo_ismapped())
            self.assertTrue(view.list_header.winfo_ismapped())
            self.assertTrue(view.panel_button.winfo_ismapped())
            self.assertEqual(errors, [])
        self.assertEqual(self.store.path.read_bytes(), self.original)

    def test_tour_scope_visible_independent_of_filters_and_reset_keeps_criteria(self):
        view = DepartureView(self.root, self.app)
        view.pack(fill="both", expand=True)
        self.root.geometry("1000x700")
        self.root.update()
        view.filters["destination"].insert(0, "Huế")
        view.filters["min_price"].insert(0, "1")
        view.only_seats.set(True)
        view.select_tour("T-HUE")
        self.root.update()
        self.assertTrue(view.records)
        self.assertTrue(view.tour_scope.winfo_ismapped())
        self.assertIn("T-HUE", view.scope_label.cget("text"))
        self.assertIn("Huế", view.scope_label.cget("text"))
        self.assertFalse(view.filters_area.winfo_manager())
        view.focus_filters()
        self.assertTrue(view.filters_area.winfo_manager())
        view.scope_reset.invoke()
        self.root.update()
        self.assertIsNone(view.filter_tour_code)
        self.assertFalse(view.tour_scope.winfo_manager())
        self.assertEqual(view.filters["destination"].get(), "Huế")
        self.assertEqual(view.filters["min_price"].get(), "1")
        self.assertTrue(view.only_seats.get())
        self.assertEqual(self.store.path.read_bytes(), self.original)

    def test_refusing_to_discard_capacity_draft_keeps_tour_scope_and_form(self):
        view = DepartureView(self.root, self.app)
        view.pack(fill="both", expand=True)
        self.root.update()
        view.select_tour("T-HUE")
        draft = view.capacity()
        draft.entries["reason"].insert(0, "Nháp sức chứa")
        with patch("gui.departures.messagebox.askyesno", return_value=False) as ask:
            view.scope_reset.invoke()
            ask.assert_called_once()
        self.assertEqual(view.filter_tour_code, "T-HUE")
        self.assertIs(view.draft, draft)
        self.assertEqual(draft.entries["reason"].get(), "Nháp sức chứa")
        self.assertTrue(view.tour_scope.winfo_manager())
        self.assertEqual(self.store.path.read_bytes(), self.original)
