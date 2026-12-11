"""Kiểm thử thẻ giá bằng Tk trên kho danh mục riêng, không dùng data/."""
import tempfile
import unittest
from pathlib import Path
from tkinter import ttk

from auth import Session
from gui.app import MainWindow
from gui.design import install_theme
from gui.fare_cards import FareCards
from gui.widgets import money
from published_catalog import open_tour_store
from service import TourService
from tests.tk_workspace import create_window


class FareCardTests(unittest.TestCase):
    def setUp(self):
        self.root = create_window()
        self.addCleanup(self.root.destroy)
        install_theme(self.root)

    def test_published_policy_from_tour_tab(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name)
        session = Session(path / "accounts.json")
        session.setup_admin("TourAdmin", "test-password")
        session.login("TourAdmin", "test-password")
        service = TourService(open_tour_store(path), session)
        original = service.store.read()
        app = MainWindow(self.root, service, session)
        app.home()
        view = app.show("Quản lý Tour")
        self.root.geometry("1280x820")
        self.root.update()
        tour = next(t for t in service.list_tours() if any(b["min_age"] == 12 and
                    b["max_age"] == 130 for b in t["price_bands"]))
        view.select_tour(tour["code"])
        view.sections.select(2)
        self.root.update()
        panel = self.root.nametowidget(view.sections.select())
        board = next(w for w in panel.winfo_children() if isinstance(w, FareCards))
        expected = [money(b["price"]) if b["price"] else "Miễn phí"
                    for b in sorted(tour["price_bands"], key=lambda b: b["min_age"])]
        self.assertEqual([c[1].cget("text") for c in board.cards], ["Trẻ nhỏ", "Trẻ em", "Người lớn"])
        self.assertEqual([c[2].cget("text") for c in board.cards],
                         ["0–4 tuổi", "5–11 tuổi", "Từ 12 tuổi trở lên"])
        self.assertEqual([c[3].cget("text") for c in board.cards], expected)
        self.assertEqual(len({c[0].winfo_y() for c in board.cards}), 1)
        self.assertIn("Miễn phí", expected)
        for size in ("940x600", "1280x820"):
            self.root.geometry(size)
            self.root.update()
            view.select_tour(tour["code"])
            view.sections.select(2)
            self.root.update()
            panel = self.root.nametowidget(view.sections.select())
            board = next(w for w in panel.winfo_children() if isinstance(w, FareCards))
            self.assertTrue(board.winfo_ismapped())
            for card, heading, age, price, _ in board.cards:
                for widget in (heading, age, price):
                    self.assertTrue(widget.winfo_ismapped())
                    self.assertLessEqual(widget.winfo_x() + widget.winfo_reqwidth(), card.winfo_width())
            labels = [w for w in panel.winfo_children() if isinstance(w, ttk.Label)]
            services = next(w for w in labels if w.cget("text") == "Dịch vụ bổ sung")
            self.assertGreaterEqual(services.winfo_y(), board.winfo_y() + board.winfo_height())
        self.assertEqual(service.store.read(), original)

    def test_custom_bands_and_narrow_to_wide_reflow(self):
        self.root.geometry("700x600")
        bands = [{"min_age": lower, "max_age": upper, "price": 0 if lower == 0 else 750000,
                  "is_adult": lower == 18} for lower, upper in ((18, 59), (60, 100), (0, 4), (5, 17))]
        board = FareCards(self.root, bands)
        board.pack(fill="x")
        for width, expected_columns in ((700, 3), (165, 1), (700, 3)):
            self.root.geometry(f"{width}x650")
            self.root.update()
            self.assertEqual(len({c[0].winfo_x() for c in board.cards}), expected_columns)
            self.assertEqual(len(board.cards), len(bands))
            self.assertEqual(board.cards[2][2].cget("text"), "18–59 tuổi")
            self.assertEqual(board.cards[3][2].cget("text"), "60–100 tuổi")
            for card, title, age, price, _ in board.cards:
                for label in (title, age, price):
                    self.assertLessEqual(label.winfo_x() + label.winfo_reqwidth(), card.winfo_width())
