"""Ánh xạ tài khoản nội bộ với định dạng accounts.json của nhóm."""
from models.nguoi_dung import NguoiDung
from storage import JsonStore, StorageError


class AccountRepository(JsonStore):
    def __init__(self, path):
        super().__init__(path, ("accounts",))

    @staticmethod
    def _model(key, record):
        try:
            return NguoiDung(key, record["username"], ten_dang_nhap=record["username"],
                             mat_khau_hash=record["hash"], vai_tro=record["role"])
        except (KeyError, ValueError, TypeError) as exc:
            raise StorageError("Hồ sơ trong tệp tài khoản không hợp lệ.") from exc

    def get(self, key):
        row = self.read()["accounts"].get(key)
        return None if row is None else self._model(key, row)

    def all_users(self):
        return [self._model(key, row) for key, row in self.read()["accounts"].items()]

    def add(self, user, first=False):
        def insert(state):
            users = state["accounts"]
            if first and users:
                raise ValueError("Hệ thống đã có tài khoản quản trị.")
            if user.ma_nguoi_dung in users:
                raise ValueError("Tên đăng nhập đã tồn tại.")
            users[user.ma_nguoi_dung] = {"username": user.ten_dang_nhap,
                                         "role": user.vai_tro, "hash": user.mat_khau_hash}

        self.update(insert)

    def replace_password(self, key, previous_hash, new_hash):
        def change(state):
            row = state["accounts"].get(key)
            if row is None or row.get("hash") != previous_hash:
                raise ValueError("Tài khoản đã thay đổi. Hãy đăng nhập lại.")
            row["hash"] = new_hash

        self.update(change)
