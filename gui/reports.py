"""Thống kê theo đợt, biểu đồ và xuất số liệu sau lọc."""
import csv
from datetime import date, datetime
import json
from pathlib import Path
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
        self.sort_key, self.sort_descending = "code", False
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
        self.scope = ttk.Label(bar, style="Muted.TLabel", justify="left")
        self.scope.pack(fill="x", pady=(6, 0))
        self.scope.bind("<Configure>", lambda e: self.scope.configure(wraplength=max(180, e.width - 4)))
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
        self.chart_choice = ttk.Combobox(charts, state="readonly")
        self.chart_choice.pack(fill="x", pady=(8, 4))
        self.chart_choice.bind("<<ComboboxSelected>>", lambda _: self.open_chart_row(self.chart_choice.get().split(" · ")[0]))
        self.chart_choice.bind("<Return>", lambda _: self.open_chart_row(self.chart_choice.get().split(" · ")[0]))
        ttk.Label(charts, text="Chọn một thanh biểu đồ hoặc chọn đợt ở trên để đối chiếu số liệu.",
                  style="Surface.TLabel", foreground=MUTED, wraplength=520).pack(anchor="w")
        self.canvas = tk.Canvas(charts, autostyle=False, bg=SURFACE, height=220, highlightthickness=0)
        self.canvas.pack(fill="x", pady=(8, 0))
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.selected_summary = wrapped_label(details, "Chọn một đợt để đối chiếu chuyến đi và số liệu.",
                                              foreground=PRIMARY, font=(BODY_FONT, 11, "bold"))
        self.selected_summary.pack_configure(pady=(12, 4))
        self.selection_note = wrapped_label(details, "Bấm tiêu đề cột để sắp xếp các kết quả đang hiển thị.", foreground=MUTED)
        self.table = DataTable(details, [("code", "Đợt"), ("count", "Khách"), ("capacity", "Sức chứa"),
                                         ("rate", "Lấp đầy"), ("revenue", "Doanh thu dự kiến"),
                                         ("cost", "Chi phí dự kiến")], 6,
                               empty_text="Không có đợt phù hợp. Bỏ lọc thời gian hoặc xóa từ khóa để xem lại.")
        self.row_finance = ttk.Button(details, text="Xem hòa vốn của đợt đã chọn",
                                      command=self.open_selected_finance, state="disabled")
        self.row_finance.pack(anchor="w", pady=(4, 6))
        self.table.tree.bind("<<TreeviewSelect>>", self.sync_finance_action, add="+")
        self.table.tree.bind("<Return>", self.open_selected_finance, add="+")
        self.table.pack(fill="both", expand=True)
        self.table_keys = dict(code="code", count="passengers", capacity="capacity", rate="occupancy",
                               revenue="revenue", cost="cost")
        for column, key in self.table_keys.items():
            self.table.tree.heading(column, command=lambda k=key: self.sort_results(k))
            self.table.tree.column(column, anchor="w" if column == "code" else "e")
        self.refresh()

    def navigation_state(self):
        selected = self.table.tree.selection()
        return dict(month=self.applied_month, day=self.applied_day, query=self.query.get(),
                    metric=self.metric.get(), tab=self.notebook.index(self.notebook.select()),
                    code=selected[0] if selected else None, sort=(self.sort_key, self.sort_descending))

    def restore_navigation(self, state):
        self.month.set(state.get("month", ""))
        self.use_day.set(bool(state.get("day")))
        if state.get("day"):
            self.day.set_date(state["day"])
        self._sync_day_input()
        self.query.search_variable.set(state.get("query", ""))
        self.metric.set(state.get("metric", "Doanh thu"))
        self.sort_key, self.sort_descending = state.get("sort", ("code", False))
        if not self.apply_period():
            return
        code = state.get("code")
        if code and self.table.tree.exists(code):
            self.table.tree.selection_set(code)
            self.table.tree.see(code)
            self.sync_finance_action()
        self.notebook.select(min(state.get("tab", 0), len(self.notebook.tabs()) - 1))

    def open_chart_row(self, code):
        if self.table.tree.exists(code):
            self.notebook.select(1)
            self.table.tree.selection_set(code)
            self.table.tree.focus(code)
            self.table.tree.see(code)
            self.table.tree.focus_set()
            self.sync_finance_action()
        return "break"

    def sync_finance_action(self, event=None):
        selection = self.table.tree.selection()
        row = next((row for row in self.rows if selection and row["code"] == selection[0]), None)
        self.row_finance.configure(state="normal" if row else "disabled")
        if row is None:
            self.selected_summary.configure(text="Chọn một đợt để đối chiếu chuyến đi và số liệu.")
            self.selection_note.configure(text="Bấm tiêu đề cột để sắp xếp các kết quả đang hiển thị.")
            return
        departure = self.departures.get(row["code"], {})
        self.selected_summary.configure(text=row["code"] + " · " + departure.get("tour_name", "Chuyến đã chọn"))
        moment = departure.get("starts_at", "")
        try:
            moment = datetime.fromisoformat(moment).strftime("%d/%m/%Y · %H:%M")
        except ValueError:
            pass
        self.selection_note.configure(text=f"{moment} · {row['passengers']}/{row['capacity']} chỗ · "
                                          f"Doanh thu {money(row['revenue'])} · Chi phí {money(row['cost'])}")

    def sort_results(self, key):
        if key not in self.table_keys.values():
            return
        selection = self.table.tree.selection()
        self.sort_descending = not self.sort_descending if self.sort_key == key else key != "code"
        self.sort_key = key
        self.filter_rows()
        if selection and self.table.tree.exists(selection[0]):
            self.table.tree.selection_set(selection[0])
            self.table.tree.see(selection[0])
        self.sync_finance_action()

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
        month, day = self.month.get().strip(), self.day.get() if self.use_day.get() else ""
        period_rows = self.app.service.statistics(month=month, day=day)
        departures = {row["code"]: row for row in self.app.service.search()}
        self.applied_month, self.applied_day = month, day
        self.departures = departures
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
        self.rows.sort(key=lambda row: row[self.sort_key], reverse=self.sort_descending)
        period = " · ".join(v for v in (getattr(self, "applied_month", ""), getattr(self, "applied_day", "")) if v) or "Toàn bộ thời gian"
        self.scope.configure(text=f"Đang xem và xuất · {len(self.rows)} đợt · {period}"
                             + (f" · Từ khóa {self.query.get().strip()}" if term else ""))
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
        for column, key in self.table_keys.items():
            title = {"code": "Đợt", "count": "Khách", "capacity": "Sức chứa", "rate": "Lấp đầy",
                     "revenue": "Doanh thu dự kiến", "cost": "Chi phí dự kiến"}[column]
            self.table.tree.heading(column, text=title + (" ↓" if self.sort_descending else " ↑") if key == self.sort_key else title)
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
        previous_choice = self.chart_choice.get()
        choices = [r["code"] + " · " + self.departures.get(r["code"], {}).get("tour_name", "") for r in data]
        self.chart_choice.configure(values=choices)
        self.chart_choice.set(previous_choice if previous_choice in choices else "")
        if not data:
            c.configure(height=100)
            c.create_text(8, 22, anchor="w", text="Chưa có đợt phù hợp với bộ lọc.", fill=MUTED)
            return
        max_value = 1 if key == "occupancy" else max(1, max(max(r[key], r["cost"] if compare else 0) for r in data))
        stacked = compare and width < 790
        line = 104 if stacked else 80 if compare else 64
        height = 24 + line * len(data)
        c.configure(height=height + 18)
        caption = "Tỷ lệ lấp đầy" if key == "occupancy" else "Doanh thu dự kiến"
        c.create_text(8, 10, anchor="w", text=caption + ("   /   Chi phí dự kiến" if compare else ""), fill=MUTED)
        right = width - 10
        for i, row in enumerate(data):
            y = 32 + line * i
            tag = f"departure-{i}"
            start = set(c.find_all())
            c.create_text(8, y, anchor="w", text=row["code"], fill=TEXT, font=("Segoe UI", 10, "bold"))
            name = self.departures.get(row["code"], {}).get("tour_name", "")
            measure = font.Font(root=c, font=(BODY_FONT, 9)).measure
            while name and measure(name) > width - 32:
                name = name[:-1]
            original_name = self.departures.get(row["code"], {}).get("tour_name", "")
            if name != original_name:
                name = name[:-1] + "…"
            c.create_text(8, y + 17, anchor="w", text=name, fill=MUTED, font=(BODY_FONT, 9))
            value = f"{row[key]:.1%}" if key == "occupancy" else money(row[key])
            if compare:
                value += "   /   " + money(row["cost"])
            if not stacked:
                c.create_text(right, y, anchor="e", text=value, fill=TEXT, font=(BODY_FONT, 10))
            for j, series in enumerate((key, "cost") if compare else (key,)):
                top = y + (46 + j * 26 if stacked else 31 + j * 12)
                if stacked:
                    label = "Chi phí" if series == "cost" else "Doanh thu"
                    c.create_text(8, top - 10, text=label, anchor="w", fill=MUTED, font=(BODY_FONT, 9))
                    c.create_text(right, top - 10, text=money(row[series]), anchor="e", fill=TEXT, font=(BODY_FONT, 10))
                c.create_rectangle(8, top, right, top + 6, width=0, fill=SELECTED)
                c.create_rectangle(8, top, 8 + (right - 8) * row[series]/max_value, top + 6, width=0,
                                   fill=(SECONDARY if series == "cost" else INFO if series == "occupancy" else PRIMARY))
            for item in set(c.find_all()) - start:
                c.addtag_withtag(tag, item)
            c.tag_bind(tag, "<Button-1>", lambda _, code=row["code"]: self.open_chart_row(code))
            c.tag_bind(tag, "<Enter>", lambda _: c.configure(cursor="hand2"))
            c.tag_bind(tag, "<Leave>", lambda _: c.configure(cursor=""))
        if len(self.rows) > 6:
            c.create_text(8, height + 5, anchor="w", text="6 đợt cao nhất · Xem toàn bộ trong Bảng số liệu", fill=MUTED)

    def export(self, kind):
        if not self.apply_period():
            return
        path = filedialog.asksaveasfilename(parent=self.app.root, defaultextension="." + kind,
                                            filetypes=[(kind.upper(), "*." + kind)])
        if not path:
            return
        target = Path(path).resolve()
        accounts = getattr(self.app.session, "accounts", None)
        stores = [getattr(self.app.service.store, "path", None), getattr(accounts, "path", None)]
        from config import DATA_DIR
        protected = [DATA_DIR / name for name in ("tours.json", "accounts.json", "tours.json.bak", "accounts.json.bak")]
        for store in stores:
            if store is not None:
                source = Path(store)
                protected.extend((source, source.with_suffix(source.suffix + ".bak"),
                                  source.parent / "accounts.json", source.parent / "accounts.json.bak"))
        if any(target == p.resolve() or (target.exists() and p.exists() and target.samefile(p)) for p in protected):
            raise ValueError("Chọn tệp xuất khác với kho dữ liệu hoặc bản sao lưu đang dùng.")
        with open(path, "w", encoding="utf-8-sig" if kind == "csv" else "utf-8", newline="") as stream:
            if kind == "csv":
                writer = csv.DictWriter(stream, fieldnames=["code", "passengers", "capacity", "occupancy", "revenue", "cost"])
                writer.writeheader()
                writer.writerows(self.rows)
            else:
                json.dump(self.rows, stream, ensure_ascii=False, indent=2)
        self.app.toast(f"Đã xuất {len(self.rows)} đợt sang {kind.upper()}.")
