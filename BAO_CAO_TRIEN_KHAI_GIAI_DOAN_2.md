# Báo cáo triển khai giai đoạn 2 · Nhóm 13, Python04

## Phiên bản và đánh giá đầu vào

Nhánh `codex/tien-do-tour-v1`, commit đầu vào `20af93ecde0cbf1d13bd29d96b6ce0e80da8a695`. Trước khi sửa, Git chỉ liệt kê bản bàn giao Markdown và thư mục `skills/` chưa được theo dõi. Lần chạy nền ngày 07/12/2026 trên Windows với Python 3.12.14, Tk và các gói từ `.venv/Lib/site-packages` đạt 123/123 trong 47,673 giây.

| Quyết định | Hiện trạng trước khi triển khai | Mục tiêu |
|---|---|---|
| 01 | Đã có | Giữ kho đơn dùng chung cho nhân viên |
| 02 | Một phần, duyệt thủ công | Chính sách toàn hệ thống có ngưỡng giờ |
| 03 | Một phần, wizard bốn bước | Hai bước, hồ sơ liên hệ và nhiều hành khách quen |
| 04 | Một phần, Model và chuỗi điểm đến | Danh mục dùng chung, chọn trên Tour, bảo vệ liên kết |
| 05 | Tạm hoãn | Giữ Model/test đánh giá |
| 06 | Chưa có | Kiểm phiên bản trong giao dịch |
| 07 | Chưa có | Yêu cầu hết hạn, đơn còn hiệu lực |
| 08 | Chưa có | Admin hủy đơn trực tiếp |
| 09 | Chưa có | Dời giờ, giữ giá khách đã xác nhận |
| 10 | Chưa có | Xóa đợt đã đóng bán và chưa từng có đơn |
| 11 | Một phần, lịch sử đơn | Ghi người, thời điểm và thay đổi quan trọng của đợt/đơn |
| 12 | Bỏ qua theo phạm vi | Giữ cơ chế backup/restore hiện tại |
| 13 | Bỏ qua theo phạm vi | Giữ dữ liệu khách trong đơn đã xác nhận |
| 14 | Một phần, Admin giảm trực tiếp | Nhân viên gửi yêu cầu theo từng người để Admin duyệt |

Môi trường dùng Tk 8.6.12, tkcalendar 1.6.1, ttkbootstrap 1.20.4 và Pillow 12.3.0. Trình chạy Python của môi trường ảo cũ không hoạt động nên dùng Python 3.12.14 có sẵn và trỏ `PYTHONPATH` đến `.venv/Lib/site-packages`. Các thay đổi đang ở working tree local. Không commit, push hoặc merge. Không sửa dữ liệu vận hành, tài liệu Word, PDF hay tệp bàn giao cũ.

## Đối chiếu sau triển khai

Tên tệp kiểm thử trong bảng nằm trong `tests/`, tên Service nằm trong `services/`.

| QĐ | Kết quả và phạm vi | Tệp chính | Kiểm chứng |
|---|---|---|---|
| 01 | Giữ kho chung, cho phép người thứ hai bổ sung đơn | bookings.py | test_phase2_version.py |
| 02 và 02.1 | Đã thêm chế độ toàn hệ thống và ngưỡng giờ do Admin đặt | cancellations.py, bookings.py, gui/accounts.py | test_phase2_cancellations.py, gui_progress.py |
| 03 | Đã thay bằng hai bước, hỗ trợ đặt hộ, chọn nhiều khách, lưu hồ sơ và đại diện | customer_profiles.py, bookings.py, gui/booking_wizard.py | test_phase2_profiles.py, test_redesign_booking.py |
| 04 | Đã thêm danh mục, lọc và liên kết Tour | catalog.py, gui/catalog.py, models/diem_den.py | test_phase2_destinations.py, gui_progress.py |
| 05 | Tạm hoãn đánh giá Tour theo yêu cầu, giữ Model | models/danh_gia_tour.py | test_danh_gia_tour.py |
| 06 | Đã kiểm phiên bản tại thời điểm ghi, cảnh báo và giữ nháp | base.py, bookings.py, gui/bookings.py | test_phase2_version.py, test_phase2_gui_version.py |
| 07 | Đã đóng yêu cầu quá hạn và giữ nguyên chỗ, doanh thu | cancellations.py, bookings.py | test_expiry_is_idempotent_and_never_releases_seats |
| 08 | Đã thêm Admin hủy trực tiếp, yêu cầu lý do và xác nhận | cancellations.py, gui/bookings.py | test_phase2_cancellations.py, gui_progress.py |
| 09 | Đã giữ giá vé cũ khi dời lịch, thêm người theo ngày mới | departures.py, bookings.py, gui/departures.py | test_birthday_preserves_fares_ids_and_frozen_services |
| 10 | Đã chặn xóa đợt đang bán hoặc từng có đơn | departures.py, gui/departures.py | test_delete_only_closed_unused, test_all_cancelled_still_protected |
| 11 | Đã ghi lịch sử đợt và đơn trong giao dịch thay đổi | base.py, catalog.py, departures.py, bookings.py, cancellations.py | test_phase2_departures.py, test_phase2_cancellations.py |
| 12 | Bỏ qua nâng cấp phục hồi theo yêu cầu, chỉ mở rộng kiểm tra cấu trúc | storage.py, json_schema.py, restore.py | test_auth_storage.py, progress_demo.py |
| 13 | Bỏ qua sửa liên hệ, đổi người hay sửa ngày sinh sau xác nhận | bookings.py, customer_profiles.py | test_explicit_save_updates_selected_profile_and_preserves_old_booking |
| 14 | Đã thêm chọn từng người, xem giá trị giảm và chờ Admin duyệt | cancellations.py, gui/bookings.py | test_phase2_cancellations.py, gui_progress.py |

## Các đợt triển khai

**2.1 · Phiên bản đơn.** `services/base.py` cung cấp `BookingConflict` và `advance_version`. `services/bookings.py` tạo đơn ở phiên bản 1. Đơn cũ thiếu trường đọc như phiên bản 0. Kiểm tra phiên bản và cập nhật nằm trong cùng callback ghi JSON. `gui/bookings.py` gửi phiên bản lúc mở biểu mẫu, giữ nháp và cho tải lại khi có xung đột. `json_schema.py` kiểm kiểu số nguyên không âm. 10/10 test phiên bản và 3/3 test GUI phiên bản đạt, cùng các test hồi quy của Service.

**2.2 · Hồ sơ và đăng ký.** `services/customer_profiles.py` tìm theo tên hoặc điện thoại và cập nhật đúng hồ sơ đã chọn bằng ID. Nếu chọn lưu với một liên hệ mới, ứng dụng cấp mã riêng. `customers` là collection tùy chọn trong kho nghiệp vụ, nên việc lưu hồ sơ và xác nhận đơn dùng chung khóa, bản sao lưu và thao tác thay tệp. Đơn lưu bản sao liên hệ, hành khách và giá. Test hồ sơ đạt 14/14, gồm đọc lại, lỗi ghi và bảo toàn dữ liệu trước giao dịch.


Trong `gui/booking_wizard.py`, bước nhập gồm chuyến, liên hệ, hành khách và dịch vụ. Chọn hồ sơ bằng tên hoặc số điện thoại rồi đánh dấu nhiều người. Bước xem lại liệt kê từng vé, số chỗ và tổng, chưa ghi JSON. Khi xác nhận, Service tính lại báo giá và so sánh cả giờ đi. Nếu giá, lịch hoặc số chỗ thay đổi, biểu mẫu giữ nháp. `tests/test_redesign_booking.py` kiểm tra người liên hệ trùng người đã chọn, ngày sinh còn thiếu, đổi giá, hết chỗ và lỗi ghi.

**2.3 · Hủy và giảm khách.** `CancellationService` trong `services/cancellations.py` cung cấp `get_cancel_policy`, `set_cancel_policy`, `direct_cancel`, `request_reduction` và `resolve_reduction`. `services/bookings.py` quyết định duyệt tự động ngay lúc gửi, theo điều kiện thời gian còn lại ≥ ngưỡng. Tắt chế độ hoặc chưa đủ giờ thì chờ duyệt. Đổi cấu hình không xử lý lại yêu cầu cũ. `list_bookings` rà soát quá hạn và kiểm tra lại dưới khóa khi cần ghi. Hết hạn giữ đơn xác nhận, giữ doanh thu và số chỗ. `gui/accounts.py` chứa chính sách. `gui/bookings.py` hiển thị lý do, chọn người, vé, dịch vụ theo người và hàng chờ **Giảm khách**. Chỉ duyệt thủ công mới giảm số người. Dịch vụ theo đơn giữ nguyên. Giữ luồng giảm trực tiếp có lý do của Admin khi chưa có yêu cầu chờ.

**2.4 · Khởi hành.** `DotKhoiHanhService.reschedule_departure` kiểm tra giờ cũ, giờ mới, lý do và danh sách đơn đang xác nhận. `delete_departure` kiểm tra trạng thái bán, khóa, snapshot và mọi đơn tham chiếu. `ServiceBase._log_departure` ghi thay đổi cùng giao dịch, kể cả đóng bán do Tour ngừng hoạt động trong `services/catalog.py`. `gui/departures.py` thêm lịch sử, đổi lịch, xác nhận xóa và lý do giảm sức chứa. Khi điều chỉnh đơn, `_quote` chỉ định giá hành khách mới. Dữ liệu vé giữ lại lấy từ đơn dưới khóa. Kịch bản đổi ngày qua sinh nhật giữ vé 50, vé bổ sung 100 và tổng 190 gồm dịch vụ, kể cả khi Tour mẫu đã sửa giá.

**2.5 · Điểm đến.** `CatalogService.list_destinations`, `save_destination`, `delete_destination` dùng `DiemDen`. Chuẩn hóa Unicode, khoảng trắng và chữ hoa thường khi so sánh. Chọn tên duy nhất trong danh mục để tránh nhập nhằng ở ô Tour. `gui/catalog.py` cho cả hai vai trò tìm theo mã, tên và tỉnh thành. Chỉ Admin được sửa. Đổi tên cập nhật Tour có liên kết ID, giữ nguyên snapshot và chuỗi cũ chưa liên kết. Xóa bị chặn khi có Tour tham chiếu bằng mã hoặc tên tương ứng.

**2.6 · Giao diện và hồi quy.** Dùng lại thành phần Sand & Sage, vùng cuộn, thẻ chi tiết và thông báo lỗi. Cập nhật kịch bản hai bước trong `tests/gui_progress.py`, `test_redesign_booking.py`, `test_polish_booking.py`, `polish_edge_cases.py` và `workspace_evidence.py`. `tests/progress_demo.py` bổ sung lý do giảm sức chứa. Hướng dẫn thao tác tại [README](README.md#sử-dụng-không-gian-điều-hành-tour).

## Cấu trúc JSON và tương thích

- Giữ ba danh mục gốc `tours`, `departures`, `bookings`. Chỉ kho nghiệp vụ nhận thêm `customers`, `destinations`, `settings.cancellation`. Chọn lưu chính sách trong cùng kho để đọc cấu hình và tạo quyết định dưới một khóa. Khi thiếu cấu hình, mặc định tắt tự duyệt và 72 giờ. Tài khoản nhân viên vẫn tách riêng.
- `customers` lưu ID, tên, điện thoại, email và danh sách hành khách quen có ID, tên, ngày sinh. Đơn có thể có `customer_id`. Hành khách có thể có `profile_id`, `representative` và `passenger_id`. Hai ID hành khách phân biệt hồ sơ dùng lại và người cụ thể trong đơn. Không gộp tự động theo điện thoại.
- Tour lưu chuỗi `destination` và có thể thêm `destination_id`. Điểm đến gồm mã, tên, tỉnh thành và mô tả. Đợt thiếu `history` hiện lịch sử rỗng. Nhật ký mới chứa mã, thao tác, thời điểm, người thực hiện, trước/sau, lý do và danh sách đơn khi đổi lịch.
- Đơn giữ hai trạng thái `confirmed` và `cancelled`. `cancel_request` lưu lý do đang chờ. Kết quả trong lịch sử gồm `cancel_approved`, `cancel_rejected`, `cancel_expired`, `direct_cancelled` hoặc `departure_cancelled`. `reduction_request` lưu ID các khách được chọn, phiên bản, người yêu cầu, thời điểm, lý do và giá trị giảm. Duyệt, từ chối hoặc hết hiệu lực đều lưu sự kiện và bỏ yêu cầu chờ.
- Không cần chạy migration. Đọc đơn cũ không tự ghi phiên bản hoặc ID. Khi cần giảm khách, Service bổ sung ID còn thiếu dưới khóa. `json_schema.py` kiểm kiểu, mã, cấu trúc giá trị giảm, nhật ký và liên kết. Lỗi phiên bản, tên trùng, quá sức chứa, thời gian sai hoặc lỗi thay tệp phải giữ nguyên dữ liệu trước thao tác.

## Kiểm thử liên kết A–K

| Luồng | Bằng chứng và kết quả quan sát |
|---|---|
| A | Tạo Tour và đợt, mở bán, đặt hộ ba người có trẻ nhỏ, đọc JSON thấy tổng 230 và còn 1/4 chỗ. |
| B | Lưu hồ sơ rồi chọn lại ba người trên Tk. Chọn thêm người liên hệ đã có trong nhóm vẫn giữ ba chỗ. Đơn đầu giữ nguyên. |
| C | Tự duyệt ở đúng ngưỡng và sớm hơn một giây. Trễ một giây thì chờ. Khi tự duyệt, actor là SYSTEM, doanh thu đơn về 0. |
| D | Kiểm tra duyệt và từ chối thủ công, giữ nguyên nháp khi bỏ xác nhận. |
| E | Đến giờ đi, tải hai lần chỉ ghi một lần hết hạn. Đơn giữ 5 chỗ, doanh thu 570. |
| F | Thử chọn 0, 1, 2, 4, 5 trên 5 khách. Chặn 0 và 5. Trên Tk, giảm 2 còn 3, tổng 2.250.000 đ và còn 9/12 chỗ. Test riêng có dịch vụ cho tổng từ 570 xuống 350. |
| G | Hai Service đọc cùng tệp, thao tác phiên bản cũ bị từ chối, tệp chính và bản sao lưu giữ nguyên. |
| H | Dời lịch qua sinh nhật và thêm khách mới. So sánh giá, ID, tuổi và dịch vụ. Kiểm tra đổi giờ dù cùng giá cũng phải xác nhận lại. |
| I | Xóa đợt trống sau khi đóng bán. Chặn đợt từng có đơn đã hủy. |
| J | Tạo, tìm, chọn điểm đến vào Tour, chống trùng và chặn xóa. Đổi tên không làm đổi snapshot. |
| K | Đăng nhập với kho tạm thiếu phiên bản, ID và lịch sử đợt. Đọc Tour, đợt và đơn không thay đổi tệp. Gửi rồi từ chối hủy vẫn giữ liên hệ và tổng ban đầu. |


## Kết quả kiểm thử ngày 07/12/2026

| Lượt chạy | Tổng | Đạt | Thất bại | Lỗi | Bỏ qua |
|---|---:|---:|---:|---:|---:|
| Unittest nền | 123 | 123 | 0 | 0 | 0 |
| Unittest sau khi ghép giao diện và nghiệp vụ | 178 | 178 | 0 | 0 | 0 |
| Kiểm tra tập trung Service sau bổ sung hai ca tích hợp | 111 | 111 | 0 | 0 | 0 |
| Chạy nền lần đầu với trình khởi chạy qua stdin | 180 | 179 | 0 | 1 | 0 |
| Unittest cuối, gồm kiểm thử đa tiến trình, 73,330 giây | **180** | **180** | **0** | **0** | **0** |
| progress_demo | 23 | 23 | 0 | 0 | 0 |
| gui_progress, kịch bản xuyên suốt trên Tk | 1 | 1 | 0 | 0 | 0 |

Các lượt có phạm vi trùng nhau, không cộng dồn. Lần chạy nền đầu, Windows multiprocessing cố mở đường dẫn giả `<stdin>` nên `test_concurrent_writers` lỗi khi tạo tiến trình con. Đã sửa cách gọi trình chạy tạm để bỏ đường dẫn giả rồi chạy đủ 180 test. Không sửa hay tắt test ghi đồng thời.

### Lệnh tái hiện

```powershell
python -B -m unittest discover -s tests -p "test_*.py"
python -B -m unittest tests.test_phase2_departures tests.test_phase2_destinations tests.test_phase2_cancellations tests.test_phase2_profiles tests.test_phase2_version tests.test_service tests.test_service_upgrade
python -B -m tests.progress_demo
python -B -m tests.gui_progress
python -B -m tests.gui_progress --screenshots .report-qa/phase2
git diff --check
```

Đã chạy lệnh discovery trực tiếp ở mốc nền và 178 test. Lượt 180 và GUI cuối chạy bằng `runpy` với cùng module và đối số trên desktop Windows riêng, không đưa cửa sổ lên màn hình làm việc. Các test tạo kho giả trong thư mục tạm. Riêng `progress_demo` chạy trên bản sao mã và dữ liệu mẫu tạm vì script xuất `docs/test_cases.json`. Kiểm tra khoảng trắng Git đạt.

### Phạm vi GUI và giới hạn

- Tk thật ở 120 DPI. Đã xác minh vùng cửa sổ đúng 940×600, 1024×700, 1280×820 và 1920×1080. Lượt đầu Windows giới hạn chiều cao 1055 px. Kịch bản sau bỏ viền tạm ở kích thước lớn nhất và kiểm kích thước thực trước khi duyệt các trang. Kiểm tra điều hướng và cuộn ở cả bốn cỡ với Admin. Luồng tương tác hai vai trò chạy ở kích thước làm việc mặc định.
- Có kiểm tra tạo tài khoản, chính sách hủy, danh mục điểm đến, Tour, lịch trình, lịch chọn ngày, mở bán, đổi giờ, lịch sử đợt, đăng ký hai bước, nháp, chống gửi lặp, giảm khách, hủy trực tiếp, duyệt hủy và xuất báo cáo CSV/JSON. Tự động trả lời hộp xác nhận trong kịch bản. Test riêng kiểm tra việc bỏ xác nhận và giữ nháp.
- Ảnh cục bộ đã đối chiếu gồm [bước xác nhận](.report-qa/phase2/bao_gia.png) và [lịch sử đợt](.report-qa/phase2/lich_su_dot.png). Thư mục này được Git bỏ qua. Hai ảnh giảm khách bắt trúng khung hình cũ trong lúc chuyển trang nên không dùng làm bằng chứng. Kết quả giảm khách dựa vào thao tác trên widget thật và đọc lại JSON.
- Chưa thử DPI khác, đa màn hình, hoặc từng tổ hợp vai trò và biểu mẫu ở mọi kích thước. Hết hạn được ghi khi tải danh sách đơn, không có tác vụ chạy thường trú. API điều chỉnh và hủy cũ vẫn chấp nhận lời gọi thiếu `expected_version` để tương thích. Khi tích hợp mới cần truyền phiên bản như GUI để phát hiện dữ liệu cũ.
- Đóng gói EXE, thử máy khác, API bên ngoài, báo cáo Word, slide và nghiệm thu cuối thuộc Giai đoạn 3, chưa thực hiện.
