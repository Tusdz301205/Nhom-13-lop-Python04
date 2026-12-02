# Thay đổi từ bản tiến độ V1

Mốc đối chiếu là `ed0f9c1` trên nhánh `codex/tien-do-tour-v1`. Chi tiết riêng của đợt hoàn thiện báo cáo và GUI ngày 02/12/2026 nằm trong [bảng bàn giao](ban_giao_gui_bao_cao.md). Hai phiên bản dùng cùng định dạng kho nghiệp vụ Tour, đợt và đơn. Nhóm tiếp tục sử dụng Python 3.12, Tkinter, ttk, tkcalendar và tệp JSON. Các thay đổi tích hợp, giao diện, kiểm thử và tài liệu trong đợt này có sự hỗ trợ của Codex.

## Số lớp trước và sau

| Nhóm | V1 | Bản nâng cấp | Thay đổi chính |
| --- | ---: | ---: | --- |
| Model / Domain | 12 | 12 | Giữ 12 lớp được phân công. `DatTour` tính theo giá vé từng khách, hỗ trợ vé miễn phí và dữ liệu V1 thiếu ngày hoặc người tạo. `DotKhoiHanh` kiểm tra sức chứa, trạng thái và hỗ trợ đợt nháp chưa định giá. |
| Service / Manager | 1 | 7 | Sửa `TourService` để giữ các điểm gọi V1. Thêm `ServiceBase`, `CatalogService`, `LichTrinhService`, `DotKhoiHanhService`, `DatTourService` và `BaoCaoService`. |
| Repository / Storage | 2 | 4 | Mở rộng `JsonStore`, giữ ngoại lệ `StorageError`. Thêm `DomainMapper` để dựng đối tượng nghiệp vụ và `AccountRepository` để đọc, cập nhật tài khoản. |
| GUI / Tkinter | 3 | 10 | `MainWindow` thay lớp `TourApp`, tên cũ là bí danh để các điểm khởi chạy trước đây vẫn hoạt động. `Dialog` thay `Form`. Sửa `DataTable`. Thêm `TourView`, `ItineraryView`, `DepartureView`, `BookingView`, `CancellationView`, `ReportView`, `AccountView`. |
| Utilities / Authentication | 1 | 2 | `Session` điều phối phiên, vai trò và tài khoản. Thêm `PasswordHasher` để tạo, xác minh mã băm và đọc tài khoản V1. |
| **Tổng** | **19** | **35** | Đếm khai báo lớp cấp module trong mã sản phẩm. Các lớp kiểm thử, thư viện, bí danh và bộ dựng tài liệu nằm ngoài phép đếm. |

Tra cứu thuộc tính, phương thức, lớp cha và module trong [kiểm kê 35 lớp](class_inventory.json). Bảng riêng mô tả nơi từng model tham gia xác thực, tính toán hoặc chuyển trạng thái. [Đối chiếu model](doi_chieu_model.md) · [Sơ đồ lớp Mermaid](uml_he_thong.mmd)

## Nghiệp vụ và màn hình

- **Tổng quan và tài khoản.** Sidebar và chỉ số theo vai trò. Admin thiết lập tài khoản đầu tiên, tạo nhân viên. Nhân viên đăng nhập để lập đơn. Quyền tài chính được kiểm tra tại Service.
- **Tour và lịch trình.** Nhập từng dòng giá, dịch vụ, ngày và hoạt động. Treeview trình bày giờ và địa điểm. Canvas nối các điểm dừng theo thứ tự. Dữ liệu V1 thiếu cờ nhóm người lớn dùng nhóm chứa tuổi 18 khi có.
- **Đợt khởi hành.** Chọn ngày trên lịch, đặt giờ, sức chứa và dịch vụ áp dụng. Đợt mới đóng bán. Sức chứa cùng chi phí trong một lần lưu được cập nhật trong cùng giao dịch.
- **Đơn đăng ký.** Nhập liên hệ, chọn ngày sinh từng hành khách, chọn dịch vụ và xem bảng tính trước khi xác nhận. Nếu một dòng giá hoặc số lượng đã thay đổi, hệ thống yêu cầu xem lại báo giá. Sau đơn đầu tiên, chính sách giá, dịch vụ và lịch trình thuộc bản chốt của đợt.
- **Yêu cầu hủy.** Yêu cầu đang chờ vẫn giữ chỗ và vẫn tính vào doanh thu dự kiến. Admin duyệt hủy thì hệ thống cập nhật đơn và trả chỗ. Bản chốt và lịch sử được giữ lại.
- **Thống kê.** Lọc theo ngày hoặc tháng khởi hành, xem số khách, tỷ lệ lấp đầy, doanh thu và chi phí dự kiến. Có thể xuất bảng hiện tại sang CSV hoặc JSON.

## Tệp mã nguồn và hồ sơ

Đường dẫn trong bảng tính từ thư mục gốc dự án.

| Khu vực | Tệp được thêm hoặc cập nhật |
| --- | --- |
| Điểm vào, xác thực và lưu trữ | `main.py`, `auth.py`, `account_repository.py`, `service.py`, `repositories.py`, `storage.py`, `json_schema.py`, `restore.py` |
| Domain và dữ liệu mẫu | `models/dat_tour.py`, `models/dot_khoi_hanh.py`, `models/pricing.py`, `examples/tours.json` |
| Nghiệp vụ | Trong `services/` gồm `__init__.py`, `base.py`, `catalog.py`, `itinerary.py`, `departures.py`, `bookings.py`, `reports.py` |
| Giao diện | Trong `gui/` gồm `app.py`, `widgets.py`, `catalog.py`, `departures.py`, `bookings.py`, `reports.py`, `accounts.py` |
| Kiểm thử | Trong `tests/` gồm `gui_progress.py`, `progress_demo.py`, `test_auth_storage.py`, `test_service_upgrade.py` |
| Hướng dẫn và hiện trạng | `README.md`, `docs/hien_trang_du_an.md`, `docs/thay_doi_ban_nang_cap.md`, `docs/doi_chieu_model.md`, `docs/git_summary.txt` |
| Word và UML | Trong `docs/` gồm `Bao_cao_tien_do_Nhom13.docx`, `build_report.py`, `report_content.py`, `render_word.ps1`, `upgrade_facts.json`, `build_uml.py`, `class_inventory.json`, `uml_he_thong.mmd`, `uml_tich_hop.png`, `uml_dang_ky.png` |
| Minh chứng | `docs/test_cases.json`, `docs/test_summary.txt`; trong `docs/evidence/` có `unittest.txt`, `gui_tests.txt`, `v1_compatibility.txt` và bốn ảnh `upgrade_tong_quan.png`, `upgrade_lich_trinh.png`, `upgrade_bao_gia.png`, `upgrade_thong_ke.png` |

## Kết quả đã xác minh

| Phép kiểm tra | Kết quả |
| --- | --- |
| Chạy lại mốc V1 | 80/80 unittest và 16/16 ca tích hợp đạt. |
| Chạy bản nâng cấp trên Windows, Python 3.12.10 | 100/100 unittest và 23/23 ca tích hợp đạt. Có ca vé miễn phí, giá trẻ em cao hơn giá người lớn, báo giá thay đổi nhưng giữ nguyên tổng, rollback khi lưu lỗi, khôi phục và quyền truy cập. |
| Các cửa sổ Tkinter thật | Mở đủ 8 màn hình Admin, tạo nhân viên, tạo Tour và lịch, mở bán, đăng nhập vai trò nhân viên, báo giá 1.040.000 đồng, xác nhận đơn, gửi yêu cầu hủy, xuất CSV/JSON, duyệt và lấy lại 12 chỗ. Kịch bản tự động thao tác trên widget, dùng kho tạm và chọn đường dẫn xuất thử. |
| Dữ liệu V1 thực | Dùng mã V1 tạo tài khoản và đơn, sau đó mở ở V2. Bổ sung khách thành 1.580.000 đồng. Duyệt hủy và đọc lại file xác nhận 12 chỗ trống, bản chốt cũ giữ nguyên. |
| Báo cáo Word | Bản hiện hành có 25 trang, 8 phần nội dung, 3 bảng và 8 hình. Có bốn sơ đồ và bốn ảnh ứng dụng đã nâng cấp. Mục lục và danh mục hình/bảng đã cập nhật trong Word. |

[Bảng 23 ca tích hợp](test_cases.json) · [Log unittest](evidence/unittest.txt) · [Log GUI](evidence/gui_tests.txt) · [Log đọc lại dữ liệu V1](evidence/v1_compatibility.txt) · [Báo cáo Word](Bao_cao_tien_do_Nhom13.docx)

## Phần tiếp tục trước khi nộp cuối kỳ

API/Crawl kèm dữ liệu thu được, đóng gói bộ cài và chạy bản phân phối trên máy khác. Hai lớp `DiemDen` và `DanhGiaTour` đang ở phạm vi model. Tuyến minh họa lấy tên điểm từ lịch trình. Nhóm còn cần thử khả năng sử dụng với người dùng thực tế và mở rộng kiểm tra các đường lỗi trên GUI.

Nhánh làm việc hiện ở máy của nhóm. Khi nhóm chọn thời điểm chia sẻ, có thể dùng nhánh `codex/tien-do-tour-v1` để mở Pull Request vào `main` sau khi rà soát. [Trạng thái Git cục bộ](git_summary.txt)
