# Hiện trạng đồ án Python Nhóm 13

**Lớp Python04 · Đề tài 19 · Hệ thống quản lý Tour và Lịch trình Du lịch**

Bản tiến độ là ứng dụng desktop dùng Python và Tkinter để quản lý tour, đợt khởi hành và đơn đăng ký cho doanh nghiệp du lịch. Dữ liệu lưu trên máy dưới dạng JSON. Tài liệu mô tả mã nguồn tại commit local `ed0f9c1` trên nhánh `codex/tien-do-tour-v1`. Bản tiến độ đang được giữ trên máy để nhóm rà soát trước khi cập nhật GitHub.

## Chức năng hiện có

| Chức năng | Cách hoạt động trong bản tiến độ |
| --- | --- |
| Tài khoản và phân quyền | Lần chạy đầu cho phép tạo Admin. Admin tạo tài khoản nhân viên (User). Cả hai vai trò có thể đăng nhập, đăng xuất và đổi mật khẩu. Các thao tác nghiệp vụ kiểm tra quyền theo vai trò. |
| Tour và lịch trình | Admin thêm, sửa, xóa tour chưa có đợt khởi hành và bật hoặc ngừng kinh doanh. Khi kích hoạt, tour phải có bảng giá và đủ số ngày theo thời lượng. Các ngày đánh số liên tục, có hoạt động và các hoạt động cùng ngày không được trùng giờ. |
| Đợt khởi hành | Admin tạo đợt, mở hoặc đóng bán, thay đổi sức chứa và hủy đợt trước giờ khởi hành. Đợt mới ở trạng thái đóng bán. Sức chứa phải ít nhất bằng số hành khách đang chiếm chỗ. |
| Đăng ký và tính giá | Admin và nhân viên có thể xác nhận đơn khi tour hoạt động, đợt mở bán, còn chỗ và chưa khởi hành. Giá vé dựa trên tuổi của từng khách vào ngày khởi hành. Dịch vụ tính theo người hoặc theo đơn. Khi xác nhận đơn đầu tiên, đợt lưu bản chốt lịch trình, bảng giá và dịch vụ để dùng cho các đơn sau. |
| Điều chỉnh và hủy đơn | Admin và nhân viên có thể bổ sung khách hoặc dịch vụ vào đơn đủ điều kiện. Admin có thể giảm khách hoặc dịch vụ, kèm lý do. Đơn chờ duyệt hủy vẫn giữ chỗ và được tính vào doanh thu dự kiến. Khi Admin duyệt hủy, hệ thống giải phóng chỗ và lưu lịch sử. Hủy cả đợt sẽ hủy các đơn còn hiệu lực của đợt đó. |
| Tìm kiếm đợt khởi hành | Lọc đồng thời theo ngày, điểm đến và khoảng giá. Mỗi dòng hiển thị một đợt cùng thông tin tour, chỗ còn và trạng thái. Giá tham chiếu là mức vé cao nhất trong bảng giá theo tuổi của đợt, chưa cộng dịch vụ. |
| Thống kê và xuất số liệu | Admin xem số khách, sức chứa, tỷ lệ lấp đầy, doanh thu dự kiến và chi phí dự kiến theo đợt. Giao diện lọc theo tháng khởi hành và xuất CSV hoặc JSON. Tầng nghiệp vụ hỗ trợ thêm lọc theo ngày. |

Giao diện có các tab **Tour và lịch trình**, **Đợt khởi hành · Tìm kiếm**, **Đơn đăng ký · Yêu cầu hủy** và **Thống kê dự kiến** dành cho Admin. Cửa sổ lịch trình dùng Treeview để hiển thị hoạt động và Canvas để vẽ thứ tự các điểm tham quan. DateEntry hỗ trợ chọn ngày. Các biểu mẫu lịch trình, bảng giá, dịch vụ và danh sách khách hiện nhập qua ô JSON. [Ảnh màn hình tour](evidence/gui_tours.png) · [Ảnh màn hình đợt khởi hành](evidence/gui_departures.png) · [Ảnh lịch trình](evidence/gui_itinerary.png)

## Mã nguồn và dữ liệu

| Tệp hoặc thư mục | Nội dung |
| --- | --- |
| [`main.py`](../main.py), [`gui/`](../gui/) | Điểm khởi động và giao diện Tkinter. |
| [`service.py`](../service.py) | Kiểm tra ràng buộc nghiệp vụ, xử lý đăng ký, tính giá, tìm kiếm và thống kê. |
| [`auth.py`](../auth.py), [`storage.py`](../storage.py), [`config.py`](../config.py) | Quản lý phiên đăng nhập, đọc ghi JSON và đặt cấu hình ứng dụng. |
| [`models/`](../models/) | 12 lớp nghiệp vụ đã phân công. Luồng tích hợp dùng `Tour`, `LichTrinh`, `HoatDongLichTrinh` và `NguoiDung` để xác thực dữ liệu. Đợt và đơn được xử lý qua bản ghi JSON tại tầng nghiệp vụ. |
| [`demo.py`](../demo.py), [`examples/tours.json`](../examples/tours.json) | Khởi tạo dữ liệu mẫu trong kho trống. Mẫu gồm tour hai ngày ở Huế, đợt `HUE01` có 12 chỗ và hai dịch vụ. Khi nạp mẫu, đợt được đặt vào một ngày trong tương lai. |
| [`tests/`](../tests/) | Kiểm thử mô hình, nghiệp vụ, tài khoản, đọc ghi JSON và kịch bản tích hợp. |

`data/tours.json` được tạo khi có dữ liệu nghiệp vụ và chứa ba nhóm `tours`, `departures`, `bookings`. `data/accounts.json` được tạo khi khởi tạo Admin và lưu mật khẩu bằng mã băm PBKDF2 với salt ngẫu nhiên. Khi ghi, ứng dụng khóa tệp, lưu một bản sao phiên bản trước rồi thay thế tệp chính. [Đối chiếu 12 lớp](doi_chieu_model.md) · [Sơ đồ UML](uml_he_thong.mmd)

## Chạy thử và kiểm thử

Dùng Python 3.12 có Tkinter. Chạy trong PowerShell tại thư mục chứa `main.py`.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python demo.py
.\.venv\Scripts\python main.py
```

Sau khi tạo Admin, chọn đợt `HUE01` và đăng ký một hành khách từ 12 tuổi trở lên với hai dịch vụ `AN` và `XE`. Giá trong dữ liệu mẫu là **1.040.000 đồng**, gồm vé 750.000 đồng, bữa trưa 90.000 đồng và đón riêng 200.000 đồng. Trong lần kiểm tra qua giao diện, đợt trở lại đủ 12 chỗ sau khi Admin duyệt hủy đơn. [Hướng dẫn thao tác chi tiết](../README.md)

Lần xác minh của bản tiến độ ghi nhận **80/80 lượt unittest đạt** và **16/16 phép đối chiếu trong kịch bản tích hợp đạt**. Một số tình huống nghiệp vụ được chạy với cả kho trong bộ nhớ và kho JSON. [Nhật ký unittest](evidence/unittest.txt) · [Kết quả tích hợp](test_cases.json)

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m tests.progress_demo
```

## Hồ sơ và phạm vi còn lại

[Báo cáo tiến độ Word](Bao_cao_tien_do_Nhom13.docx) có 8 phần, mục lục, sơ đồ UML, ảnh chạy ứng dụng và bảng kết quả kiểm thử. Bản tiến độ còn phần tích hợp API/Crawl, đóng gói bộ cài, kiểm thử trên máy khác và hoàn thiện các biểu mẫu nhập liệu. Tính năng đánh giá tour hiện có lớp `DanhGiaTour` và kiểm thử lớp.
