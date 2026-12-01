"""Tài khoản nội bộ và phiên hiện hành. Tài khoản khách hàng không cần đăng nhập."""
import hashlib
import hmac
import secrets

from config import PASSWORD_ITERATIONS
from models.nguoi_dung import NguoiDung
from storage import JsonStore, StorageError


class Session:
    ROLES = {"QUAN_TRI_VIEN": "Admin", "NHAN_VIEN": "User"}

    def __init__(self, path):
        self.accounts = JsonStore(path, ("accounts",))
        self.logout()

    @staticmethod
    def _key(username):
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Nhập tên đăng nhập.")
        return username.strip().casefold()

    @staticmethod
    def _encode(password):
        if not isinstance(password, str) or len(password) < 8:
            raise ValueError("Mật khẩu cần ít nhất 8 ký tự.")
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
        return f"{PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"

    @staticmethod
    def _matches(password, encoded):
        try:
            count, salt, expected = encoded.split("$")
            if int(count) != PASSWORD_ITERATIONS or len(salt) != 32 or len(expected) != 64:
                raise ValueError
            actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(count))
            return hmac.compare_digest(actual, bytes.fromhex(expected))
        except (ValueError, AttributeError, TypeError) as exc:
            raise StorageError("Dữ liệu mã băm tài khoản bị lỗi.") from exc

    def needs_setup(self):
        return not self.accounts.read()["accounts"]

    def _create(self, username, password, first):
        key = self._key(username)
        role = "QUAN_TRI_VIEN" if first else "NHAN_VIEN"
        model = NguoiDung(key, username, ten_dang_nhap=username, mat_khau_hash=self._encode(password), vai_tro=role)

        def add(state):
            users = state["accounts"]
            if first and users:
                raise ValueError("Hệ thống đã có tài khoản quản trị.")
            if key in users:
                raise ValueError("Tên đăng nhập đã tồn tại.")
            users[key] = {"username": model.ten_dang_nhap, "role": model.vai_tro, "hash": model.mat_khau_hash}

        self.accounts.update(add)

    def setup_admin(self, username, password):
        self._create(username, password, True)

    def create_user(self, username, password):
        self.require("Admin")
        self._create(username, password, False)

    def login(self, username, password):
        self.logout()
        key = self._key(username)
        record = self.accounts.read()["accounts"].get(key)
        if record is None or not self._matches(password, record.get("hash")):
            raise ValueError("Sai tên đăng nhập hoặc mật khẩu.")
        if record.get("role") not in self.ROLES:
            raise StorageError("Vai trò trong tệp tài khoản không hợp lệ.")
        self.username = key
        self.role = self.ROLES[record["role"]]
        return self.role

    def change_password(self, old, new):
        self.require("Admin", "User")

        def change(state):
            record = state["accounts"].get(self.username)
            if record is None or not self._matches(old, record.get("hash")):
                raise ValueError("Mật khẩu hiện tại không đúng.")
            record["hash"] = self._encode(new)

        self.accounts.update(change)

    def logout(self):
        self.username = None
        self.role = None

    def require(self, *roles):
        if self.role not in roles:
            raise PermissionError("Tài khoản chưa đăng nhập hoặc không có quyền thực hiện.")
