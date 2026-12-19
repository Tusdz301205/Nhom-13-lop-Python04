"""Selectable photo and text cards for the travel workspaces."""
import tkinter as tk
from tkinter import ttk

from gui.design import PRIMARY, SURFACE, MUTED, TEXT, BORDER, SELECTED, PALE, BACKGROUND
from gui.travel_images import image_key, travel_photo


class RecordList(ttk.Frame):
    """Vertical cards with stable selection and arrow-key navigation.

    fill accepts (key, title, subtitle, metadata) rows. photo_for optionally
    resolves a key to a tour dictionary or photo code. Existing text lists keep
    the same interface.
    """

    def __init__(self, parent, on_select=None, height=440, photo_for=None):
        super().__init__(parent)
        self.on_select = on_select
        self.on_activate = None
        self.photo_for = photo_for
        self.rows = {}
        self.cards = {}
        self._empty = None
        self._selected = None
        self._pin_selection = False
        self._reveal_job = None
        self._body_size = None
        self.canvas = tk.Canvas(self, autostyle=False, highlightthickness=1, highlightbackground=BORDER,
                                background=BACKGROUND, height=height, width=230, takefocus=True)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.body = tk.Frame(self.canvas, autostyle=False, bg=BACKGROUND)
        self.item = self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.body.bind("<Configure>", self._body_resized)
        self.canvas.bind("<Configure>", self._resize)
        self.canvas.bind("<Return>", lambda event: self.activate())
        self.canvas.bind("<space>", lambda event: self.activate())
        self.canvas.bind("<Up>", lambda event: self._move(-1))
        self.canvas.bind("<Down>", lambda event: self._move(1))
        self.canvas.bind("<Home>", lambda event: self.select(next(iter(self.rows), None)))
        self.canvas.bind("<End>", lambda event: self.select(next(reversed(self.rows), None)))
        self.canvas.bind("<FocusIn>", lambda event: self.canvas.configure(highlightthickness=1, highlightbackground=PRIMARY))
        self.canvas.bind("<FocusOut>", lambda event: self.canvas.configure(highlightthickness=1, highlightbackground=BORDER))
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.bind("<Destroy>", self._destroyed)
        self.note = ttk.Label(self, foreground=MUTED)
        self.note.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def _destroyed(self, event):
        if event.widget is self and self._reveal_job is not None:
            self.after_cancel(self._reveal_job)
            self._reveal_job = None

    def _wheel(self, event):
        self._pin_selection = False
        self.canvas.yview_scroll(-int(event.delta / 120), "units")
        return "break"

    def _body_resized(self, event):
        size = (event.width, event.height)
        if size != self._body_size:
            self._body_size = size
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            self._queue_reveal()

    def _resize(self, event):
        self.canvas.itemconfigure(self.item, width=max(100, event.width))
        available = max(90, event.width - (106 if self.photo_for else 34))
        for card in self.cards.values():
            for label in card.text_labels:
                label.configure(wraplength=available)
        self._queue_reveal()

    def _queue_reveal(self):
        if self._reveal_job is not None:
            self.after_cancel(self._reveal_job)
        self._reveal_job = self.after_idle(self._reveal_selected)

    def _reveal_selected(self):
        self._reveal_job = None
        if self._selected not in self.cards or self.canvas.winfo_height() <= 1:
            return
        card = self.cards[self._selected]
        top, bottom = card.winfo_y(), card.winfo_y() + card.winfo_height()
        view_top = self.canvas.canvasy(0)
        view_bottom = view_top + self.canvas.winfo_height()
        total = max(1, self.body.winfo_height())
        if self._pin_selection or card.winfo_height() > self.canvas.winfo_height() or top < view_top:
            self.canvas.yview_moveto(top / total)
        elif bottom > view_bottom:
            self.canvas.yview_moveto((bottom - self.canvas.winfo_height()) / total)

    def reveal_selection(self):
        """Reveal against final row geometry after packing, reflow or filtering."""
        self.canvas.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        if self._reveal_job is not None:
            self.after_cancel(self._reveal_job)
            self._reveal_job = None
        self._reveal_selected()
        self.canvas.update_idletasks()

    @staticmethod
    def _paint(card, color):
        card.configure(bg=color)
        for child in card.winfo_children():
            accent = child is getattr(card, "accent", None)
            child.configure(bg=PRIMARY if accent and color == SELECTED else color)
            if isinstance(child, tk.Frame):
                for label in child.winfo_children():
                    label.configure(bg=color)

    def fill(self, rows, *, preferred=None):
        """Reconcile by ID and notify the detail pane once, after all edits."""
        old = self.rows
        self.rows = {str(row[0]): row[1:] for row in rows}
        for key in old.keys() - self.rows.keys():
            self.cards.pop(key).destroy()
        if self.rows and self._empty is not None:
            self._empty.destroy()
            self._empty = None
        available = max(90, self.canvas.winfo_width() - (106 if self.photo_for else 34))
        for key, (title, subtitle, metadata) in self.rows.items():
            photo = self.photo_for(key) if self.photo_for else None
            if key in self.cards:
                card = self.cards[key]
                for label, before, after in zip(card.text_labels, old[key], self.rows[key]):
                    if before != after:
                        label.configure(text=after)
                if self.photo_for and card.photo_key != image_key(photo):
                    card.photo_key = image_key(photo)
                    card.thumbnail.configure(image=travel_photo(card.thumbnail, photo, (65, 65), radius=9))
                continue
            card = tk.Frame(self.body, autostyle=False, bg=SURFACE, padx=10, pady=9,
                            highlightthickness=1, highlightbackground=BORDER, cursor="hand2")
            card.pack(fill="x", pady=(0, 6))
            self.cards[key] = card
            accent = tk.Frame(card, autostyle=False, bg=SURFACE, width=4)
            accent.place(x=-10, y=-9, height=18, relheight=1)
            card.accent = accent
            widgets = [card, accent]
            if self.photo_for:
                thumbnail = tk.Label(card, autostyle=False, bg=SURFACE, borderwidth=0)
                card.thumbnail = thumbnail
                card.photo_key = image_key(photo)
                thumbnail.configure(image=travel_photo(thumbnail, photo, (65, 65), radius=9))
                thumbnail.pack(side="left", anchor="n", padx=(0, 9))
                widgets.append(thumbnail)
            content = tk.Frame(card, autostyle=False, bg=SURFACE)
            content.pack(side="left", fill="both", expand=True)
            widgets.append(content)
            card.text_labels = []
            for text, font, color in (
                (title, ("Segoe UI", 10, "bold"), TEXT),
                (subtitle, ("Segoe UI", 9), MUTED),
                (metadata, ("Segoe UI", 9, "bold"), PRIMARY),
            ):
                label = tk.Label(content, autostyle=False, text=text, font=font, fg=color,
                                 bg=SURFACE, anchor="w", justify="left", wraplength=available)
                label.pack(fill="x", pady=(0, 2))
                widgets.append(label)
                card.text_labels.append(label)
            for widget in widgets:
                widget.bind("<Button-1>", lambda event, code=key: self.activate(code))
                widget.bind("<MouseWheel>", self._wheel)
            card.bind("<Enter>", lambda event, code=key: self._hover(code, True))
            card.bind("<Leave>", lambda event, code=key: self._hover(code, False))
        self.note.configure(text=f"{len(self.rows)} kết quả" if self.rows else "Không có kết quả phù hợp")
        if list(self.cards) != list(self.rows):
            self.cards = {key: self.cards[key] for key in self.rows}
            previous = None
            for card in reversed(self.cards.values()):
                if previous is not None:
                    card.pack_configure(before=previous)
                previous = card
        if not self.rows and self._empty is None:
            self._empty = tk.Label(self.body, autostyle=False, text="Thử từ khóa hoặc bộ lọc khác.",
                                   bg=BACKGROUND, fg=MUTED, wraplength=200, pady=24)
            self._empty.pack(fill="x")
        target = preferred if preferred in self.rows else self._selected
        if target not in self.rows:
            target = next(iter(self.rows), None)
        if target is None:
            # Views handle their own empty state after fill().
            self._selected = None
        elif target != self._selected:
            self.select(target, focus=False, align_top=True)
        elif self.on_select:
            # Non-visible fields (e.g. prices or passengers) may have changed.
            self.on_select()

    def _hover(self, key, active):
        if key != self._selected and key in self.cards:
            self._paint(self.cards[key], PALE if active else SURFACE)

    def selected(self):
        if self._selected is None:
            raise ValueError("Chọn một mục trong danh sách.")
        return self._selected

    def select(self, key, focus=True, align_top=False):
        key = str(key) if key is not None else None
        if key is not None and key not in self.rows:
            return
        previous = self._selected
        changed = key != previous
        self._selected = key
        self._pin_selection = align_top
        if changed:
            for code in (previous, key):
                if code in self.cards:
                    card = self.cards[code]
                    self._paint(card, SELECTED if code == key else SURFACE)
                    card.configure(highlightbackground=PRIMARY if code == key else BORDER)
        if focus:
            self.canvas.focus_set()
        self._queue_reveal()
        if changed and self.on_select:
            self.on_select()

    def activate(self, key=None):
        if key is not None:
            self.select(key)
        if self._selected is not None and self.on_activate is not None:
            self.on_activate()
        return "break"

    def _move(self, direction):
        keys = list(self.rows)
        if keys:
            index = keys.index(self._selected) if self._selected in keys else 0
            self.select(keys[min(max(index + direction, 0), len(keys) - 1)], align_top=True)
        return "break"
