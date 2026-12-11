# Mẫu nhập danh mục

Trong **Quản lý Tour → Nhập CSV / Excel**, Admin chọn loại Điểm đến hoặc Tour và bảng liên kết. Dữ liệu ví dụ chỉ phục vụ thực hành. Hãy dùng kho tạm nếu muốn nhập nguyên mẫu có sẵn.

- Điểm đến nhận một CSV bất kỳ có header của `Destinations`, hoặc workbook chỉ có sheet `Destinations` như `diem_den_mau.xlsx`.
- Tour nhận `Tours.csv` cùng thư mục với `PriceBands.csv` và `Itinerary.csv`. Có thể có thêm `Destinations.csv` và `Services.csv`. Workbook `tour_mau.xlsx` chứa năm sheet tương ứng.
- CSV dùng UTF-8 hoặc UTF-8 BOM, dấu phẩy và quy tắc trích dẫn chuẩn CSV. Thứ tự và tên cột phải đúng mẫu. Dòng hoàn toàn trống được bỏ qua. Kiểu boolean nhận `true` hoặc `false`, không phân biệt hoa thường. Tiền và các số đếm phải là số nguyên, đơn vị VND. Giờ dùng ISO `HH:MM` hoặc `HH:MM:SS`, không có múi giờ.

| Bảng | Cột theo đúng thứ tự | Ý nghĩa và ràng buộc |
|---|---|---|
| Destinations | code,name,province,description | Mã, tên và tỉnh thành bắt buộc. Mô tả có thể trống. Mã/tên đã tồn tại bị từ chối |
| Tours | code,name,destination_code,days,active | Điểm đến liên kết phải tồn tại hoặc được nhập hợp lệ trong cùng lô. Số ngày dương. `active=true` yêu cầu lịch đủ ngày và bảng giá hợp lệ |
| PriceBands | tour_code,min_age,max_age,price,is_adult | Mỗi dòng là một nhóm tuổi liên tục từ 0, không giao nhau. Giá không âm. Một nhóm người lớn có `is_adult=true` |
| Itinerary | tour_code,day,start,end,place,description | Mỗi dòng là một hoạt động. Ngày liên tục, khung giờ hợp lệ và không trùng. Giữ thứ tự các hoạt động trong file |
| Services | tour_code,code,name,price,unit | Dịch vụ không bắt buộc. `unit` nhận `person` hoặc `order`. Giá không âm, mã không trùng trong cùng Tour |

Không nhập đơn đã xác nhận, lịch sử, tài khoản hoặc hồ sơ hành khách bằng các mẫu này. Bộ nhập tạo bản ghi mới và không có chế độ ghi đè mã trùng. Những dòng liên kết phải trỏ tới Tour trong bảng Tours của cùng lô. Việc nhập chỉ thực hiện sau khi Admin xem dữ liệu và xác nhận.

Một lỗi trong lô làm toàn bộ lô bị từ chối. Thông báo có tên bảng và dòng khi kiểm dữ liệu. Nếu danh mục bị người khác thay đổi sau bước xem trước, phải xem trước lại. Khi ghi lỗi, kho giữ trạng thái trước giao dịch theo cơ chế `JsonStore`.

Giới hạn một lô là 2.000 dòng trên tất cả bảng, tổng CSV/tệp Excel tối đa 8 MiB, nội dung Excel sau giải nén tối đa 32 MiB. Workbook chỉ chứa sheet của mẫu, không chứa macro hoặc công thức. Dùng giá trị tĩnh, không dùng công thức để tính giá hoặc liên kết mã. Dữ liệu được đọc nền và chỉ xử lý trên máy cục bộ.

Mô-đun `import_templates.py` có `write_workbook(path, kind)` và `write_csv_examples(folder)` để tạo lại mẫu vào tên đích mới. Các ví dụ XLSX có ô tiêu đề, bộ lọc và hàng đầu cố định để dễ nhập dữ liệu.
