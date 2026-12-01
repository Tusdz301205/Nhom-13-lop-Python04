"""Phục hồi tệp nghiệp vụ ở máy vận hành từ bản sao trước lần ghi gần nhất."""
import argparse
from pathlib import Path

from config import DATA_DIR
from storage import JsonStore, StorageError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()
    store = JsonStore(args.data_dir / "tours.json")
    try:
        previous = store.restore_backup()
    except StorageError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Đã khôi phục {store.path} từ {store.backup_path}.")
    if previous:
        print(f"Bản trước khi phục hồi: {previous}")


if __name__ == "__main__":
    main()
