"""Các thành phần biểu mẫu và bảng dùng chung."""

from datetime import date
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkcalendar import DateEntry
from PIL import Image, ImageDraw, ImageTk


BG, NAVY, BLUE, INK, MUTED = "#F4F7FB", "#102F3A", "#087E8B", "#173542", "#607786"


STATUS = {"open": "Mở bán", "closed": "Đóng bán", "cancelled": "Đã hủy", "confirmed": "Đã xác nhận"}


def money(value):
    return f"{value:,.0f} đ".replace(",", ".") if value is not None else "Chưa có giá"


def error_text(exc):
    if isinstance(exc, KeyError):
        return f"Thiếu mã hoặc trường {exc}. Hãy kiểm tra dữ liệu."
    message = str(exc)
    if isinstance(exc, ValueError):
        if message.startswith("invalid literal for int()"):
            return "Trường số cần nhập số nguyên, ví dụ 750000."
        if message.startswith(("Invalid isoformat string", "time data", "unconverted data remains")):
            return "Hãy kiểm tra định dạng ngày, tháng hoặc giờ theo nhãn của trường."
    return message


def button(parent, title, command, primary=False):
    if not hasattr(parent, "action_area"):
        parent.action_area = ttk.Frame(parent)
        parent.action_area.pack(fill="x", expand=True)
        parent.action_buttons = []

        def reflow(event=None):
            area = parent.action_area
            available = max(area.winfo_width(), 180)
            x, row, col = 0, 0, 0
            for widget in parent.action_buttons:
                width = widget.winfo_reqwidth() + 8
                if x and x + width > available:
                    row, col, x = row + 1, 0, 0
                widget.grid(row=row, column=col, sticky="w", padx=(0, 8), pady=4)
                x, col = x + width, col + 1

        parent.action_area.bind("<Configure>", reflow)
        parent.reflow_actions = reflow
    danger = any(word in title for word in ("Xóa", "Hủy đợt", "Từ chối"))
    style = "Primary.TButton" if primary else "Danger.TButton" if danger else "TButton"
    widget = ttk.Button(parent.action_area, text=title, command=command, style=style)
    parent.action_buttons.append(widget)
    parent.action_area.after_idle(parent.reflow_actions)
    return widget


def navigation_icon(index, color="#B7D3D6"):
    """Render crisp small navigation glyphs with retained ImageTk references."""
    image = Image.new("RGBA", (72, 72), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    if index == 0:
        for x, y in ((12, 12), (42, 12), (12, 42), (42, 42)):
            draw.rounded_rectangle((x, y, x + 19, y + 19), radius=4, outline=color, width=4)
    elif index in (1, 2, 3):
        draw.rounded_rectangle((12, 17, 60, 61), radius=6, outline=color, width=4)
        draw.line((12, 30, 60, 30), fill=color, width=4)
        for y in (40, 50):
            draw.line((23, y, 49, y), fill=color, width=3)
        if index == 3:
            draw.line((23, 10, 23, 23), fill=color, width=4)
            draw.line((49, 10, 49, 23), fill=color, width=4)
    elif index == 6:
        for x, y in ((16, 42), (32, 28), (48, 14)):
            draw.rounded_rectangle((x, y, x + 9, 60), radius=2, fill=color)
    elif index == 7:
        draw.ellipse((25, 10, 47, 32), outline=color, width=4)
        draw.arc((13, 31, 59, 76), 180, 360, fill=color, width=4)
    else:
        draw.rounded_rectangle((17, 10, 55, 62), radius=5, outline=color, width=4)
        for y in (25, 36, 47):
            draw.line((26, y, 46, y), fill=color, width=3)
        if index == 5:
            draw.line((13, 58, 61, 13), fill=color, width=4)
    return ImageTk.PhotoImage(image.resize((22, 22), Image.Resampling.LANCZOS))


def field(parent, label, value="", kind="text", choices=None):
    row = ttk.Frame(parent)
    row.pack(fill="x", pady=5)
    if kind != "check":
        ttk.Label(row, text=label).pack(anchor="w", pady=(0, 4))
    if kind == "date":
        entry = DateEntry(row, date_pattern="yyyy-mm-dd")
        entry.set_date(value or date.today())
    elif kind == "check":
        variable = tk.BooleanVar(value=bool(value))
        entry = ttk.Checkbutton(row, text=label, variable=variable)
        entry.value = variable
        entry.get = variable.get
    elif choices == ["person", "order"]:
        names = {"person": "Theo người", "order": "Theo đơn"}
        entry = ttk.Combobox(row, values=list(names.values()), state="readonly")
        entry.set(names.get(value, "Theo người"))
        entry.get = lambda: choices[entry.current()]
    elif choices is not None:
        entry = ttk.Combobox(row, values=choices, state="normal" if kind == "editable" else "readonly")
        entry.set(value if kind == "editable" else value or (choices[0] if choices else ""))
    else:
        entry = ttk.Entry(row, show="*" if kind == "password" else "")
        entry.insert(0, str(value))
    entry.pack(fill="x")
    return entry


def header(parent, title, description):
    ttk.Label(parent, text=title, style="Title.TLabel").pack(anchor="w")
    subtitle = ttk.Label(parent, text=description, style="Muted.TLabel", wraplength=820)
    subtitle.pack(anchor="w", pady=(5, 18))

    def wrap_subtitle(event):
        subtitle.configure(wraplength=max(260, event.width - 12))

    binding = parent.bind("<Configure>", wrap_subtitle, add="+")
    subtitle.bind("<Destroy>", lambda event: parent.unbind("<Configure>", binding))
    bar = ttk.Frame(parent)
    bar.pack(fill="x", pady=(0, 12))
    return bar


def cards(parent, values):
    strip = ttk.Frame(parent)
    strip.pack(fill="x", pady=(0, 18))
    for label, value in values:
        panel = tk.Frame(
            strip, autostyle=False, bg="white", highlightbackground="#DCE4EE", highlightthickness=1
        )
        panel.pack(side="left", fill="both", expand=True, padx=(0, 12))
        tk.Frame(panel, autostyle=False, height=3, bg=BLUE).pack(fill="x")
        tk.Label(
            panel, autostyle=False, text=label, bg="white", fg=MUTED, font=("Segoe UI", 10), anchor="w"
        ).pack(fill="x", padx=16, pady=(15, 4))
        tk.Label(
            panel,
            autostyle=False,
            text=str(value),
            bg="white",
            fg=INK,
            font=("Segoe UI", 20, "bold"),
            anchor="w",
        ).pack(fill="x", padx=16, pady=(0, 15))


class DataTable(ttk.Frame):
    """Bảng cuộn hai chiều, trạng thái rỗng và chọn dòng."""

    def __init__(self, parent, columns, height=12):
        super().__init__(parent)
        self.tree = ttk.Treeview(
            self,
            columns=[key for key, _ in columns],
            show="headings",
            selectmode="browse",
            height=height,
        )
        for key, title in columns:
            self.tree.heading(key, text=title)
            self.tree.column(
                key,
                width=220
                if key in ("tour", "name", "description", "reason")
                else 170
                if key in ("date", "revenue", "cost")
                else 120,
                minwidth=90,
                anchor="e"
                if key in ("price", "total", "remaining", "capacity", "revenue", "cost")
                else "w",
            )
        self.tree.tag_configure("odd", background="#F6F9FB")
        self.tree.tag_configure("closed", foreground="#8A6019")
        self.tree.tag_configure("cancelled", foreground="#B42338")
        self.tree.tag_configure("open", foreground="#087260")
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.note = ttk.Label(self, style="Muted.TLabel")
        self.note.grid(row=2, column=0, sticky="w", pady=6)
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def fill(self, rows):
        old = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for index, (key, values) in enumerate(rows):
            tags = ["odd"] if index % 2 else []
            for status, label in STATUS.items():
                if label in values:
                    tags.append(status)
            self.tree.insert("", "end", iid=str(key), values=values, tags=tags)
        if old and self.tree.exists(old[0]):
            self.tree.selection_set(old[0])
        count = len(self.tree.get_children())
        self.note.configure(
            text=f"{count} bản ghi"
            if count
            else "Chưa có dữ liệu phù hợp. Hãy thêm mới hoặc thay đổi bộ lọc."
        )

    def selected(self):
        values = self.tree.selection()
        if not values:
            raise ValueError("Hãy chọn một dòng trong bảng.")
        return values[0]


class Dialog(tk.Toplevel):
    """Biểu mẫu cuộn, lỗi tại chỗ và thanh xác nhận cố định."""

    def __init__(self, app, title, width=720):
        super().__init__(app.root)
        self.app = app
        self.title(title)
        self.transient(app.root)
        self.geometry(
            f"{min(width, app.root.winfo_screenwidth() - 40)}x{min(650, app.root.winfo_screenheight() - 90)}"
        )
        self.minsize(560, 430)
        self.configure(bg=BG)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.canvas = tk.Canvas(self, autostyle=False, bg=BG, highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=scroll.set)
        self.body = ttk.Frame(self.canvas, padding=22)
        item = self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.body.bind(
            "<Configure>", lambda event: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.bind("<Configure>", lambda event: self.canvas.itemconfigure(item, width=event.width))
        footer = ttk.Frame(self, padding=(20, 12))
        footer.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.error = ttk.Label(footer, foreground="#B42318", wraplength=500)
        self.error.pack(anchor="w", pady=(0, 6))
        self.actions = ttk.Frame(footer)
        self.actions.pack(fill="x")
        self.save_button = button(self.actions, "Lưu thay đổi", lambda: None, True)
        button(self.actions, "Đóng", self.destroy)
        self.bind(
            "<MouseWheel>",
            lambda event: (
                self.canvas.yview_scroll(-int(event.delta / 120), "units")
                if event.widget.winfo_class() not in ("Treeview", "TCombobox", "TEntry")
                else None
            ),
        )
        self.bind("<Escape>", lambda event: self.destroy())
        self.bind("<Control-Return>", lambda event: self.save_button.invoke())
        previous_grab = self.grab_current()
        self.grab_set()

        def restore_parent(event):
            if event.widget is self and previous_grab and previous_grab.winfo_exists():
                previous_grab.grab_set()

        self.bind("<Destroy>", restore_parent)

    def commit(self, action, close=True):
        def run():
            try:
                self.error.configure(text="")
                action()
                if close:
                    self.destroy()
                    self.app.refresh()
            except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
                self.error.configure(text=error_text(exc))
                self.bell()

        self.save_button.configure(command=run)


def list_editor(parent, app, title, records, columns, specs):
    section = ttk.LabelFrame(parent, text=title, padding=10)
    section.pack(fill="x", pady=10)
    table = DataTable(section, columns, 3)
    table.pack(fill="x")

    def cell(record, key):
        value = record.get(key, "")
        if key == "unit":
            return {"person": "Theo người", "order": "Theo đơn"}.get(value, value)
        if key == "is_adult":
            return "Có" if value else ""
        return value

    def refresh():
        table.fill(
            (i, tuple(cell(record, key) for key, _ in columns)) for i, record in enumerate(records)
        )

    def edit(existing=False):
        index = int(table.selected()) if existing else None
        record = records[index] if existing else {}
        popup = Dialog(app, title, 610)
        entries = {
            key: field(popup.body, label, record.get(key, default), kind, choices)
            for key, label, kind, default, choices in specs
        }

        def save():
            values = {}
            for key, label, kind, default, choices in specs:
                raw = entries[key].get()
                values[key] = int(raw) if kind == "int" else raw
                if kind not in ("check", "int") and not str(raw).strip():
                    raise ValueError(f"{label} không được trống.")
            if existing:
                records[index] = values
            else:
                records.append(values)
            refresh()
            popup.destroy()

        popup.commit(save, False)
        popup.entries = entries
        return popup

    def remove():
        index = int(table.selected())
        if messagebox.askyesno("Xóa dòng", "Xóa dòng đang chọn?", parent=app.root):
            records.pop(index)
            refresh()

    bar = ttk.Frame(section)
    bar.pack(fill="x")
    table.add_button = button(bar, "Thêm", lambda: app.guard(lambda: edit(False)))
    button(bar, "Sửa", lambda: app.guard(lambda: edit(True)))
    button(bar, "Xóa", lambda: app.guard(remove))
    table.edit = edit
    refresh()
    return table
