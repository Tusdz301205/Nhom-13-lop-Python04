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
    """Write the required student progress report from product and test evidence."""
    import re
    from docx.shared import Pt

    classes = inventory(root)

    def topic(title, *paragraphs):
        h(title)
        for text in paragraphs:
            p(text)

    def figure(filename, label):
        path = out / filename
        if not path.exists():
            raise FileNotFoundError(path)
        para = doc.add_paragraph()
        para.alignment = 1
        para.paragraph_format.first_line_indent = Cm(0)
        para.paragraph_format.keep_with_next = True
        para.paragraph_format.space_before = Pt(8)
        para.add_run().add_picture(str(path), width=Cm(15.5))
        cap = doc.add_paragraph(style="Caption")
        cap.alignment = 1
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.add_run("Hình ")
        field(cap, "SEQ Hinh \\* ARABIC")
        cap.add_run(" " + label)

    def json_example(value):
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.line_spacing = 1
        paragraph.paragraph_format.keep_together = True
        run = paragraph.add_run(json.dumps(value, ensure_ascii=False, indent=2))
        run.font.name = "Courier New"
        run.font.size = Pt(10)

    section("PHÂN TÍCH YÊU CẦU")
    topic(
        "Mục tiêu hệ thống",
        "Trong bài toán quản lý du lịch, một Tour có thể được tổ chức nhiều lần với ngày đi, sức chứa và số người đăng ký khác nhau. Vì vậy, nhóm xây dựng ứng dụng để quản lý đồng thời nội dung Tour và từng đợt khởi hành. Nhân viên có thể tra cứu chuyến phù hợp, tính giá cho khách và theo dõi đơn đăng ký trong cùng một chương trình.",
        "Ở giai đoạn hiện tại, nhóm tập trung vào phân tích yêu cầu, tổ chức các lớp, thiết kế giao diện, lưu dữ liệu và kiểm thử các nghiệp vụ chính. Kết quả hướng tới một ứng dụng desktop có thể chạy thử với dữ liệu mẫu và giải thích được quá trình xử lý từ lúc nhập liệu đến khi lưu xuống tệp.",
    )
    topic(
        "Các tác nhân sử dụng hệ thống",
        "Nhóm xác định hai tác nhân trực tiếp là Admin và User. Admin phụ trách danh mục Tour, lịch trình, giá, dịch vụ, các đợt khởi hành và tài khoản nhân viên. User đóng vai trò nhân viên tiếp nhận nhu cầu, tìm đợt, đăng ký hành khách và gửi yêu cầu hủy khi khách thay đổi kế hoạch.",
        "Khách hàng liên hệ và hành khách được quản lý dưới dạng dữ liệu. Người liên hệ có thể đặt Tour cho nhiều người nên nhóm tách thông tin liên hệ khỏi danh sách hành khách. Cách tổ chức này giúp lưu đúng người cần liên lạc và tính vé riêng theo tuổi của từng người đi.",
    )
    topic(
        "Yêu cầu chức năng",
        "Từ yêu cầu của đề tài 19, nhóm xây dựng các chức năng quản lý lịch trình nhiều ngày, đăng ký Tour có kiểm tra sức chứa, tính giá vé và dịch vụ, tìm kiếm theo nhiều điều kiện và thống kê hoạt động của từng đợt. Chương trình còn hỗ trợ quản lý tài khoản, phân quyền, điều chỉnh đơn, xử lý hủy và xuất dữ liệu.",
        "Dữ liệu cần quản lý gồm thông tin Tour, nhóm tuổi và giá vé, hoạt động từng ngày, dịch vụ, ngày khởi hành, hành khách và trạng thái đơn. Các chức năng cùng sử dụng kho JSON để thông tin có thể được đọc lại trong những lần chạy tiếp theo.",
    )
    topic(
        "Yêu cầu phi chức năng",
        "Nhóm lựa chọn Python 3.12 và Tkinter theo định hướng của môn học. Giao diện dùng tiếng Việt, có nhãn cho các trường nhập và có thanh cuộn khi nội dung dài. Những thao tác thường gặp cần thực hiện được với nhân viên hiểu nghiệp vụ du lịch.",
        "Về dữ liệu, nhóm sử dụng UTF-8 để lưu tiếng Việt và tổ chức xử lý lỗi khi tệp rỗng, sai định dạng hoặc thiếu quyền truy cập. Các phần giao diện, nghiệp vụ và lưu trữ có trách nhiệm riêng để việc sửa bố cục thuận tiện và hạn chế ảnh hưởng đến các quy tắc tính giá, giữ chỗ.",
    )
    topic(
        "Quy tắc nghiệp vụ",
        "Một Tour có thể được lưu ở trạng thái ngừng kinh doanh để tiếp tục hoàn thiện. Trước khi kích hoạt, chương trình kiểm tra bảng giá, lịch trình đủ số ngày, các ngày liên tục và thời gian hoạt động hợp lệ. Đợt mới được tạo ở trạng thái đóng bán. Hệ thống nhận đăng ký khi Tour hoạt động, đợt mở bán, còn chỗ và chưa đến giờ đi.",
        "Mỗi hành khách chiếm một chỗ, kể cả người được miễn tiền vé. Giá vé được xác định theo tuổi tại ngày khởi hành. Sau đơn đầu tiên, đợt giữ bản chốt lịch trình, giá và dịch vụ để các đơn sau cùng sử dụng chính sách đã áp dụng. Bản chốt tiếp tục được giữ khi các đơn đã hủy.",
        "Đơn đang chờ duyệt hủy vẫn chiếm chỗ và được tính vào doanh thu dự kiến. Khi Admin duyệt hủy, số chỗ được trả lại và giá trị đơn được loại khỏi thống kê. Số liệu được tổng hợp theo ngày hoặc tháng khởi hành.",
    )
    topic(
        "Phân quyền Admin và User",
        "Nhóm phân quyền theo trách nhiệm công việc. Admin thay đổi cấu hình, quản lý nhân viên, quyết định yêu cầu hủy và xem số liệu tài chính. User tìm đợt, đăng ký khách, bổ sung dữ liệu trong điều kiện cho phép và gửi yêu cầu hủy.",
        "Thao tác giảm hành khách hoặc dịch vụ yêu cầu quyền Admin cùng lý do điều chỉnh. Quyền được kiểm tra tại tầng xử lý nghiệp vụ, đồng thời các nút trên giao diện được hiển thị phù hợp với tài khoản đang đăng nhập.",
    )

    section("THIẾT KẾ LỚP")
    topic(
        "Kiến trúc tổng thể hệ thống",
        "Nhóm tổ chức chương trình thành các thành phần phụ trách giao diện, xử lý nghiệp vụ, đối tượng dữ liệu, lưu trữ và xác thực. Khi người dùng xác nhận biểu mẫu, giao diện chuyển dữ liệu cho Service. Service kiểm tra điều kiện, sử dụng các lớp nghiệp vụ để tính toán và chuyển trạng thái cần lưu cho JsonStore.",
        "Cách phân chia này phù hợp với những chức năng có nhiều điều kiện như đăng ký và hủy Tour. Cùng một quy tắc có thể được gọi từ màn hình hoặc chương trình kiểm thử. Hình {refHinh1} thể hiện hướng phối hợp giữa các thành phần chính.",
    )
    figure("uml_tich_hop.png", "Kiến trúc tổng thể của ứng dụng")
    h("Phân chia các nhóm Class")
    p(
        "Trong quá trình thiết kế, nhóm chia chương trình thành năm nhóm lớp chính. Mỗi nhóm phụ trách một công việc cụ thể để thuận tiện cho việc phát triển và giải thích. Bảng {refBang1} thể hiện số lớp hiện có và trách nhiệm của từng nhóm."
    )
    groups = [
        ("Model / Domain", "Biểu diễn Tour, đợt, đơn và các đối tượng liên quan."),
        ("Service / Manager", "Kiểm tra quyền và điều phối quy tắc nghiệp vụ."),
        ("Repository / Storage", "Đọc bản ghi, dựng đối tượng và lưu tệp."),
        ("GUI / Tkinter", "Tổ chức màn hình, biểu mẫu và phản hồi thao tác."),
        ("Utilities / Authentication", "Quản lý phiên và xác thực mật khẩu."),
    ]
    table(
        "Các nhóm lớp của chương trình",
        ["Nhóm", "Số lớp", "Trách nhiệm"],
        [(name, sum(c["group"] == name for c in classes), role) for name, role in groups]
        + [("Tổng", len(classes), "")],
    )
    topic(
        "Các Class nghiệp vụ chính",
        "Tour lưu thông tin nhận diện sản phẩm du lịch. LichTrinh quản lý HoatDongLichTrinh theo ngày và thời gian. DotKhoiHanh đại diện cho lần tổ chức cụ thể, còn DatTour quản lý đơn cùng phần tính tiền. HanhKhach, DichVu và DichVuDatTour hỗ trợ xác thực người đi và tính các khoản dịch vụ.",
        "Các Service chia công việc theo nhóm chức năng. CatalogService quản lý Tour, LichTrinhService kiểm tra lịch, DotKhoiHanhService xử lý đợt, DatTourService xử lý đơn và BaoCaoService phục vụ tìm kiếm, thống kê. TourService kết hợp các khả năng này để giao diện sử dụng chung một đầu mối.",
        "Nhóm giữ DiemDen và DanhGiaTour trong mô hình và bộ kiểm thử. Hiện tại tên điểm tham quan được nhập trong lịch trình, còn danh mục tọa độ và màn hình đánh giá cần tiếp tục tích hợp.",
    )
    h("Thuộc tính và phương thức tiêu biểu")
    p(
        "Nhóm lựa chọn những thuộc tính và phương thức gắn trực tiếp với bài toán để trình bày trong Bảng {refBang2}. Các thành phần này cho thấy dữ liệu được giữ ở đâu và lớp nào chịu trách nhiệm thực hiện từng thao tác."
    )
    table(
        "Một số thành phần tiêu biểu",
        ["Class", "Dữ liệu chính", "Thao tác tiêu biểu"],
        [
            ("Tour", "Mã, tên, điểm đến, trạng thái", "Cập nhật thông tin và trạng thái."),
            ("LichTrinh", "Danh sách hoạt động", "them_hoat_dong() kiểm tra hoạt động."),
            ("DotKhoiHanh", "Ngày đi, sức chứa, trạng thái", "co_du_cho(), cap_nhat_suc_chua()."),
            ("DatTour", "Khách, giá vé và dịch vụ", "tinh_tong_tien() tính giá trị đơn."),
            ("DichVuDatTour", "Số lượng, đơn giá đã chốt", "tinh_thanh_tien() tính tiền dịch vụ."),
            ("DatTourService", "Kho dữ liệu và phiên", "quote(), book(), resolve_cancel()."),
            ("JsonStore", "Đường dẫn tệp và tập bản ghi", "read(), update(), restore_backup()."),
        ],
    )
    topic(
        "Quan hệ giữa các Class",
        "Một Tour có thể có nhiều đợt khởi hành và mỗi đợt có nhiều đơn. Trong kho dữ liệu, những quan hệ này được lưu bằng mã Tour và mã đợt. Một đơn có danh sách hành khách và các dòng dịch vụ. LichTrinh giữ tập hoạt động để kiểm tra thời gian trong từng ngày.",
        "DomainMapper chuyển bản ghi thành DatTour, DotKhoiHanh và các đối tượng liên quan khi cần xác thực hoặc tính toán. Nhờ vậy, phép tính của lớp nghiệp vụ được sử dụng trong luồng lập đơn, trong khi dữ liệu trên đĩa vẫn có cấu trúc JSON dễ đọc.",
    )
    topic(
        "Sơ đồ lớp UML",
        "Hình {refHinh2} trình bày các quan hệ nghiệp vụ khi lập một đơn đăng ký. Cách trình bày này giúp đọc tên lớp, phương thức và bội số trên trang A4. Các ký hiệu phân biệt quan hệ chứa dữ liệu, tham chiếu, kế thừa và sử dụng.",
    )
    figure("uml_dang_ky.png", "Quan hệ giữa các lớp nghiệp vụ chính")
    if (out / "uml_xu_ly.png").exists():
        p(
            "Hình {refHinh3} minh họa cách Service, Repository và xác thực phối hợp. Quan hệ kế thừa giúp chia sẻ các bước dùng chung như kiểm tra quyền và cập nhật dữ liệu."
        )
        figure("uml_xu_ly.png", "Các lớp điều phối nghiệp vụ và lưu trữ")
    topic(
        "Áp dụng lập trình hướng đối tượng",
        "Nhóm sử dụng hàm khởi tạo và các phương thức kiểm tra để bảo đảm đối tượng có dữ liệu hợp lệ. Các lớp nghiệp vụ đóng gói thuộc tính và cung cấp thao tác có ý nghĩa như kiểm tra chỗ, thêm hoạt động hoặc tính tiền. DatTour sử dụng các dòng DichVuDatTour để cộng tiền dịch vụ với tiền vé.",
        "Kế thừa được sử dụng ở các Service và thành phần giao diện. Các Service cùng dùng ServiceBase, AccountRepository mở rộng JsonStore và DataTable kế thừa ttk.Frame và kết hợp Treeview với thanh cuộn. Nhóm lựa chọn những quan hệ này để sử dụng lại hành vi có chung trách nhiệm.",
    )
    section("THIẾT KẾ GIAO DIỆN")
    topic(
        "Công nghệ xây dựng giao diện",
        "Nhóm sử dụng Tkinter làm nền tảng cửa sổ và xử lý sự kiện. ttkbootstrap bổ sung bộ màu, kiểu nút và thành phần ttk đồng nhất. Pillow hỗ trợ chuẩn bị và hiển thị tài nguyên ảnh. Chương trình giữ tham chiếu ảnh trong thời gian sử dụng. tkcalendar.DateEntry cung cấp lịch chọn ngày cho đợt khởi hành và ngày sinh.",
        "Canvas được dùng cho tuyến tham quan và biểu đồ. Các thành phần xuất hiện ở nhiều nơi như bảng dữ liệu và hộp nhập liệu được xây dựng dùng lại, giúp các màn hình có cách thao tác nhất quán.",
    )
    topic(
        "Định hướng thiết kế UX/UI",
        "Giao diện hướng đến nhân viên điều hành cần tra cứu và nhập liệu thường xuyên. Nhóm chọn nền sáng, màu nhấn rõ và khoảng cách thống nhất để phân biệt khu vực điều hướng, dữ liệu và hành động. Trạng thái được thể hiện bằng chữ kết hợp màu để người dùng nhận biết được ý nghĩa khi xem bảng.",
        "Biểu mẫu chia dữ liệu thành trường có nhãn và bảng theo dòng. Nhân viên thêm từng hành khách, dịch vụ hoặc hoạt động rồi kiểm tra kết quả trước khi lưu. Những thao tác thay đổi quan trọng có bước xác nhận để người dùng xem lại lựa chọn.",
    )
    topic(
        "Bố cục và điều hướng",
        "Thanh điều hướng bên trái dẫn đến Tổng quan, Quản lý Tour, Lịch trình, Đợt khởi hành, Đơn đăng ký, Yêu cầu hủy, Thống kê và Tài khoản. Khu vực bên phải chứa tiêu đề, bộ lọc, bảng và nút thao tác của màn hình đang chọn. Nhân viên có thể chuyển công việc mà vẫn giữ cách bố trí quen thuộc.",
        "Thông tin người đăng nhập được đặt cùng khu vực điều hướng. Nội dung được cập nhật theo phiên và quyền sử dụng. Với bảng rộng hoặc biểu mẫu dài, các thanh cuộn giúp truy cập đủ cột và trường nhập.",
    )
    topic(
        "Thiết kế các màn hình chính",
        "Trang Tổng quan tập hợp số liệu và các đợt để nhân viên bắt đầu công việc. Màn hình Tour cho phép xem danh mục, tìm tên hoặc điểm đến và chỉnh bảng giá. Màn hình Lịch trình thể hiện hoạt động theo ngày, kèm tuyến các điểm dừng trên Canvas.",
        "Đợt khởi hành hỗ trợ chọn ngày, giờ đi, sức chứa, dịch vụ và trạng thái bán. Đăng ký Tour tập trung vào người liên hệ, danh sách khách và bảng tính giá. Yêu cầu hủy trình bày đơn cần xử lý cùng lý do. Thống kê phục vụ xem số liệu và xuất bảng. Tài khoản cung cấp các thao tác theo vai trò đang đăng nhập.",
    )
    topic(
        "Các thành phần giao diện",
        "Nhóm kết hợp Label, Entry, Button, Combobox, Checkbutton, Treeview, Scrollbar, DateEntry và Canvas. Mỗi thành phần được chọn theo loại dữ liệu, chẳng hạn Combobox cho danh mục, DateEntry cho ngày và Treeview cho nhiều bản ghi.",
        "DataTable thống nhất cách chọn dòng, cuộn và thông báo dữ liệu trống. Dialog cung cấp vùng nhập có thể cuộn và vị trí lưu dễ nhận biết. Việc sử dụng lại những thành phần này giúp giảm khác biệt giữa các biểu mẫu và thuận tiện khi chỉnh kích thước.",
    )
    h("Hình ảnh giao diện thực tế")
    p(
        "Các hình dưới đây được chụp từ chương trình chạy với dữ liệu thử. Hình {refHinh4} cho thấy tình hình mở bán và Hình {refHinh5} trình bày các điểm dừng theo lịch. Hình {refHinh6} ghi từng khoản tiền trước xác nhận. Trên Hình {refHinh7}, báo cáo vẫn tính giá trị của đơn đang chờ duyệt hủy."
    )
    for name, label in [
        ("tong_quan", "Trang Tổng quan dành cho Admin"),
        ("lich_trinh", "Lịch trình nhiều ngày và tuyến tham quan"),
        ("bao_gia", "Chi tiết báo giá trước khi xác nhận"),
        ("thong_ke", "Thống kê khi đơn đang chờ duyệt hủy"),
    ]:
        figure("evidence/upgrade_" + name + ".png", label)

    section("THIẾT KẾ CẤU TRÚC DỮ LIỆU")
    topic(
        "Phương pháp lưu trữ JSON",
        "Nhóm lựa chọn JSON vì cấu trúc này phù hợp với yêu cầu lưu tệp của đồ án và biểu diễn được dữ liệu nhiều cấp. Một lịch trình gồm các ngày, mỗi ngày gồm nhiều hoạt động. Một đơn chứa nhiều hành khách và dịch vụ. Danh sách và đối tượng JSON thể hiện được các cấu trúc đó mà vẫn thuận tiện khi đọc để kiểm tra.",
        "Trong Python, dữ liệu trên tệp được đọc thành dictionary và list. Những đối tượng nghiệp vụ cần cho từng thao tác được dựng từ bản ghi. Mã và định dạng ngày được sử dụng thống nhất để các phần dữ liệu liên kết được với nhau.",
    )
    topic(
        "Danh sách các tệp dữ liệu",
        "Tệp data/tours.json lưu ba tập tours, departures và bookings. Tệp data/accounts.json lưu tài khoản gồm tên đăng nhập, vai trò và mã băm mật khẩu. Nhóm tách tài khoản khỏi dữ liệu Tour để mỗi kho có trách nhiệm rõ ràng.",
        "Tệp examples/tours.json cung cấp dữ liệu minh họa. Khi nạp bằng demo.py, chương trình chọn ngày đi trong tương lai và kiểm tra kho đích trước khi ghi. Các tệp có đuôi .json.bak giữ phiên bản trước lần cập nhật gần nhất để khôi phục.",
    )
    topic(
        "Cấu trúc dữ liệu Tour, đợt khởi hành và đơn đăng ký",
        "Bản ghi Tour gồm mã, tên, điểm đến, số ngày, bảng giá theo tuổi, lịch trình, dịch vụ và trạng thái. Đợt khởi hành bổ sung ngày giờ đi, sức chứa, chi phí, trạng thái bán và bản chốt chính sách. Nhóm tách đợt khỏi Tour để một sản phẩm được tổ chức ở nhiều thời điểm.",
        "Đơn đăng ký lưu mã đợt, người liên hệ, hành khách đã tính tuổi và giá vé, các dòng dịch vụ, tổng tiền và trạng thái. Lịch sử điều chỉnh giữ thông tin phục vụ tra cứu. Mỗi dòng dịch vụ có đơn giá và số lượng đã áp dụng để tính lại tổng đơn khi cần.",
    )
    topic(
        "Quan hệ giữa các bản ghi",
        "Trong từng tập dữ liệu, mã bản ghi được dùng làm khóa. tour_code của đợt liên kết đến Tour, còn departure_code của đơn liên kết đến đợt. Khi đọc tệp, chương trình kiểm tra mã và các tham chiếu để phát hiện bản ghi thiếu liên kết.",
        "Hành khách và dịch vụ đã chọn được đặt bên trong đơn. Bản chốt snapshot nằm trong đợt và giữ chính sách sau đăng ký đầu tiên. Nhờ đó, việc sửa danh mục Tour cho lần tổ chức khác có phạm vi áp dụng rõ ràng.",
    )
    h("Ví dụ dữ liệu JSON")
    p(
        "Đoạn trích dưới đây lấy các trường trong Tour mẫu Huế. Giá được lưu bằng số nguyên đồng, còn cờ is_adult xác định nhóm giá tham chiếu khi tìm đợt. Các trường lịch trình, dịch vụ và nhóm tuổi còn lại được lưu trong cùng bản ghi."
    )
    json_example(
        {
            "code": "T-HUE",
            "name": "Hai ngày khám phá Huế",
            "destination": "Huế",
            "days": 2,
            "price_bands": [{"min_age": 12, "max_age": 130, "is_adult": True, "price": 750000}],
        }
    )
    p(
        "Đối với đợt khởi hành, mã Tour giữ liên kết đến danh mục. Giá trị snapshot bằng null thể hiện đợt mẫu chưa có bản chốt. Khi xác nhận đơn đầu tiên, chương trình lưu chính sách áp dụng vào trường này."
    )
    json_example(
        {
            "code": "HUE01",
            "tour_code": "T-HUE",
            "capacity": 12,
            "status": "open",
            "locked": False,
            "snapshot": None,
        }
    )
    topic(
        "Ràng buộc dữ liệu",
        "Mã Tour, mã đợt và mã đơn phải phân biệt trong từng tập. Các nhóm tuổi bắt đầu từ tuổi 0, liên tục và có giá hợp lệ. Lịch trình cần phù hợp số ngày. Các khoảng thời gian hoạt động cùng ngày được kiểm tra để tránh giao nhau.",
        "Đơn phải có ít nhất một hành khách. Số chỗ hiệu lực được tính lại khi đăng ký hoặc điều chỉnh. Sức chứa mới phải đủ cho những khách đã giữ chỗ. Ngày và giờ được kiểm tra trước xử lý, còn bản chốt cùng lịch sử được giữ khi đơn chuyển sang trạng thái hủy.",
    )

    section("XÂY DỰNG CHỨC NĂNG NGHIỆP VỤ")
    topic(
        "Quản lý tài khoản và phân quyền",
        "Lần đầu sử dụng, người dùng tạo tài khoản Admin trên màn hình khởi tạo. Sau đó, Admin tạo nhân viên trong mục Tài khoản. Mỗi người đăng nhập bằng tên và mật khẩu, có thể đổi mật khẩu và đăng xuất khi kết thúc công việc.",
        "Session quản lý tài khoản đang sử dụng và yêu cầu quyền trước các thao tác. Mật khẩu được lưu dưới dạng mã băm có salt. Khi đăng nhập sai hoặc dùng quyền chưa phù hợp, chương trình thông báo để người dùng điều chỉnh.",
    )
    topic(
        "Quản lý Tour và lịch trình",
        "Admin nhập tên, điểm đến và thời lượng, sau đó cấu hình bảng tuổi, dịch vụ và hoạt động. Tour có thể được lưu nháp ở trạng thái ngừng kinh doanh. Khi hoàn tất, Admin kích hoạt để chuẩn bị mở bán.",
        "Trước khi lưu, chương trình kiểm tra mã, giá và trình tự ngày. Mỗi hoạt động có giờ bắt đầu, kết thúc, địa điểm và nội dung. Nếu hai hoạt động cùng ngày giao nhau, hệ thống yêu cầu sửa thời gian. Tour đã có đợt được quản lý bằng trạng thái kinh doanh để giữ dữ liệu liên quan.",
    )
    topic(
        "Quản lý đợt khởi hành và sức chứa",
        "Admin chọn Tour, ngày giờ đi và sức chứa rồi tạo đợt. Dịch vụ áp dụng cùng chi phí dự kiến được cấu hình theo lần tổ chức. Đợt mới đóng bán để Admin kiểm tra trước khi nhận khách.",
        "Khi mở bán, hệ thống kiểm tra Tour đang hoạt động và ngày đi còn trong tương lai. Khi cập nhật sức chứa, số khách trong các đơn hiệu lực được đối chiếu với giá trị mới. Đợt đã hủy được giữ để tra cứu và các đơn liên quan được xử lý đồng bộ.",
    )
    topic(
        "Đăng ký Tour và tính giá",
        "Nhân viên tìm và chọn đợt, nhập người liên hệ, thêm từng hành khách theo ngày sinh rồi chọn dịch vụ. Chức năng tính giá xác định tuổi tại ngày đi và áp dụng nhóm giá tương ứng. Dịch vụ tính theo người nhân số khách, còn dịch vụ tính theo đơn áp dụng cho cả đơn.",
        "Trước khi ghi, hệ thống kiểm tra quyền, trạng thái bán, thời điểm đi và chỗ còn. Bảng báo giá được kiểm tra lại khi xác nhận để phát hiện chính sách đã thay đổi. Lần đăng ký đầu đồng thời chốt lịch trình, bảng giá và dịch vụ.",
        "Hình {refHinh8} thể hiện các bước đăng ký và nhánh xử lý khi chưa đủ điều kiện. Sau thông báo lỗi, nhân viên cần sửa lựa chọn hoặc dữ liệu trước khi xác nhận lại.",
    )
    figure("luong_dang_ky.png", "Quy trình đăng ký Tour và lưu dữ liệu")
    topic(
        "Điều chỉnh đơn và xử lý hủy",
        "Từ màn hình đơn đăng ký, nhân viên có thể bổ sung khách và dịch vụ trong điều kiện cho phép. Chương trình kiểm tra lại chỗ và tính giá theo bản chốt. Thao tác giảm yêu cầu Admin ghi lý do và lưu thông tin thay đổi vào lịch sử.",
        "Khi khách muốn hủy, nhân viên gửi yêu cầu kèm lý do. Trong thời gian chờ, đơn tiếp tục giữ chỗ. Admin xem nội dung rồi duyệt hoặc từ chối trước giờ đi. Nếu duyệt, đơn chuyển trạng thái hủy và trả lại chỗ. Nếu từ chối, đơn tiếp tục có hiệu lực.",
    )
    topic(
        "Tìm kiếm Tour",
        "Nhân viên sử dụng bộ lọc ngày đi, điểm đến và khoảng giá để tìm từng đợt. Kết quả có ngày giờ, chỗ còn và trạng thái bán, giúp đối chiếu nhu cầu của khách. Các điều kiện có thể kết hợp trong một lần tìm.",
        "Giá dùng để lọc là giá vé của nhóm được đánh dấu người lớn, trước khi cộng dịch vụ. Với dữ liệu trước đây thiếu cờ này, chương trình nhận nhóm chứa tuổi 18 khi xác định được. Tour nháp chưa có giá vẫn có thể được xem để tiếp tục hoàn thiện.",
    )
    topic(
        "Thống kê doanh thu dự kiến và tỷ lệ lấp đầy",
        "Admin chọn ngày hoặc tháng khởi hành để xem số khách, doanh thu, chi phí và mức lấp đầy. Tỷ lệ lấp đầy bằng số hành khách hiệu lực chia sức chứa. Chi phí dự kiến gồm phần cố định và phần theo mỗi khách.",
        "Đơn đã hủy được loại khỏi doanh thu, còn đơn chờ duyệt vẫn được tính. Bảng và biểu đồ hỗ trợ xem nhanh mức sử dụng chỗ của từng đợt. Nút xuất CSV hoặc JSON lưu bảng theo bộ lọc hiện tại để sử dụng ngoài chương trình.",
    )
    topic(
        "Kết quả chạy thử",
        "Với Tour Huế mẫu, nhóm sử dụng giá người lớn 750.000 đồng, bữa trưa 90.000 đồng theo người và xe đón 200.000 đồng theo đơn. Một khách chọn hai dịch vụ có tổng 1.040.000 đồng. Sau xác nhận, đợt 12 chỗ còn 11 chỗ.",
        "Khi nhân viên gửi yêu cầu hủy, doanh thu dự kiến vẫn gồm đơn này. Sau khi Admin duyệt, số chỗ trở về 12 và đơn được lưu với trạng thái hủy. Các hình trong phần giao diện minh họa báo giá và thống kê, còn bảng ở phần kiểm thử ghi kết quả từng tình huống.",
    )
    section("LƯU FILE")
    topic(
        "Phương pháp đọc và ghi JSON",
        "Nhóm dùng JsonStore để tập trung việc truy cập tệp. Dữ liệu được đọc bằng with để tệp được đóng sau thao tác. Khi ghi, chương trình sử dụng UTF-8 và cấu trúc có thụt dòng để thuận tiện kiểm tra.",
        "Lỗi định dạng và truy cập được chuyển thành StorageError với thông tin liên quan đến tệp. Giao diện tiếp nhận lỗi để người dùng biết thao tác lưu đã gặp vấn đề và có thể kiểm tra dữ liệu.",
    )
    topic(
        "Quy trình lưu dữ liệu",
        "Khi cập nhật, chương trình khóa tệp thao tác rồi đọc trạng thái mới nhất. Service thực hiện kiểm tra và thay đổi trên trạng thái vừa đọc. Sau khi xác thực dữ liệu, JsonStore ghi bản sao trạng thái trước đó và chuẩn bị tệp tạm chứa trạng thái mới.",
        "Tệp tạm được ghi đầy đủ, đồng bộ rồi thay thế tệp chính. Nhóm chọn trình tự này để hạn chế việc tệp đích bị ghi dở khi xảy ra lỗi. Những thao tác đồng thời cùng đi qua cơ chế khóa để lần sau đọc được kết quả của lần trước.",
    )
    topic(
        "Chuyển đổi dữ liệu giữa đối tượng và JSON",
        "Khi đọc đơn, DomainMapper dựng DatTour và các dòng DichVuDatTour từ bản ghi. Phương thức nghiệp vụ kiểm tra dữ liệu và tính thành tiền. Service cập nhật các trường cần lưu trong dictionary rồi chuyển cho JsonStore.",
        "Ngày giờ được biểu diễn bằng chuỗi ISO, tiền lưu theo số nguyên đồng và các danh sách giữ thứ tự dữ liệu. Cách chuyển đổi này giúp sử dụng đối tượng Python trong xử lý và lưu được cấu trúc JSON giữa các lần chạy.",
    )
    topic(
        "Sao lưu và khôi phục",
        "Mỗi lần thay tệp đã tồn tại, chương trình giữ phiên bản ngay trước cập nhật trong tệp .json.bak. Khi khôi phục dữ liệu nghiệp vụ, công cụ restore.py đọc và kiểm tra bản sao trước khi thay tệp chính.",
        "Công cụ giữ riêng nội dung tệp hiện tại để đối chiếu sau khôi phục. Nếu bản sao sai cấu trúc hoặc thiếu liên kết, chương trình thông báo để người vận hành kiểm tra lại nguồn dữ liệu.",
    )
    topic(
        "Kết quả kiểm tra lưu trữ",
        "Nhóm kiểm tra ghi đơn, đọc lại tệp, phục hồi bản sao và lỗi khi thay tệp. Các ca kiểm thử so sánh trạng thái trước và sau nhằm bảo đảm chỉ công nhận cập nhật khi lưu thành công.",
        "Trong phép thử dữ liệu từ phiên bản trước, chương trình đọc được tài khoản và đơn đã có, bổ sung khách rồi ghi lại. Sau khi duyệt hủy và mở lại dữ liệu, số chỗ được trả đúng và bản chốt lịch sử tiếp tục được giữ. Kết quả chi tiết được lưu trong nhật ký đi kèm.",
    )

    section("XỬ LÝ LỖI")
    topic(
        "Kiểm tra dữ liệu đầu vào",
        "Nhóm kiểm tra các trường bắt buộc trước khi lưu. Sức chứa và thời lượng phải là số nguyên dương, giá dịch vụ hợp lệ và danh sách khách phải có người. Ngày hoặc giờ sai định dạng phát sinh lỗi khi chuyển đổi để yêu cầu nhập lại.",
        "Các điều kiện liên quan nhiều trường được kiểm tra ở Service. Ví dụ, mã Tour trùng bị từ chối và hoạt động kết thúc trước lúc bắt đầu cần được sửa. Những kiểm tra này được đặt gần phần xử lý để các cách gọi cùng áp dụng một quy tắc.",
    )
    topic(
        "Kiểm tra email và số điện thoại bằng Regex",
        "Trong chức năng đăng ký, email được kiểm tra để có phần tên, ký tự @ và tên miền. Số điện thoại được kiểm tra theo các đầu số di động Việt Nam mà chương trình hỗ trợ, với cách viết bắt đầu bằng 0 hoặc +84.",
        "Nếu nhân viên nhập email thiếu tên miền hoặc điện thoại thiếu chữ số, hệ thống yêu cầu sửa trước khi lưu đơn. Regex kiểm tra hình thức dữ liệu. Thông tin liên hệ thực tế vẫn cần được nhân viên xác nhận với khách.",
    )
    topic(
        "Xử lý ngoại lệ bằng try...except",
        "Khi người dùng nhấn Lưu, biểu mẫu gọi Service trong một khối try...except. ValueError báo dữ liệu chưa hợp lệ, PermissionError báo thiếu quyền và StorageError báo lỗi kho JSON.",
        "Nếu gặp lỗi, biểu mẫu vẫn giữ các giá trị vừa nhập để nhân viên có thể sửa tại chỗ.",
    )
    topic(
        "Xử lý lỗi đọc/ghi JSON",
        "Tệp chưa được tạo được xử lý như kho mới. Với tệp đã có nhưng rỗng, sai JSON hoặc sai cấu trúc, chương trình báo lỗi để kiểm tra bản sao. Thiếu quyền đọc hoặc ghi cũng được chuyển thành thông báo có tên tệp.",
        "Khi khôi phục, một đơn trỏ tới đợt không tồn tại cũng khiến bản sao bị từ chối.",
    )
    topic(
        "Xử lý lỗi nghiệp vụ",
        "Đơn bị từ chối nếu đợt đóng bán, Tour ngừng hoạt động, đã đến giờ đi hoặc hành khách vượt chỗ còn. Nếu User thực hiện thao tác dành cho Admin, kiểm tra quyền dừng xử lý trước khi cập nhật.",
        "Hệ thống còn kiểm tra trạng thái yêu cầu hủy và đơn điều chỉnh. Đơn đang chờ hủy cần được xử lý yêu cầu trước khi thay đổi tiếp. Các điều kiện giúp tránh số chỗ hoặc giá trị đơn mâu thuẫn giữa các màn hình.",
    )
    topic(
        "Thông báo lỗi trên giao diện",
        "Trong lần thử lập đơn, nhóm nhập 123 vào ô điện thoại. Dòng báo lỗi xuất hiện cạnh nút lưu, đơn chưa ghi và các hành khách vẫn còn trên biểu mẫu.",
        "Sau khi thay bằng số hợp lệ, nhân viên xác nhận được chính đơn đang nhập.",
    )

    section("KIỂM THỬ BƯỚC ĐẦU")
    topic(
        "Mục tiêu kiểm thử",
        "Một phép thử trọng tâm của nhóm là theo dõi cùng một đơn lúc vừa xác nhận, khi đang chờ hủy và sau khi duyệt hủy. Số chỗ và doanh thu phải thay đổi đúng ở từng thời điểm.",
        "Các ca còn lại xét tuổi sát ranh giới nhóm vé, quyền và dữ liệu sau khôi phục.",
    )
    topic(
        "Phương pháp kiểm thử",
        "Các kiểm thử tự động dùng unittest trên kho riêng, gồm kho trong bộ nhớ và tệp JSON. Kịch bản tích hợp thực hiện nhiều bước liên tiếp rồi so sánh kết quả mong đợi với giá trị thực tế.",
        "Với Tkinter, nhóm chạy ứng dụng trên kho tạm và thao tác qua cửa sổ thật bằng cả hai vai trò.",
    )
    h("Các trường hợp kiểm thử")
    p(
        "Bảng {refBang3} ghi lại kết quả của từng bước trên cùng bộ dữ liệu thử."
    )
    cases = json.loads((out / "test_cases.json").read_text(encoding="utf8"))
    table(
        "Kết quả các trường hợp kiểm thử",
        ["Mã", "Chức năng", "Đầu vào", "Mong đợi", "Thực tế", "Trạng thái"],
        [
            (
                c["id"],
                c.get("function", c.get("chức_năng", "")),
                c["input"],
                c["expected"],
                c["actual"],
                "Đạt" if c["status"] == "PASS" else "Chưa đạt",
            )
            for c in cases
        ],
    )
    h("Kết quả kiểm thử")
    log = (out / "evidence" / "unittest.txt").read_text(encoding="utf-8-sig")
    count = re.search(r"Ran (\d+) tests", log)
    if not count or not re.search(r"\nOK\s*$", log):
        raise ValueError("Cần nhật ký unittest đã chạy đạt trước khi dựng báo cáo.")
    passed = sum(c["status"] == "PASS" for c in cases)
    p(
        f"Kết quả chạy unittest ghi nhận {count.group(1)}/{count.group(1)} lượt kiểm thử đạt. Kịch bản tích hợp có {passed}/{len(cases)} trường hợp đạt theo bảng trên."
    )
    p(
        "Luồng thử giao diện kiểm tra các màn hình quản trị, đăng nhập nhân viên, lập đơn giá 1.040.000 đồng, gửi yêu cầu hủy và duyệt trả chỗ. Nhóm cũng mở lịch chọn ngày, nhập sai số điện thoại để kiểm tra phản hồi và đọc lại hai tệp CSV, JSON vừa xuất."
    )
    topic(
        "Những lỗi phát hiện và khắc phục",
        "Qua các lần kiểm tra, nhóm đã điều chỉnh chọn giá tham chiếu để bộ lọc dùng đúng nhóm người lớn khi giá trẻ em cao hơn. Phép tính đơn được bổ sung giá theo từng khách, kể cả vé miễn phí. Hệ thống so sánh bảng báo giá chi tiết để phát hiện thay đổi có cùng tổng tiền.",
        "Cập nhật sức chứa cùng chi phí được thực hiện trong một giao dịch. Khi thử giao diện ở 940 × 600, nhóm phát hiện nút Đăng xuất bị khuất và hai bảng Lịch trình, Thống kê bị thu quá thấp. Nhóm cố định vùng đăng xuất và cho phép cuộn phần nội dung. Sau khi sửa, hai bảng giữ đủ chiều cao để xem và người dùng có thể cuộn đến phần cuối.",
    )
    topic(
        "Đánh giá kết quả của giai đoạn hiện tại",
        "Trong các ca đã thử, giá chốt, số khách và doanh thu dự kiến của cùng một đợt khớp nhau giữa đơn, bảng thống kê và tệp đã lưu.",
        "Nhóm mới thử trên một máy Windows. Danh mục điểm đến bằng tọa độ và đánh giá Tour hiện ở mức mô hình. Việc lấy dữ liệu qua API, đóng gói và thử trên máy khác còn dành cho giai đoạn sau.",
    )
    (out / "class_inventory.json").write_text(
        json.dumps(classes, ensure_ascii=False, indent=2), encoding="utf8"
    )
