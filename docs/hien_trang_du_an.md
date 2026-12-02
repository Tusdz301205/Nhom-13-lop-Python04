# Hiện trạng hệ thống quản lý Tour và Lịch trình Du lịch

**Nhóm 13 · Python04 · Đề tài 19 · Bản nâng cấp tháng 12/2026**

Ứng dụng Tkinter dùng ttkbootstrap cho giao diện, Pillow cho biểu tượng và Canvas cho tuyến, biểu đồ. Ứng dụng phục vụ nhân viên điều hành tại doanh nghiệp du lịch. Admin xây dựng lịch trình, thiết lập giá và mở đợt khởi hành. Nhân viên tìm chuyến, báo giá và lập đơn. Thông tin giữ chỗ, giá đã chốt và trạng thái hủy được lưu trên máy bằng JSON.

## Những việc người dùng có thể làm

| Công việc | Kết quả và điều kiện |
| --- | --- |
| Bắt đầu phiên làm việc | Khi kho tài khoản trống, ứng dụng cho tạo Admin đầu tiên. Admin tạo nhân viên. Hai vai trò đăng nhập, đổi mật khẩu và đăng xuất. Danh sách tài khoản chỉ dành cho Admin. |
| Chuẩn bị tour | Admin thêm, xem, sửa và xóa tour chưa có đợt. Tour có thể lưu nháp. Trước khi kích hoạt, hệ thống kiểm tra bảng giá, số ngày liên tục và thời gian hoạt động trong từng ngày. |
| Tổ chức đợt khởi hành | Admin chọn tour, giờ đi, sức chứa, dịch vụ áp dụng và chi phí dự kiến. Đợt mới ở trạng thái đóng bán. Ngừng kinh doanh tour sẽ đóng các đợt đang mở. Khi kích hoạt lại tour, Admin mở bán từng đợt. |
| Tìm và báo giá | Kết quả là từng đợt khởi hành, có số chỗ còn, trạng thái và giá người lớn. Nhân viên có thể kết hợp ngày đi, điểm đến và giới hạn giá. Báo giá chi tiết tính theo tuổi tại ngày khởi hành và danh sách dịch vụ. |
| Xác nhận và điều chỉnh đơn | Người liên hệ có thể khác hành khách. Mỗi khách chiếm một chỗ. Đơn đầu tiên chốt chính sách của đợt. Có thể bổ sung người hoặc dịch vụ trong điều kiện cho phép. Giảm người hoặc dịch vụ cần quyền Admin và lý do. |
| Giải quyết yêu cầu hủy | Đơn chờ hủy vẫn giữ chỗ và được tính doanh thu. Admin duyệt trước giờ đi sẽ giải phóng chỗ. Có thể từ chối yêu cầu hoặc hủy đồng bộ cả đợt. Lịch sử và bản chốt vẫn được lưu. |
| Xem hiệu quả kinh doanh | Thống kê của Admin dùng ngày hoặc tháng khởi hành. Tỷ lệ lấp đầy bằng số khách trong đơn hiệu lực chia sức chứa. Chi phí dự kiến gồm chi phí cố định cộng chi phí mỗi khách. Có thể xuất dữ liệu tổng hợp sang CSV hoặc JSON. |

## Lớp nghiệp vụ và dữ liệu

`TourService` duy trì các phương thức mà ứng dụng và kiểm thử V1 đang gọi. Mã thực hiện được tách sang các module lịch trình, danh mục, đợt, đăng ký và báo cáo. `DomainMapper` ánh xạ bản ghi thành đối tượng để `DotKhoiHanh` kiểm tra sức chứa và `DatTour` tính tổng vé, dịch vụ. Các lớp và quan hệ cụ thể nằm trong [bảng đối chiếu](doi_chieu_model.md) và [sơ đồ UML](uml_he_thong.mmd).

- `data/accounts.json` lưu tên đăng nhập, vai trò và mã băm PBKDF2 có salt. `data/tours.json` lưu tour, đợt và đơn. `JsonStore` đọc lại trạng thái dưới khóa ghi, kiểm tra cấu trúc và liên kết rồi thay tệp chính bằng tệp tạm đã ghi xong.
- Trên dữ liệu mới, Admin chỉ định một nhóm tuổi làm giá tham chiếu người lớn. Với dữ liệu V1 thiếu dấu này, hệ thống dùng nhóm chứa tuổi 18 khi có. Giá vé trên đơn và chính sách trong bản chốt cũ tiếp tục được giữ sau khi mở lại.
- Tệp `.json.bak` chứa phiên bản ngay trước lần cập nhật gần nhất. Công cụ `restore.py` kiểm tra bản sao và giữ riêng tệp hiện tại trước khi phục hồi kho nghiệp vụ. [Hướng dẫn chạy và khôi phục](../README.md)

## Minh chứng và giới hạn

Bộ dữ liệu [tour Huế hai ngày](../examples/tours.json) dùng để thực hành. Một khách người lớn chọn bữa trưa theo người và xe đón theo đơn có tổng giá trị 1.040.000 đồng. Nhóm đã kiểm tra trường hợp giá trẻ em cao hơn giá người lớn để xác nhận bộ lọc chọn đúng nhóm giá. [Bảng kết quả tích hợp](test_cases.json) · [Nhật ký kiểm thử](evidence/unittest.txt)

Bản nâng cấp có 35 lớp trong năm tầng, so với 19 lớp ở V1. Trên Windows, Python 3.12.10 chạy đạt 100/100 unittest, 23/23 ca tích hợp và kịch bản Tkinter kiểm tra tám màn hình Admin cùng luồng báo giá, đăng ký, yêu cầu hủy và duyệt hủy. [Thay đổi theo tệp và lớp](thay_doi_ban_nang_cap.md) · [Ảnh tổng quan](evidence/upgrade_tong_quan.png) · [Ảnh báo giá](evidence/upgrade_bao_gia.png) · [Tương thích dữ liệu V1](evidence/v1_compatibility.txt)

Bản hướng dẫn và báo cáo ghi riêng kết quả chạy nghiệp vụ, kiểm thử giao diện, các mục cần kiểm tra trên máy khác và các tính năng cuối kỳ như API/Crawl, đóng gói. [Báo cáo Word](Bao_cao_tien_do_Nhom13.docx) · [Bảng bàn giao GUI và báo cáo](ban_giao_gui_bao_cao.md)

Mã nguồn được bàn giao trên nhánh local `codex/tien-do-tour-v1`. Mốc trước nâng cấp là `ed0f9c1`. Nhóm sẽ quyết định thời điểm gửi nhánh và mở Pull Request.
