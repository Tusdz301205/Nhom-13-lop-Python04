"""Kiểm thử lịch chọn ngày trên widget Tk thật, không cần dữ liệu vận hành."""
from datetime import date
import tkinter as tk
from tkinter import ttk
import unittest

from tkcalendar import Calendar

from gui.departures import _date_picker
from gui.widgets import add_date_picker, field
from tests.tk_workspace import create_window


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


def action(parent, text):
    return next(w for w in descendants(parent) if isinstance(w, ttk.Button) and w.cget("text") == text)


class OptionalDatePickerTests(unittest.TestCase):
    def setUp(self):
        self.root = create_window()
        self.root.update()
        self.addCleanup(self.root.destroy)
        self.form = ttk.Frame(self.root)
        self.form.pack()
        self.root.grab_set()

    def open_picker(self, value=""):
        entry = field(self.form, "Ngày thử", value)
        add_date_picker(entry)
        action(self.form, "Chọn ngày…").invoke()
        self.root.update()
        popup = next(w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel))
        calendar = next(w for w in descendants(popup) if isinstance(w, Calendar))
        return entry, popup, calendar

    def test_blank_stays_blank_and_close_restores_the_parent_grab(self):
        entry, popup, _ = self.open_picker()
        self.assertTrue(action(popup, "Dùng ngày này").instate(["disabled"]))
        self.assertEqual(entry.get(), "")
        action(popup, "Đóng").invoke()
        self.assertFalse(popup.winfo_exists())
        self.assertEqual(entry.get(), "")
        self.assertEqual(self.root.grab_current(), self.root)

    def test_chosen_leap_day_is_committed_as_iso_only_on_confirm(self):
        entry, popup, calendar = self.open_picker("2000-02-28")
        picked = []
        entry.bind("<<DatePicked>>", lambda event: picked.append(event.widget.get()))
        self.assertEqual(calendar.selection_get(), date(2000, 2, 28))
        calendar.selection_set(date(2000, 2, 29))
        calendar.event_generate("<<CalendarSelected>>")
        self.root.update()
        self.assertEqual(entry.get(), "2000-02-28")
        action(popup, "Dùng ngày này").invoke()
        self.assertEqual(entry.get(), "2000-02-29")
        self.root.update()
        self.assertEqual(picked, ["2000-02-29"])

    def test_year_jump_requires_a_selection_and_invalid_year_keeps_the_entry(self):
        entry, popup, calendar = self.open_picker("2026-12-20")
        year = next(w for w in descendants(popup) if isinstance(w, ttk.Spinbox))
        year.set("0")
        action(popup, "Đi").invoke()
        self.assertEqual(calendar.get_displayed_month(), (12, 2026))
        self.assertEqual(entry.get(), "2026-12-20")
        year.set("1992")
        action(popup, "Đi").invoke()
        self.assertEqual(calendar.get_displayed_month(), (12, 1992))
        self.assertTrue(action(popup, "Dùng ngày này").instate(["disabled"]))
        action(popup, "Đóng").invoke()
        self.assertEqual(entry.get(), "2026-12-20")

    def test_outside_month_days_do_not_overflow_the_calendar(self):
        entry, popup, calendar = self.open_picker("9999-12-31")
        self.assertEqual(calendar.selection_get(), date.max)
        action(popup, "Đóng").invoke()
        self.assertEqual(entry.get(), "9999-12-31")

    def test_departure_date_displays_full_year_and_preserves_the_iso_value(self):
        entry = _date_picker(field(self.form, "Ngày khởi hành", date(2026, 12, 20), kind="date"))
        self.assertEqual(entry.get(), "20/12/2026")
        self.assertEqual(entry.get_date().isoformat(), "2026-12-20")
        entry.pack()
        self.root.update()
        entry.drop_down()
        self.root.update()
        from tkinter import font
        for label in entry._calendar._week_days:
            self.assertGreaterEqual(label.winfo_width(),
                                    font.Font(root=self.root, font=label.cget("font")).measure(label.cget("text")))
