"""Các thành phần biểu mẫu và bảng dùng chung."""

from datetime import date
import tkinter as tk
from tkinter import font, ttk
from tkinter import messagebox
from tkcalendar import Calendar, DateEntry
from PIL import Image, ImageDraw, ImageTk


from gui.design import (
    BACKGROUND as BG, NAV_BG as NAVY, PRIMARY as BLUE, TEXT as INK,
    MUTED, BORDER, SURFACE, SELECTED, BODY_FONT, SECONDARY, DANGER, WARNING, SUCCESS, PALE,
)

STATUS = {"open": "Mở bán", "closed": "Đóng bán", "cancelled": "Đã hủy", "confirmed": "Đã xác nhận"}
QUARTER_HOURS = tuple(f"{hour:02d}:{minute:02d}" for hour in range(24) for minute in (0, 15, 30, 45))


def money(value):
    return f"{value:,.0f} đ".replace(",", ".") if value is not None else "Chưa có giá"


def departure_summary(row):
    """Phân biệt ghế chưa có người với chỗ thực sự còn nhận đăng ký."""
    status = row["operational_label"]
    if row["bookable"]:
        return f"{status}  ·  Còn {row['remaining']}/{row['capacity']} chỗ"
    return f"{status}  ·  {row['capacity'] - row['remaining']}/{row['capacity']} khách"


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


def wrapped_label(parent, text, **options):
    """Label with text reflow determined by the actual panel width."""
    if parent.cget("style") in ("Surface.TFrame", "Card.TFrame"):
        options.setdefault("background", SURFACE)
    label = ttk.Label(parent, text=text, wraplength=235, justify="left", **options)
    label.pack(fill="x", pady=4)
    label.bind("<Configure>", lambda e: label.configure(wraplength=max(90, e.width - 4)))
    return label


def button(parent, title, command, primary=False):
    if not hasattr(parent, "action_area"):
        parent.action_area = ttk.Frame(parent, style=parent.cget("style"))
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
    parent.reflow_actions()
    return widget


def navigation_icon(index, color="#CEE3F3", size=20, background=None):
    """Các biểu tượng nét mảnh được vẽ tại chỗ, không phụ thuộc phông biểu tượng."""
    image = Image.new("RGBA", (96, 96))
    draw = ImageDraw.Draw(image)

    def stroke(*points):
        draw.line(points, fill=color, width=7, joint="curve")

    def ring(x, y, radius):
        draw.ellipse((x-radius, y-radius, x+radius, y+radius), outline=color, width=7)

    if index == 0:
        for x, y in ((11, 11), (54, 11), (11, 54), (54, 54)):
            draw.rounded_rectangle((x, y, x+30, y+30), 8, outline=color, width=7)
    elif index == 1:
        stroke(10, 23, 35, 11, 61, 23, 86, 11, 86, 73, 61, 85, 35, 73, 10, 85, 10, 21)
        stroke(35, 11, 35, 74)
        stroke(61, 22, 61, 85)
    elif index == 2:
        ring(21, 74, 12)
        ring(74, 21, 12)
        stroke(32, 74, 68, 74, 77, 68, 77, 55, 70, 48, 26, 48, 18, 40, 18, 28, 26, 21, 62, 21)
    elif index == 3:
        draw.rounded_rectangle((10, 18, 86, 86), 12, outline=color, width=7)
        stroke(13, 39, 83, 39)
        for x in (30, 66):
            stroke(x, 7, x, 29)
        for x in (31, 48, 65):
            stroke(x, 56, x, 65)
    elif index == 4:
        draw.rounded_rectangle((16, 11, 80, 85), 11, outline=color, width=7)
        for y in (32, 49, 66):
            stroke(31, y, 49 if y == 66 else 65, y)
    elif index == 5:
        draw.arc((10, 10, 86, 86), 185, 506, fill=color, width=7)
        stroke(9, 17, 9, 41, 33, 41)
        stroke(48, 25, 48, 49, 65, 60)
    elif index == 6:
        for x, y in ((12, 51), (41, 12), (70, 32)):
            draw.rounded_rectangle((x, y, x+15, 82), 6, fill=color)
    elif index == 7:
        ring(48, 29, 20)
        draw.arc((13, 56, 83, 114), 180, 360, fill=color, width=7)
    elif index == 8:
        ring(32, 30, 18)
        draw.arc((6, 57, 58, 108), 180, 360, fill=color, width=7)
        stroke(73, 29, 73, 64)
        stroke(55, 47, 91, 47)
    elif index == 9:
        ring(39, 39, 29)
        stroke(59, 59, 85, 85)
    elif index == 10:
        draw.rounded_rectangle((1, 1, 94, 94), 27, fill="#10A18F")
        draw.polygon((12, 53, 79, 17, 54, 83, 41, 59, 65, 33, 34, 55), fill=SURFACE)
        draw.polygon((34, 59, 34, 74, 43, 65), fill="#ACF3E5")
    elif index == 11:
        stroke(49, 13, 13, 13, 13, 83, 49, 83)
        stroke(39, 48, 86, 48)
        stroke(64, 26, 86, 48, 64, 70)
    elif index == 12:
        stroke(48, 16, 16, 48, 48, 80)
        stroke(16, 48, 86, 48)
    if background:
        # Tách nền để giữ khoảng thở quanh nét vẽ.
        small = image.resize((52, 52), Image.Resampling.LANCZOS)
        image = Image.new("RGBA", (96, 96))
        ImageDraw.Draw(image).rounded_rectangle((0, 0, 95, 95), 27, fill=background)
        image.alpha_composite(small, (22, 22))
    return ImageTk.PhotoImage(image.resize((size, size), Image.Resampling.LANCZOS))


class BirthDateEntry(DateEntry):
    """Ngày sinh phải được nhập hoặc xác nhận, kể cả khi chọn hôm nay."""

    def __init__(self, parent):
        super().__init__(parent, date_pattern="yyyy-mm-dd")
        self.configure(validate="none")
        self.delete(0, "end")
        self.bind("<Alt-Down>", lambda _: self.drop_down())

    def drop_down(self):
        # Lịch gốc tự thay giá trị trống ngay khi mở. Lịch có nút đồng ý
        # cho phép chọn năm nhanh và hủy mà không đổi thông tin hành khách.
        _pick_date(self)
        return "break"

    def get_date(self):
        return date.fromisoformat(self.get().strip())


def field(parent, label, value="", kind="text", choices=None):
    surface = parent.cget("style") in ("Surface.TFrame", "Card.TFrame")
    row = ttk.Frame(parent, style="Surface.TFrame" if surface else "TFrame")
    row.pack(fill="x", pady=5)
    if kind != "check":
        ttk.Label(row, text=label, style="Surface.TLabel" if surface else "TLabel").pack(anchor="w", pady=(0, 4))
    if kind == "birth":
        entry = BirthDateEntry(row)
    elif kind == "date":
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


def add_date_picker(entry):
    """Thêm lịch cho ô ISO, chỉ thay nội dung khi người dùng xác nhận."""
    entry.pack_configure(side="left", fill="x", expand=True)
    ttk.Button(entry.master, text="Chọn ngày…", command=lambda: _pick_date(entry)).pack(side="right", padx=(6, 0))
    return entry


def _pick_date(entry):
    try:
        selected = date.fromisoformat(entry.get().strip())
    except ValueError:
        selected = None
    shown = selected or date.today()
    owner = entry.winfo_toplevel()
    previous_grab = owner.grab_current()
    popup = tk.Toplevel(owner)
    popup.title("Chọn ngày")
    popup.transient(owner)
    popup.resizable(False, False)
    popup.minsize(370, 340)
    panel = ttk.Frame(popup, padding=12)
    panel.pack(fill="both", expand=True)
    tools = ttk.Frame(panel)
    tools.pack(fill="x", pady=(0, 6))
    ttk.Label(tools, text="Đến năm").pack(side="left", padx=(0, 6))
    year = ttk.Spinbox(tools, from_=1, to=9999, width=7)
    year.set(str(shown.year))
    year.pack(side="left")
    notice = ttk.Label(panel, style="Muted.TLabel")
    calendar = Calendar(panel, selectmode="day", locale="vi_VN", showweeknumbers=False,
                        showothermonthdays=False, mindate=date.min, maxdate=date.max,
                        year=shown.year, month=shown.month, day=shown.day)
    calendar.pack(fill="both", expand=True)
    if selected is None:
        calendar.selection_clear()
    notice.pack(fill="x", pady=6)
    actions = ttk.Frame(panel)
    actions.pack(fill="x")

    def confirm():
        value = calendar.selection_get()
        if value is not None:
            entry.delete(0, "end")
            entry.insert(0, value.isoformat())
            popup.destroy()
            entry.event_generate("<<DatePicked>>", when="tail")

    accept = ttk.Button(actions, text="Dùng ngày này", command=confirm, style="Primary.TButton")
    accept.pack(side="right")
    ttk.Button(actions, text="Đóng", command=popup.destroy).pack(side="right", padx=(0, 6))

    def update_choice(event=None):
        available = calendar.selection_get() is not None
        notice.configure(text="" if available else "Chọn một ngày trên lịch.")
        accept.configure(state="normal" if available else "disabled")

    def jump_to_year(event=None):
        try:
            month, _ = calendar.get_displayed_month()
            target = date(int(year.get()), month, 1)
        except ValueError:
            notice.configure(text="Nhập năm từ 1 đến 9999.")
        else:
            calendar.selection_clear()
            calendar.see(target)
            update_choice()
        return "break"

    ttk.Button(tools, text="Đi", command=jump_to_year).pack(side="left", padx=(6, 0))
    year.bind("<Return>", jump_to_year)
    calendar.bind("<<CalendarSelected>>", update_choice)
    popup.bind("<Escape>", lambda event: popup.destroy())

    def restore_parent(event):
        if event.widget is popup:
            if previous_grab and previous_grab.winfo_exists():
                previous_grab.grab_set()
            if entry.winfo_exists():
                entry.focus_set()

    popup.bind("<Destroy>", restore_parent)
    update_choice()
    popup.grab_set()
    year.focus_set()



def header(parent, title, description):
    title_label = ttk.Label(parent, text=title, style="Title.TLabel", justify="left")
    title_label.pack(anchor="w")
    subtitle = ttk.Label(parent, text=description, style="Muted.TLabel", wraplength=820)
    subtitle.pack(anchor="w", pady=(2, 8))

    def wrap_subtitle(event):
        title_label.configure(wraplength=max(260, event.width - 12))
        subtitle.configure(wraplength=max(260, event.width - 12))

    binding = parent.bind("<Configure>", wrap_subtitle, add="+")
    subtitle.bind("<Destroy>", lambda event: parent.unbind("<Configure>", binding))
    bar = ttk.Frame(parent)
    bar.pack(fill="x", pady=(0, 12))
    return bar


def cards(parent, values):
    """Resize metric cards as a group and keep long monetary figures readable."""
    strip = ttk.Frame(parent)
    strip.pack(fill="x", pady=(0, 12))
    items = []
    for label, value, *details in values:
        panel = ttk.Frame(strip, style="Card.TFrame", padding=(12, 8))
        heading = ttk.Frame(panel, style="Surface.TFrame")
        heading.pack(fill="x")
        if len(details) > 1:
            icon = navigation_icon(details[1], BLUE, 26, SELECTED)
            symbol = ttk.Label(heading, image=icon, style="Surface.TLabel")
            symbol.image = icon
            symbol.pack(side="left", padx=(0, 4))
        ttk.Label(heading, text=label, style="Surface.TLabel", foreground=MUTED).pack(side="left")
        number = ttk.Label(panel, text=str(value), style="SurfaceTitle.TLabel",
                           font=(BODY_FONT, 14 if len(str(value)) > 10 else 20, "bold"))
        number.pack(anchor="w")
        caption = None
        if details:
            caption = ttk.Label(panel, text=details[0], style="Surface.TLabel", foreground=MUTED,
                      font=(BODY_FONT, 9))
            caption.pack(anchor="w")
        items.append((panel, heading, number, caption))
    last_columns = [0]

    def layout(width):
        columns = len(items) if width >= 850 else min(2, len(items))
        if columns == last_columns[0] or not columns:
            return
        last_columns[0] = columns
        for index, (panel, heading, number, caption) in enumerate(items):
            strip.columnconfigure(index, weight=int(index < columns), uniform="kpi" if index < columns else "")
            # Compact cards keep the label and figure on one row.
            heading.pack_forget()
            number.pack_forget()
            if caption is not None:
                caption.pack_forget()
            if columns < len(items):
                number.pack(side="right", padx=(6, 0))
                heading.pack(anchor="w", fill="x")
            else:
                heading.pack(fill="x")
                number.pack(after=heading, anchor="w")
            if caption is not None:
                caption.pack(anchor="w")
            row, column = divmod(index, columns)
            panel.grid(row=row, column=column, sticky="nsew",
                       padx=(0, 8 if column < columns - 1 else 0), pady=(0, 6))

    layout(900)
    strip.bind("<Configure>", lambda event: layout(event.width))
    return strip


def reveal_focus(canvas, event):
    """Cuộn vừa đủ để thấy ô nhập đang nhận focus, kể cả trong dialog."""
    widget = event.widget
    if not str(widget).startswith(str(canvas) + "."):
        return

    def reveal():
        if not widget.winfo_exists() or not widget.winfo_ismapped() or not canvas.winfo_exists():
            return
        height = canvas.winfo_height()
        box = canvas.bbox("all")
        if not box or box[3] <= height:
            return
        offset = widget.winfo_rooty() - canvas.winfo_rooty()
        bottom = offset + widget.winfo_height()
        if offset < 0 or bottom > height:
            # Với bảng lớn hơn viewport, giữ phần đầu và để bảng tự cuộn.
            delta = offset - 8 if offset < 0 or widget.winfo_height() >= height else bottom - height + 8
            canvas.yview_moveto((canvas.canvasy(0) + delta) / max(1, box[3]))

    canvas.after_idle(reveal)


class DataTable(ttk.Frame):
    """Bảng cuộn hai chiều, trạng thái rỗng và chọn dòng."""

    def __init__(self, parent, columns, height=12, *, empty_text="Chưa có bản ghi để hiển thị."):
        super().__init__(parent)
        self.empty_text = empty_text
        self.tree = ttk.Treeview(
            self,
            columns=[key for key, _ in columns],
            show="headings",
            selectmode="browse",
            height=height,
        )
        heading_font = font.Font(root=self.tree, font=ttk.Style(self.tree).lookup("Treeview.Heading", "font")
                                 or (BODY_FONT, 10, "bold"))
        for key, title in columns:
            numeric = key in ("price", "total", "remaining", "capacity", "revenue", "cost",
                              "sold", "booked", "available", "occupancy", "amount", "quantity",
                              "score", "rate", "count", "age")
            self.tree.heading(key, text=title, anchor="e" if numeric else "w")
            self.tree.column(
                key,
                width=220
                if key in ("tour", "name", "description", "reason")
                else 170
                if key in ("date", "revenue", "cost")
                else 120,
                minwidth=max(62, heading_font.measure(title) + 26),
                anchor="e" if numeric else "w",
            )
        self.tree.tag_configure("odd", background=PALE)
        self.tree.tag_configure("closed", foreground=WARNING)
        self.tree.tag_configure("cancelled", foreground=DANGER)
        self.tree.tag_configure("open", foreground=SUCCESS)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.note = ttk.Label(self, style="Muted.TLabel", wraplength=360, justify="left")
        self.note.grid(row=2, column=0, sticky="ew", pady=6)
        self.note.bind("<Configure>", lambda event: self.note.configure(wraplength=max(100, event.width - 6)))
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def fill(self, rows):
        existing = set(self.tree.get_children())
        order = []
        for index, (key, values) in enumerate(rows):
            iid = str(key)
            order.append(iid)
            tags = ["odd"] if index % 2 else []
            for status, label in STATUS.items():
                if label in values:
                    tags.append(status)
            if iid in existing:
                existing.remove(iid)
                self.tree.item(iid, values=values, tags=tags)
            else:
                self.tree.insert("", "end", iid=iid, values=values, tags=tags)
        if existing:
            self.tree.delete(*existing)
        if tuple(order) != self.tree.get_children():
            self.tree.set_children("", *order)
        count = len(order)
        self.note.configure(
            text=f"{count} bản ghi"
            if count
            else self.empty_text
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
        previous_grab = self.grab_current()
        owner = previous_grab.winfo_toplevel() if previous_grab else app.root
        previous_focus = owner.focus_get()
        self.transient(owner)
        self._draft_fields = ()
        self._extra_changes = None
        width = min(width, owner.winfo_screenwidth() - 40)
        height = min(650, owner.winfo_screenheight() - 90)
        x = max(0, min(owner.winfo_screenwidth() - width - 16,
                       owner.winfo_rootx() + (owner.winfo_width() - width) // 2))
        y = max(0, min(owner.winfo_screenheight() - height - 80,
                       owner.winfo_rooty() + (owner.winfo_height() - height) // 2))
        self.geometry(f"{width}x{height}+{x}+{y}")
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
        self.error = ttk.Label(footer, foreground=DANGER, wraplength=500)
        self.error.pack(anchor="w", pady=(0, 6))
        self.actions = ttk.Frame(footer)
        self.actions.pack(fill="x")
        self.save_button = button(self.actions, "Lưu thay đổi", lambda: None, True)
        button(self.actions, "Đóng", self.request_close)
        self.bind(
            "<MouseWheel>",
            lambda event: (
                self.canvas.yview_scroll(-int(event.delta / 120), "units")
                if event.widget.winfo_class() not in ("Treeview", "Listbox", "TCombobox", "Text")
                else None
            ),
        )
        self.bind("<FocusIn>", lambda event: reveal_focus(self.canvas, event), add="+")
        self.bind("<Escape>", lambda event: self.request_close())
        self.protocol("WM_DELETE_WINDOW", self.request_close)
        self.bind("<Control-Return>", lambda event: self.save_button.invoke())
        self.grab_set()

        def restore_parent(event):
            if event.widget is self and previous_grab and previous_grab.winfo_exists():
                previous_grab.grab_set()
            if event.widget is self and previous_focus and previous_focus.winfo_exists():
                previous_focus.focus_set()

        self.bind("<Destroy>", restore_parent)

    def watch_changes(self, *fields, extra=None):
        """Gọi sau khi nạp giá trị ban đầu, chỉ cho biểu mẫu có thể ghi."""
        self._draft_fields = tuple((entry, entry.get()) for entry in fields)
        self._extra_changes = extra
        if fields:
            fields[0].focus_set()

    def request_close(self):
        dirty = any(entry.winfo_exists() and entry.get() != saved for entry, saved in self._draft_fields)
        if self._extra_changes:
            dirty = dirty or self._extra_changes()
        if not dirty or messagebox.askyesno(
            "Bỏ thay đổi?", f"{self.title()} có thay đổi chưa lưu. Bỏ thay đổi và đóng?",
            parent=self, default="no"
        ):
            self.destroy()
        return "break"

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
        popup.watch_changes(*entries.values())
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
