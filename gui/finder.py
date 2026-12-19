"""Tra cứu theo quyền của phiên hiện tại, chỉ giữ chỉ mục trong lúc hộp tìm đang mở."""

from dataclasses import dataclass
from datetime import datetime
import tkinter as tk
from tkinter import ttk
from unicodedata import combining, normalize

from gui.design import BODY_FONT, MUTED, SURFACE, TEXT
from gui.widgets import STATUS, money


def fold(text):
    text = normalize("NFD", text.casefold().replace("đ", "d"))
    return "".join(char for char in text if not combining(char))


@dataclass(frozen=True)
class Result:
    route: str
    code: str
    kind: str
    title: str
    detail: str
    keys: str = ""

    def index(self):
        return fold(" ".join((self.code, self.kind, self.title, self.detail, self.keys)))


def records(app):
    for route, (group, label) in app.locations.items():
        yield Result(route, "", "Màn hình", label, group, route)
    for tour in app.service.list_tours():
        state = "Hoạt động" if tour["active"] else "Tạm ngừng"
        yield Result("Quản lý Tour", tour["code"], "Tour", tour["name"],
                     f"{tour['destination']} · {state}")
    for trip in app.service.search():
        when = datetime.fromisoformat(trip["starts_at"])
        yield Result("Đợt khởi hành", trip["code"], "Chuyến", trip["tour_name"],
                     f"{when:%d/%m/%Y %H:%M} · {trip['operational_label']}",
                     f"{trip['destination']} {trip['tour_code']} {when:%Y-%m-%d} {money(trip['price'])}")
    for order in app.service.list_bookings():
        contact = order["contact"]
        state = ("Chờ duyệt hủy" if order["cancel_request"] else
                 "Chờ duyệt giảm" if order.get("reduction_request") else
                 STATUS.get(order["status"], order["status"]))
        yield Result("Đơn đăng ký", order["code"], "Đơn", contact["name"],
                     f"{order['departure_code']} · {state}", contact["phone"])


class Finder(tk.Toplevel):
    """Mở hồ sơ từ một kết quả mà không ghi dữ liệu hay tự bỏ bản nháp."""

    def __init__(self, app):
        self.app = app
        self.entries = [(item, item.index()) for item in records(app)]
        super().__init__(app.root)
        self.title("Tìm nhanh  ·  TourDesk")
        self.transient(app.root)
        self.minsize(660, 380)
        self.configure(background=SURFACE)
        width = min(850, max(690, app.root.winfo_width() - 110))
        height = min(520, max(410, app.root.winfo_height() - 115))
        x = app.root.winfo_rootx() + (app.root.winfo_width() - width) // 2
        y = app.root.winfo_rooty() + (app.root.winfo_height() - height) // 3
        self.geometry(f"{width}x{height}+{max(0,x)}+{max(0,y)}")
        body = ttk.Frame(self, style="Surface.TFrame", padding=(20, 16))
        body.pack(fill="both", expand=True)
        ttk.Label(body, style="Surface.TLabel", text="Tìm màn hình, tour, chuyến hoặc đơn",
                  font=(BODY_FONT, 14, "bold"), foreground=TEXT).pack(anchor="w")
        ttk.Label(body, style="Surface.TLabel", foreground=MUTED,
                  text="Nhập mã, điểm đến, ngày đi, tên hoặc số điện thoại. Có thể gõ không dấu.").pack(
                      anchor="w", pady=(2, 10))
        self.query = tk.StringVar(master=self)
        self.entry = ttk.Entry(body, textvariable=self.query, font=(BODY_FONT, 12))
        self.entry.pack(fill="x")
        bottom = ttk.Frame(body, style="Surface.TFrame")
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        self.open_button = ttk.Button(bottom, text="Mở kết quả", style="Primary.TButton", command=self.activate)
        self.open_button.pack(side="right")
        self.count = ttk.Label(bottom, style="Surface.TLabel", foreground=MUTED)
        self.count.pack(side="left")
        tree_box = ttk.Frame(body, style="Surface.TFrame")
        tree_box.pack(fill="both", expand=True, pady=(12, 0))
        self.table = ttk.Treeview(tree_box, columns=("kind", "title", "detail"),
                                  selectmode="browse", show="headings", height=6)
        for key, label, span in (("kind", "Loại", 98), ("title", "Kết quả", 295), ("detail", "Thông tin", 250)):
            self.table.heading(key, text=label, anchor="w")
            self.table.column(key, width=span, minwidth=80, stretch=key != "kind")
        scroll = ttk.Scrollbar(tree_box, command=self.table.yview)
        scroll.pack(side="right", fill="y")
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.dismiss)
        self.bind("<Escape>", lambda event: self.dismiss())
        self.entry.bind("<Down>", lambda event: self.move(1))
        self.entry.bind("<Up>", lambda event: self.move(-1))
        self.entry.bind("<Return>", self.activate)
        self.table.bind("<Return>", self.activate)
        self.table.bind("<Double-Button-1>", self.double_click)
        self.query.trace_add("write", self.filter)
        self.filter()
        self.grab_set()
        self.entry.focus_set()

    def filter(self, *_):
        query = fold(self.query.get().strip())
        words = query.split()
        # Match a person's name as a phrase. Do not join unrelated fragments
        # of menu/group labels (e.g. "Đỗ An" matching "đơn" and "quản trị").
        def matches(item, index):
            if not words:
                return not item.code
            if not item.code:
                return " ".join(words) in index
            return all(word in index for word in words)

        self.matches = [item for item, index in self.entries if matches(item, index)]
        if words:
            self.matches.sort(key=lambda r: (fold(r.code) != query, not fold(r.title).startswith(query)))
        self.table.delete(*self.table.get_children())
        for index, result in enumerate(self.matches):
            name = f"{result.code}  ·  {result.title}" if result.code else result.title
            self.table.insert("", "end", iid=str(index), values=(result.kind, name, result.detail))
        if self.matches:
            self.choose(0)
        self.open_button.configure(state="normal" if self.matches else "disabled")
        self.count.configure(text=(f"{len(self.matches)} kết quả   ·   ↑ ↓ chọn    Enter mở    Esc đóng"
                                   if self.matches else "Không tìm thấy. Thử mã hoặc tên khác."))

    def choose(self, index):
        self.table.selection_set(str(index))
        self.table.focus(str(index))
        self.table.see(str(index))

    def move(self, step):
        if self.matches:
            current = int(self.table.focus() or 0)
            self.choose(max(0, min(current + step, len(self.matches) - 1)))
        return "break"

    def double_click(self, event):
        row = self.table.identify_row(event.y)
        if row:
            self.choose(int(row))
            return self.activate()

    def dismiss(self):
        self.app.finder = None
        self.grab_release()
        self.destroy()

    def activate(self, event=None):
        if self.table.selection():
            result = self.matches[int(self.table.selection()[0])]
            self.dismiss()
            if result.code:
                self.app.guard(lambda: self.app.open_record(result.route, result.code))
            else:
                self.app.open_navigation(result.route)
        return "break"
