"""Kho JSON cho ứng dụng desktop. Các lần cập nhật đọc lại dữ liệu dưới khóa hệ điều hành."""
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


class StorageError(ValueError):
    """Lỗi dữ liệu có thể trình bày cho người vận hành."""


class JsonStore:
    def __init__(self, path, collections=("tours", "departures", "bookings")):
        self.path = Path(path)
        self.collections = tuple(collections)

    def _validate(self, data):
        if not isinstance(data, dict) or set(data) != set(self.collections):
            raise StorageError(f"{self.path.name}: cấu trúc dữ liệu không hợp lệ.")
        for name in self.collections:
            records = data[name]
            if not isinstance(records, dict) or not all(isinstance(v, dict) for v in records.values()):
                raise StorageError(f"{self.path.name}: danh mục {name} bị lỗi.")
        return data

    def read(self):
        try:
            with self.path.open(encoding="utf-8-sig") as stream:
                return self._validate(json.load(stream))
        except FileNotFoundError:
            return {name: {} for name in self.collections}
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise StorageError(f"{self.path.name} rỗng hoặc sai định dạng JSON. Hãy kiểm tra bản sao lưu.") from exc
        except OSError as exc:
            raise StorageError(f"Không đọc được {self.path.name}: {exc}") from exc

    @contextmanager
    def _lock(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.with_suffix(".lock").open("a+b") as handle:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX)
            # Đóng handle sẽ nhả khóa, kể cả khi callback ném ngoại lệ.
            yield

    def _replace(self, path, data):
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                             prefix=path.name + ".", delete=False) as stream:
                temp_path = Path(stream.name)
                json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_path, path)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    def update(self, operation):
        try:
            with self._lock():
                data = self.read()
                result = operation(data)
                self._validate(data)
                if self.path.exists():
                    self._replace(self.path.with_suffix(".json.bak"), self.read())
                self._replace(self.path, data)
                return result
        except PermissionError as exc:
            # PermissionError từ phân quyền nghiệp vụ cũng có thể đến từ callback.
            if exc.filename is None:
                raise
            raise StorageError(f"Không có quyền ghi {self.path.name}.") from exc
        except OSError as exc:
            raise StorageError(f"Không thể cập nhật {self.path.name}: {exc}") from exc
