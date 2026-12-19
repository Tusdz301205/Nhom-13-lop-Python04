# Quản lý Tour và Lịch trình Du lịch

Ứng dụng desktop của Nhóm 13, lớp Python04, đề tài 19. Admin quản lý tour, lịch trình, sức chứa và báo cáo. Nhân viên tra cứu từng đợt khởi hành, đăng ký khách, bổ sung dịch vụ và lập yêu cầu hủy. Doanh thu và chi phí trong ứng dụng là các giá trị dự kiến.

Ở cửa sổ hẹp, chọn tour, đợt hoặc đơn để mở hồ sơ toàn chiều rộng. Trong bước nhập khách, có thể thu gọn thông tin liên hệ đã hoàn thành.

## Mở nhanh bản nộp trên Windows 64-bit

1. Giải nén `NHOM_13_BAITAPLON.RAR`, vào `02_Ung_dung` và mở **TourDesk.exe**. Bạn có thể chép riêng tệp này sang máy Windows x64 khác mà không cần cài Python.
2. Khi mở kho mới, nhập tên đăng nhập, đặt mật khẩu từ 8 ký tự rồi chọn **Tạo Admin và bắt đầu**. Kho chính có sẵn 19 tour. Vào **Danh sách tour**, chọn một tour đang kinh doanh rồi chọn **Tạo đợt** để lên lịch khởi hành.
3. Để thử đăng ký khách trên một chuyến có sẵn, mở PowerShell trong `02_Ung_dung` và chạy `.\TourDesk.exe --demo`. Tạo Admin riêng cho kho thử, nhấn **Ctrl+K** rồi tìm `HUE01`. Xem quy trình mẫu ở mục 2 của `00_HUONG_DAN.txt`.

Dữ liệu phát sinh được lưu trong hồ sơ Windows. Xem [cách sao lưu và đóng gói lại EXE](docs/HUONG_DAN_DONG_GOI.md) trước khi chuyển dữ liệu sang máy khác.

## Nhập danh mục 10 tour từ Hà Nội

Trong bản nộp, mở thư mục `06_Du_lieu_nhap`. Trong kho Git, dùng `Danh_muc_TourDesk`. Đăng nhập bằng Admin, vào **Danh sách tour → Nhập CSV / Excel → Tour và bảng liên kết**. Chọn `00_TourDesk_Tron_bo.xlsx`. Kiểm tra có 10 điểm đến và 10 tour hợp lệ rồi xác nhận một lần. Nếu đã nhập riêng điểm đến, dùng `02_Tour.xlsx` theo hướng dẫn trong `HUONG_DAN_VA_NGUON.txt` để tránh trùng mã.

## Chạy từ mã nguồn trên Windows

Cần Python 3.12 có Tkinter. Tệp `requirements.txt` ghi phiên bản các thư viện cho giao diện, hình ảnh, lịch và bảng tính Excel, gồm cả các thư viện phụ. Từ thư mục chứa `main.py`, chạy trong PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python main.py
```

Khi mở lần đầu, ứng dụng nạp danh mục công bố vào kho nghiệp vụ mới. Tùy chọn `--data-dir THU_MUC` cho phép chọn thư mục lưu. Ở lần mở đầu tiên, nhập tên và mật khẩu ít nhất 8 ký tự để tạo tài khoản Admin.

## Sử dụng không gian điều hành tour

Sau khi đăng nhập, **Tổng quan** hiển thị bốn chỉ số, yêu cầu cần xử lý và chuyến sắp đi. Trong **Danh sách tour**, tìm theo tên, mã hoặc điểm đến rồi chọn thẻ ảnh để xem hồ sơ. Từ hồ sơ, có thể mở lịch trình, xem đợt, hoặc tạo đợt mới nếu có quyền Admin. Mười ảnh điểm đến được đóng gói trong ứng dụng và hiển thị cả khi máy ngoại tuyến. [Nguồn và giấy phép ảnh](gui/assets/travel/credits.json)

### Đăng ký trong hai bước

1. Trong **Đợt khởi hành**, chọn **Đăng ký khách** để dùng ngay chuyến đang xem. Hoặc mở **Đăng ký tour** và chọn chuyến. Nhập người liên hệ hoặc tìm theo tên, điện thoại rồi chọn hồ sơ. Đánh dấu nhiều hành khách quen và nhấn **Thêm các khách đã chọn**. Có thể thêm khách mới, sửa danh sách nháp, chọn một người đại diện và thêm dịch vụ. Đánh dấu **Lưu hồ sơ** nếu muốn sử dụng lại thông tin lần sau.
2. Nhấn **Xem lại đăng ký**. Đối chiếu lịch, liên hệ, từng vé, dịch vụ, số chỗ và tổng tiền. Dùng **Quay lại** để sửa. Chỉ **Xác nhận đăng ký** mới tạo đơn và giữ chỗ. Khi giá hoặc lịch thay đổi, xem lại trước khi xác nhận.

Tuổi được tính vào ngày khởi hành. Chỉ khách đủ 18 tuổi mới có thể làm đại diện đoàn. Trẻ chưa tròn một tuổi hiển thị là **Dưới 1 tuổi** và vẫn áp dụng giá vé theo nhóm tuổi.

Người đặt hộ không chiếm chỗ. Nếu cùng đi, chọn **Người liên hệ cũng đi tour** và nhập ngày sinh dạng `1990-03-25`. Mỗi hành khách, kể cả trẻ dưới hai tuổi, chiếm một chỗ. Đơn giữ thông tin tại thời điểm đăng ký. Khi nhiều hồ sơ trùng tên hoặc điện thoại, đối chiếu email và mã hiển thị trước khi chọn.

### Hủy đơn và giảm khách

- Trong **Đơn đăng ký**, mở đơn và chọn **Yêu cầu hủy**, nhập lý do rồi xác nhận. Admin có thể dùng **Hủy đơn** để hủy trực tiếp trước khi khởi hành. Mở thẻ **Lịch sử** để tra cứu kết quả.
- Admin vào **Tài khoản → Duyệt hủy toàn đơn**. Chọn chế độ, nhập số giờ nguyên không âm và nhấn **Lưu chính sách**. Mặc định duyệt thủ công, ngưỡng gợi ý 72 giờ. Khi bật, yêu cầu mới gửi trước giờ đi ít nhất bằng ngưỡng sẽ được hệ thống duyệt. Các yêu cầu cũ vẫn chờ xử lý. Đến giờ đi, lần tải danh sách đơn tiếp theo đánh dấu hết hạn và giữ nguyên vé.
- Để giảm một phần, chọn **Giảm hành khách**, đánh dấu người rút, kiểm tra vé và dịch vụ tính theo người rồi tiếp tục nhập lý do. Giá trị giảm không phải số tiền hoàn lại. Nếu cả đoàn rút, dùng yêu cầu hủy toàn đơn.
- Admin mở **Yêu cầu hủy**, chọn **Chờ duyệt** hoặc **Giảm khách**, kiểm tra đơn và ghi lý do duyệt hoặc từ chối. Giảm khách luôn cần Admin duyệt. Trong lúc chờ, chỗ và tổng tiền vẫn giữ nguyên. Mở **Thống kê** để đối chiếu doanh thu dự kiến và xuất dữ liệu đã lọc.
- Khi có cảnh báo đơn đã thay đổi, kiểm tra nháp rồi chọn **Tải lại đơn mới nhất…** và đối chiếu lại danh sách trước khi thao tác.

### Điểm đến và đợt khởi hành

Trong **Danh sách tour → Điểm đến**, tìm theo tên, mã hoặc tỉnh thành. Admin có thể thêm, sửa và xóa địa điểm chưa được Tour sử dụng. Khi sửa Tour, gõ một phần tên rồi mở danh sách gợi ý. Tên dạng văn bản trên các Tour cũ vẫn dùng được.

Trong **Đợt khởi hành**, bộ lọc **Mở bán** và **Chỉ hiện chuyến còn chỗ** chỉ lấy các chuyến có thể nhận khách. Chọn **Đã khởi hành** để tra lịch sử. Chọn đợt rồi mở **Quản lý đợt** để đổi lịch, sức chứa hoặc chi phí. Giảm sức chứa và đổi lịch cần lý do. Kiểm tra mã đơn cần liên hệ, xác nhận rồi xem **Lịch sử**. Dời lịch giữ vé đã chốt. Khách bổ sung được tính tuổi vào ngày mới theo bảng giá đã khóa. Chỉ xóa được đợt đã ngừng bán và chưa từng có đơn, kể cả khi tất cả đơn cũ đã hủy thì đợt vẫn phải giữ lại.

### Điều hướng trong TourDesk

- **Tổng quan** hiển thị chuyến sắp đi, số chỗ còn lại và yêu cầu đang chờ. Chọn **Nhận khách** để đăng ký đúng chuyến hoặc mở từng yêu cầu để xem hồ sơ. Khi chưa có chuyến, Admin có thể tạo đợt từ trang này.
- Nhấn **Ctrl+K** để tìm màn hình, tour, chuyến hoặc đơn theo mã, điểm đến, ngày đi, tên liên hệ hoặc số điện thoại. Có thể gõ không dấu, chẳng hạn `hue`. Dùng **↑** và **↓** để chọn, **Enter** để mở, **Esc** để đóng.
- Dùng **Ctrl+F** để tìm trong trang đang xem. Ở **Đợt khởi hành**, phím này mở bộ lọc ngày, điểm đến và khoảng giá. Chọn **Trở lại** hoặc nhấn **Alt+←** để quay về trang trước.
- Trong **Đăng ký tour**, dùng các nút **Liên hệ**, **Hành khách**, **Dịch vụ & giá** để chuyển nhanh giữa các phần. Kiểm tra báo giá và xác nhận ở bước cuối để lưu đơn.

### Tra cứu điểm đến trực tuyến (API)

Admin vào **Danh sách tour → Điểm đến → Tra cứu điểm đến (API)**. Nhập tên địa danh Việt Nam (ví dụ `Hue`), chọn một kết quả đã xem trước, rồi xác nhận **Thêm điểm đã chọn**. Ứng dụng chỉ gửi tên địa danh, không gửi dữ liệu hành khách. Lỗi mạng, phản hồi quá thời gian, JSON sai hoặc hàng thiếu tên, tỉnh/thành hay tọa độ đều có thông báo; bản ghi trùng bị từ chối, không ghi đè. Điểm mới lưu vào chung kho JSON với mã `GEO-…` và ghi nguồn trong mô tả. Tên hành chính là cách gọi của nguồn, không phải xác nhận địa giới hiện hành hay dữ liệu đặt chỗ.

Nguồn: [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api), dữ liệu từ [GeoNames](https://www.geonames.org). Dùng điểm cuối miễn phí cho đồ án phi thương mại theo [điều khoản Open-Meteo](https://open-meteo.com/en/terms), không cần tài khoản hoặc khóa API. Đây là luồng trực tuyến riêng, không phải chức năng nhập CSV/Excel.


## Danh mục tour và nguồn dữ liệu

Mở **Danh sách tour** để tìm theo tên hoặc điểm đến. Mục **Lịch trình** hiển thị các hoạt động từng ngày. Các mã dưới đây là mã quản lý nội bộ. Trong **Đợt khởi hành**, mở **Lịch công bố** để xem giờ chạy, giá, dịch vụ, điều kiện, giới hạn số khách nếu có và trang nguồn. Số khách tối đa là giới hạn của nhà cung cấp. Chỗ còn và đơn đặt chỗ được theo dõi trong kho nghiệp vụ khi nhóm có số liệu xác nhận.

| Mã tour | Nội dung và giá theo nguồn công bố | Nguồn |
| --- | --- | --- |
| HN-HTTL | Tour đêm Hoàng thành Thăng Long, khoảng 90 phút. Người từ 12 tuổi trả 300.000 đồng, trẻ 5–11 tuổi trả 150.000 đồng, trẻ dưới 5 tuổi miễn phí. | [Trung tâm Bảo tồn Di sản Thăng Long – Hà Nội](https://hoangthanhthanglong.vn/tour-dem-giai-ma-hoang-thanh-thang-long-2/) |
| HN-XB2T | Một vòng Hà Nội bằng xe buýt hai tầng, khoảng 60 phút. Vé người lớn 150.000 đồng. Giá trẻ em phụ thuộc tuổi và chiều cao. | [Ảnh Việt Hop On – Hop Off Việt Nam](https://www.hopon-hopoff.vn/tour/1-round-hanoi-panoramic-bus-tour/) |
| PN-GT1 | Đi 7 km trong động Thiên Đường đến Giếng Trời và về trong ngày, giá 2.000.000 đồng/khách. | [Vườn quốc gia Phong Nha – Kẻ Bàng](https://phongnhakebang.vn/du-lich/dong-thien-duong13) |
| PN-GT2 | Khám phá Giếng Trời trong hai ngày, nghỉ đêm trong động, giá 4.000.000 đồng/khách. | [Vườn quốc gia Phong Nha – Kẻ Bàng](https://phongnhakebang.vn/du-lich/dong-thien-duong13) |
| PQ-CM | Ngắm hoàng hôn và câu mực đêm. Người lớn 430.000 đồng, trẻ 4–9 tuổi 300.000 đồng, dưới 4 tuổi miễn phí. | [John’s Tours](https://phuquoctrip.com/vi/tour-bien-hang-ngay/option-2-ngam-hoang-hon-va-cau-muc-dem.html) |
| PQ-NAM | Nam đảo Phú Quốc – Bãi Sao và Thị trấn Hoàng Hôn. Người lớn 620.000 đồng, trẻ 4–9 tuổi 430.000 đồng, dưới 4 tuổi miễn phí. | [John’s Tours](https://phuquoctrip.com/vi/tour-bo-hang-ngay/land-tour-1-tham-quan-nam-dao-dong-dao.html) |
| PQ-BAC | Bắc đảo Phú Quốc – Cửa Cạn và Rạch Vẹm. Người lớn 990.000 đồng, trẻ 4–9 tuổi 690.000 đồng, dưới 4 tuổi miễn phí. | [John’s Tours](https://phuquoctrip.com/vi/tour-bo-hang-ngay/land-tour-2-tham-quan-bac-dao-cheo-kayak-kham-pha-rach-vem.html) |
| SG-CC | Địa đạo Củ Chi bằng ca nô. Người lớn 2.399.000 đồng, trẻ 4–12 tuổi 1.799.000 đồng, dưới 4 tuổi miễn phí. | [Les Rives](https://lesrivesexperience.com/tours/cu-chi-tunnels-tour/) |
| SG-CG | Khám phá rừng ngập mặn Cần Giờ. Người lớn 3.099.000 đồng, trẻ 4–12 tuổi 2.399.000 đồng, dưới 4 tuổi miễn phí. | [Les Rives](https://lesrivesexperience.com/tours/can-gio-forest-tour/) |
| MK-CS | Miền Tây bằng ca nô – chợ ven sông và miệt vườn. Người lớn 3.099.000 đồng, trẻ 4–12 tuổi 2.399.000 đồng, dưới 4 tuổi miễn phí. | [Les Rives](https://lesrivesexperience.com/tours/mekong-delta-tour/) |
| SG-HH | Ngắm hoàng hôn trên sông Sài Gòn. Người lớn 1.699.000 đồng, trẻ 4–12 tuổi 1.299.000 đồng, dưới 4 tuổi miễn phí. | [Les Rives](https://lesrivesexperience.com/tours/saigon-sunset-cruise/) |
| SG-CCMK | Một ngày từ địa đạo Củ Chi đến miền Tây. Người lớn 5.499.000 đồng, trẻ 4–12 tuổi 4.199.000 đồng, dưới 4 tuổi miễn phí. | [Les Rives](https://lesrivesexperience.com/tours/cu-chi-tunnels-mekong-delta-tour/) |
| DN-CLC | Cù Lao Chàm từ Đà Nẵng. Người lớn 750.000–900.000 đồng tùy quy mô đoàn. | [Đà Nẵng Xanh](https://www.danangxanh.com/18-tour-ghep-cu-lao-cham.html) |
| DN-HUE | Từ Đà Nẵng thăm Đại Nội Huế, chùa Thiên Mụ và lăng Khải Định. Người lớn 870.000–1.200.000 đồng tùy quy mô đoàn. | [Đà Nẵng Xanh](https://www.danangxanh.com/2-tour-da-nang-hue-1-ngay.html) |
| HL-AMB | Du thuyền Hạ Long – hang Sửng Sốt, đảo Ti Tốp và hang Luồn. Lịch trình 08:00–16:00. Tài liệu hành trình không niêm yết giá. | [Ambassador Cruise](https://ambassadorcruise.com/wp-content/uploads/2025/08/EN-Ambassador-Day-Cruise-Itinerary.pdf) |
| PQ-2DAO | Ca nô hai đảo Phú Quốc và buffet trưa. Người lớn từ 10 tuổi 1.150.000 đ. Trẻ 4–9 tuổi 890.000 đ. Miễn phí dưới 4 tuổi. | [John’s Tours](https://phuquoctrip.com/vi/tour-bien-hang-ngay/tour-cano-2-dao.html) |
| PQ-3DAO | Ca nô ba đảo phía nam Phú Quốc. 850.000 đ từ 10 tuổi. 590.000 đ cho trẻ 4–9 tuổi. Miễn phí dưới 4 tuổi. | [John’s Tours](https://phuquoctrip.com/vi/tour-bien-hang-ngay/tour-cano-3-dao-phia-nam.html) |
| PN-TL1 | Trải nghiệm Tú Làn trong ngày. 2.000.000 đ/khách. | [Oxalis Adventure](https://oxalisadventure.com/vi/tour/trai-nghiem-tu-lan/) |
| SG-GT | Đón giao thừa bằng ca nô trên sông Sài Gòn. Tối đa 20 khách theo nguồn công bố. 3.999.000 đ người lớn. 2.899.000 đ cho trẻ 4–12 tuổi. Miễn phí cho trẻ 0–3 tuổi. | [Les Rives](https://lesrivesexperience.com/tours/fireworks-cruise-by-speedboat/) |

Danh mục lập ngày 02/12/2026. Đợt rà soát ngày 13/12/2026 cập nhật giá tham khảo của PQ-2DAO và giới hạn khách của SG-GT. Trạng thái kinh doanh và các đợt đã lưu được giữ nguyên. Những tour có bảng giá theo tuổi được nhập theo giá cơ bản của nhà cung cấp. Phụ thu đưa đón ngoài khu vực tiêu chuẩn và các lựa chọn trả phí tính riêng. Các tour có điều kiện về chiều cao, độ tuổi tối thiểu, quy mô đoàn hoặc chưa xác nhận được giá được lưu ở trạng thái **Ngừng**. Admin xác nhận ngày đi, điều kiện bán và sức chứa với đơn vị khai thác trước khi tạo đợt khởi hành.

Với tour tự tạo, Admin có thể lưu bản nháp, khai báo đủ lịch trình và đánh dấu một nhóm giá người lớn trước khi kích hoạt. Mỗi đợt mới mặc định đóng bán. Admin chọn danh sách dịch vụ áp dụng, khai báo sức chứa và mở bán trước khi nhận khách. Đơn đầu tiên chốt chính sách giá, dịch vụ và lịch trình cho đợt.

## Mã nguồn và dữ liệu

| Thành phần | Vai trò |
| --- | --- |
| `main.py`, `gui/` | Khởi động Tkinter, điều hướng và các biểu mẫu theo vai trò |
| `service.py`, `services/` | API ứng dụng, nghiệp vụ tour, đợt, báo giá, đặt chỗ, hủy và thống kê |
| `models/`, `repositories.py` | Các lớp miền nghiệp vụ và phép ánh xạ bản ghi với đối tượng |
| `auth.py`, `account_repository.py` | Xác thực, phân quyền và truy xuất tài khoản |
| `storage.py`, `json_schema.py`, `restore.py` | Ghi JSON dưới khóa, kiểm tra cấu trúc và liên kết, khôi phục bản sao |
| `catalog/tours.json`, `catalog/references.json`, `published_catalog.py` | Danh mục, dữ liệu tham khảo theo nhà cung cấp và khởi tạo kho mới |
| `tests/` | Unit test, kiểm thử tích hợp và kịch bản giao diện |

`data/tours.json` lưu tour, đợt và đơn. `data/accounts.json` lưu tài khoản và mã băm PBKDF2 có salt. Dữ liệu vận hành nằm ngoài Git. Tệp V1 tiếp tục dùng được. Với bảng giá V1 chưa có cờ `is_adult`, ứng dụng đọc giá nhóm chứa tuổi 18. Nếu không thể xác định giá, đợt vẫn xuất hiện khi xem toàn bộ và sẽ bị loại khi lọc theo khoảng giá. Với dữ liệu mới, Admin chọn nhóm người lớn của từng tour.

Sau mỗi lần cập nhật một tệp đã tồn tại, bản trước lần ghi nằm ở tệp cùng tên có đuôi `.json.bak`. Để phục hồi **dữ liệu nghiệp vụ** từ bản này, đóng ứng dụng rồi chạy lệnh bên dưới. Công cụ kiểm tra bản sao, giữ lại nội dung tệp hiện tại ở một tệp riêng và in đường dẫn sau khi hoàn tất.

```powershell
.\.venv\Scripts\python restore.py --data-dir data
```

## Kiểm thử

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m tests.progress_demo
.\.venv\Scripts\python -m tests.gui_progress
```

Các kiểm thử nghiệp vụ dùng dữ liệu riêng. Lệnh thứ hai tạo tệp kết quả tích hợp `docs/test_cases.json` trên máy chạy. Lệnh thứ ba kiểm tra luồng đăng ký, báo giá và duyệt hủy bằng giao diện Tkinter với kho tạm.

## Phân công lớp ban đầu

| Thành viên | Các Class được phân công |
| --- | --- |
| Hồ Ngọc Tú | Tour, DiemDen, LichTrinh, HoatDongLichTrinh |
| Trang Trung Tiến | DatTour, DotKhoiHanh, DichVu, DichVuDatTour |
| Phạm Bảo Ngọc | NguoiDung, HanhKhach, YeuCauHuy, DanhGiaTour |

Xem [hướng dẫn đóng gói và chạy bản Windows](docs/HUONG_DAN_DONG_GOI.md), bao gồm khởi tạo kho demo và kiểm bản phân phối trên máy sạch.
