"""Khởi tạo dữ liệu nghiệp vụ minh họa, giữ nguyên tài khoản của người dùng."""
import argparse
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

from config import DATA_DIR
from storage import JsonStore

SAMPLE = Path(__file__).resolve().parent / "examples" / "tours.json"


def load_demo(data_dir):
    if not SAMPLE.is_file():
        raise ValueError("Thiếu tệp mẫu examples/tours.json.")
    sample = JsonStore(SAMPLE).read()
    # Đợt mẫu luôn ở tương lai để có thể lặp lại bài thực hành ở học kỳ sau.
    for index, dep in enumerate(sample["departures"].values(), start=1):
        start = date.today() + timedelta(days=7 * index)
        dep["starts_at"] = datetime.combine(start, time(7, 30)).isoformat()

    def populate(state):
        if any(state.values()):
            raise ValueError("Thư mục đã có dữ liệu nghiệp vụ. Hãy chọn thư mục thực hành trống.")
        state.update(sample)

    JsonStore(Path(data_dir) / "tours.json").update(populate)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()
    try:
        load_demo(args.data_dir)
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"Đã tạo tour và đợt mẫu tại {args.data_dir}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
