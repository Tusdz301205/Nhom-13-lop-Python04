"""Tra cứu và gợi ý trong danh mục Tour."""
from datetime import datetime
import tkinter as tk
from tkinter import ttk
from gui.design import status_badge
from gui.widgets import DataTable, Dialog, add_date_picker, field, header, money, wrapped_label
from gui.travel_images import travel_photo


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
    dialog = Dialog(app, "Gợi ý theo nhu cầu", 1040)
    header(dialog.body, "Gợi ý theo nhu cầu",
           "Lọc theo số chỗ và ngày đi. Ngân sách dùng để xếp hạng, chưa bao gồm dịch vụ."
           ).pack_forget()
    criteria = ttk.Frame(dialog.body)
    criteria.pack(fill="x")
    criteria.columnconfigure(0, weight=1, uniform="criteria")
    criteria.columnconfigure(1, weight=1, uniform="criteria")
    inputs = dialog.entries = {}
    for index, (key, label, default) in enumerate((("passengers", "Số hành khách", "1"), ("day", "Ngày đi nếu có (YYYY-MM-DD)", ""),
            ("budget", "Ngân sách đoàn nếu có (đồng)", ""), ("destination", "Điểm đến mong muốn", ""),
            ("days", "Thời lượng mong muốn (ngày)", ""))):
        cell = ttk.Frame(criteria)
        cell.grid(row=index // 2, column=index % 2, sticky="ew", padx=(0, 12) if index % 2 == 0 else 0)
        inputs[key] = field(cell, label, default)
    add_date_picker(inputs["day"])
    def fit_criteria(event):
        narrow = event.width < 720
        criteria.columnconfigure(1, weight=0 if narrow else 1, uniform="" if narrow else "criteria")
        for index, entry in enumerate(inputs.values()):
            row, column = (index, 0) if narrow else divmod(index, 2)
            entry.master.master.grid_configure(row=row, column=column, padx=(0, 12 if not narrow and not column else 0))

    criteria.bind("<Configure>", fit_criteria)
    results = ttk.Frame(dialog.body)
    results.pack(fill="x")
    dialog.result_rows = {}
    dialog.result_criteria = None
    summary = wrapped_label(results, "Nhập nhu cầu rồi chọn Tìm Tour phù hợp.", style="Muted.TLabel")
    board = ttk.Frame(results)
    board.pack(fill="x")
    board.columnconfigure(0, weight=2, uniform="results")
    board.columnconfigure(1, weight=1, uniform="results")
    table = dialog.result_table = DataTable(board, [
        ("rank", "Hạng"), ("name", "Điểm đến"), ("date", "Ngày đi"),
        ("remaining", "Chỗ"), ("total", "Ước tính"), ("score", "Điểm")],
        height=5, empty_text="Chưa có kết quả. Chọn Tìm Tour phù hợp để tra cứu.")
    table.grid(row=0, column=0, sticky="new")
    for key, width in (("rank", 72), ("name", 170), ("date", 112), ("remaining", 70), ("total", 126), ("score", 78)):
        minimum = max(table.tree.column(key, "minwidth"), 110 if key == "name" else width)
        table.tree.column(key, width=max(minimum, width), minwidth=minimum)
    detail = ttk.Frame(board, padding=12, style="Surface.TFrame")
    detail.grid(row=0, column=1, sticky="nsew", padx=(12, 0))
    photo = ttk.Label(detail, style="Surface.TLabel")
    photo.pack(anchor="w")
    title = wrapped_label(detail, "Chọn một kết quả để xem lý do.", style="SurfaceTitle.TLabel")
    facts = wrapped_label(detail, "", style="Surface.TLabel")
    reason = wrapped_label(detail, "", style="Surface.TLabel")
    open_button = dialog.open_result = ttk.Button(detail, text="Xem đợt", state="disabled")
    open_button.pack(anchor="w", pady=(8, 0))
    wrapped_label(results, "Ước tính cho cả đoàn theo vé người lớn, chưa gồm dịch vụ. Điểm số thể hiện mức phù hợp với nhu cầu.",
                  style="Muted.TLabel")

    def raw_criteria():
        # Tk gọi trace trước khi ô nhập hiển thị giá trị mới.
        return {key: variable.get().strip() for key, variable in variables.items()}

    def invalidate(*_):
        if dialog.result_criteria is not None and raw_criteria() != dialog.result_criteria:
            open_button.configure(state="disabled")
            summary.configure(text="Nhu cầu đã đổi. Chọn Tìm Tour phù hợp để cập nhật kết quả.")

    variables = {}
    for key, entry in inputs.items():
        variable = tk.StringVar(master=entry, value=entry.get())
        entry.configure(textvariable=variable)
        variable.trace_add("write", invalidate)
        variables[key] = variable
    dialog.criteria_variables = variables

    def select_result(_event=None):
        selection = table.tree.selection()
        if not selection or selection[0] not in dialog.result_rows:
            return
        row = dialog.result_rows[selection[0]]
        photo.configure(image=travel_photo(photo, row, size=(176, 88), radius=10))
        title.configure(text=row["tour_name"])
        estimate = money(row["estimate"]) if row["estimate"] is not None else "Chưa có giá"
        facts.configure(text=f"{row['code']} · {row['destination']}\n"
                        f"{_format_departure_time(row['starts_at'])}\n"
                        f"Còn {row['remaining']} chỗ · {row['score']:g}/100 điểm\n"
                        f"Ước tính đoàn · {estimate}")
        reason.configure(text=row["reason"])
        open_button.configure(text=f"Xem đợt {row['code']}",
                              state="normal" if raw_criteria() == dialog.result_criteria else "disabled")

    def open_result(_event=None):
        try:
            if dialog.result_criteria is None or raw_criteria() != dialog.result_criteria:
                raise ValueError("Nhu cầu đã đổi. Hãy tìm lại trước khi mở đợt.")
            code = table.selected()
            passengers = int(dialog.result_criteria["passengers"])
            if code not in {row["code"] for row in app.service.available_departures(passengers)}:
                raise ValueError("Đợt không còn nhận đủ khách. Hãy tìm lại để cập nhật số chỗ.")
            _open_trip(app, dialog, code)
        except (ValueError, OSError) as exc:
            dialog.error.configure(text=str(exc))
        return "break"

    open_button.configure(command=open_result)
    table.tree.bind("<<TreeviewSelect>>", select_result)
    table.tree.bind("<Return>", open_result)

    def fit_results(event):
        narrow = event.width < 850
        board.columnconfigure(1, weight=0 if narrow else 1, uniform="" if narrow else "results")
        detail.grid_configure(row=1 if narrow else 0, column=0 if narrow else 1,
                              padx=(0, 0) if narrow else (12, 0), pady=(8, 0) if narrow else 0)

    board.bind("<Configure>", fit_results)

    def search():
        raw = raw_criteria()
        values = raw.copy()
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
        dialog.result_rows = {row["code"]: row for row in rows}
        dialog.result_criteria = raw
        summary.configure(text=f"{len(rows)} chuyến phù hợp · Chọn dòng để đối chiếu lý do.")
        table.empty_text = "Không có chuyến đáp ứng số chỗ và ngày đi. Thử đổi nhu cầu rồi tìm lại."
        table.fill((row["code"], (index, row["destination"], _format_departure_time(row["starts_at"]).split(" · ")[0],
                                 row["remaining"], money(row["estimate"]) if row["estimate"] is not None else "Chưa có giá",
                                 f"{row['score']:g}")) for index, row in enumerate(rows, 1))
        if rows:
            table.tree.selection_set(rows[0]["code"])
            table.tree.focus(rows[0]["code"])
            table.tree.see(rows[0]["code"])
            select_result()
        else:
            title.configure(text="Chưa có chuyến phù hợp")
            facts.configure(text="")
            reason.configure(text="Số khách và ngày đi được lọc chính xác. Ngân sách dùng để xếp hạng.")
            photo.configure(image="")
            open_button.configure(state="disabled")
        dialog.update_idletasks()
        bounds = dialog.canvas.bbox("all")
        if bounds and bounds[3] > 0:
            dialog.canvas.yview_moveto(results.winfo_y() / bounds[3])
    dialog.commit(search, False)
    dialog.save_button.configure(text="Tìm Tour phù hợp")
    return dialog
