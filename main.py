"""Khởi động ứng dụng quản lý tour Nhóm 13."""
import argparse
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox

from auth import Session
from config import DATA_DIR
from service import TourService
from storage import JsonStore


def main():
    parser = argparse.ArgumentParser(description="Quản lý Tour và Lịch trình Du lịch")
    parser.add_argument('--data-dir', type=Path, default=DATA_DIR, help="Thư mục dữ liệu JSON")
    args = parser.parse_args()
    root = tk.Tk()
    root.withdraw()
    try:
        from gui.app import TourApp
        service = TourService(JsonStore(args.data_dir / 'tours.json'), Session(args.data_dir / 'accounts.json'))
        TourApp(root, service, service.session)
    except (ImportError, ValueError, OSError, KeyError) as exc:
        messagebox.showerror("Không thể khởi động", f"{exc}\nKiểm tra dữ liệu và cài thư viện trong requirements.txt.", parent=root)
        root.destroy()
        return 1
    root.deiconify()
    root.mainloop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
