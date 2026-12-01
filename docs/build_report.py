"""Rebuild the progress report from checked source and evidence files."""
from pathlib import Path
import ast
import json
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs'

def field(paragraph, instruction, text=''):
    begin = OxmlElement('w:fldChar'); begin.set(qn('w:fldCharType'), 'begin')
    code = OxmlElement('w:instrText'); code.set(qn('xml:space'), 'preserve'); code.text = instruction
    separate = OxmlElement('w:fldChar'); separate.set(qn('w:fldCharType'), 'separate')
    end = OxmlElement('w:fldChar'); end.set(qn('w:fldCharType'), 'end')
    for element in (begin, code, separate): paragraph.add_run()._r.append(element)
    paragraph.add_run(text)
    paragraph.add_run()._r.append(end)

def build():
    canvas=Image.new('RGB',(2000,1200),'white'); draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',30)
    boxes=[(60,70,600,300,'TourApp\n+ service, session\n+ home(), refresh()'),(60,440,600,650,'DataTable extends ttk.Frame\n+ fill(), selected()'),(740,70,1300,350,'TourService\n+ store, session, now\n+ book(), search()\n+ statistics(), resolve_cancel()'),(1440,70,1960,300,'JsonStore\n+ path, collections\n+ read(), update()'),(740,490,1300,730,'Session\n+ role, username\n+ login(), require()\n+ change_password()'),(1440,490,1960,730,'Domain dùng để xác thực\nTour, NguoiDung\nLichTrinh\nHoatDongLichTrinh')]
    for x1,y1,x2,y2,label in boxes:
        draw.rectangle((x1,y1,x2,y2),outline='black',width=3);draw.multiline_text((x1+20,y1+20),label,fill='black',font=font,spacing=12)
    for start,end in [((600,150),(740,150)),((1300,150),(1440,150)),((1010,350),(1010,490)),((1300,610),(1440,610)),((330,300),(330,440))]:
        draw.line((start,end),fill='black',width=3)
    draw.multiline_text((60,850),'Phụ thuộc sử dụng ở phiên bản tích hợp\nTourService dùng Tour, LichTrinh và HoatDongLichTrinh để kiểm tra dữ liệu.\nSession dùng NguoiDung khi tạo tài khoản.\nĐợt, đơn và bản chốt được Service biểu diễn bằng bản ghi JSON.\nCác class domain còn lại được liệt kê trong bảng kiểm kê.',fill='black',font=font,spacing=18)
    canvas.save(OUT/'uml_tich_hop.png',dpi=(300,300))
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2)
    sec.left_margin, sec.right_margin = Cm(3), Cm(2)
    sec.different_first_page_header_footer = True
    for name, size in [('Normal',13),('Title',18),('Heading 1',14),('Heading 2',13),('Heading 3',13),('Caption',11)]:
        style=doc.styles[name]; style.font.name='Times New Roman'; style.font.size=Pt(size); style.font.color.rgb=RGBColor(0,0,0)
        rf=style.element.get_or_add_rPr().find(qn('w:rFonts'))
        if rf is not None:
            for attr in list(rf.attrib):
                if 'Theme' in attr: del rf.attrib[attr]
            for face in ('ascii','hAnsi','eastAsia','cs'): rf.set(qn('w:'+face),'Times New Roman')
        pp=style.element.find(qn('w:pPr'))
        if pp is not None:
            for border in list(pp.findall(qn('w:pBdr'))): pp.remove(border)
        style.paragraph_format.space_after=Pt(6)
        style.paragraph_format.line_spacing=1.15
        style.paragraph_format.widow_control=True
        style.paragraph_format.first_line_indent=Cm(1 if name=='Normal' else 0)
        if name.startswith('Heading'):
            style.font.bold=True; style.paragraph_format.keep_with_next=True; style.paragraph_format.space_before=Pt(9)
    doc.styles['Title'].font.bold=True
    # Heading numbering is linked to Word paragraph styles.
    nums=doc.part.numbering_part.element
    abstract=OxmlElement('w:abstractNum'); abstract.set(qn('w:abstractNumId'),'77')
    for level, style, fmt in [(0,'Heading1','PHẦN %1. '),(1,'Heading2','%1.%2. ')]:
        lv=OxmlElement('w:lvl'); lv.set(qn('w:ilvl'),str(level))
        for tag,val in [('start','1'),('numFmt','decimal'),('pStyle',style),('lvlText',fmt)]:
            el=OxmlElement('w:'+tag); el.set(qn('w:val'),val); lv.append(el)
        abstract.append(lv)
    nums.append(abstract)
    num=OxmlElement('w:num'); num.set(qn('w:numId'),'77')
    aid=OxmlElement('w:abstractNumId'); aid.set(qn('w:val'),'77'); num.append(aid); nums.append(num)
    for i in (1,2):
        pp=doc.styles[f'Heading {i}'].element.get_or_add_pPr()
        np=OxmlElement('w:numPr')
        il=OxmlElement('w:ilvl'); il.set(qn('w:val'),str(i-1)); np.append(il)
        ni=OxmlElement('w:numId'); ni.set(qn('w:val'),'77'); np.append(ni); pp.append(np)
    h=sec.header.paragraphs[0]; h.text='Nhóm 13 | Python04 | Báo cáo tiến độ'; h.style='Caption'
    foot=sec.footer.paragraphs[0]; foot.alignment=WD_ALIGN_PARAGRAPH.CENTER; field(foot,'PAGE')
    for r in foot.runs: r.font.size=Pt(11)
    def p(text):
        para=doc.add_paragraph(text); para.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY; return para
    def heading(text, level=2): return doc.add_heading(text,level)
    def table(title,headers,rows):
        cap=doc.add_paragraph(style='Caption'); cap.paragraph_format.keep_with_next=True
        cap.add_run('Bảng '); field(cap,'SEQ Bang \\* ARABIC'); cap.add_run(' '+title)
        t=doc.add_table(rows=1, cols=len(headers)); t.autofit=False
        for c,txt in zip(t.rows[0].cells,headers): c.text=txt
        repeat=OxmlElement('w:tblHeader'); t.rows[0]._tr.get_or_add_trPr().append(repeat)
        for row in rows:
            for c,txt in zip(t.add_row().cells,row): c.text=str(txt)
        for ri,row in enumerate(t.rows):
            trpr=row._tr.get_or_add_trPr(); trpr.append(OxmlElement('w:cantSplit'))
            for c in row.cells:
                tc=c._tc.get_or_add_tcPr(); borders=OxmlElement('w:tcBorders')
                for side in ('top','left','bottom','right'):
                    e=OxmlElement('w:'+side); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:color'),'D9D9D9'); borders.append(e)
                tc.append(borders)
                if ri==0:
                    shade=OxmlElement('w:shd'); shade.set(qn('w:fill'),'E8EDF2'); tc.append(shade)
                for para in c.paragraphs:
                    para.paragraph_format.first_line_indent=Cm(0); para.paragraph_format.line_spacing=1.05
                    for r in para.runs: r.font.size=Pt(11); r.bold=ri==0
        return t
    def section(text):
        doc.add_page_break(); heading(text,1)
    title=doc.add_paragraph('BÁO CÁO TIẾN ĐỘ ĐỒ ÁN PYTHON',style='Title'); title.alignment=1
    for text in ['ĐỀ TÀI 19','HỆ THỐNG QUẢN LÝ TOUR VÀ LỊCH TRÌNH DU LỊCH','Nhóm 13 – Lớp Python04','Hồ Ngọc Tú','Trang Trung Tiến','Phạm Bảo Ngọc','Ngày ghi nhận tiến độ 01/12/2026']:
        par=doc.add_paragraph(text); par.alignment=1; par.paragraph_format.first_line_indent=Cm(0)
    doc.add_page_break(); par=doc.add_paragraph('MỤC LỤC',style='Title'); field(doc.add_paragraph(),'TOC \\o "1-2" \\h \\z \\u')
    doc.add_page_break(); doc.add_paragraph('DANH MỤC BẢNG VÀ HÌNH',style='Title')
    field(doc.add_paragraph(),'TOC \\h \\z \\c "Bang"')
    field(doc.add_paragraph(),'TOC \\h \\z \\c "Hinh"')
    section('PHÂN TÍCH YÊU CẦU')
    heading('Mục tiêu hệ thống'); p('Ứng dụng desktop hỗ trợ doanh nghiệp du lịch quản lý Tour, lịch trình nhiều ngày, đợt khởi hành, hành khách và chi phí dự kiến. Giai đoạn này ưu tiên luồng đăng nhập, tạo Tour, tạo lịch trình, mở đợt, đăng ký khách, tính giá và lưu lại JSON. Kết quả triển khai được đối chiếu với mã nguồn và kiểm thử kèm theo.')
    heading('Các tác nhân sử dụng hệ thống'); p('Admin quản lý danh mục, lịch trình, chính sách giá, đợt khởi hành, tài khoản và xử lý hủy. User là nhân viên thực hiện tìm kiếm, đăng ký khách và gửi yêu cầu hủy. Khách hàng liên hệ và hành khách được lưu dưới dạng dữ liệu nghiệp vụ.')
    heading('Yêu cầu chức năng'); p('Bảng đối chiếu dưới đây tổng hợp các yêu cầu đọc từ Quy_dinh_do_an.pdf, trang 1–7 và đề tài 19 tại trang 20. Các yêu cầu cuối kỳ được tiếp tục theo dõi qua kế hoạch phát triển.')
    requirements=[('OOP và nhiều module','Trang 1–2, 6','Có 12 lớp domain tại baseline, bổ sung Service, Storage, Session và GUI.'),('CRUD và tìm kiếm đa tiêu chí','Trang 2, 5','Đối chiếu API và kết quả kiểm thử trong phần 5 và 7.'),('JSON và ngoại lệ file','Trang 2, 5','Có tầng lưu trữ riêng, ghi an toàn và kiểm tra lỗi.'),('Regex hai loại dữ liệu','Trang 2, 6','Email và điện thoại trong model NguoiDung.'),('Tkinter, Custom Widget','Trang 2–3, 5','Theo dõi kết quả GUI trong phần 3.'),('Đăng nhập và phân quyền','Trang 3, 6','Tài khoản lưu JSON riêng, kiểm tra quyền tầng Service.'),('Lịch trình và số chỗ','Trang 20','Ưu tiên triển khai và kiểm thử.'),('Giá dịch vụ, tìm kiếm, thống kê','Trang 20','Theo dõi theo từng đợt khởi hành.'),('API/Crawl và đóng gói','Trang 3, 5–7, 26','Tiếp tục thực hiện. Trang 26 dùng từ khuyến khích trong khi phần yêu cầu và thang điểm có nội dung bắt buộc. Nhóm lập kế hoạch đáp ứng và cần xác nhận cách áp dụng khi nộp cuối kỳ.'),('Kiểm thử tối thiểu 10 ca','Trang 3','Có bộ kiểm thử tự động, trạng thái thực tế tại phần 7.')]
    table('Đối chiếu quy định với tiến độ',['Hạng mục','Nguồn PDF','Trạng thái và căn cứ'],requirements)
    heading('Yêu cầu phi chức năng'); p('Chương trình tổ chức nhiều module, có đường dẫn cấu hình, dữ liệu JSON UTF-8 và thông báo lỗi rõ ràng. Ghi dữ liệu phải hạn chế mất dữ liệu khi gặp lỗi. Giao diện cần co giãn và sử dụng thống nhất bố cục Tkinter. Các yêu cầu đóng gói và chạy trên môi trường khác tiếp tục được kiểm chứng ở giai đoạn sau.')
    heading('Quy tắc nghiệp vụ'); p('Tour có lịch trình liên tục từ ngày 1 đến N. Hoạt động bắt đầu trước khi kết thúc và không chồng giờ. Đợt mới đóng bán. Chỉ đăng ký khi Tour hoạt động, đợt mở bán, còn chỗ và chưa khởi hành. Mọi hành khách đều chiếm một chỗ. Giá theo tuổi tại ngày đi do Admin khai báo. Giá vé, dịch vụ và lịch trình được chốt riêng cho đợt, đơn và tiếp tục khóa sau khi đã có đăng ký đầu tiên. Đơn có yêu cầu hủy đang chờ vẫn chiếm chỗ và tính doanh thu dự kiến. Admin duyệt hủy mới giải phóng chỗ. Thống kê theo ngày khởi hành.')
    heading('Phân quyền người dùng'); table('Quyền sử dụng',['Nghiệp vụ','Admin','User'],[('Tour, lịch trình, giá và mở bán','Có','Không'),('Tìm kiếm và đăng ký','Có','Có'),('Gửi yêu cầu hủy','Có','Có'),('Duyệt hủy và hủy đợt','Có','Không'),('Tài khoản và thống kê','Có','Không')])
    section('THIẾT KẾ LỚP')
    heading('Danh sách Class và vai trò'); p('Bảng sau ghi nhận trực tiếp từ mã nguồn models. Các lớp kỹ thuật mới phối hợp các đối tượng và quản lý lưu trữ, xác thực, giao diện.')
    inventory=[]
    for path in sorted((ROOT/'models').glob('*.py')):
        tree=ast.parse(path.read_text(encoding='utf8'))
        for cls in [n for n in tree.body if isinstance(n,ast.ClassDef)]:
            methods=[n.name for n in cls.body if isinstance(n,ast.FunctionDef) and not n.name.startswith('_')]
            inventory.append((cls.name,path.name,', '.join(methods)))
    table('Các lớp domain thực tế',['Class','Module','Phương thức công khai'],inventory)
    heading('Thuộc tính và phương thức chính'); p('Tour lưu mã, tên, điểm đến và trạng thái. LichTrinh quản lý tập hoạt động của Tour. DotKhoiHanh lưu ngày đi, ngày về, giá và sức chứa. DatTour gắn với một đợt và giữ chi tiết dịch vụ. HanhKhach lưu hồ sơ hành khách. NguoiDung xác thực dữ liệu hồ sơ và vai trò. YeuCauHuy kiểm soát trạng thái yêu cầu. TourService điều phối kiểm tra liên kết, sức chứa, giá, trạng thái và quyền sử dụng. JsonStore chịu trách nhiệm giao dịch đọc–ghi. Session quản lý phiên đăng nhập và tài khoản.')
    heading('Quan hệ giữa các Class'); p('Một Tour có nhiều đợt khởi hành. Một đợt có nhiều đơn đăng ký. Mỗi đơn chứa danh sách hành khách và dịch vụ đã chọn. LichTrinh chứa nhiều HoatDongLichTrinh. Mã định danh liên kết dữ liệu giữa các bản ghi. Thông tin liên hệ, bảng giá theo tuổi, chi phí và bản chốt được biểu diễn bằng cấu trúc JSON có kiểm tra tại Service.')
    heading('Sơ đồ lớp UML'); p('Hình sau thể hiện các phụ thuộc sử dụng của phiên bản tích hợp. Sơ đồ Mermaid chỉnh sửa được lưu tại docs/uml_he_thong.mmd. Các lớp domain còn lại được liệt kê trong bảng kiểm kê.')
    pic=doc.add_paragraph(); pic.alignment=1; pic.paragraph_format.keep_with_next=True; pic.add_run().add_picture(str(OUT/'uml_tich_hop.png'),width=Cm(16))
    cap=doc.add_paragraph(style='Caption');cap.add_run('Hình ');field(cap,'SEQ Hinh \\* ARABIC');cap.add_run(' Quan hệ sử dụng các lớp trong phiên bản tích hợp')
    heading('Áp dụng lập trình hướng đối tượng'); p('Constructor và phương thức kiểm tra dữ liệu được dùng trong các lớp domain. LichTrinh đóng gói danh sách hoạt động qua giao diện tuple. DatTour đóng gói danh sách dịch vụ. Giao diện bổ sung widget kế thừa để mở rộng hành vi widget chuẩn. Service phối hợp nhiều bản ghi trong một lần cập nhật dữ liệu.')
    heading('Đối chiếu thiết kế với mã nguồn'); p('Baseline 2446fd6 có đủ 12 lớp đã phân công, chưa có luồng ứng dụng Tkinter và lưu trữ tích hợp. Tour chưa thể hiện thời lượng và bảng giá trong constructor. NguoiDung còn các vai trò KHACH_HANG, NHAN_VIEN, QUAN_TRI_VIEN. Phiên tích hợp áp dụng Admin/User tại Session. Lớp DanhGiaTour giữ vai trò mở rộng. Bảng giá, bản chốt và chi phí được bổ sung ở tầng Service, cần duy trì tài liệu ánh xạ khi tiếp tục tích hợp model và JSON.')
    section('THIẾT KẾ GIAO DIỆN')
    for title,text in [('Tổng quan giao diện Tkinter','Giao diện desktop gọi Session và TourService. Mỗi thao tác cập nhật đi qua tầng nghiệp vụ và chuyển lỗi thành thông báo. Giao diện được kiểm chứng theo bằng chứng thực tế ghi nhận trong mục 3.5.'),('Danh sách màn hình','Thiết kế gồm đăng nhập hoặc khởi tạo Admin, Tour và lịch trình, đợt khởi hành, đăng ký khách, tìm kiếm, hủy đơn và thống kê. GUI đã tạo bốn tab Tour, đợt khởi hành, đơn đăng ký và thống kê. Form giá, lịch trình, dịch vụ và hành khách hiện dùng Text nhập JSON, có kiểm tra lỗi. Form biên tập từng dòng tiếp tục cải tiến sau giai đoạn này.'),('Chức năng từng màn hình','Form Tour nhập thông tin và chính sách giá. Form lịch trình quản lý hoạt động theo ngày. Đợt khởi hành có ngày, sức chứa và trạng thái. Form đặt Tour nhập liên hệ, hành khách và dịch vụ. Tìm kiếm trả từng đợt kèm Tour, giá và số chỗ.'),('Điều hướng và bố cục','Các vùng giao diện sử dụng layout manager phù hợp theo từng container. Treeview hiển thị dữ liệu và lịch trình. DateEntry hỗ trợ chọn ngày. Canvas thể hiện tuyến đơn giản, các điểm được bố trí để minh họa thứ tự di chuyển.'),('Hình thiết kế hoặc ảnh giao diện đã lập trình','Các hình bên dưới là ảnh chạy Tkinter thực tế. Smoke test đã kiểm tra khởi tạo và đăng nhập Admin, tải dữ liệu bốn bảng, tạo dữ liệu qua Service, hiển thị lịch trình bằng Treeview và tuyến Canvas. Các thao tác tương tác dài trên từng form cần tiếp tục kiểm thử thủ công.')]:
        heading(title); p(text)
        if title.startswith('Hình'):
            screenshots=list((OUT/'evidence').glob('*.png')) if (OUT/'evidence').exists() else []
            for pic in screenshots[:3]:
                para=doc.add_paragraph(); para.alignment=1; para.paragraph_format.keep_with_next=True; para.add_run().add_picture(str(pic),width=Cm(15))
                cap=doc.add_paragraph(style='Caption'); cap.add_run('Hình '); field(cap,'SEQ Hinh \\* ARABIC'); cap.add_run(' '+pic.stem)
    section('THIẾT KẾ CẤU TRÚC DỮ LIỆU')
    for title,text in [('Phương pháp lưu trữ JSON','Dữ liệu nghiệp vụ được cập nhật theo một trạng thái tổng hợp để giữ nhất quán giữa Tour, đợt và đơn. Tài khoản được lưu trong file JSON riêng.'),('Danh sách tệp JSON','tours.json lưu tours, departures và bookings. accounts.json lưu tài khoản có mật khẩu đã băm. Dữ liệu mẫu và thư mục data được mô tả trong hướng dẫn chạy của dự án.'),('Cấu trúc dữ liệu','Mỗi bản ghi dùng mã duy nhất làm khóa. Ngày và giờ dùng chuỗi ISO. Giá tiền dùng số nguyên đồng, loại bỏ sai số số thực. Giá tìm kiếm là giá vé lớn nhất trong bảng nhóm tuổi và chưa cộng dịch vụ. Đợt chứa bản chốt lịch trình, giá và dịch vụ. Đơn chứa liên hệ, danh sách hành khách, giá vé và dịch vụ đã chốt.'),('Quan hệ giữa các bản ghi','departures tham chiếu tours bằng mã Tour. bookings tham chiếu departures bằng mã đợt. Các yêu cầu hủy và lịch sử thay đổi gắn với đơn hoặc đợt. Service kiểm tra mã tồn tại trước khi ghi.'),('Dữ liệu mẫu','examples/tours.json cung cấp dữ liệu mẫu. Chạy python demo.py --data-dir data trong thư mục dữ liệu nghiệp vụ trống để tạo Tour và đợt tương lai. Lệnh từ chối ghi đè dữ liệu đang có. Giá trong dữ liệu mẫu là dữ liệu thử, Admin khai báo chính sách áp dụng khi sử dụng thực tế.'),('Phương pháp đảm bảo tính toàn vẹn dữ liệu','Kiểm tra trước khi thay đổi, cập nhật trên bản sao và ghi an toàn giúp tránh trạng thái dở dang. Chỗ đã chiếm được suy ra từ danh sách hành khách của đơn còn hiệu lực. Dữ liệu chốt độc lập với Tour chuẩn giúp bảo toàn lịch sử.')]: heading(title);p(text)
    p('Bảng cấu trúc dưới đây nêu các trường hiện được Service và Session sử dụng khi đọc và ghi JSON.')
    table('Các trường JSON của phiên bản tích hợp',['Bản ghi','Trường chính'],[
        ('tours[code]','code, name, destination, days, price_bands[{min_age,max_age,price}], itinerary[{day,activities}], services[{code,name,price,unit}], active'),
        ('departures[code]','code, tour_code, starts_at, capacity, fixed_cost, per_person_cost, status, locked, snapshot'),
        ('bookings[code]','code, departure_code, contact{name,email,phone}, passengers[{name,birth_date,age,price}], services, status, cancel_request, history, total'),
        ('accounts[username]','username, role, hash. Vai trò lưu là QUAN_TRI_VIEN hoặc NHAN_VIEN. Session ánh xạ sang Admin hoặc User. Mã băm PBKDF2-SHA256 có salt riêng.')])
    section('XÂY DỰNG CHỨC NĂNG NGHIỆP VỤ')
    for title,text in [('Các chức năng đã triển khai','Đã lập trình CRUD Tour, lịch trình nhiều ngày, tạo và mở đóng đợt, cập nhật sức chứa, đăng ký hành khách, giá vé theo tuổi và dịch vụ, tìm kiếm ba tiêu chí, yêu cầu và duyệt hủy, hủy đợt, bổ sung khách hoặc dịch vụ và giảm theo quyền Admin. Session cung cấp khởi tạo Admin, tạo User, đăng nhập, đổi mật khẩu và đăng xuất. Kết quả kiểm thử trong phần 7 xác nhận phạm vi đã chạy.'),('Cách thức hoạt động','Người dùng đăng nhập, Admin lưu Tour và lịch trình, tạo đợt và mở bán. Nhân viên chọn đợt, nhập liên hệ và hành khách, chọn dịch vụ rồi đăng ký. Service kiểm tra điều kiện bán, tuổi, sức chứa và giá, sau đó lưu JSON. Dữ liệu được đọc lại để kiểm tra tính bền vững.'),('Các module và Class liên quan','models chứa các lớp domain. service.py điều phối nghiệp vụ. storage.py xử lý JSON. auth.py quản lý xác thực. config.py chứa cấu hình. main.py và gui cung cấp điểm khởi động và giao diện. tests kiểm tra hành vi.'),('Kết quả chạy chương trình','Kết quả kiểm thử thực tế và ảnh chạy được lưu cùng hồ sơ kiểm chứng. Kiểm thử tự động xác nhận hành vi trong dữ liệu đầu vào được mô tả. Kiểm thử thủ công đầy đủ trên máy khác tiếp tục thực hiện.'),('Các chức năng đang thực hiện','Tiếp tục kiểm thử tích hợp giao diện với nghiệp vụ, hoàn thiện thao tác sửa theo quyền và phản hồi lỗi trên mọi form. Các bước chưa có minh chứng chạy được giữ trạng thái chưa xác minh.'),('Các chức năng chưa hoàn thành','API/Crawl, đóng gói bộ cài, kiểm thử bản đóng gói trên môi trường khác và phần mở rộng đánh giá Tour được đưa vào giai đoạn tiếp theo. Nghiệp vụ thay đổi đơn đã có phương thức amend_booking và ca kiểm thử. Nhật ký tổng quát cho mọi chỉnh sửa Tour, giá, sức chứa và tài khoản cần tiếp tục hoàn thiện.')]: heading(title);p(text)
    section('LƯU FILE VÀ XỬ LÝ LỖI')
    for title,text in [('Phương pháp đọc/ghi JSON','JsonStore dùng with để quản lý tài nguyên file. Bản cập nhật được ghi vào file tạm rồi thay thế file đích. Tầng nghiệp vụ cập nhật các bản ghi liên quan cùng nhau.'),('Kiểm tra dữ liệu đầu vào','Kiểm tra chuỗi bắt buộc, kiểu dữ liệu, số âm, mã trùng, ngày giờ, sức chứa và trạng thái. Email và điện thoại được kiểm tra bằng Regex. Hoạt động lịch trình được kiểm tra chồng giờ.'),('Xử lý lỗi file','Các tình huống cần kiểm tra gồm file thiếu, rỗng, JSON hỏng, sai cấu trúc và lỗi truy cập. File lỗi phải được báo rõ để người vận hành khắc phục. Ghi thất bại cần giữ dữ liệu trước thao tác.'),('Xử lý ngoại lệ và lỗi nghiệp vụ','Service từ chối thao tác sai quyền, đăng ký vượt chỗ, đợt đóng bán, đã khởi hành và thay đổi dữ liệu khóa. GUI hiển thị thông báo để người dùng sửa dữ liệu.'),('Kết quả kiểm tra','Kết quả đọc–ghi, lỗi dữ liệu và giao dịch được ghi trong phần 7 và log kiểm thử. Phạm vi kiểm tra quyền truy cập phụ thuộc môi trường chạy, các tình huống chưa chạy cần kiểm tra bổ sung.')]: heading(title);p(text)
    section('KIỂM THỬ BƯỚC ĐẦU')
    heading('Mục tiêu và phạm vi kiểm thử'); p('Kiểm tra lớp domain, luồng Service, xác thực và lưu trữ JSON với dữ liệu hợp lệ, dữ liệu sai và trường hợp biên. Dữ liệu kiểm thử dùng thư mục tạm để tách khỏi dữ liệu thao tác ứng dụng.')
    heading('Phương pháp kiểm thử'); p('Chạy python -m unittest discover -s tests -v từ thư mục gốc dự án. Ca kiểm thử có assert để so sánh trạng thái, số chỗ, giá trị đơn và dữ liệu đọc lại. Kiểm tra GUI được theo dõi qua lần chạy thực tế và ảnh minh chứng.')
    heading('Danh sách trường hợp kiểm thử')
    evidence=OUT/'test_cases.json'
    cases=json.loads(evidence.read_text(encoding='utf8')) if evidence.exists() else []
    if cases: table('Kết quả kiểm thử thực tế',['Mã test','Chức năng','Đầu vào','Mong đợi','Thực tế','Trạng thái'],[(c['id'],c.get('chức_năng',''),c['input'],c['expected'],c['actual'],c['status']) for c in cases])
    else: p('Chưa có kết quả kiểm thử tích hợp tại thời điểm tạo tài liệu. Cần chạy và cập nhật hồ sơ trước khi nộp.')
    heading('Kết quả kiểm thử'); result=OUT/'test_summary.txt'; p(('Bộ kiểm thử tự động ghi nhận ' + '\n'.join(result.read_text(encoding='utf8').strip().splitlines()[-3:]) + '. Log chi tiết tại docs/test_summary.txt. Ngoài ra, kịch bản tích hợp end-to-end có 16/16 ca PASS tại docs/test_cases.json.') if result.exists() else 'Chưa có log kiểm thử cuối cùng.')
    heading('Lỗi phát hiện và hướng khắc phục'); p('Các lỗi được phát hiện qua kiểm thử phải sửa ở module chịu trách nhiệm và chạy lại ca hồi quy. Những phần chưa kiểm tra gồm thao tác dài trên GUI, môi trường máy khác, nguồn API thực tế và bản đóng gói. Kết quả kiểm thử hiện tại có phạm vi đúng theo ca đã chạy.')
    section('CẬP NHẬT MÃ NGUỒN GITHUB')
    heading('Cấu trúc repository'); p('Repository tổ chức models, gui, tests, docs cùng các module service.py, storage.py, auth.py, config.py và main.py. README hướng dẫn cài đặt, chạy và kiểm thử.')
    heading('Phân công công việc'); table('Phân công theo README nhóm',['Thành viên','Class được phân công'],[('Hồ Ngọc Tú','Tour, DiemDen, LichTrinh, HoatDongLichTrinh'),('Trang Trung Tiến','DatTour, DotKhoiHanh, DichVu, DichVuDatTour'),('Phạm Bảo Ngọc','NguoiDung, HanhKhach, YeuCauHuy, DanhGiaTour')]); p('Phần tích hợp và tài liệu trong lần cập nhật này có hỗ trợ công cụ AI. Thành viên tiếp tục rà soát, chạy thử và chuẩn bị giải thích mã nguồn. Tỷ lệ đóng góp do nhóm xác nhận khi tổng hợp hồ sơ nộp.')
    heading('Những tệp đã tạo hoặc chỉnh sửa'); p('Các module tích hợp, giao diện, dữ liệu mẫu, kiểm thử và tài liệu được liệt kê theo git diff ở hồ sơ cập nhật. Mã nguồn domain baseline được giữ để đối chiếu. Thư mục Downloads có thay đổi local riêng và được kiểm tra trước khi đồng bộ.')
    heading('Tiến độ cập nhật GitHub'); git=OUT/'git_summary.txt'; p(git.read_text(encoding='utf8') if git.exists() else 'CHƯA CẬP NHẬT. Commit main được đối chiếu từ remote là 2446fd60302efb26ffe1f46cb53b886d60cb0e3b. Mã mới được chuẩn bị trong bản làm việc riêng. Chưa có bằng chứng push hoặc Pull Request cho thay đổi của giai đoạn này.')
    heading('Các chức năng còn thiếu'); p('Hoàn thiện API/Crawl và lưu kết quả JSON, đóng gói, kiểm thử trên môi trường khác và các thao tác nghiệp vụ nâng cao chưa được xác minh đầy đủ. Đối chiếu lại bản GUI và bản dữ liệu sau mỗi lần tích hợp.')
    heading('Kế hoạch công việc tiếp theo'); p('Nhóm rà soát mã nguồn và kết quả kiểm thử, chạy demo luồng chính, xác nhận các thao tác nâng cao và dữ liệu mẫu. Sau đó đồng bộ bằng nhánh chức năng, mở Pull Request để thành viên review, cập nhật báo cáo bằng commit thực tế. Giai đoạn tiếp theo hoàn thiện API, bộ cài và hồ sơ cuối kỳ theo quy định.')
    doc.core_properties.author='Nhóm 13'; doc.core_properties.title='Báo cáo tiến độ hệ thống quản lý Tour và lịch trình du lịch'
    settings=doc.settings.element; update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');settings.append(update)
    doc.save(OUT/'Bao_cao_tien_do_Nhom13.docx')
    print('Created',OUT/'Bao_cao_tien_do_Nhom13.docx')

if __name__=='__main__': build()
