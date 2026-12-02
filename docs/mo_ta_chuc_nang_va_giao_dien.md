# Đặc tả chức năng và giao diện ứng dụng điều hành tour

**Nhóm 13 · Lớp Python04 · Đề tài 19**

**Phạm vi mô tả** · Phiên bản desktop hiện có trong dự án ngày 02/12/2026.

Tài liệu này giúp người đọc hoặc AI hiểu ứng dụng từ góc nhìn của người dùng, hình dung cách bố trí từng màn hình và nắm các quy tắc cần giữ khi chỉnh sửa giao diện hay triển khai tiếp.

## 1. Mục đích và người dùng

Ứng dụng **Quản lý Tour và Lịch trình Du lịch** hỗ trợ công việc điều hành nội bộ của nhóm du lịch. Người dùng chuẩn bị tour và lịch trình, lên lịch cho từng đợt cụ thể, nhận đăng ký khách, điều chỉnh đơn, xử lý yêu cầu hủy và thống kê dự kiến.

Ứng dụng là một cửa sổ desktop tiếng Việt, viết bằng Python và Tkinter. ttkbootstrap dùng chủ đề `litera`. tkcalendar cung cấp ô chọn ngày. Pillow vẽ biểu tượng điều hướng, còn Tkinter Canvas dùng cho sơ đồ tuyến và biểu đồ lấp đầy. Dữ liệu lưu cục bộ bằng JSON.

| Công việc | Quản trị viên (`Admin`) | Nhân viên (`User`) |
| --- | --- | --- |
| Xem Tổng quan, danh sách tour, lịch trình, đợt và lịch công bố | Có | Có |
| Thêm, sửa, bật, ngừng, xóa tour và biên tập lịch trình | Có | — |
| Tạo đợt, quản lý tình trạng bán, sức chứa, chi phí và hủy đợt | Có | — |
| Tìm đợt, báo giá, đăng ký và xem đơn | Có | Có |
| Bổ sung khách hoặc dịch vụ, gửi yêu cầu hủy | Có | Có |
| Giảm khách hoặc dịch vụ, duyệt hoặc từ chối hủy | Có | — |
| Xem thống kê, xuất CSV hoặc JSON | Có | — |
| Xem toàn bộ tài khoản và tạo nhân viên | Có | — |
| Xem tài khoản cá nhân, đổi mật khẩu và đăng xuất | Có | Có |

Lần khởi động đầu tiên với kho tài khoản trống, người dùng tạo một tài khoản Admin bằng tên đăng nhập và mật khẩu tối thiểu 8 ký tự. Các lần sau, ứng dụng mở màn hình đăng nhập và chỉ chuyển vào **Tổng quan** khi xác thực thành công.

## 2. Cấu trúc giao diện

### 2.1 Màn hình đăng nhập

- Khối bên trái chiếm khoảng 43% chiều rộng, có nền xanh đậm. Nội dung gồm **NHÓM 13 / PYTHON04**, tên ứng dụng và dòng **Ứng dụng điều hành nội bộ**.
- Form nằm giữa vùng bên phải. Phần đầu là **Chào mừng trở lại** hoặc **Thiết lập quản trị**, tiếp theo là tên đăng nhập, mật khẩu, vùng thông báo lỗi và nút chính **Đăng nhập** hoặc **Tạo Admin và bắt đầu**. Phím Enter tại ô mật khẩu thực hiện thao tác chính.

### 2.2 Cửa sổ sau khi đăng nhập

```text
┌───────────────────────┬─────────────────────────────────────────┐
│ NHÓM 13               │ ĐIỀU HÀNH DU LỊCH                  Ngày │
│ ĐIỀU HÀNH TOUR        ├─────────────────────────────────────────┤
│                       │ Tên màn hình                           │
│ Tổng quan             │ Mô tả ngắn                             │
│ Quản lý Tour          │ Nút thao tác và bộ lọc                  │
│ Lịch trình            │                                         │
│ Đợt khởi hành         │ Thẻ chỉ số, bảng hoặc sơ đồ theo mục     │
│ Đơn đăng ký           │                                         │
│ Yêu cầu hủy           │                              Cuộn dọc   │
│ Thống kê · Admin      │                                         │
│ Tài khoản             │                                         │
│                       │                                         │
│ Đăng xuất             │                                         │
│ Tên đăng nhập, vai trò│                                         │
└───────────────────────┴─────────────────────────────────────────┘
```

- Cửa sổ mở tối đa khoảng **1280 × 820** theo kích thước màn hình. Kích thước tối thiểu là **940 × 600**. Thanh điều hướng rộng 224 px và thanh đầu vùng làm việc cao 48 px.
- Cột trái xanh đậm, mỗi mục có biểu tượng nhỏ và mục hiện tại có nền sáng hơn. Khi chọn mục khác, ứng dụng thay phần nội dung bên phải. Thanh trên cùng hiển thị ngày máy tính theo dạng `DD/MM/YYYY`.
- Phông chữ chính là **Segoe UI**. Nền vùng làm việc `#F4F7FB`, nền thanh bên `#102F3A`, nút chính `#087E8B` và thân bảng màu trắng. Hàng được chọn có nền xanh nhạt. Nút xóa, hủy đợt và từ chối dùng màu chữ đỏ.
- Các nút thao tác tự xuống hàng khi vùng nội dung hẹp. Bảng dùng Treeview với cuộn ngang và dọc, chọn một dòng và có số bản ghi bên dưới. Bảng rỗng hiện thông báo.
- Hộp thoại thêm, sửa, đăng ký và xử lý hủy mở trên cửa sổ chính. Form có vùng cuộn và thanh nút cố định ở đáy. Lỗi nhập liệu khi lưu hiện gần thanh nút. Thao tác ở màn hình chính có thể mở hộp thông báo lỗi. Các tác vụ quan trọng như xác nhận đơn hoặc hủy có bước xác nhận.

## 3. Đặc tả từng màn hình

### 3.1 Tổng quan

Màn hình đầu tiên sau đăng nhập. Ba thẻ xếp ngang hiển thị **Tour hoạt động**, **Đợt mở bán** và **Yêu cầu chờ duyệt**. Hàng nút bên dưới có **Tìm đợt và đăng ký khách**. Với Admin, có thêm **Xem báo cáo dự kiến**.

Phần dưới hiển thị bảng **Các đợt khởi hành** với mã đợt, tên tour, ngày giờ khởi hành, chỗ còn và trạng thái. Cuối trang có dòng giải thích số tiền trên đơn và báo cáo là giá trị dự kiến.

### 3.2 Quản lý Tour

Ô tìm kiếm ở trên lọc theo mã tour, tên hoặc điểm đến khi nhập. Bảng hiển thị cột **Mã Tour**, **Tên Tour**, **Điểm đến**, **Số ngày** và **Kinh doanh**. Trạng thái trên bảng là **Hoạt động** hoặc **Ngừng**.

Admin có các nút **Thêm Tour**, **Chỉnh sửa**, **Bật / ngừng** và **Xóa**. Hộp thêm hoặc sửa có các nhóm trường:

- Mã, tên, điểm đến, thời lượng và trạng thái kinh doanh. Mã đi theo bản ghi và bị khóa khi sửa.
- Bảng chính sách giá gồm tuổi từ, tuổi đến, giá VND và dấu nhận diện nhóm giá người lớn.
- Danh mục dịch vụ chuẩn gồm mã, tên, giá và đơn vị **Theo người** hoặc **Theo đơn**.

Tour mới có thể lưu ở trạng thái **Ngừng** để hoàn thiện trước. Tour hoạt động cần lịch trình đủ ngày, mỗi ngày có hoạt động và bảng giá hợp lệ. Tour đã có đợt khởi hành có thể ngừng kinh doanh. Khi ngừng, các đợt đang mở bán của tour được đóng.

### 3.3 Lịch trình

- Trên cùng là hộp chọn tour theo dạng `MÃ · Tên tour` và nút **Làm mới**.
- Bảng giữa trang hiển thị toàn bộ hoạt động của tour theo **Ngày**, **Bắt đầu**, **Kết thúc**, **Điểm tham quan** và **Nội dung**. Hộp chọn ngày phục vụ thao tác thêm hoạt động vào ngày tương ứng.
- Cuối trang là Canvas có nền trắng và thanh cuộn ngang. Mỗi hoạt động xuất hiện dưới dạng một nút tròn đánh số, có tên địa điểm bên dưới và mũi tên nối các nút theo thứ tự tham quan.
- Admin có thể thêm ngày, xóa ngày cuối và thêm, sửa hoặc xóa hoạt động. Hệ thống kiểm tra giờ bắt đầu và kết thúc trong ngày cùng điều kiện tránh chồng giờ. Đợt đã có đơn giữ lịch trình theo bản chốt của đợt.

### 3.4 Đợt khởi hành

Hàng nút ở trên gồm **Đăng ký khách**, **Làm mới** và **Lịch công bố**. Bộ lọc có tùy chọn bật lọc ngày, ô lịch, điểm đến và khoảng giá. Giá trong bảng và khoảng lọc dùng **giá vé người lớn**, trước khi cộng dịch vụ. Bảng kết quả gồm mã đợt, tour, ngày giờ, điểm đến, giá người lớn, chỗ còn và trạng thái bán.

- **Đăng ký khách** mở form của đợt đang được chọn trong bảng.
- **Lịch công bố** mở một hộp thoại chỉ để tra cứu. Chọn tour để xem lịch theo nguồn, giá, dịch vụ bao gồm, lưu ý, số khách tối đa nếu có và tên đơn vị công bố. Nút **Mở trang nguồn** mở URL trong trình duyệt.
- Với Admin, **Tạo đợt** yêu cầu mã đợt, tour, ngày, giờ, sức chứa, chi phí cố định, chi phí mỗi khách và danh sách dịch vụ áp dụng. Các nút còn lại gồm **Mở / đóng**, **Sức chứa / chi phí** và **Hủy đợt**.

Một **lịch công bố** mô tả giờ chạy của nhà cung cấp. Một **đợt khởi hành** là bản ghi của nhóm, có ngày giờ cụ thể, chỉ tiêu khách và trạng thái bán. Chỗ còn trong bảng được tính từ sức chứa của đợt và đơn đã xác nhận.

### 3.5 Đơn đăng ký

Danh sách đơn hiển thị mã đơn, mã đợt, khách liên hệ, số khách, giá trị và trạng thái. Nút **Đăng ký khách** dẫn về **Đợt khởi hành** để chọn chuyến. Các thao tác trên dòng đang chọn gồm **Chi tiết**, **Điều chỉnh** và **Yêu cầu hủy**.

**Hộp Đăng ký khách** trình bày theo thứ tự từ trên xuống:

1. Tên tour, ngày giờ đi và số chỗ còn.
2. Mã đơn, tên người liên hệ, email và số điện thoại.
3. Bảng hành khách, mỗi người có tên và ngày sinh.
4. Dịch vụ bổ sung áp dụng cho đợt, nếu có.
5. Bảng tính giá theo hành khách và dịch vụ, gồm tuổi hoặc số lượng, đơn giá, thành tiền và tổng đơn.

Người dùng bấm **Tính giá**, kiểm tra bảng tính rồi xác nhận. Nếu thông tin thay đổi sau báo giá, ứng dụng cập nhật bảng giá và yêu cầu xác nhận lại.

**Hộp Chi tiết** hiển thị dữ liệu liên hệ, danh sách hành khách, giá vé, dịch vụ, tổng đơn, trạng thái và lịch sử. **Hộp Điều chỉnh** cho phép bổ sung khách hoặc dịch vụ trước giờ đi. Admin có thêm phần chọn khách hoặc dịch vụ cần giảm và nhập lý do điều chỉnh.

### 3.6 Yêu cầu hủy

Màn hình liệt kê các yêu cầu còn chờ duyệt theo mã đơn, đợt, liên hệ, lý do và giá trị đơn. Nhân viên có thể xem danh sách và làm mới. Admin chọn một yêu cầu, bấm **Chấp thuận hủy** hoặc **Từ chối**, rồi nhập lý do xử lý.

Khi chấp thuận, đơn chuyển sang **Đã hủy** và trả chỗ cho đợt. Khi từ chối, đơn vẫn **Đã xác nhận** và yêu cầu được gỡ khỏi danh sách chờ. Lịch sử đơn lưu quyết định, lý do và thông tin người xử lý.

### 3.7 Thống kê

Chỉ Admin thấy mục này. Bộ lọc ở trên có ô tháng `YYYY-MM` và tùy chọn ngày cụ thể. Tính theo **ngày khởi hành của đợt**. Hàng thao tác gồm **Áp dụng**, **Xuất CSV** và **Xuất JSON**.

Bên dưới lần lượt là ba thẻ **Doanh thu dự kiến**, **Chi phí dự kiến**, **Tỷ lệ lấp đầy**, bảng chi tiết theo đợt và biểu đồ thanh ngang. Bảng chứa toàn bộ đợt phù hợp. Biểu đồ minh họa tối đa bốn đợt đầu. Đợt đã hủy được loại khỏi thống kê.

### 3.8 Tài khoản

Bảng gồm **Tên đăng nhập** và **Vai trò**. Nhân viên thấy tài khoản đang đăng nhập. Admin thấy danh sách tài khoản và có nút **Tạo nhân viên**. Hộp **Đổi mật khẩu** có mật khẩu hiện tại, mật khẩu mới và nhập lại mật khẩu mới.

## 4. Luồng nghiệp vụ cần giữ khi chỉnh giao diện

### 4.1 Từ tour đến một đợt mở bán

1. Admin tạo tour, khai báo lịch trình, giá theo tuổi và dịch vụ.
2. Admin chuyển tour sang **Hoạt động** khi đủ dữ liệu.
3. Admin tạo đợt có giờ khởi hành tương lai và sức chứa lớn hơn 0. Đợt mới ở trạng thái **Đóng bán**.
4. Admin mở bán đợt. Đợt của tour đang ngừng kinh doanh chỉ mở được sau khi tour hoạt động.

### 4.2 Từ báo giá đến đơn đã xác nhận

1. Người dùng chọn một đợt mở bán còn chỗ và chưa tới giờ khởi hành.
2. Người dùng nhập liên hệ, hành khách và dịch vụ. Người liên hệ có thể khác hành khách.
3. Hệ thống tính tuổi tại ngày khởi hành. Mỗi hành khách chiếm một chỗ, kể cả khi vé giá 0 đồng.
4. Dịch vụ theo người nhân với số hành khách. Dịch vụ theo đơn tính một lần. Tổng đơn bằng tổng tiền vé cộng tổng tiền dịch vụ.
5. Khi xác nhận, hệ thống kiểm tra lại số chỗ và báo giá. Đơn đầu tiên chốt lịch trình, bảng giá và dịch vụ áp dụng cho đợt. Các đơn sau sử dụng chính sách đã chốt.

### 4.3 Từ yêu cầu hủy đến cập nhật số liệu

1. Người dùng gửi yêu cầu hủy kèm lý do trước giờ khởi hành. Đơn chờ duyệt vẫn giữ chỗ và được tính vào doanh thu dự kiến.
2. Admin chấp thuận hoặc từ chối trước giờ đi. Chấp thuận trả chỗ và loại giá trị đơn khỏi doanh thu dự kiến. Từ chối giữ trạng thái xác nhận.
3. Admin có thể hủy cả đợt trước giờ đi. Đợt và các đơn đã xác nhận liên quan cùng chuyển sang trạng thái hủy. Các đơn được giữ trong lịch sử.

### 4.4 Cách tính chỉ số

| Chỉ số | Cách tính |
| --- | --- |
| Chỗ còn | Sức chứa đợt trừ số hành khách trong các đơn đã xác nhận |
| Lấp đầy theo đợt | Số hành khách trong đơn đã xác nhận chia sức chứa của đợt |
| Lấp đầy tổng hợp | Tổng số hành khách chia tổng sức chứa của các đợt được thống kê |
| Doanh thu dự kiến | Tổng giá trị các đơn đã xác nhận trong các đợt được thống kê |
| Chi phí dự kiến | Chi phí cố định cộng chi phí mỗi khách nhân với số khách của đợt |

## 5. Dữ liệu và cấu trúc mã

### 5.1 Quan hệ dữ liệu

```text
Tour
├── Lịch trình chuẩn
│   └── Hoạt động theo từng ngày
├── Bảng giá theo tuổi
├── Dịch vụ chuẩn
└── Nhiều đợt khởi hành
    ├── Giờ đi, sức chứa, trạng thái bán và chi phí dự kiến
    ├── Dịch vụ áp dụng và bản chốt chính sách
    └── Nhiều đơn đăng ký
        ├── Người liên hệ và danh sách hành khách
        ├── Giá vé, dịch vụ và tổng đơn
        └── Yêu cầu hủy và lịch sử xử lý
```

Bản danh mục hiện có **19 tour, 76 hoạt động và 19 mục lịch công bố**. Sáu mục có giới hạn số khách được nhà cung cấp công bố. Kho mới khởi tạo từ danh mục tour với số đợt và đơn bằng 0. Nhóm tạo đợt và nhận đơn khi có dữ liệu vận hành.

| Tệp hoặc thư mục | Vai trò |
| --- | --- |
| [main.py](../main.py) | Điểm chạy. Tạo cửa sổ, nạp kho dữ liệu và khởi tạo phiên đăng nhập. |
| [gui/app.py](../gui/app.py), [gui/widgets.py](../gui/widgets.py) | Cửa sổ chính, điều hướng, bảng, thẻ, form và hộp thoại dùng chung. |
| [gui/catalog.py](../gui/catalog.py), [gui/departures.py](../gui/departures.py) | Tour, lịch trình, đợt khởi hành và tra cứu nguồn công bố. |
| [gui/bookings.py](../gui/bookings.py), [gui/reports.py](../gui/reports.py), [gui/accounts.py](../gui/accounts.py) | Đơn, yêu cầu hủy, thống kê và tài khoản. |
| [service.py](../service.py), [services/](../services/), [models/](../models/) | API `TourService`, kiểm tra quyền, nghiệp vụ và các lớp miền. |
| [storage.py](../storage.py), [json_schema.py](../json_schema.py), [restore.py](../restore.py) | Kiểm tra cấu trúc và liên kết, khóa khi ghi JSON, thay tệp sau khi ghi xong và phục hồi bản sao. |
| [catalog/tours.json](../catalog/tours.json), [catalog/references.json](../catalog/references.json) | Danh mục khởi tạo và dữ liệu công bố tra cứu theo mã tour. |
| `data/tours.json`, `data/accounts.json` | Kho vận hành cục bộ gồm tour, đợt, đơn và tài khoản. Mật khẩu lưu dưới dạng mã băm PBKDF2 có salt. |

### 5.2 Chạy để đối chiếu giao diện

Từ thư mục gốc trên Windows, khi đã có môi trường Python của dự án:

```powershell
.\.venv\Scripts\python.exe main.py
```

Có thể chạy với `--data-dir` để đọc hoặc khởi tạo một kho riêng khi kiểm thử. Hướng dẫn cài đặt, nguồn dữ liệu và quy trình khôi phục nằm trong README. [README](../README.md)
