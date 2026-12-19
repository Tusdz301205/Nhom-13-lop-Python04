# TourDesk trên Windows x64

## Chạy bản nộp

Giải nén `NHOM_13_BAITAPLON.RAR`, mở thư mục `02_Ung_dung` rồi nhấp đúp vào **TourDesk.exe**. Khi chuyển ứng dụng sang máy khác, chỉ cần chép tệp EXE. Python, thư viện, danh mục tour và ảnh đã được đóng gói sẵn. Tính năng tra cứu API cần kết nối mạng.

Lần đầu mở một kho dữ liệu, hãy tạo Admin với mật khẩu từ 8 ký tự. Kho chính có 19 tour và chưa có đợt khởi hành. Để thử đặt chỗ trên chuyến Huế, mở PowerShell tại thư mục chứa EXE và chạy lệnh sau.

```powershell
.\TourDesk.exe --demo
```

Kho thử tạo chuyến `HUE01` từ `examples/tours.json` và lưu các thay đổi cho lần sau. Mỗi kho có tài khoản riêng.

## Sao lưu và chuyển dữ liệu

Đóng ứng dụng trước khi sao chép toàn bộ thư mục dữ liệu. Tệp EXE không chứa tài khoản hoặc đơn đăng ký bạn đã tạo.

| Cách chạy | Thư mục dữ liệu |
| --- | --- |
| Mở TourDesk.exe | `%LOCALAPPDATA%\Nhom13\QuanLyTour\data` |
| Chạy TourDesk.exe với `--demo` | `%LOCALAPPDATA%\Nhom13\QuanLyTour\demo-data` |
| Chạy main.py theo mặc định | `data` trong dự án |

Bạn có thể dán đường dẫn bắt đầu bằng `%LOCALAPPDATA%` vào thanh địa chỉ File Explorer. Để dùng bản sao trên máy mới, đặt thư mục dữ liệu tại vị trí có quyền ghi rồi chỉ định đúng đường dẫn mỗi khi chạy. Ví dụ dưới đây dùng thư mục `D:\TourData`.

```powershell
.\TourDesk.exe --data-dir "D:\TourData"
```

Chọn riêng một trong hai tùy chọn `--demo` và `--data-dir`. Khi nâng cấp, giữ bản sao lưu riêng và tránh trộn tệp từ hai kho.

## Đóng gói lại thành một EXE

Trên máy đóng gói, dùng Windows x64 và Python 3.12 có Tcl/Tk. Mở PowerShell ở thư mục chứa `main.py`. Nếu có sẵn môi trường ảo phù hợp, bỏ qua lệnh đầu tiên.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -B tools\build_windows.py --onefile
```

`requirements.txt` lưu kết quả `pip freeze` của môi trường chạy ứng dụng trước khi cài PyInstaller. Công cụ đóng gói được quản lý riêng trong `requirements-build.txt`.

Script dùng PyInstaller với `--onefile --windowed` và thêm các tài nguyên của TourDesk. Dòng `Build` cho biết thư mục kết quả bên trong `.report-qa\windows-release`. Thư mục này chứa `dist\QuanLyTour.exe`, nhật ký `build.log` và `build-info.json` có mã SHA-256. Khi chuẩn bị bài nộp, sao chép EXE đã kiểm tra sang `02_Ung_dung` và đặt tên bản sao là `TourDesk.exe`.

## Kiểm tra trước khi phân phối

Thay `<thu-muc-build>` bằng đường dẫn mà script vừa in ra. Giữ nguyên cấu trúc thư mục để công cụ tìm được `build-info.json`.

```powershell
.\.venv\Scripts\python.exe -B tools\smoke_windows_release.py "<thu-muc-build>\dist\QuanLyTour.exe"
```

Công cụ kiểm tra mã SHA-256, chép riêng EXE vào thư mục mới, tạo hồ sơ Windows tạm và loại Python khỏi `PATH` của ứng dụng. Công cụ kiểm tra cửa sổ cùng dữ liệu khởi tạo khi chạy thường, chạy `--demo` và chạy với `--data-dir`. Xem kết quả ở `smoke-…\smoke-result.json` trong thư mục build.

Để thử trên máy Windows x64 khác chưa cài Python, chép riêng EXE, đối chiếu SHA-256, mở ứng dụng và tạo Admin thử. Đăng nhập, xem ảnh Hạ Long, mở lịch chọn ngày và xuất thử một báo cáo. Đóng rồi mở lại để kiểm tra dữ liệu đã lưu. Bản học phần chưa ký số, vì vậy hãy kiểm tra nguồn tệp trước khi mở.

## Tùy chọn phát hành dạng ZIP

Nếu bỏ `--onefile` khi đóng gói, script tạo `QuanLyTour-Windows.zip`. Với bản ZIP, giải nén toàn bộ và giữ `QuanLyTour.exe` cạnh thư mục `_internal`. Công cụ kiểm tra cũng nhận đường dẫn tới ZIP ngay trong thư mục build.
