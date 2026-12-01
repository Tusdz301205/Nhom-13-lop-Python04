"""Evidence-driven content for the upgraded progress report."""

import ast
import json
from docx.shared import Cm

ROLES = {
    "TourService": "Façade giữ điểm gọi cũ, phối hợp các Service chuyên trách.",
    "ServiceBase": "Phiên, giao dịch, trạng thái và tiện ích nghiệp vụ dùng chung.",
    "CatalogService": "CRUD Tour và điều phối trạng thái kinh doanh.",
    "LichTrinhService": "Kiểm tra lịch nhiều ngày, bảng tuổi và dịch vụ trước khi lưu.",
    "DatTourService": "Báo giá, đăng ký, điều chỉnh, hủy và lịch sử đơn.",
    "DotKhoiHanhService": "Tạo đợt, mở đóng bán, sức chứa và dịch vụ áp dụng.",
    "BaoCaoService": "Tìm kiếm theo giá người lớn và thống kê theo ngày khởi hành.",
    "JsonStore": "Đọc, ghi giao dịch, sao lưu, khôi phục JSON.",
    "StorageError": "Ngoại lệ lỗi dữ liệu và lưu trữ có thể hiển thị.",
    "DomainMapper": "Chuyển bản ghi sang domain để xác thực và tính toán.",
    "AccountRepository": "Truy xuất và lưu tài khoản JSON theo mã.",
    "PasswordHasher": "Tạo và xác minh mã băm mật khẩu.",
    "Session": "Đăng nhập, tài khoản và kiểm tra quyền của phiên.",
}


ROLES.update(
    {
        "DataTable": "Bảng Treeview có thanh cuộn, chọn dòng và thông báo dữ liệu trống.",
        "Dialog": "Hộp nhập liệu có vùng cuộn, nút lưu và dòng báo lỗi tại chỗ.",
        "MainWindow": "Quản lý đăng nhập, phiên, thanh điều hướng và màn hình tổng quan.",
        "TourView": "Quản lý Tour, các dòng giá theo tuổi và danh mục dịch vụ.",
        "ItineraryView": "Chỉnh từng hoạt động, kiểm tra lịch theo ngày và vẽ tuyến trên Canvas.",
        "DepartureView": "Lọc đợt khởi hành, cấu hình sức chứa, chi phí và mở hoặc đóng bán.",
        "BookingView": "Xem đơn, điều chỉnh khách, dịch vụ và gửi yêu cầu hủy.",
        "CancellationView": "Theo dõi yêu cầu hủy và ghi quyết định của Admin.",
        "ReportView": "Tổng hợp hiệu quả từng đợt, lọc kỳ khởi hành và xuất dữ liệu.",
        "AccountView": "Quản lý tài khoản nhân viên và đổi mật khẩu theo quyền.",
    }
)


def inventory(root):
    rows = []
    files = list(root.glob("*.py"))
    for folder in ("models", "services", "gui"):
        files.extend((root / folder).rglob("*.py"))
    for file in sorted(files):
        relative = file.relative_to(root)
        if any(part.startswith((".", "_")) for part in relative.parts):
            continue
        tree = ast.parse(file.read_text(encoding="utf-8-sig"))
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            prefix = relative.parts[0]
            group = (
                "Model / Domain"
                if prefix == "models"
                else "GUI / Tkinter"
                if prefix == "gui"
                else "Repository / Storage"
                if prefix in ("storage.py", "repositories.py", "repository.py", "account_repository.py")
                else "Utilities / Authentication"
                if prefix in ("auth.py", "validation.py", "utils.py")
                else "Service / Manager"
            )
            methods = [
                n.name
                for n in node.body
                if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")
            ]
            attrs = []
            for n in ast.walk(node):
                if (
                    isinstance(n, ast.Attribute)
                    and isinstance(n.value, ast.Name)
                    and n.value.id == "self"
                    and isinstance(n.ctx, ast.Store)
                    and n.attr not in attrs
                ):
                    attrs.append(n.attr)
            bases = [ast.unparse(b) for b in node.bases]
            rows.append(
                dict(
                    name=node.name,
                    file=relative.as_posix(),
                    group=group,
                    methods=methods,
                    attrs=attrs,
                    bases=bases,
                    role=ROLES.get(node.name, ast.get_docstring(node) or ""),
                )
            )
    return rows


def populate(doc, p, h, table, section, field, root, out):
    facts = (
        json.loads((out / "upgrade_facts.json").read_text(encoding="utf8"))
        if (out / "upgrade_facts.json").exists()
        else {}
    )
    classes = inventory(root)

    def topic(title, text):
        h(title)
        p(text)

    def figure(path, label):
        para = doc.add_paragraph()
        para.alignment = 1
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.keep_with_next = True
        para.add_run().add_picture(str(path), width=Cm(15.8))
        cap = doc.add_paragraph(style="Caption")
        cap.add_run("Hình ")
        field(cap, "SEQ Hinh \\* ARABIC")
        cap.add_run(" " + label)

    section("PHÂN TÍCH YÊU CẦU")
    topic(
        "Mục tiêu hệ thống",
        "Ứng dụng desktop hỗ trợ doanh nghiệp du lịch quản lý Tour, lịch trình, đợt khởi hành và đơn đăng ký. Giai đoạn tiến độ này nâng cấp kiến trúc nhiều tầng và biểu mẫu Tkinter, bảo toàn dữ liệu JSON và quy tắc nghiệp vụ. Kết quả được đối chiếu với mã nguồn, kiểm thử và hình chạy thực tế.",
    )
    topic(
        "Tác nhân sử dụng",
        "Admin quản lý Tour, lịch trình, giá, dịch vụ, đợt, tài khoản, yêu cầu hủy và báo cáo tài chính. User là nhân viên tìm kiếm, đăng ký khách và gửi yêu cầu hủy. Khách hàng liên hệ có thể khác hành khách và được lưu dưới dạng dữ liệu.",
    )
    topic(
        "Yêu cầu chức năng",
        "Năm nghiệp vụ ưu tiên theo đề tài 19 gồm lịch trình nhiều ngày, đăng ký và kiểm tra chỗ, tính giá theo dịch vụ, tìm kiếm ngày–điểm đến–giá và thống kê doanh thu dự kiến cùng tỷ lệ lấp đầy. Các yêu cầu chung còn gồm CRUD, tài khoản, phân quyền, xuất dữ liệu, JSON, ngoại lệ và kiểm thử. Bảng đối chiếu dưới đây gắn yêu cầu với nơi xác minh.",
    )
    table(
        "Đối chiếu quy định đồ án",
        ["Yêu cầu và nguồn PDF", "Căn cứ kiểm tra"],
        [
            (
                "Tối thiểu 4 lớp, dữ liệu và quản lý, OOP nâng cao · trang 1–2, 6",
                "Kiểm kê Class và UML tại phần 2. Mục tiêu 30–40 lớp do nhóm chọn.",
            ),
            (
                "CRUD, Search ít nhất hai tiêu chí, ít nhất 8 nghiệp vụ · trang 2, 5",
                "Luồng Service và bộ kiểm thử tại phần 5, 8.",
            ),
            (
                "JSON an toàn, with, file thiếu/rỗng/hỏng/quyền · trang 2, 5",
                "Storage, Repository và kiểm thử phần 6–8.",
            ),
            ("Regex ít nhất hai loại · trang 2, 6", "Email và số điện thoại tại phần 7."),
            ("6 widget, Custom Widget, Treeview · trang 2–3, 5", "GUI thực tế và kiểm chứng phần 3."),
            ("DateEntry và Canvas tuyến · trang 20", "Màn hình lịch trình và đợt khởi hành."),
            (
                "Đăng ký tài khoản, đăng nhập/xuất, đổi mật khẩu, hai vai trò · trang 3, 6",
                "Tầng xác thực và quyền Service.",
            ),
            ("Thống kê, xuất dữ liệu, dữ liệu mẫu · trang 2–3", "Màn hình thống kê và ví dụ JSON."),
            (
                "API/Crawl và đóng gói · trang 3, 5–7, 26",
                "Chưa hoàn thiện trong bản tiến độ. Trang 26 gọi khuyến khích trong khi yêu cầu và thang điểm có nội dung bắt buộc. Tiếp tục đưa vào kế hoạch nộp cuối kỳ.",
            ),
            ("Tối thiểu 10 ca kiểm thử · trang 3", "Kết quả thực chạy ở phần 8."),
        ],
    )
    topic(
        "Yêu cầu phi chức năng",
        "Python 3.12, Tkinter và JSON là nền tảng của hệ thống. Các tầng có trách nhiệm rõ ràng, đường dẫn cấu hình độc lập máy, dữ liệu UTF-8, lỗi có thông báo và thao tác lưu giữ được dữ liệu trước khi thất bại. Giao diện cần co giãn và thao tác bàn phím trên form chính.",
    )
    topic(
        "Quy tắc nghiệp vụ",
        "Tour ngừng kinh doanh được lưu khi chưa hoàn chỉnh. Chỉ kích hoạt khi thông tin, bảng giá và lịch trình hợp lệ. Đợt mới đóng bán. Chỉ nhận khách trước giờ đi khi Tour hoạt động, đợt mở và còn chỗ. Mỗi khách chiếm một suất. Bản chốt giá, lịch trình và dịch vụ giữ nguyên từ đơn đầu tiên dù đơn bị hủy. Giá khách tính theo tuổi ngày đi, giá tham chiếu tìm kiếm là giá người lớn. Yêu cầu hủy chờ duyệt vẫn chiếm chỗ và tính doanh thu dự kiến. Admin duyệt hủy mới giải phóng chỗ. Thống kê theo ngày hoặc tháng khởi hành.",
    )
    topic(
        "Phân quyền Admin/User",
        "Service kiểm tra quyền ngoài việc ẩn hoặc vô hiệu hóa thao tác trên GUI. Admin quản lý cấu hình và quyết định hủy. User được đăng ký, bổ sung dữ liệu trong phạm vi cho phép và gửi yêu cầu hủy. Giảm khách hoặc dịch vụ cần Admin cùng lý do. Giá trị đơn được dùng để tổng hợp doanh thu dự kiến.",
    )
    section("THIẾT KẾ LỚP")
    topic(
        "Kiến trúc hệ thống",
        "GUI gọi các Service để xử lý nghiệp vụ. Service phối hợp các đối tượng domain và Repository. DomainMapper phục hồi đối tượng từ bản ghi JSON. Service cập nhật bản ghi và chuyển cho Storage ghi xuống đĩa. Storage xử lý giao dịch file, sao lưu và khôi phục. Authentication cung cấp phiên và kiểm tra quyền. Các façade giữ điểm gọi đang được sử dụng để bảo đảm tương thích.",
    )
    h("Phân chia các nhóm Class")
    p(
        "Bảng sau đếm trực tiếp Class khai báo ở cấp module trong mã sản phẩm, loại trừ tests và bộ tạo báo cáo. Mốc trước refactor có 19 Class gồm 12 domain, 1 service, 2 storage kể cả StorageError, 3 GUI và 1 authentication. Số lượng thiết kế là mục tiêu do nhóm lựa chọn."
    )
    groups = [
        "Model / Domain",
        "Service / Manager",
        "Repository / Storage",
        "GUI / Tkinter",
        "Utilities / Authentication",
    ]
    table(
        "Số Class thực tế theo tầng",
        ["Nhóm", "Trước", "Sau"],
        [(g, [12, 1, 2, 3, 1][i], sum(c["group"] == g for c in classes)) for i, g in enumerate(groups)]
        + [("Tổng", 19, len(classes))],
    )
    p(
        "Nhóm giữ 12 model ban đầu và phân tách các trách nhiệm xử lý, lưu trữ, giao diện và xác thực. ServiceBase và TourService có vai trò dùng chung và giữ API tương thích. StorageError là ngoại lệ chuyên biệt. DiemDen và DanhGiaTour có hành vi riêng, được giữ cùng kiểm thử model, còn phần tích hợp sản phẩm tiếp tục hoàn thiện. Nhóm tiếp tục rà soát mức sử dụng từng Class theo bảng đối chiếu."
    )
    h("Danh sách và trách nhiệm từng Class")
    p(
        "Bảng kiểm kê dưới đây lấy tên Class, module và mô tả trách nhiệm trực tiếp từ source. Chi tiết thuộc tính/phương thức đầy đủ được lưu trong docs/class_inventory.json để đối chiếu."
    )
    table(
        "Danh sách Class đã triển khai",
        ["Class và module", "Trách nhiệm"],
        [
            (
                c["name"] + "\n" + c["file"],
                c["role"].split("\n")[0] or ("Các phương thức " + ", ".join(c["methods"][:5])),
            )
            for c in classes
        ],
    )
    h("Thuộc tính và phương thức chính")
    p(
        "Các thuộc tính được nhận diện từ phép gán self trong mã nguồn. Bảng tiếp theo ghi các phương thức công khai quan trọng, hỗ trợ đối chiếu trách nhiệm với lời gọi thực tế."
    )
    table(
        "Giao diện các lớp xử lý",
        ["Class", "Thuộc tính chính", "Phương thức chính"],
        [
            (c["name"], ", ".join(c["attrs"][:6]), ", ".join(c["methods"][:7]))
            for c in classes
            if c["group"] not in ("GUI / Tkinter",)
        ],
    )
    topic(
        "Quan hệ giữa các Class",
        "Tour có nhiều đợt. Đợt có nhiều đơn. Đơn chứa hành khách và các dòng dịch vụ. LichTrinh quản lý nhiều HoatDongLichTrinh. Service dùng Repository để phục hồi domain từ JSON, kiểm tra và tính toán rồi ghi lại trong giao dịch. Bản chốt đợt tách dữ liệu áp dụng khỏi Tour chuẩn. Các quan hệ kế thừa GUI và quan hệ sử dụng giữa module được thể hiện trong UML.",
    )
    h("Sơ đồ UML")
    p(
        "Hình sau tóm tắt các tầng. Sơ đồ Class đầy đủ có tên, phương thức và quan hệ được sinh từ mã nguồn tại docs/uml_he_thong.mmd."
    )
    if (out / "uml_tich_hop.png").exists():
        figure(out / "uml_tich_hop.png", "Các tầng và quan hệ sử dụng sau nâng cấp")
    if (out / "uml_dang_ky.png").exists():
        p(
            "Hình tiếp theo mô tả các Class trong luồng đăng ký. TourService kế thừa DatTourService cùng các Service khác. DatTourService kế thừa ServiceBase, gọi DomainMapper để khởi tạo và tính giá qua DatTour cùng DichVuDatTour. Mũi tên kế thừa hướng về lớp cha, phụ thuộc hướng về lớp được sử dụng."
        )
        figure(out / "uml_dang_ky.png", "UML Class tập trung vào luồng đăng ký và tính giá")
    topic(
        "Cách ứng dụng OOP",
        "Constructor kiểm tra dữ liệu nội tại. Domain đóng gói dữ liệu và các phép tính. Service điều phối nhiều đối tượng. Thành phần GUI kế thừa Tkinter chuẩn và mở rộng sự kiện. Repository chịu trách nhiệm chuyển đổi, giúp luồng nghiệp vụ sử dụng đối tượng có tên và trách nhiệm rõ ràng.",
    )
    topic(
        "Đối chiếu UML với mã nguồn thực tế",
        "Sơ đồ, kiểm kê Class và bảng đối chiếu model được tạo từ source hiện có. DiemDen và DanhGiaTour còn ở phạm vi tiếp tục tích hợp. Các model còn lại tham gia xác thực, tính toán hoặc chuyển trạng thái theo đường gọi được ghi trong docs/doi_chieu_model.md. Bảng số lượng dùng mã sau refactor. StorageError được tính như một Class ngoại lệ thuộc nhóm lưu trữ. Các thuộc tính thừa kế có thể được khai báo ở lớp cha, không lặp trong bảng.",
    )
    section("THIẾT KẾ GIAO DIỆN")
    topic(
        "Công nghệ Tkinter",
        "Ứng dụng sử dụng Tkinter, ttk và tkcalendar.DateEntry. Custom Widget kế thừa widget chuẩn. GUI gọi Service và chuyển ngoại lệ thành thông báo rõ ràng.",
    )
    topic(
        "Định hướng UX/UI",
        "Giao diện quản trị desktop dùng nền trung tính sáng, sidebar navy, màu nhấn xanh, phân cấp tiêu đề và khoảng cách thống nhất. Các tài liệu UX/UI trên máy được nhóm khảo sát và chọn nguyên tắc phù hợp cho phần mềm desktop. Nội dung nhập liệu dùng trường có nhãn và bảng chỉnh sửa từng dòng.",
    )
    topic(
        "Cấu trúc điều hướng",
        "Sidebar tổ chức tổng quan, Tour, lịch trình, đợt khởi hành, đơn, yêu cầu hủy, thống kê và tài khoản theo quyền. Nội dung có tiêu đề, bộ lọc, bảng và hành động theo lựa chọn. Mỗi luồng dùng dữ liệu thật từ Service.",
    )
    topic(
        "Thiết kế các màn hình chính",
        "Tour nhập tên, điểm đến, thời lượng, nhóm tuổi và giá. Lịch trình chọn ngày rồi thêm/sửa/xóa hoạt động. Đợt chọn Tour, DateEntry, giờ, sức chứa và dịch vụ. Đăng ký nhập liên hệ, thêm từng hành khách và chọn dịch vụ, xem bảng tính trước khi xác nhận. Thống kê lọc tháng khởi hành, tổng hợp và xuất file.",
    )
    topic(
        "Thành phần giao diện",
        "Label, Entry, Button, Combobox, Checkbutton, Treeview, Scrollbar, DateEntry và Canvas phục vụ các thao tác tương ứng. Dữ liệu rỗng và lỗi được thông báo theo ngữ cảnh. Các thành phần kế thừa được đối chiếu trong kiểm kê Class.",
    )
    h("Hình ảnh giao diện thực tế")
    p(
        facts.get(
            "gui_summary", "Chờ xác minh GUI mới và cập nhật bằng chứng chạy thực tế trước khi bàn giao."
        )
    )
    for name, label in [
        ("tong_quan", "Tổng quan dành cho Admin"),
        ("lich_trinh", "Lịch trình nhiều ngày và tuyến tham quan"),
        ("bao_gia", "Báo giá chi tiết trước khi xác nhận đơn"),
        ("thong_ke", "Doanh thu dự kiến trong lúc đơn đang chờ hủy"),
    ]:
        figure(out / "evidence" / ("upgrade_" + name + ".png"), label)
    h("Những cải tiến so với phiên bản cũ")
    p(
        "Phiên bản trước dùng nhiều biểu mẫu Text nhập JSON. Phiên bản nâng cấp chuyển sang trường nhập có nhãn, danh sách hành khách, bảng giá và hoạt động theo dòng. Bố cục sidebar và hành động theo ngữ cảnh giúp truy cập nghiệp vụ. Các ảnh cũ ở hồ sơ baseline được giữ để đối chiếu thời điểm, ảnh nâng cấp mang tiền tố upgrade_."
    )
    old = out / "evidence" / "gui_tours.png"
    if old.exists():
        p(
            "Hình dưới ghi nhận giao diện Tour của phiên bản trước để so sánh bố cục với các màn hình nâng cấp ở mục 3.6."
        )
        figure(old, "Giao diện Tour trước nâng cấp tại mốc tiến độ V1")
    section("THIẾT KẾ CẤU TRÚC DỮ LIỆU")
    topic(
        "Kiến trúc dữ liệu JSON",
        "Kho nghiệp vụ lưu các tập Tour, đợt và đơn trong một trạng thái giao dịch. Kho tài khoản tách riêng. Repository chuyển đổi cấu trúc này thành đối tượng domain để xử lý. Trường bổ sung cần có giá trị mặc định hoặc quy tắc đọc tương thích dữ liệu đã tạo trước refactor.",
    )
    topic(
        "Danh sách file JSON",
        "data/tours.json lưu nghiệp vụ, data/accounts.json lưu tài khoản. examples/tours.json là dữ liệu mẫu. File .json.bak lưu phiên bản trước để khôi phục. docs/class_inventory.json là kiểm kê kỹ thuật phục vụ báo cáo.",
    )
    topic(
        "Cấu trúc các bản ghi",
        facts.get(
            "schema_summary",
            "Tour gồm mã, tên, điểm đến, số ngày, bảng nhóm tuổi, lịch trình, dịch vụ và trạng thái. Đợt gồm mã Tour, giờ đi, sức chứa, trạng thái, chi phí và bản chốt. Đơn gồm liên hệ, danh sách hành khách, dịch vụ, tổng tiền, yêu cầu hủy và lịch sử.",
        ),
    )
    topic(
        "Quan hệ và khóa định danh",
        "Mã bản ghi là duy nhất. Đợt tham chiếu Tour, đơn tham chiếu đợt. Chi tiết hành khách và dịch vụ thuộc đơn. Repository kiểm tra cấu trúc, Service kiểm tra quan hệ và trạng thái trước cập nhật. Sức chứa được đối chiếu với đơn còn hiệu lực.",
    )
    topic(
        "Dữ liệu mẫu",
        "Lệnh demo.py tạo dữ liệu thử vào thư mục trống, đặt ngày khởi hành ở tương lai và từ chối ghi đè dữ liệu nghiệp vụ đã có. Giá mẫu phục vụ kiểm thử. Tài khoản được khởi tạo riêng qua màn hình đăng nhập.",
    )
    topic(
        "Các ràng buộc toàn vẹn",
        "Bảo toàn mã và liên kết khi đọc dữ liệu cũ. Ngày ISO, giá nguyên đồng và bảng tuổi được xác thực. Không giảm sức chứa dưới số khách hiệu lực. Đơn hủy giữ lịch sử. Bản chốt vẫn khóa sau đơn đầu tiên và mọi thay đổi ghi nhất quán trong giao dịch.",
    )
    section("XÂY DỰNG CHỨC NĂNG NGHIỆP VỤ")
    topic(
        "Các chức năng đã xây dựng",
        facts.get(
            "business_summary",
            "Có CRUD Tour, lịch trình, mở đóng bán, đăng ký và tính giá, điều chỉnh đơn, hủy, tìm kiếm và thống kê. Sau refactor, từng chức năng được đối chiếu bằng kết quả chạy thực tế trong phần 8.",
        ),
    )
    topic(
        "Luồng xử lý",
        "Admin tạo Tour, cấu hình giá và lịch trình, tạo đợt rồi mở bán. Nhân viên chọn đợt, nhập liên hệ, hành khách và dịch vụ. Service kiểm tra tuổi, quyền, trạng thái và sức chứa, tính tổng rồi lưu qua Repository. Admin xử lý yêu cầu hủy trước giờ đi. Dữ liệu mở lại được so sánh với kết quả đã lưu.",
    )
    topic(
        "Các Class/Service liên quan",
        "Phân tầng tách quản lý Tour, lịch trình, đợt, đăng ký và báo cáo. Tầng tài khoản cung cấp đăng nhập và phân quyền. Repository sử dụng các model nghiệp vụ trong chuyển đổi và tính toán. Danh sách tên Class và phương thức thực tế nằm tại phần 2.",
    )
    topic(
        "Kết quả chạy thử",
        facts.get(
            "run_summary",
            "Kết quả cuối cùng được cập nhật từ lần chạy unit test, tích hợp, tương thích dữ liệu và GUI sau khi hoàn tất refactor.",
        ),
    )
    topic(
        "Hình minh chứng",
        "Các hình GUI thực tế ở mục 3.6 thể hiện điểm vào của các nghiệp vụ. Kết quả cho từng thao tác được ghi trong docs/test_cases.json. Nhật ký tương thích ở docs/evidence/v1_compatibility.txt ghi số chỗ, giá trị đơn và kết quả đọc lại sau khi duyệt hủy.",
    )
    topic(
        "Chức năng đang hoàn thiện",
        "Tiếp tục API/Crawl, đóng gói, kiểm thử trên máy khác và hoàn thiện hồ sơ cuối kỳ. Model mở rộng chưa có giao diện được ghi rõ trong bảng đối chiếu. Phạm vi kiểm thử GUI được giới hạn theo thao tác thật đã chạy.",
    )
    section("LƯU FILE")
    topic(
        "Cơ chế đọc/ghi JSON",
        "Storage sử dụng with, UTF-8, khóa file khi cập nhật, ghi file tạm, flush và đồng bộ trước khi thay thế. Repository chuyển đổi dữ liệu cho domain. Ngoại lệ ghi được chuyển thành lỗi có thể hiển thị trên GUI.",
    )
    topic(
        "Quy trình lưu trữ",
        "Mỗi thao tác đọc bản mới nhất dưới khóa, xác thực, thực hiện cập nhật trên trạng thái làm việc, ghi sao lưu rồi thay file đích. Nếu thao tác nghiệp vụ hoặc ghi thất bại, bản dữ liệu trước thao tác được bảo toàn theo cơ chế và ca kiểm thử tương ứng.",
    )
    topic(
        "Cách chuyển đổi dữ liệu",
        "Repository ánh xạ trạng thái JSON sang domain, bao gồm giá và danh sách khách, dịch vụ. Khi ghi, ngày giờ đổi sang chuỗi ISO và số tiền sang biểu diễn JSON nhất quán. Dữ liệu cũ được đọc với ánh xạ và giá trị mặc định phù hợp, bảo toàn mã và tổng tiền lịch sử.",
    )
    topic(
        "Sao lưu và bảo vệ dữ liệu",
        facts.get(
            "backup_summary",
            "Bản sao .json.bak được tạo trước khi ghi đè. Khôi phục phải đọc, kiểm tra cấu trúc và liên kết, sau đó ghi an toàn. Kết quả khôi phục được đối chiếu trong ca kiểm thử thực tế.",
        ),
    )
    topic(
        "Minh chứng dữ liệu được lưu và đọc lại",
        facts.get(
            "compatibility_summary",
            "Kết quả tương thích được cập nhật từ lần đọc dữ liệu baseline, xử lý qua Service mới và ghi đọc lại. Các giá trị đơn, bản chốt và chỗ phải giữ đúng trong phạm vi kiểm thử.",
        ),
    )
    section("XỬ LÝ LỖI")
    topic(
        "Kiểm tra đầu vào",
        "Kiểm tra chuỗi bắt buộc, số nguyên dương hoặc không âm, mã trùng, nhóm tuổi, thứ tự ngày, khoảng thời gian và dữ liệu tham chiếu. Biểu mẫu mới chuyển kiểu trước khi gọi Service và hiển thị lỗi để người dùng sửa.",
    )
    topic(
        "Regex",
        "Email và điện thoại Việt Nam được kiểm tra theo biểu thức chính quy. Các trường hợp rỗng, sai kiểu và sai định dạng có ca kiểm tra. Các trường bắt buộc của người liên hệ được kiểm tra trước xác nhận đơn.",
    )
    topic(
        "Xử lý ngoại lệ",
        "Validation phát sinh lỗi có nội dung nghiệp vụ, quyền phát sinh PermissionError, lỗi JSON và truy cập file được Storage bao bọc. GUI bắt các lỗi dự kiến để hiển thị, không bỏ qua ngoại lệ chung không có xử lý.",
    )
    topic(
        "Xử lý lỗi file",
        "Phân biệt file chưa có với file rỗng, hỏng hoặc sai cấu trúc. File hỏng được báo để khôi phục từ bản sao đã xác minh. Ghi lỗi không được công nhận cập nhật thành công. Thao tác khôi phục có kiểm tra và xác nhận phù hợp.",
    )
    topic(
        "Xử lý vi phạm quy tắc nghiệp vụ",
        "Từ chối đợt đóng bán, quá giờ, vượt sức chứa, Tour ngừng hoạt động, hủy lặp, sửa đơn sai trạng thái và thao tác giảm thiếu quyền hoặc lý do. Dữ liệu chốt dùng lại dù Tour chuẩn đã đổi. Kích hoạt lại Tour cần Admin mở từng đợt.",
    )
    topic(
        "Thông báo lỗi trên giao diện",
        facts.get(
            "gui_errors",
            "Thông báo nêu trường cần sửa hoặc điều kiện nghiệp vụ chưa đáp ứng. Thao tác quan trọng có xác nhận. Tính đúng của các thông báo được kiểm tra theo kịch bản GUI đã chạy.",
        ),
    )
    section("KIỂM THỬ BƯỚC ĐẦU")
    topic(
        "Mục tiêu kiểm thử",
        "Bảo toàn nghiệp vụ đang hoạt động sau refactor, xác minh domain tham gia xử lý, dữ liệu cũ đọc được và GUI mới gọi logic thật. Phạm vi gồm hợp lệ, sai, biên, quyền, JSON và tương tác chính.",
    )
    topic(
        "Phương pháp kiểm thử",
        "Chạy unittest từ gốc dự án, chạy kịch bản tích hợp có đối chiếu mong đợi và thực tế, kiểm tra tương thích dữ liệu baseline, chạy GUI và chụp ảnh trạng thái thật. Các dữ liệu thử dùng kho riêng.",
    )
    h("Kịch bản kiểm thử")
    p(
        "Bảng sau ghi các ca được thực thi trong đợt nâng cấp. Log đầy đủ và kịch bản chạy nằm trong docs/evidence và tests."
    )
    casefile = out / "test_cases.json"
    if casefile.exists():
        cases = json.loads(casefile.read_text(encoding="utf8"))
        table(
            "Kiểm thử sau nâng cấp",
            ["Mã", "Chức năng", "Đầu vào", "Mong đợi", "Thực tế", "Trạng thái"],
            [
                (
                    c["id"],
                    c.get("function", c.get("chức_năng", "")),
                    c["input"],
                    c["expected"],
                    c["actual"],
                    c["status"],
                )
                for c in cases
            ],
        )
    else:
        p("Chưa có bảng kết quả kiểm thử nâng cấp cuối cùng tại thời điểm dựng bản này.")
    topic(
        "Kết quả thực tế",
        facts.get(
            "test_summary",
            "Chờ log chạy sau refactor. Kết quả 80/80 và 16/16 của bản trước là mốc lịch sử, cần chạy lại để công nhận cho bản mới.",
        ),
    )
    topic(
        "Các lỗi phát hiện và sửa chữa",
        facts.get(
            "fixes_summary",
            "Các lỗi và biện pháp sửa được ghi từ kiểm thử sau refactor, sau đó chạy lại ca hồi quy liên quan.",
        ),
    )
    topic(
        "Đánh giá mức độ hoàn thành",
        facts.get(
            "completion_summary",
            "Ứng dụng được đánh giá theo chức năng có mã, đã chạy và có bằng chứng. API/Crawl, đóng gói và kiểm thử trên môi trường khác còn trong kế hoạch trước nộp cuối kỳ.",
        ),
    )
    (out / "class_inventory.json").write_text(
        json.dumps(classes, ensure_ascii=False, indent=2), encoding="utf8"
    )
