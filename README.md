# Quản lý Tour và Lịch trình Du lịch

Ứng dụng desktop của Nhóm 13, lớp Python04, đề tài 19. Admin quản lý tour, lịch trình, sức chứa và báo cáo. Nhân viên tra cứu từng đợt khởi hành, đăng ký khách, bổ sung dịch vụ và lập yêu cầu hủy. Doanh thu và chi phí trong ứng dụng là các giá trị dự kiến.

## Cài đặt trên Windows

Cần Python 3.12 có Tkinter và thư viện chọn ngày tkcalendar. Từ thư mục chứa `main.py`, chạy trong PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python demo.py
.\.venv\Scripts\python main.py
```

`demo.py` nạp tour Huế hai ngày vào kho nghiệp vụ trống và đặt đợt khởi hành vào tương lai. Để bắt đầu với danh mục trống, chạy thẳng `main.py`. Cả hai lệnh nhận tùy chọn `--data-dir THU_MUC`. Ở lần mở đầu tiên, nhập tên và mật khẩu ít nhất 8 ký tự để tạo tài khoản Admin. Để thử vai trò User, tạo một tài khoản nhân viên ở màn hình tài khoản rồi đăng xuất và đăng nhập lại.

## Thử quy trình đặt tour

1. Mở mục lịch trình để xem hai ngày của tour Huế. Treeview hiển thị hoạt động theo ngày và giờ. Canvas thể hiện thứ tự các điểm dừng.
2. Mở danh sách đợt khởi hành. Lọc theo Huế để tìm HUE01 với 12 chỗ. Cột giá và bộ lọc sử dụng **giá vé người lớn** trước khi cộng dịch vụ.
3. Chọn HUE01 và nhập người liên hệ. Thêm một hành khách người lớn và chọn dịch vụ bữa trưa, đón riêng. Với chính sách mẫu, giá vé 750.000 đồng cộng 90.000 đồng tiền ăn và 200.000 đồng tiền xe cho **tổng giá trị 1.040.000 đồng**. Kiểm tra báo giá rồi xác nhận đăng ký.
4. Mở đơn vừa tạo để kiểm tra hành khách và dịch vụ. Thoát và mở lại ứng dụng với cùng thư mục dữ liệu để xem đơn đã lưu.
5. Nhân viên gửi yêu cầu hủy. Trước khi Admin duyệt, đợt vẫn còn 11 chỗ và báo cáo tính cả giá trị đơn. Khi Admin duyệt, đợt trở lại 12 chỗ, đơn còn trong lịch sử và doanh thu dự kiến của đơn đó về 0.

Với tour tự tạo, Admin có thể lưu bản nháp, khai báo đủ lịch trình và đánh dấu một nhóm giá người lớn trước khi kích hoạt. Mỗi đợt mới mặc định đóng bán. Admin chọn danh sách dịch vụ áp dụng, khai báo sức chứa và mở bán trước khi nhận khách. Đơn đầu tiên chốt chính sách giá, dịch vụ và lịch trình cho đợt.

## Mã nguồn và dữ liệu

| Thành phần | Vai trò |
| --- | --- |
| `main.py`, `gui/` | Khởi động Tkinter, điều hướng và các biểu mẫu theo vai trò |
| `service.py`, `services/` | API ứng dụng, nghiệp vụ tour, đợt, báo giá, đặt chỗ, hủy và thống kê |
| `models/`, `repositories.py` | Các lớp miền nghiệp vụ và phép ánh xạ bản ghi với đối tượng |
| `auth.py`, `account_repository.py` | Xác thực, phân quyền và truy xuất tài khoản |
| `storage.py`, `json_schema.py`, `restore.py` | Ghi JSON dưới khóa, kiểm tra cấu trúc và liên kết, khôi phục bản sao |
| `examples/tours.json`, `demo.py` | Chính sách giá và dịch vụ minh họa, nạp dữ liệu mẫu |
| `tests/`, `docs/evidence/` | Kiểm thử và bằng chứng lần chạy của bản tiến độ |

`data/tours.json` lưu tour, đợt và đơn. `data/accounts.json` lưu tài khoản và mã băm PBKDF2 có salt. Dữ liệu vận hành nằm ngoài Git. Tệp V1 tiếp tục dùng được. Với bảng giá V1 chưa có cờ `is_adult`, ứng dụng đọc giá nhóm chứa tuổi 18. Nếu không thể xác định giá, đợt vẫn xuất hiện khi xem toàn bộ và sẽ bị loại khi lọc theo khoảng giá. Với dữ liệu mới, Admin chọn nhóm người lớn của từng tour.

Sau mỗi lần cập nhật một tệp đã tồn tại, bản trước lần ghi nằm ở tệp cùng tên có đuôi `.json.bak`. Để phục hồi **dữ liệu nghiệp vụ** từ bản này, đóng ứng dụng rồi chạy lệnh bên dưới. Công cụ kiểm tra bản sao, giữ lại nội dung tệp hiện tại ở một tệp riêng và in đường dẫn sau khi hoàn tất.

```powershell
.\.venv\Scripts\python restore.py --data-dir data
```

## Kiểm thử và hồ sơ tiến độ

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m tests.progress_demo
.\.venv\Scripts\python -m tests.gui_progress
```

Các kiểm thử nghiệp vụ dùng dữ liệu riêng. Lệnh thứ hai tái tạo bảng [kết quả tích hợp](docs/test_cases.json). Lệnh thứ ba mở các cửa sổ Tkinter thật và thực hiện luồng đăng ký, báo giá, duyệt hủy trên kho tạm. Chi tiết phiên bản nằm trong [danh sách thay đổi](docs/thay_doi_ban_nang_cap.md). Nhóm có thể xem [báo cáo Word](docs/Bao_cao_tien_do_Nhom13.docx), [hiện trạng dự án](docs/hien_trang_du_an.md), [sơ đồ lớp](docs/uml_he_thong.mmd) và [đối chiếu các model](docs/doi_chieu_model.md).

## Phân công lớp ban đầu

| Thành viên | Các Class được phân công |
| --- | --- |
| Hồ Ngọc Tú | Tour, DiemDen, LichTrinh, HoatDongLichTrinh |
| Trang Trung Tiến | DatTour, DotKhoiHanh, DichVu, DichVuDatTour |
| Phạm Bảo Ngọc | NguoiDung, HanhKhach, YeuCauHuy, DanhGiaTour |

Bản tiến độ được giữ trên nhánh local `codex/tien-do-tour-v1`. Khi nhóm duyệt việc chia sẻ, có thể đối chiếu `git diff main...HEAD` và mở Pull Request từ nhánh chức năng. Các phần còn lại trước cuối kỳ gồm API/Crawl lưu JSON, đóng gói và kiểm thử bản phân phối trên máy khác.
