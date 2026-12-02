# Bàn giao giao diện và báo cáo tiến độ ngày 02/12/2026

| Hạng mục | Thay đổi | Minh chứng |
| --- | --- | --- |
| Tổng quan và điều hướng | Thanh bên có biểu tượng Pillow và tên vai trò. Tổng quan hiển thị các đợt và số liệu thực từ kho. Khi thu nhỏ cửa sổ, có thể cuộn nội dung và dùng nút đăng xuất. | [Tổng quan](evidence/upgrade_tong_quan.png) |
| Tour và lịch trình | Bảng phân biệt trạng thái bằng chữ và màu. Biểu mẫu vẫn nhập giá, dịch vụ và hoạt động theo dòng. Các điểm trên tuyến Canvas được đánh số theo thứ tự tham quan. | [Tour](evidence/upgrade_tour.png) · [Lịch trình](evidence/upgrade_lich_trinh.png) |
| Đợt khởi hành và đăng ký | Bộ lọc ngày đi, điểm đến và giá có nhãn riêng. Nhân viên nhập người liên hệ, ngày sinh và dịch vụ, xem từng khoản trước khi xác nhận. Số điện thoại sai giữ biểu mẫu mở để sửa. | [Đợt khởi hành](evidence/upgrade_khoi_hanh.png) · [Báo giá](evidence/upgrade_bao_gia.png) |
| Đơn, hủy và tài khoản | Dùng chung bảng cuộn, trạng thái và kiểu nút theo tác vụ. Admin có thể duyệt hoặc từ chối yêu cầu và quản lý nhân viên. | [Đơn đăng ký](evidence/upgrade_don_dang_ky.png) · [Yêu cầu hủy](evidence/upgrade_yeu_cau_huy.png) · [Tài khoản](evidence/upgrade_tai_khoan.png) |
| Thống kê | Tách bộ lọc ngày, tháng khỏi các thao tác xuất. Thẻ số liệu và biểu đồ lấy giá trị theo kỳ đang chọn. | [Thống kê](evidence/upgrade_thong_ke.png) |
| Thiết kế hệ thống | Giữ 35 lớp sản phẩm. Các hình có nguồn SVG chỉnh sửa được và bản PNG rộng 2400 px để đưa vào Word. UML được tách để đọc rõ tên lớp, bội số và chiều phụ thuộc. | [Kiến trúc](uml_tich_hop.svg) · [UML nghiệp vụ](uml_dang_ky.svg) · [UML xử lý](uml_xu_ly.svg) · [Quy trình đăng ký](luong_dang_ky.svg) · [Mermaid toàn hệ thống](uml_he_thong.mmd) |
| Báo cáo Word | Viết lại theo góc nhìn của nhóm sinh viên. Có ví dụ JSON Tour Huế, diễn giải quy tắc giữ chỗ, giá chốt, quyết định thiết kế và lỗi gặp khi thu nhỏ giao diện. Bản đã in thử bằng Word có 25 trang, 8 phần, 50 mục con, 3 bảng, 4 sơ đồ và 4 ảnh chạy mới. Phần văn bản dùng Times New Roman 13, giãn dòng 1,5 trên A4. | [Mở báo cáo](Bao_cao_tien_do_Nhom13.docx) |
| Kiểm thử | Chạy trên Windows bằng Python 3.12.10, ttkbootstrap 1.20.4 và Pillow 12.3.0. Đạt 100/100 unittest, 23/23 ca tích hợp và kịch bản Tkinter qua hai vai trò. Thử một đơn 1.040.000 đồng, xác nhận 11 chỗ còn, kiểm tra doanh thu khi chờ hủy, sau duyệt còn 12 chỗ. | [Unittest](evidence/unittest.txt) · [Tích hợp](test_cases.json) · [GUI](evidence/gui_tests.txt) |

Mã nguồn nghiệp vụ, kho JSON và cơ chế xác thực tiếp tục xử lý các thao tác của giao diện. Chín ảnh trong thư mục minh chứng đều lấy từ phiên chạy trên kho thử tạm. Báo cáo sử dụng bốn ảnh cho Tổng quan, Lịch trình, Báo giá và Thống kê.

## Phạm vi kiểm tra

Đã thử các màn hình ở 1280 × 820, 1024 × 700 và 940 × 600 trên cùng một máy Windows. Nhóm còn cần thử trên máy khác và với người dùng thực tế. Hai lớp DiemDen và DanhGiaTour hiện ở mức mô hình. Tích hợp nguồn dữ liệu ngoài và đóng gói ứng dụng thuộc phần việc cuối kỳ.

## Dựng lại sơ đồ và báo cáo

Trong môi trường có Python, Pillow và python-docx, chạy `python docs/build_uml.py` rồi `python docs/build_report.py`. Trên Windows có Microsoft Word, chạy `.\docs\render_word.ps1` để cập nhật mục lục, tham chiếu và số trang. Khi cần chụp lại bằng chứng, chạy `python -m tests.gui_progress --screenshots docs/evidence` trước khi dựng Word. Các kiểm thử sử dụng thư mục dữ liệu tạm.

## Tệp cập nhật trong đợt này

- `README.md`, `requirements.txt`
- `docs/Bao_cao_tien_do_Nhom13.docx`, `docs/ban_giao_gui_bao_cao.md`, `docs/build_report.py`, `docs/build_uml.py`, `docs/class_inventory.json`, `docs/hien_trang_du_an.md`, `docs/luong_dang_ky.png`, `docs/luong_dang_ky.svg`, `docs/render_word.ps1`, `docs/report_content.py`, `docs/test_summary.txt`, `docs/thay_doi_ban_nang_cap.md`, `docs/uml_dang_ky.png`, `docs/uml_dang_ky.svg`, `docs/uml_tich_hop.png`, `docs/uml_tich_hop.svg`, `docs/uml_xu_ly.png`, `docs/uml_xu_ly.svg`
- `docs/evidence/gui_tests.txt`, `docs/evidence/unittest.txt`, `docs/evidence/upgrade_bao_gia.png`, `docs/evidence/upgrade_don_dang_ky.png`, `docs/evidence/upgrade_khoi_hanh.png`, `docs/evidence/upgrade_lich_trinh.png`, `docs/evidence/upgrade_tai_khoan.png`, `docs/evidence/upgrade_thong_ke.png`, `docs/evidence/upgrade_tong_quan.png`, `docs/evidence/upgrade_tour.png`, `docs/evidence/upgrade_yeu_cau_huy.png`
- `gui/app.py`, `gui/catalog.py`, `gui/departures.py`, `gui/reports.py`, `gui/widgets.py`
- `tests/gui_progress.py`
