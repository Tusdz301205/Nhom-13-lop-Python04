"""Chọn nơi lưu chương trình Tour và xác nhận ghi đè."""
from pathlib import Path
from tkinter import filedialog, messagebox


def export_program(app, *, tour_code=None, departure_code=None):
    path = filedialog.asksaveasfilename(
        parent=app.root, title="Xuất chương trình Tour", defaultextension=".html",
        filetypes=[("Chương trình HTML UTF-8", "*.html")], confirmoverwrite=False,
        initialfile=(departure_code or tour_code or "chuong_trinh") + ".html",
    )
    if not path:
        return None
    overwrite = Path(path).exists()
    if overwrite and not messagebox.askyesno("Ghi đè tệp", "Tệp đã tồn tại. Thay bằng chương trình Tour vừa chọn?", parent=app.root):
        return None
    result = app.service.export_program(path, tour_code=tour_code, departure_code=departure_code, overwrite=overwrite)
    if hasattr(app, "toast"):
        app.toast("Đã xuất chương trình Tour.")
    return result
