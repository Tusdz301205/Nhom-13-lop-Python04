"""Xem đề xuất theo ngày và xác nhận trước khi sửa lịch trình mẫu."""
from tkinter import ttk, messagebox

from gui.widgets import DataTable, Dialog, wrapped_label
from services.itinerary_analysis import ITINERARY_REVIEW_RULES


def analysis_dialog(view):
    if not view.record:
        raise ValueError("Chọn một Tour để phân tích lịch trình.")
    if not view.can_leave():
        return None
    view.close_editor()
    record = view.record
    day = int(view.days.get())
    app = view.app
    result = app.service.analyze_itinerary(record["code"], day, record["expected_revision"])
    dialog = Dialog(app, f"Phân tích lịch trình · {record['code']} · Ngày {day}", 820)
    dialog.analysis = result
    wrapped_label(dialog.body, result["summary"], font=("Segoe UI", 12, "bold"))
    wrapped_label(dialog.body, result["route_note"])
    rules = ITINERARY_REVIEW_RULES
    wrapped_label(dialog.body, f"Mốc tham khảo: chuyển tiếp dưới {rules['min_break_minutes']} phút, khoảng trống trên {rules['long_gap_minutes']} phút, {rules['min_activities']}–{rules['max_activities']} hoạt động/ngày. Đây là gợi ý rà soát, người điều hành quyết định theo chương trình thực tế.")
    for warning in result["warnings"]:
        wrapped_label(dialog.body, "• " + warning)
    for label, key in (("Đang lưu", "before"), ("Đề xuất giữ nguyên giờ và nội dung", "after")):
        ttk.Label(dialog.body, text=label, font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(12, 5))
        table = DataTable(dialog.body, [("start", "Bắt đầu"), ("end", "Kết thúc"),
                                      ("place", "Điểm tham quan"), ("description", "Nội dung")], 4)
        table.pack(fill="x")
        table.fill((str(index), tuple(item[k] for k in ("start", "end", "place", "description")))
                   for index, item in enumerate(result[key]))
    wrapped_label(dialog.body, "Áp dụng chỉ cập nhật lịch trình mẫu của Tour. Các đợt giữ bản chương trình và giá đã chốt riêng.")
    def apply():
        if not messagebox.askyesno("Áp dụng thứ tự", f"Sắp lại ngày {day} của Tour {record['code']} theo bản đã xem?", parent=dialog):
            return
        app.service.apply_itinerary_order(record["code"], day, result["expected_revision"])
        dialog.destroy()
        view.refresh()
        if hasattr(app, "toast"):
            app.toast("Đã áp dụng thứ tự lịch trình mẫu.")
    dialog.commit(apply, False)
    dialog.save_button.configure(text="Áp dụng đề xuất", state="normal" if result["can_apply"] else "disabled")
    return dialog
