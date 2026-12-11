"""Chương trình quản lý Tour và Lịch trình Du lịch của Nhóm 13."""
import argparse
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from auth import Session
from config import DATA_DIR
from service import TourService
from published_catalog import open_tour_store


def enable_windows_dpi():
    if sys.platform == "win32":
        import ctypes
        # Chọn DPI hệ thống trước khi Tk tạo cửa sổ để chữ và bảng rõ trên màn hình HiDPI.
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--data-dir", type=Path, default=DATA_DIR, help="Thư mục dữ liệu JSON")
    options.add_argument("--demo", action="store_true", help="Mở kho minh họa riêng, không thay đổi kho đang dùng")
    args = parser.parse_args()
    enable_windows_dpi()
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print(f"Không khởi tạo được Tk. Hãy dùng Python 3.12 có Tcl/Tk. {exc}", file=sys.stderr)
        return 1
    root.withdraw()
    try:
        from gui.app import TourApp
        if args.demo:
            from demo import load_demo
            args.data_dir = DATA_DIR.parent / "demo-data"
            if not (args.data_dir / "tours.json").exists():
                load_demo(args.data_dir)
        session = Session(args.data_dir / "accounts.json")
        service = TourService(open_tour_store(args.data_dir), session)
        TourApp(root, service, session)
    except (ImportError, ValueError, OSError, KeyError, tk.TclError) as exc:
        messagebox.showerror("Không thể khởi động", str(exc), parent=root)
        root.destroy()
        return 1
    root.deiconify()
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
