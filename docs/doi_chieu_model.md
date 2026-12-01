# Đối chiếu 12 lớp với luồng nghiệp vụ V1

## Mốc kiểm tra

Workspace ban đầu chỉ có một repository Git rỗng ở nhánh `master`, chưa có remote. Bản trong `Documents/GitHub/Nhom-13-lop-Python04` ở `289e8b6`. Bản trong `Downloads/Nhom-13-lop-Python04` ở `2446fd6` trùng với `refs/heads/main` khi đối chiếu. Tại Downloads, năm tệp trong thư mục tests có thay đổi xóa chưa commit, gồm `__init__.py` và bốn module kiểm thử của Bảo Ngọc. PDF và thư mục skills là tệp ngoài Git. Nhánh tích hợp mới được tạo từ nội dung đã commit tại `2446fd6` trong một bản làm việc riêng. Bảng dưới đây phân biệt hành vi của lớp gốc và đường chạy từ `main.py`.

| Class | Dữ liệu và hành vi đã có tại mốc gốc | Quyết định cho luồng V1 và phần còn cần hợp nhất |
|---|---|---|
| Tour | Mã, tên, mã điểm đến, mô tả, trạng thái. Kiểm tra thông tin cơ bản và ngừng kinh doanh. | Dùng constructor khi xác thực. Bản ghi tours bổ sung số ngày, bảng giá, dịch vụ, lịch trình. Kích hoạt qua TourService để kiểm tra đủ lịch và giá. |
| DiemDen | Tên, mã, mô tả và tọa độ có kiểm tra miền. | Giữ cho danh mục điểm đến. Trong bản tích hợp, destination và place dùng tên hiển thị. Canvas nối điểm theo thứ tự hoạt động. Muốn quản lý tọa độ cần bổ sung liên kết mã điểm. |
| LichTrinh | Giữ tập hoạt động của tour, kiểm tra trùng thời gian, thêm/sửa/xóa. | Dùng trực tiếp để kiểm tra từng hoạt động. TourService kiểm số ngày liên tục và lưu các ngày vào itinerary. |
| HoatDongLichTrinh | Ngày thứ, giờ bắt đầu/kết thúc, điểm và nội dung. Có kiểm tra khoảng thời gian. | Khởi tạo từ mỗi hoạt động khi lưu lịch. JSON dùng giờ dạng HH:MM để có thể hiển thị và đọc lại. |
| DotKhoiHanh | Mã tour/đợt, ngày đi/về, giá chung, trạng thái và sức chứa. Tính chỗ trống từ số đã chiếm do bên gọi cung cấp. | Đợt trong V1 dùng bản ghi departures và chốt bảng giá theo tuổi. Các đơn hiệu lực trong cùng giao dịch quyết định sức chứa còn lại. Cần hợp nhất biểu diễn giá và trạng thái khi tích hợp đầy đủ lớp gốc. |
| DatTour | Có số người, đơn giá dùng chung, hạn giữ chỗ và trạng thái chờ xác nhận. Tính tiền vé bằng số người nhân đơn giá. | Đường đăng ký V1 xác nhận ngay, suy số người từ passengers và cộng từng giá vé đã chốt. Không gọi hàm tính giá đồng nhất của lớp cũ. Hướng sửa lớp là nhận danh sách vé và bỏ hạn giữ chỗ khỏi luồng V1. |
| DichVu | Danh mục dịch vụ có đơn giá, đơn vị tính và trạng thái cung cấp. | V1 lưu danh mục theo Tour, sau đó chốt vào đợt ở đơn đầu tiên. Có hai đơn vị person/order. Cần ánh xạ danh mục trước khi gọi model trực tiếp. |
| DichVuDatTour | Mã đơn, mã dịch vụ, số lượng, đơn giá đã chốt và thành tiền. | Chi tiết đơn JSON lưu thêm tên và đơn vị để giải thích cách tính. Số lượng dịch vụ theo người thay đổi cùng số khách. Có thể dùng model để tính từng dòng khi hợp nhất. |
| NguoiDung | Kiểm tra thông tin, vai trò, trạng thái, email và điện thoại. Nhận mật khẩu ở dạng hash. | Session dùng lớp khi tạo tài khoản nội bộ. QUAN_TRI_VIEN ánh xạ Admin, NHAN_VIEN ánh xạ User. Khách liên hệ lưu trong đơn. |
| HanhKhach | Mã khách, mã đơn, họ tên và điện thoại. | Đơn V1 cần ngày sinh để tính tuổi tại ngày khởi hành, giá từng khách và chỗ ngồi. Bổ sung các thuộc tính này khi thay bản ghi lồng bằng model. |
| YeuCauHuy | Mã đơn, lý do, thời điểm và người xử lý, hỗ trợ duyệt hoặc từ chối một lần. | V1 lưu yêu cầu đang chờ trên đơn và quyết định vào history trong cùng giao dịch giải phóng chỗ. Hướng hợp nhất là bổ sung mã người thao tác vào lịch sử và dùng mô hình trạng thái thống nhất. |
| DanhGiaTour | Sao 1–5, nội dung và mã đơn. Có kiểm tra miền sao và phương thức cập nhật. | Giữ lớp và kiểm thử model. Chức năng đánh giá qua giao diện thuộc giai đoạn sau. |

## Lớp bổ sung và minh chứng

- **TourService** điều phối xác thực lịch, tính giá, giữ chỗ và cập nhật nhiều bản ghi. Dùng một giao dịch JSON cho mỗi thay đổi.
- **JsonStore** khóa khi ghi, đọc bản mới nhất, giữ một bản sao trước khi thay tệp chính. **Session** quản lý xác thực và quyền.
- **TourApp**, **DataTable** và **Form** tổ chức cửa sổ, bảng có thanh cuộn và biểu mẫu. DataTable kế thừa ttk.Frame, Form kế thừa tk.Toplevel.
- Bảng giá minh họa và cấu trúc dữ liệu có trong `examples/tours.json`. Các giá trị sau đăng ký, duyệt hủy và mở lại file được đối chiếu trong `tests/progress_demo.py` và `docs/test_cases.json`. UML chỉnh sửa được nằm ở `docs/uml_he_thong.mmd`.
