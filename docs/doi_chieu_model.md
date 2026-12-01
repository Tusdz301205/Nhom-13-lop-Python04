# Đối chiếu thiết kế với mã nguồn nâng cấp

Bản nâng cấp tiếp tục từ ứng dụng tiến độ V1. Kiểm kê Class hiện hành được sinh từ source trong [class_inventory.json](class_inventory.json), có module, thuộc tính, phương thức và nhóm trách nhiệm. [UML Class](uml_he_thong.mmd) phản ánh quan hệ kế thừa và sử dụng được nhận diện từ thân Class. [Báo cáo Word](Bao_cao_tien_do_Nhom13.docx) dùng đúng tám phần theo yêu cầu nâng cấp.

## Các model và đường gọi thực tế

| Class | Đường sử dụng và quyết định |
| --- | --- |
| Tour | LichTrinhService khởi tạo để xác thực danh tính Tour. CatalogService điều phối lưu và trạng thái. Thời lượng, bảng tuổi và lịch trình vẫn được lưu trong bản ghi JSON tương thích V1. |
| DiemDen | Model danh mục có tọa độ, giữ để tiếp tục tích hợp. Địa điểm hiển thị hiện dùng chuỗi trong bản ghi. Canvas thể hiện thứ tự tuyến minh họa. Chưa có kho tọa độ điểm đến đầy đủ. |
| LichTrinh | Dùng trực tiếp khi kiểm tra hoạt động cùng ngày. Quản lý tập hoạt động và phát hiện trùng thời gian. |
| HoatDongLichTrinh | Tạo từ từng dòng lịch trình để kiểm tra ngày, giờ bắt đầu/kết thúc và nội dung. |
| DotKhoiHanh | DomainMapper chuyển từ đợt JSON. Service dùng đối tượng để kiểm tra chỗ và cập nhật sức chứa. Bản chốt, dịch vụ áp dụng và chi phí được Service giữ trong dữ liệu đợt. |
| DatTour | DomainMapper dựng đơn với danh sách giá vé hành khách và các dòng dịch vụ. Phương thức tính tổng dùng giá từng hành khách. Constructor cũ tiếp tục được hỗ trợ cho các caller trước đây. Đơn V1 thiếu created_at giữ giá trị None khi ánh xạ với cờ cho phép thiếu ngày, không tạo thời điểm lịch sử giả. |
| DichVu | DomainMapper dựng danh mục khi tính dịch vụ, ánh xạ person/order với đơn vị model. |
| DichVuDatTour | Dùng tính thành tiền từng dòng dịch vụ và tổng đơn. |
| NguoiDung | Tạo tài khoản nội bộ qua Session và xác thực dữ liệu hồ sơ. Vai trò JSON QUAN_TRI_VIEN/NHAN_VIEN được ánh xạ Admin/User trong phiên. |
| HanhKhach | Tạo và kiểm tra danh tính hành khách khi báo giá/đăng ký. Ngày sinh, tuổi ngày đi và giá chốt giữ trong bản ghi hành khách thuộc đơn. |
| YeuCauHuy | Dùng khi tạo yêu cầu và xử lý yêu cầu có thời điểm ghi nhận. Yêu cầu cũ thiếu thời điểm đi theo nhánh tương thích, giữ lịch sử cũ. |
| DanhGiaTour | Có model và kiểm thử. Màn hình đánh giá thuộc phạm vi tiếp tục phát triển, chưa công nhận là nghiệp vụ GUI hoàn thành. |

## Tầng Service

TourService giữ giao diện điểm gọi cũ bằng cách phối hợp CatalogService, DotKhoiHanhService, DatTourService và BaoCaoService. CatalogService dùng LichTrinhService để kiểm tra trước lưu. ServiceBase cung cấp giao dịch, quyền, trạng thái, sức chứa và chính sách tham chiếu giá người lớn.

Bảng giá mới có is_adult để Admin chỉ định nhóm người lớn. Dữ liệu V1 chưa có cờ được đọc theo nhóm bao phủ tuổi 18. Đây là quy tắc tương thích kỹ thuật cần công bố cùng dữ liệu cũ. Tour nháp thiếu nhóm người lớn có giá tham chiếu None, hiển thị chưa có giá và cần bổ sung bảng giá trước kích hoạt. Giá tìm kiếm lấy nhóm người lớn, chưa cộng dịch vụ.

## Tầng lưu trữ và xác thực

DomainMapper thực hiện ánh xạ bản ghi vào đối tượng. JsonStore giữ schema nghiệp vụ và giao dịch file JSON. AccountRepository chuyên trách dữ liệu tài khoản. PasswordHasher đảm nhận băm/xác minh, Session điều phối phiên và kiểm tra quyền. Khôi phục JSON kiểm tra dữ liệu và giữ bản file hỏng để người vận hành đối chiếu.

## Phạm vi còn tiếp tục

Một số thông tin như bảng tuổi, bản chốt, chi phí và lịch sử vẫn là cấu trúc lồng trong JSON. Các model trên tham gia tại đường xác thực hoặc tính toán được nêu trong bảng. Thiết kế hiện chưa đưa toàn bộ trạng thái lưu trữ thành object graph lâu dài. Mở rộng danh mục điểm đến và màn hình đánh giá cần được kiểm chứng riêng. API/Crawl, đóng gói và thử trên máy khác còn trong kế hoạch cuối kỳ.
