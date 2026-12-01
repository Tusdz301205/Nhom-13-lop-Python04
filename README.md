# Phân công công việc – Nhóm 13

## Phạm Bảo Ngọc
- `NguoiDung` – Quản lý thông tin và vai trò người dùng
- `HanhKhach` – Quản lý thông tin hành khách
- `YeuCauHuy` – Quản lý yêu cầu hủy đăng ký tour
- `DanhGiaTour` – Quản lý đánh giá, nhận xét tour

## Trang Trung Tiến
- `DatTour` – Quản lý đơn đăng ký tour
- `DotKhoiHanh` – Quản lý đợt khởi hành, sức chứa và giá
- `DichVu` – Quản lý các dịch vụ du lịch
- `DichVuDatTour` – Quản lý dịch vụ được chọn trong đơn đặt tour

## Hồ Ngọc Tú
- `Tour` – Quản lý thông tin tour
- `DiemDen` – Quản lý thông tin điểm đến
- `LichTrinh` – Quản lý lịch trình của tour
- `HoatDongLichTrinh` – Quản lý hoạt động trong lịch trình

## Chạy bản tiến độ

Dùng Python 3.12 có Tkinter. Tại thư mục chứa `main.py`, chạy các lệnh sau trong PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python demo.py
.\.venv\Scripts\python main.py
```

Lần đầu mở ứng dụng, tự đặt tên và mật khẩu Admin (tối thiểu 8 ký tự). Admin dùng **Tạo nhân viên** để thêm tài khoản User. Có thể chạy ngay `main.py` để bắt đầu với danh mục trống. Hai lệnh `demo.py` và `main.py` cùng chấp nhận `--data-dir THU_MUC` để chọn bộ dữ liệu riêng. Trình nạp mẫu từ chối ghi vào kho đã có nghiệp vụ.

### Thử một đơn đăng ký

1. Ở **Tour và lịch trình**, nhấp đúp tour Huế để xem hai ngày, giờ hoạt động và sơ đồ tuyến. Admin có thể tạo tour ngừng kinh doanh, khai báo lịch và bảng giá rồi kích hoạt tour.
2. Chọn **Đợt khởi hành · Tìm kiếm**, tìm Huế và chọn đợt HUE01. Với đợt tự tạo, Admin cần mở bán trước. Giá tham chiếu dùng để lọc là mức vé cao nhất trong bảng giá theo tuổi, chưa cộng dịch vụ.
3. Chọn **Đăng ký khách**, nhập mã đơn mới, tên liên hệ, email và số điện thoại. Chẳng hạn nhập danh sách khách `[{"name":"Khách mẫu","birth_date":"1995-05-10"}]` và mã dịch vụ `["AN","XE"]`. Với dữ liệu mẫu, một vé người lớn 750.000 đồng, một bữa ăn 90.000 đồng và một lần đón riêng 200.000 đồng cho giá trị đơn **1.040.000 đồng**. Bảng giá này chỉ là dữ liệu minh họa.
4. Đóng và mở lại ứng dụng. Xem tổng tiền và dịch vụ ở **Chi tiết đơn**. Sau khi nhân viên yêu cầu hủy, đối chiếu số chỗ và doanh thu trước/sau khi Admin duyệt hủy.
5. Admin mở **Thống kê dự kiến** để xem hoặc xuất số liệu. Ngày dùng giờ địa phương. Doanh thu dự kiến là tổng giá trị đơn còn hiệu lực.

### Dữ liệu và kiểm thử

`data/accounts.json` lưu tài khoản với salt ngẫu nhiên và mã băm PBKDF2. `data/tours.json` lưu tour, đợt, đơn cùng các bản giá chốt. Dữ liệu vận hành và file sao lưu nằm ngoài Git. Khi cần khôi phục, đóng các phiên ứng dụng, giữ bản sao của tệp bị lỗi rồi chép tệp cùng tên có đuôi `.json.bak` về `.json`. Bản sao lưu chứa phiên bản trước lần ghi gần nhất. Nguồn mẫu có thể tái tạo tại `examples/tours.json`.

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m tests.progress_demo
```

Lệnh thứ hai chạy bằng thư mục tạm và tái tạo bảng `docs/test_cases.json`. Bằng chứng của lần kiểm tra tiến độ được lưu trong `docs/evidence/`. Dữ liệu mẫu và giá minh họa do nhóm có thể điều chỉnh. Giao diện chọn ngày sử dụng [tkcalendar](https://github.com/j4321/tkcalendar).

### Cập nhật GitHub sau khi nhóm duyệt

Bản tiến độ được chuẩn bị trên nhánh `codex/tien-do-tour-v1` từ commit `2446fd6`. Đối chiếu trạng thái và thay đổi của nhánh trước khi xuất bản.

```powershell
git status --short --branch
git remote -v
git fetch origin
git log --oneline --left-right origin/main...HEAD
git diff --stat origin/main...HEAD
```

Khi nhóm quyết định gửi, chạy `git push -u origin codex/tien-do-tour-v1`, rồi mở Pull Request với nhánh đích `main`. Nếu `main` có thay đổi mới, tích hợp thay đổi đó trên nhánh làm việc và chạy lại kiểm thử trước khi đề nghị merge.
