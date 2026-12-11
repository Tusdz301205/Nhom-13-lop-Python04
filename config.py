import os
import sys
from pathlib import Path

# PyInstaller's resource directory is read-only application material, never a user store.
if getattr(sys, "frozen", False):
    local = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    DATA_DIR = local / "Nhom13" / "QuanLyTour" / "data"
else:
    DATA_DIR = Path(__file__).resolve().parent / "data"
PASSWORD_ITERATIONS = 310_000

# Ngưỡng giao diện giúp điều hành nhận biết số chỗ ít dần, có thể đổi tại đây.
CAPACITY_WARNING_PERCENT = 80
CAPACITY_CRITICAL_PERCENT = 90
