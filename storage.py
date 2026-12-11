"""Đọc/ghi JSON và phục hồi bản sao gần nhất dưới khóa hệ điều hành."""
import json
import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

from json_schema import validate_travel_data


class StorageError(ValueError):
    """Lỗi dữ liệu có thể trình bày cho người vận hành."""


class JsonStore:
    def __init__(self, path, collections=("tours", "departures", "bookings")):
        self.path = Path(path)
        self.collections = tuple(collections)

    @property
    def backup_path(self):
        return self.path.with_suffix(".json.bak")

    def _validate(self, data):
        required = set(self.collections)
        optional = {"customers", "settings", "destinations"} if self.collections == ("tours", "departures", "bookings") else set()
        if not isinstance(data, dict) or not required <= set(data) <= required | optional:
            raise StorageError(f"{self.path.name}: cấu trúc dữ liệu không hợp lệ.")
        for name in data:
            records = data[name]
            if not isinstance(records, dict) or not all(isinstance(v, dict) for v in records.values()):
                raise StorageError(f"{self.path.name}: danh mục {name} bị lỗi.")
        if self.collections == ("tours", "departures", "bookings"):
            for name in self.collections:
                for code, record in data[name].items():
                    if code != record.get("code"):
                        raise StorageError(f"Mã {code} trong {name} khác với mã bản ghi.")
            for name, parent, field in (("departures", "tours", "tour_code"),
                                        ("bookings", "departures", "departure_code")):
                for code, record in data[name].items():
                    key = record.get(field)
                    if not isinstance(key, str) or key not in data[parent]:
                        raise StorageError(f"Bản ghi {code} thiếu liên kết {field} hợp lệ.")
            try:
                validate_travel_data(data)
            except ValueError as exc:
                raise StorageError(f"{self.path.name}: {exc}") from exc
        return data

    def _read_path(self, path):
        with path.open(encoding="utf-8-sig") as stream:
            try:
                data = self._validate(json.load(stream))
                if self.collections == ("tours", "departures", "bookings"):
                    # Older unlocked departures had no snapshot key. Normalize
                    # the returned copy without rewriting the file on startup.
                    for departure in data["departures"].values():
                        departure.setdefault("snapshot", None)
                return data
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise StorageError(f"{path.name} rỗng hoặc sai định dạng JSON. Hãy kiểm tra bản sao lưu.") from exc

    def read(self):
        try:
            return self._read_path(self.path)
        except FileNotFoundError:
            return {name: {} for name in self.collections}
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
                    self._replace(self.backup_path, self.read())
                self._replace(self.path, data)
                return result
        except PermissionError as exc:
            if exc.filename is None:
                raise
            raise StorageError(f"Không có quyền ghi {self.path.name}.") from exc
        except OSError as exc:
            raise StorageError(f"Không thể cập nhật {self.path.name}: {exc}") from exc

    def restore_backup(self):
        """Phục hồi dưới khóa ghi, giữ cả bản .bak và nội dung gốc (kể cả JSON lỗi)."""
        previous = None
        try:
            with self._lock():
                restored = self._read_path(self.backup_path)
                if self.path.exists():
                    with self.path.open("rb") as source, tempfile.NamedTemporaryFile(
                        dir=self.path.parent, prefix=self.path.name + ".before-restore-", delete=False
                    ) as saved:
                        previous = Path(saved.name)
                        shutil.copyfileobj(source, saved)
                        saved.flush()
                        os.fsync(saved.fileno())
                self._replace(self.path, restored)
                return previous
        except OSError as exc:
            raise StorageError(f"Không thể phục hồi {self.path.name}: {exc}") from exc
