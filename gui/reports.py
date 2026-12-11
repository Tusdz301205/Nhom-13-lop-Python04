"""Thống kê theo đợt, biểu đồ và xuất số liệu sau lọc."""
import csv
from datetime import date
import json
import tkinter as tk
from tkinter import ttk, filedialog, font
from tkcalendar import DateEntry
from gui.design import DANGER, BODY_FONT, MUTED, PRIMARY, SECONDARY, SURFACE, TEXT, INFO, SELECTED, search_bar
from gui.widgets import DataTable, Dialog, cards, field, header, money, wrapped_label
from storage import StorageError


class ReportView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        app.session.require("Admin")
        self.rows = []
        self.period_rows = []
        self.departures = {}
        bar = header(self, "Thống kê", "Số liệu dự kiến theo ngày khởi hành, tính trên các đợt chưa hủy.")
        filters = ttk.Frame(bar)
        filters.pack(fill="x", pady=(0, 8))
        ttk.Label(filters, text="Tháng (YYYY-MM)").pack(side="left", padx=(0, 4))
        self.month = ttk.Combobox(filters, width=10, state="normal")
        self.month.pack(side="left", padx=(0, 8))
        self.use_day = tk.BooleanVar(master=self)
        ttk.Checkbutton(filters, text="Lọc ngày", variable=self.use_day,
                        command=self._sync_day_input).pack(side="left")
        self.day = DateEntry(filters, date_pattern="yyyy-mm-dd", width=10)
        self.day.pack(side="left", padx=4)
        self._sync_day_input()
        ttk.Button(filters, text="Áp dụng", style="Primary.TButton", command=self.apply_period).pack(side="left")
        ttk.Button(filters, text="Bỏ lọc thời gian", command=self.clear_period).pack(side="left", padx=4)
        self.month.bind("<Return>", lambda event: self.apply_period())
        self.month.bind("<<ComboboxSelected>>", lambda event: self.apply_period())
        export = ttk.Menubutton(filters, text="Xuất báo cáo")
        menu = tk.Menu(export, tearoff=False)
        for kind in ("csv", "json"):
            menu.add_command(label=kind.upper(), command=lambda k=kind: app.guard(lambda: self.export(k)))
        export.configure(menu=menu)
        export.pack(side="right")
        # Export stays reachable when large system fonts exhaust the toolbar row.
        controls = filters.pack_slaves()
        single_row_width = sum(w.winfo_reqwidth() for w in controls) + 46
        wrapped = [None]
        def fit_filters(event):
            narrow = event.width < single_row_width
            if narrow == wrapped[0]:
                return
            wrapped[0] = narrow
            for widget in controls:
                widget.pack_forget()
                widget.grid_forget()
            for i, widget in enumerate(controls):
                row, col = divmod(i, 4) if narrow else (0, i)
                widget.grid(row=row, column=col, sticky="w", padx=(0, 6), pady=2)
        filters.bind("<Configure>", fit_filters)
        self.period_error = ttk.Label(bar, foreground=DANGER)
        self.query = search_bar(bar, "Tìm theo mã đợt, tên tour hoặc điểm đến", self.filter_rows)
        self.metrics = ttk.Frame(self)
        self.metrics.pack(fill="x")
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        charts = ttk.Frame(self.notebook, style="Surface.TFrame", padding=12)
        details = ttk.Frame(self.notebook)
        self.notebook.add(charts, text="Biểu đồ")
        self.notebook.add(details, text="Bảng số liệu")
        toolbar = ttk.Frame(charts, style="Surface.TFrame")
        toolbar.pack(fill="x")
        ttk.Button(charts, text="Lợi nhuận và hòa vốn theo đợt",
                   command=lambda: app.guard(self.finance_dialog)).pack(anchor="w", pady=5)
        ttk.Label(toolbar, text="So sánh các chuyến", style="SurfaceTitle.TLabel").pack(side="left")
        self.metric = ttk.Combobox(toolbar, values=("Doanh thu", "Lấp đầy", "Doanh thu và chi phí"),
                                   state="readonly", width=20)
        self.metric.current(0)
        self.metric.pack(side="right")
        self.metric.bind("<<ComboboxSelected>>", lambda event: self.draw())
        self.canvas = tk.Canvas(charts, autostyle=False, bg=SURFACE, height=220, highlightthickness=0)
        self.canvas.pack(fill="x", pady=(8, 0))
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.table = DataTable(details, [("code", "Đợt"), ("count", "Khách"), ("capacity", "Sức chứa"),
                                         ("rate", "Lấp đầy"), ("revenue", "Doanh thu dự kiến"),
                                         ("cost", "Chi phí dự kiến")], 6)
        self.row_finance = ttk.Button(details, text="Xem hòa vốn của đợt đã chọn",
                                      command=self.open_selected_finance, state="disabled")
        self.row_finance.pack(anchor="w", pady=(4, 6))
        self.table.tree.bind("<<TreeviewSelect>>", self.sync_finance_action, add="+")
        self.table.tree.bind("<Return>", self.open_selected_finance, add="+")
        self.table.pack(fill="both", expand=True)
        self.refresh()

    def sync_finance_action(self, event=None):
        self.row_finance.configure(state="normal" if self.table.tree.selection() else "disabled")

    def open_selected_finance(self, event=None):
        selection = self.table.tree.selection()
        if selection and self.table.tree.exists(selection[0]):
            self.app.guard(lambda: self.finance_dialog(selection[0]))
        return "break"

    def finance_dialog(self, selected_code=None):
        codes = [r["code"] for r in self.rows]
        dialog = Dialog(self.app, "Lợi nhuận và hòa vốn dự kiến")
        if not codes:
            wrapped_label(dialog.body, "Không có đợt phù hợp với bộ lọc thống kê.")
            dialog.save_button.pack_forget()
            return dialog
        choice = field(dialog.body, "Đợt khởi hành", choices=codes)
        if selected_code in codes:
            choice.set(selected_code)
        fare = dialog.fare = field(dialog.body, "Giá vé giả định cho một khách mới (đồng, để trống dùng giá người lớn)")
        wrapped_label(dialog.body, "Giữ giá vé và dịch vụ đã chốt của khách hiện tại. Mỗi khách bổ sung mua một vé theo giả định và không mua thêm dịch vụ.")
        result = ttk.Frame(dialog.body)
        result.pack(fill="x")
        def calculate():
            raw = fare.get().strip()
            if raw and not raw.isdecimal():
                raise ValueError("Giá vé giả định phải là số nguyên không âm.")
            row = self.app.service.finances(choice.get(), int(raw) if raw else None)
            for child in result.winfo_children():
                child.destroy()
            rate = "Chưa có doanh thu" if row["margin"] is None else f"{row['margin']:.1%}"
            cards(result, [("Doanh thu dự kiến", money(row["revenue"])), ("Chi phí dự kiến", money(row["cost"])),
                           ("Lợi nhuận dự kiến", money(row["profit"])), ("Tỷ suất", rate)])
            wrapped_label(result, f"Định phí {money(row['fixed_cost'])} · Biến phí {money(row['variable_cost'])} ({money(row['unit_cost'])}/khách).")
            price = money(row["assumed_fare"]) if row["assumed_fare"] is not None else "chưa có giá"
            wrapped_label(result, f"Đã đăng ký {row['passengers']}/{row['capacity']} · Giá vé giả định {price}.")
            line = row["outcome"]
            if row["additional"] is not None:
                line += f" · Cần thêm {row['additional']} khách, tổng {row['break_even_count']} khách."
            wrapped_label(result, line)
        dialog.commit(calculate, False)
        dialog.save_button.configure(text="Tính kịch bản")
        choice.bind("<<ComboboxSelected>>", lambda event: dialog.save_button.invoke())
        calculate()
        return dialog

    def _sync_day_input(self):
        self.day.configure(state="normal" if self.use_day.get() else "disabled")

    def clear_period(self):
        self.month.delete(0, "end")
        self.use_day.set(False)
        self._sync_day_input()
        return self.apply_period()


    def apply_period(self):
        try:
            self.refresh()
        except (ValueError, OSError) as exc:
            if isinstance(exc, StorageError) or isinstance(exc, OSError):
                message = str(exc)
            else:
                message = "Nhập tháng theo dạng YYYY-MM, ví dụ 2026-12."
                self.month.focus_set()
            self.period_error.configure(text=message)
            self.period_error.pack(after=self.month.master, anchor="w")
            return False
        self.period_error.pack_forget()
        return True

    def fit_table(self):
        tree = self.table.tree
        style = ttk.Style(tree)
        measure = font.Font(root=tree, font=style.lookup("Treeview", "font") or (BODY_FONT, 10)).measure
        heading = font.Font(root=tree, font=style.lookup("Treeview.Heading", "font") or (BODY_FONT, 10, "bold")).measure
        for key in tree["columns"]:
            labels = (heading(tree.heading(key, "text")), *(measure(str(tree.set(item, key))) for item in tree.get_children()))
            wanted = max(labels) + 20
            tree.column(key, minwidth=wanted, width=wanted, stretch=True)

    def refresh(self):
        period_rows = self.app.service.statistics(month=self.month.get().strip(),
                                                 day=self.day.get() if self.use_day.get() else "")
        self.departures = {row["code"]: row for row in self.app.service.search()}
        current_month = date.today().isoformat()[:7]
        months = {dep["starts_at"][:7] for dep in self.departures.values() if dep["status"] != "cancelled"}
        self.month.configure(values=(current_month, *sorted(months - {current_month}, reverse=True)))
        self.period_rows = period_rows
        self.filter_rows()

    def filter_rows(self):
        term = self.query.get().strip().casefold()
        def matches(row):
            dep = self.departures.get(row["code"], {})
            return term in " ".join((row["code"], dep.get("tour_name", ""), dep.get("destination", ""))).casefold()
        self.rows = [row for row in self.period_rows if matches(row)]
        for widget in self.metrics.winfo_children():
            widget.destroy()
        passengers = sum(r["passengers"] for r in self.rows)
        capacity = sum(r["capacity"] for r in self.rows)
        cards(self.metrics, [
            ("Doanh thu dự kiến", money(sum(r["revenue"] for r in self.rows))),
            ("Chi phí dự kiến", money(sum(r["cost"] for r in self.rows))),
            ("Tỷ lệ lấp đầy", f"{passengers / capacity:.1%}" if capacity else "0%"),
            ("Khách đăng ký", passengers),
        ])
        self.table.fill((r["code"], (r["code"], r["passengers"], r["capacity"], f"{r['occupancy']:.1%}",
                                     money(r["revenue"]), money(r["cost"]))) for r in self.rows)
        self.sync_finance_action()
        self.fit_table()
        self.draw()

    def draw(self):
        c = self.canvas
        c.delete("all")
        width = max(200, c.winfo_width())
        mode = self.metric.get()
        key = "occupancy" if mode == "Lấp đầy" else "revenue"
        compare = mode == "Doanh thu và chi phí"
        data = sorted(self.rows, key=lambda r: (-r[key], r["code"]))[:6]
        if not data:
            c.configure(height=100)
            c.create_text(8, 22, anchor="w", text="Chưa có đợt phù hợp với bộ lọc.", fill=MUTED)
            return
        max_value = 1 if key == "occupancy" else max(1, max(max(r[key], r["cost"] if compare else 0) for r in data))
        stacked = compare and width < 790
        line = 86 if stacked else 62 if compare else 46
        height = 24 + line * len(data)
        c.configure(height=height + 18)
        caption = "Tỷ lệ lấp đầy" if key == "occupancy" else "Doanh thu dự kiến"
        c.create_text(8, 10, anchor="w", text=caption + ("   /   Chi phí dự kiến" if compare else ""), fill=MUTED)
        right = width - 10
        for i, row in enumerate(data):
            y = 32 + line * i
            c.create_text(8, y, anchor="w", text=row["code"], fill=TEXT, font=("Segoe UI", 10, "bold"))
            value = f"{row[key]:.1%}" if key == "occupancy" else money(row[key])
            if compare:
                value += "   /   " + money(row["cost"])
            if not stacked:
                c.create_text(right, y, anchor="e", text=value, fill=TEXT, font=(BODY_FONT, 10))
            for j, series in enumerate((key, "cost") if compare else (key,)):
                top = y + (28 + j * 26 if stacked else 13 + j * 12)
                if stacked:
                    label = "Chi phí" if series == "cost" else "Doanh thu"
                    c.create_text(8, top - 10, text=label, anchor="w", fill=MUTED, font=(BODY_FONT, 9))
                    c.create_text(right, top - 10, text=money(row[series]), anchor="e", fill=TEXT, font=(BODY_FONT, 10))
                c.create_rectangle(8, top, right, top + 6, width=0, fill=SELECTED)
                c.create_rectangle(8, top, 8 + (right - 8) * row[series]/max_value, top + 6, width=0,
                                   fill=(SECONDARY if series == "cost" else INFO if series == "occupancy" else PRIMARY))
        if len(self.rows) > 6:
            c.create_text(8, height + 5, anchor="w", text="6 đợt cao nhất · Xem toàn bộ trong Bảng số liệu", fill=MUTED)

    def export(self, kind):
        if not self.apply_period():
            return
        path = filedialog.asksaveasfilename(parent=self.app.root, defaultextension="." + kind,
                                            filetypes=[(kind.upper(), "*." + kind)])
        if not path:
            return
        with open(path, "w", encoding="utf-8-sig" if kind == "csv" else "utf-8", newline="") as stream:
            if kind == "csv":
                writer = csv.DictWriter(stream, fieldnames=["code", "passengers", "capacity", "occupancy", "revenue", "cost"])
                writer.writeheader()
                writer.writerows(self.rows)
            else:
                json.dump(self.rows, stream, ensure_ascii=False, indent=2)
        self.app.toast(f"Đã xuất {len(self.rows)} đợt sang {kind.upper()}.")
