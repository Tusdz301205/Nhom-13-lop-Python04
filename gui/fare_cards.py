"""Thẻ minh họa bảng giá vé của tour; không thay đổi dữ liệu hay cách tính vé."""
import tkinter as tk
from tkinter import ttk

from gui.design import BODY_FONT, BORDER, MUTED, PALE, PRIMARY, SELECTED, SURFACE
from gui.widgets import money
from models.pricing import age_band_label


def _group_name(band, has_flag):
    low, high = band["min_age"], band["max_age"]
    if band.get("is_adult") or (not has_flag and low <= 18 <= high):
        return "Người lớn", "adult"
    if high <= 4:
        return "Trẻ nhỏ", "baby"
    if high < 18:
        return "Trẻ em", "child"
    return "Nhóm tuổi", "other"


def _icon(parent, kind, background=PALE):
    # Vector đơn sắc: không phụ thuộc emoji/font trên từng máy Windows.
    size = max(24, round(parent.winfo_fpixels("20p")))
    cv = tk.Canvas(parent, width=size, height=size, bg=background, autostyle=False,
                   highlightthickness=0, borderwidth=0)
    cv.create_oval(1, 1, 27, 27, fill=SELECTED, outline="")
    stroke = max(1.5, size / 18)
    if kind == "baby":  # xe nôi
        cv.create_arc(6, 5, 21, 20, start=180, extent=180, fill=PRIMARY, outline="")
        cv.create_arc(6, 5, 20, 19, start=90, extent=90, fill=PRIMARY, outline="")
        cv.create_line(20, 13, 22, 9, 24, 9, fill=PRIMARY, width=stroke)
        for x in (10, 17):
            cv.create_oval(x-1.5, 20, x+1.5, 23, fill=PRIMARY, outline="")
    elif kind in ("child", "adult"):  # người nhỏ / người lớn
        cv.create_oval(10, 6, 18, 14, outline=PRIMARY, width=stroke)
        if kind == "child":
            cv.create_line(10, 8, 13, 6, 15, 8, fill=PRIMARY, width=stroke)
            cv.create_arc(8, 15, 20, 24, start=0, extent=180, style="arc", outline=PRIMARY, width=stroke)
        else:
            cv.create_line(5, 22, 7, 18, 11, 16, 14, 19, 17, 16, 21, 18, 23, 22,
                           fill=PRIMARY, width=stroke, joinstyle="round")
    else:
        cv.create_rectangle(7, 9, 21, 19, outline=PRIMARY, width=stroke)
        cv.create_line(16, 10, 16, 18, fill=PRIMARY, dash=(2, 2))
    cv.scale("all", 0, 0, size / 28, size / 28)
    return cv


class FareCards(tk.Frame):
    """Tối đa ba cột; dùng bề rộng thực của tab, không dựa vào cỡ màn hình."""
    def __init__(self, parent, bands):
        super().__init__(parent, bg=SURFACE, autostyle=False)
        self.cards = []
        self._columns = 0
        self._gap = max(4, round(self.winfo_fpixels("4p")))
        self._min_width = 1
        has_flag = any(b.get("is_adult") is True for b in bands)
        for band in sorted(bands, key=lambda b: b["min_age"]):
            title, kind = _group_name(band, has_flag)
            fill = SELECTED if kind == "adult" else PALE
            pad = max(7, round(self.winfo_fpixels("6p")))
            card = tk.Frame(self, bg=fill, highlightbackground=PRIMARY if kind == "adult" else BORDER,
                            highlightthickness=1,
                            padx=pad, pady=pad, autostyle=False)
            card.columnconfigure(0, weight=1)
            card.rowconfigure(2, weight=1)
            icon = _icon(card, kind, fill)
            icon.grid(row=0, column=0, sticky="w", pady=(0, 3))

            def label(text, color, size, bold=False):
                return ttk.Label(card, style="Paper.TLabel", text=text, foreground=color, background=fill,
                                 font=(BODY_FONT, size, "bold" if bold else "normal"),
                                 anchor="w", justify="left")

            heading = label(title, PRIMARY, 10, True)
            age = label(age_band_label(bands, band), MUTED, 9)
            price = label("Miễn phí" if band["price"] == 0 else money(band["price"]), PRIMARY, 13, True)
            heading.grid(row=1, column=0, sticky="w")
            age.grid(row=2, column=0, sticky="nw", pady=(1, 6))
            price.grid(row=3, column=0, sticky="sw")
            unit = label("Giá vé / khách", MUTED, 9)
            unit.grid(row=4, column=0, sticky="w", pady=(4, 0))
            self._min_width = max(self._min_width,
                                  max(heading.winfo_reqwidth(), price.winfo_reqwidth()) + 2 * (pad + 1))
            self.cards.append((card, heading, age, price, pad))
        self.bind("<Configure>", lambda event: self.arrange(event.width))
        self.arrange(3 * (self._min_width + self._gap))

    def arrange(self, width):
        gap = self._gap
        columns = min(len(self.cards), 3, max(1, (width + gap) // (self._min_width + gap)))
        if not columns:
            return
        if columns != self._columns:
            for col in range(3):
                self.columnconfigure(col, weight=int(col < columns), uniform="fares" if col < columns else "")
            for index, (card, *_) in enumerate(self.cards):
                row, col = divmod(index, columns)
                card.grid(row=row, column=col, sticky="nsew", padx=(0, gap if col < columns-1 else 0),
                          pady=(gap if row else 0, 0))
            self._columns = columns
        available = (width - (columns - 1) * gap) // columns
        for _card, heading, age, price, pad in self.cards:
            wrap = max(36, available - 2 * (pad + 1) - gap)
            for label in (heading, age, price):
                if str(label.cget("wraplength")) != str(wrap):
                    label.configure(wraplength=wrap)
