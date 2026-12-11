"""Tra cứu và gợi ý trong danh mục Tour."""
from datetime import datetime
from tkinter import ttk
from gui.design import status_badge
from gui.widgets import Dialog, add_date_picker, field, header, money, wrapped_label


def _format_departure_time(value):
    try:
        return f"{datetime.fromisoformat(value):%d/%m/%Y · %H:%M}"
    except (TypeError, ValueError):
        return value


def _open_trip(app, dialog, code):
    page = app.show("Đợt khởi hành")
    if page is not None:
        dialog.destroy()
        page.open_departure(code)


def random_dialog(view, kind):
    app = view.app
    is_trip = kind == "departure"
    row = app.service.random_suggestion(kind)
    dialog = Dialog(app, "Gợi ý chuyến còn chỗ" if is_trip else "Điểm đến tham khảo")
    title = "Gợi ý chuyến còn chỗ" if is_trip else "Điểm đến tham khảo"
    header(dialog.body, title, "Xem chi tiết trước khi chọn chuyến." if is_trip else
           "Tra cứu thông tin trong danh mục điểm đến.").pack_forget()
    if not row:
        wrapped_label(dialog.body, "Chưa có chuyến còn nhận khách." if is_trip else "Danh mục điểm đến đang trống.")
        dialog.save_button.configure(text="Không có kết quả", state="disabled")
        return dialog
    if is_trip:
        fare = money(row["price"]) if row["price"] is not None else "Chưa có giá"
        info = ttk.Frame(dialog.body, style="Surface.TFrame", padding=14)
        info.pack(fill="x", pady=8)
        wrapped_label(info, row["tour_name"], style="SurfaceTitle.TLabel")
        wrapped_label(info, f"{row['destination']} · {row['days']} ngày")
        wrapped_label(info, f"{row['code']} · {_format_departure_time(row['starts_at'])}", style="Surface.TLabel")
        status_badge(info, f"Còn {row['remaining']} chỗ", "success").pack(anchor="w", pady=4)
        wrapped_label(info, f"Vé người lớn: {fare}")
        dialog.save_button.configure(text="Xem chi tiết đợt", command=lambda: _open_trip(app, dialog, row["code"]))
    else:
        info = ttk.Frame(dialog.body, style="Surface.TFrame", padding=14)
        info.pack(fill="x", pady=8)
        wrapped_label(info, row["name"], style="SurfaceTitle.TLabel")
        wrapped_label(info, f"{row['province']} · {row['code']}")
        wrapped_label(info, row["description"] or "Chưa có mô tả điểm đến.")
        def open_destinations():
            dialog.destroy()
            catalog = view.destinations()
            tree = catalog.table.tree
            if tree.exists(row["code"]):
                tree.selection_set(row["code"])
                tree.see(row["code"])
        dialog.save_button.configure(text="Mở danh mục điểm đến", command=open_destinations)
    return dialog


def recommendation_dialog(view):
    app = view.app
    dialog = Dialog(app, "Gợi ý theo nhu cầu")
    header(dialog.body, "Gợi ý theo nhu cầu",
           "Chuyến phải đủ chỗ; ngày đi đã nhập sẽ được lọc chính xác. Ngân sách chỉ dùng để xếp hạng."
           ).pack_forget()
    inputs = dialog.entries = {}
    for key, label, default in (("passengers", "Số hành khách", "1"), ("day", "Ngày đi nếu có (YYYY-MM-DD)", ""),
            ("budget", "Ngân sách đoàn nếu có (đồng)", ""), ("destination", "Điểm đến mong muốn", ""),
            ("days", "Thời lượng mong muốn (ngày)", "")):
        inputs[key] = field(dialog.body, label, default)
    add_date_picker(inputs["day"])
    results = ttk.Frame(dialog.body)
    results.pack(fill="x")

    def search():
        values = {key: widget.get().strip() for key, widget in inputs.items()}
        for key, label, example in (("passengers", "Số hành khách", "2"),
                                    ("budget", "Ngân sách đoàn", "500000"),
                                    ("days", "Thời lượng", "3")):
            try:
                values[key] = int(values[key]) if values[key] else None
            except ValueError:
                inputs[key].focus_set()
                inputs[key].selection_range(0, "end")
                raise ValueError(f"{label} phải là số nguyên, ví dụ {example}.") from None
        rows = app.service.recommend(**values)
        for child in results.winfo_children():
            child.destroy()
        ttk.Separator(results).pack(fill="x", pady=(10, 6))
        wrapped_label(results, f"Kết quả phù hợp · {len(rows)}", style="Title.TLabel")
        wrapped_label(results, "Ước tính cho cả đoàn theo vé người lớn, chưa gồm dịch vụ.", style="Muted.TLabel")
        if not rows:
            wrapped_label(results, "Không có đợt tương lai đang mở đáp ứng số chỗ và ngày đã chọn.")
        for index, row in enumerate(rows, 1):
            card = ttk.Frame(results, style="Surface.TFrame", padding=(12, 8))
            card.pack(fill="x", pady=5)
            estimate = money(row["estimate"]) if row["estimate"] is not None else "Chưa có giá"
            status_badge(card, f"Hạng {index} · {row['score']:g}/100").pack(anchor="w")
            wrapped_label(card, f"{row['tour_name']} · {row['destination']}", style="SurfaceTitle.TLabel")
            wrapped_label(card, f"{_format_departure_time(row['starts_at'])} · Ước tính đoàn: {estimate}")
            wrapped_label(card, row["reason"], style="Surface.TLabel")
            ttk.Button(card, text=f"Xem đợt {row['code']}",
                       command=lambda code=row["code"]: _open_trip(app, dialog, code)).pack(anchor="w", pady=(4, 0))
        dialog.update_idletasks()
        bounds = dialog.canvas.bbox("all")
        if bounds and bounds[3] > 0:
            dialog.canvas.yview_moveto(results.winfo_y() / bounds[3])
    dialog.commit(search, False)
    dialog.save_button.configure(text="Tìm Tour phù hợp")
    return dialog
