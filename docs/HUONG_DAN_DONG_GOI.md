# Quản lý Tour · Chạy bản Windows
## Cài và khởi chạy
1. Giải nén **toàn bộ** `QuanLyTour-Windows.zip` vào một thư mục mới trên Windows x64. Giữ `QuanLyTour.exe` và thư mục `_internal` cạnh nhau. Không chạy từ trong ZIP và không chép riêng EXE.
2. Mở `QuanLyTour.exe`. Không cần cài Python, thư viện hoặc cấp quyền quản trị Windows. Lần đầu, ứng dụng sao chép danh mục công bố sang hồ sơ của bạn và hiện màn hình tạo tài khoản quản trị. Không có mật khẩu mặc định.
3. Dữ liệu hoạt động của **bản EXE** nằm tại `%LOCALAPPDATA%\Nhom13\QuanLyTour\data`, không nằm cạnh EXE. Sao lưu cả thư mục sau khi đã đóng ứng dụng. Bản chạy mã nguồn vẫn dùng `data/` như trước. Để dùng một kho đã có, chọn một bản sao lưu an toàn, không trộn hai kho:
   ```powershell
   .\QuanLyTour.exe --data-dir "D:\TourData"
   ```
4. **Chạy thử bằng dữ liệu minh họa** (kho riêng, không ghi đè kho hoạt động):
   ```powershell
   .\QuanLyTour.exe --demo
   ```
   Lần đầu chương trình tạo kho `%LOCALAPPDATA%\Nhom13\QuanLyTour\demo-data` từ `examples/tours.json`, với các đợt ở tương lai, và yêu cầu tạo tài khoản cho kho thử. Các lần mở `--demo` sau giữ nguyên chỉnh sửa. Không dùng đồng thời `--demo` và `--data-dir`.
5. Nâng cấp bằng cách giải nén bản mới sang thư mục khác. Không xóa kho người dùng. Danh mục mẫu và 10 ảnh kèm ghi công được đóng gói sẵn; các tính năng truy vấn nguồn ngoài vẫn cần mạng. Bản học phần chưa ký số; chỉ mở gói do nhóm cung cấp và đối chiếu SHA-256 trước khi phát hành.

## Đóng gói lại từ mã nguồn
Môi trường build: Windows x64, Python 3.12 có Tcl/Tk. Thực hiện ở gốc dự án. Không cần cài công cụ build trên máy người dùng cuối.
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -B tools\build_windows.py
```
Nếu đã có môi trường phát triển phù hợp, bỏ qua bước tạo lại venv. Để giữ nguyên các gói đang cài trong `.venv`, có thể cài phần build vào thư mục **mới** bằng `pip install --target .report-qa\build-tools\site -r requirements-build.txt`, rồi chạy script với `--tools-dir .report-qa\build-tools\site`. Không dùng máy Linux để build EXE Windows.

Mỗi lần build được lưu tại `.report-qa/windows-release/<mốc-thời-gian>/`: ZIP phát hành, thư mục `dist/QuanLyTour/`, `build.log` và `build-info.json` (SHA-256). Script chỉ gom mã được ứng dụng import, danh mục JSON công bố, dữ liệu ví dụ và ảnh/ghi công. Không đưa kho `data/`, tệp tài khoản thật, `.git` hoặc thư mục kiểm thử của người phát triển vào gói. Kiểm hash ZIP bằng `Get-FileHash .\QuanLyTour-Windows.zip -Algorithm SHA256`.

## Kiểm tra bản phát hành
Chạy `.\.venv\Scripts\python.exe -B tools\smoke_windows_release.py "<đường-dẫn-đến-QuanLyTour-Windows.zip>"` trên máy build. Script giải nén vào một thư mục mới có khoảng trắng, đổi thư mục làm việc, dùng hồ sơ dữ liệu trống riêng, bỏ biến môi trường Python và chạy **chính EXE** ở chế độ thường lẫn `--demo`. Kiểm tra cửa sổ ứng dụng và dữ liệu khởi tạo; ghi `smoke-result.json` dưới `smoke-.../` cạnh ZIP. Việc này kiểm tra tính di động trên máy hiện tại, **không thay thế** chạy trên máy sạch.

Để nghiệm thu độc lập: chép duy nhất ZIP sang một máy Windows x64 không cài Python, kiểm hash, mở app, tạo Admin thử, đăng nhập, xem ảnh/Hạ Long, mở lịch chọn ngày và xuất một báo cáo thử. Đóng rồi mở lại để xác nhận dữ liệu vẫn còn. Ghi phiên bản Windows, DPI và kết quả; không dùng chung kho thật.
