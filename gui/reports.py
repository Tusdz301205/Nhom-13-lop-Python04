"""Thống kê theo đợt và xuất báo cáo."""

import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from tkinter import filedialog
from tkcalendar import DateEntry
import csv
import json
from gui.widgets import BLUE, DataTable, INK, MUTED, button, cards, header, money


class ReportView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        app.session.require("Admin")
        bar = header(
            self, "Thống kê", "Tổng hợp theo thời điểm khởi hành. Các đợt đã hủy được loại khỏi báo cáo."
        )
        filter_row = ttk.Frame(bar)
        filter_row.pack(fill="x", pady=(0, 6))
        ttk.Label(filter_row, text="Tháng YYYY-MM").pack(side="left", padx=(0, 8))
        self.month = ttk.Entry(filter_row, width=10)
        self.month.pack(side="left", padx=(0, 8))
        self.use_day = tk.BooleanVar()
        ttk.Checkbutton(filter_row, text="Ngày cụ thể", variable=self.use_day).pack(side="left")
        self.day = DateEntry(filter_row, date_pattern="yyyy-mm-dd", width=12)
        self.day.pack(side="left", padx=8)
        button(bar, "Áp dụng", lambda: app.guard(self.refresh), True)
        button(bar, "Xuất CSV", lambda: app.guard(lambda: self.export("csv")))
        button(bar, "Xuất JSON", lambda: app.guard(lambda: self.export("json")))
        self.metrics = ttk.Frame(self)
        self.metrics.pack(fill="x")
        self.table = DataTable(
            self,
            [
                ("code", "Đợt"),
                ("count", "Khách"),
                ("capacity", "Sức chứa"),
                ("rate", "Lấp đầy"),
                ("revenue", "Doanh thu dự kiến"),
                ("cost", "Chi phí dự kiến"),
            ],
            8,
        )
        self.canvas = tk.Canvas(self, autostyle=False, height=130, bg="white", highlightthickness=0)
        self.canvas.pack(side="bottom", fill="x", pady=(10, 0))
        self.table.pack(fill="both", expand=True)
        self.rows = []
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.refresh()

    def refresh(self):
        self.rows = self.app.service.statistics(
            month=self.month.get().strip(), day=self.day.get() if self.use_day.get() else ""
        )
        for child in self.metrics.winfo_children():
            child.destroy()
        total_capacity = sum(r["capacity"] for r in self.rows)
        count = sum(r["passengers"] for r in self.rows)
        cards(
            self.metrics,
            [
                ("Doanh thu dự kiến", money(sum(r["revenue"] for r in self.rows))),
                ("Chi phí dự kiến", money(sum(r["cost"] for r in self.rows))),
                ("Tỷ lệ lấp đầy", f"{count / total_capacity:.1%}" if total_capacity else "0%"),
            ],
        )
        self.table.fill(
            (
                r["code"],
                (
                    r["code"],
                    r["passengers"],
                    r["capacity"],
                    f"{r['occupancy']:.1%}",
                    money(r["revenue"]),
                    money(r["cost"]),
                ),
            )
            for r in self.rows
        )
        self.draw()

    def draw(self):
        self.canvas.delete("all")
        self.canvas.create_text(
            16, 18, anchor="w", text="Tỷ lệ lấp đầy theo đợt", fill=INK, font=("Segoe UI", 10, "bold")
        )
        if not self.rows:
            self.canvas.create_text(
                16,
                60,
                anchor="w",
                text="Chưa có đợt khởi hành trong khoảng thời gian đã chọn.",
                fill=MUTED,
            )
        if len(self.rows) > 4:
            self.canvas.create_text(
                self.canvas.winfo_width() - 18,
                18,
                anchor="e",
                text="4 đợt đầu · xem đủ ở bảng",
                fill=MUTED,
            )
        for i, r in enumerate(self.rows[:4]):
            y = 42 + i * 22
            self.canvas.create_text(16, y, anchor="w", text=r["code"], fill=MUTED)
            self.canvas.create_rectangle(
                130, y - 6, max(131, self.canvas.winfo_width() - 110), y + 6, fill="#E8F0F2", outline=""
            )
            self.canvas.create_rectangle(
                130,
                y - 6,
                130 + max(1, self.canvas.winfo_width() - 240) * r["occupancy"],
                y + 6,
                fill=BLUE,
                outline="",
            )
            self.canvas.create_text(
                self.canvas.winfo_width() - 70, y, text=f"{r['occupancy']:.1%}", fill=INK
            )

    def export(self, kind):
        self.refresh()
        path = filedialog.asksaveasfilename(
            parent=self.app.root, defaultextension="." + kind, filetypes=[(kind.upper(), "*." + kind)]
        )
        if path:
            with open(
                path, "w", encoding="utf-8-sig" if kind == "csv" else "utf-8", newline=""
            ) as stream:
                if kind == "csv":
                    writer = csv.DictWriter(
                        stream,
                        fieldnames=["code", "passengers", "capacity", "occupancy", "revenue", "cost"],
                    )
                    writer.writeheader()
                    writer.writerows(self.rows)
                else:
                    json.dump(self.rows, stream, ensure_ascii=False, indent=2)
            messagebox.showinfo(
                "Đã xuất báo cáo", "Dữ liệu theo bộ lọc hiện tại đã được lưu.", parent=self.app.root
            )
