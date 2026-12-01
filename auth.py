"""Tạo tài khoản nội bộ, xác thực mật khẩu và quản lý quyền theo phiên."""
import hashlib
import hmac
import secrets

from account_repository import AccountRepository
from config import PASSWORD_ITERATIONS
from models.nguoi_dung import NguoiDung
from storage import StorageError


class PasswordHasher:
    @staticmethod
    def encode(password):
        if not isinstance(password, str) or len(password) < 8:
            raise ValueError("Mật khẩu cần ít nhất 8 ký tự.")
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
        return f"{PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"

    @staticmethod
    def matches(password, encoded):
        if not isinstance(password, str):
            return False
        try:
            count, salt, expected = encoded.split("$")
            if int(count) != PASSWORD_ITERATIONS or len(salt) != 32 or len(expected) != 64:
                raise ValueError
            actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(count))
            return hmac.compare_digest(actual, bytes.fromhex(expected))
        except (ValueError, AttributeError, TypeError) as exc:
            raise StorageError("Dữ liệu mã băm tài khoản bị lỗi.") from exc


class Session:
    ROLES = {"QUAN_TRI_VIEN": "Admin", "NHAN_VIEN": "User"}

    def __init__(self, path):
        self.accounts = AccountRepository(path)
        self.logout()

    @staticmethod
    def _key(username):
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Nhập tên đăng nhập.")
        return username.strip().casefold()

    @classmethod
    def _role(cls, user):
        if user.vai_tro not in cls.ROLES:
            raise StorageError("Vai trò trong tệp tài khoản không hợp lệ.")
        return cls.ROLES[user.vai_tro]

    def needs_setup(self):
        return not self.accounts.read()["accounts"]

    def _create(self, username, password, first):
        key = self._key(username)
        role = "QUAN_TRI_VIEN" if first else "NHAN_VIEN"
        user = NguoiDung(key, username, ten_dang_nhap=username,
                         mat_khau_hash=PasswordHasher.encode(password), vai_tro=role)
        self.accounts.add(user, first=first)

    def setup_admin(self, username, password):
        self._create(username, password, True)

    def create_user(self, username, password):
        self.require("Admin")
        self._create(username, password, False)

    def list_users(self):
        self.require("Admin")
        return [{"username": u.ten_dang_nhap, "role": self._role(u)} for u in self.accounts.all_users()]

    def login(self, username, password):
        self.logout()
        key = self._key(username)
        user = self.accounts.get(key)
        if user is None or not PasswordHasher.matches(password, user.mat_khau_hash):
            raise ValueError("Sai tên đăng nhập hoặc mật khẩu.")
        self.role = self._role(user)
        self.username = key
        return self.role

    def change_password(self, old, new):
        self.require("Admin", "User")
        user = self.accounts.get(self.username)
        if user is None or not PasswordHasher.matches(old, user.mat_khau_hash):
            raise ValueError("Mật khẩu hiện tại không đúng.")
        self.accounts.replace_password(self.username, user.mat_khau_hash, PasswordHasher.encode(new))

    def logout(self):
        self.username = None
        self.role = None

    def require(self, *roles):
        if self.role not in roles:
            raise PermissionError("Tài khoản chưa đăng nhập hoặc không có quyền thực hiện.")
