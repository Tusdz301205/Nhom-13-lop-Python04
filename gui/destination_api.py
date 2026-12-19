"""Tra cứu và chọn tối đa một điểm đến để thêm vào danh mục."""
from queue import Empty, Queue
from threading import Thread
import webbrowser
from tkinter import messagebox, ttk, StringVar

from destination_api import GEONAMES_PAGE, SOURCE_PAGE
from gui.widgets import DataTable, Dialog, field, header, wrapped_label


class OnlineDestinationDialog(Dialog):
    def __init__(self, view, refresh):
        self.service = view.app.service
        view.app.session.require("Admin")
        super().__init__(view.app, "Tra cứu điểm đến trực tuyến", 860)
        self.refresh_catalog = refresh
        self.rows = {}
        self.results = Queue()
        self.poll_id = None
        self.searching = False
        self.search_query = None
        header(self.body, "Tra cứu điểm đến trực tuyến",
               "Tìm địa danh Việt Nam bằng Open-Meteo. Xem trước và chọn một điểm để thêm vào danh mục."
               ).pack_forget()
        self.query = field(self.body, "Tên địa danh, ví dụ Huế")
        self.term = StringVar(master=self)
        self.query.configure(textvariable=self.term)
        self.query.bind("<Return>", lambda _event: self.search())
        self.search_button = ttk.Button(self.body, text="Tra cứu API", command=self.search)
        self.search_button.pack(anchor="w")
        self.table = DataTable(self.body, (("name", "Điểm đến"), ("province", "Tỉnh/thành theo nguồn"),
                                          ("code", "Mã nguồn")), 6, empty_text="Nhập tên địa danh rồi nhấn Enter để tìm.")
        self.table.pack(fill="x", pady=(10, 0))
        self.table.tree.bind("<<TreeviewSelect>>", self.update_save)
        self.table.fill([])
        self.selection_info = wrapped_label(self.body, "", style="Muted.TLabel")
        self.summary = wrapped_label(self.body, "Chưa tra cứu. Không gửi thông tin hành khách.")
        self.summary.pack_configure(before=self.table)
        self.selection_info.pack_configure(before=self.table)
        wrapped_label(self.body, "Tên hành chính theo GeoNames có thể chưa theo địa giới mới nhất.", style="Muted.TLabel")
        self.source_note = ttk.Frame(self.body)
        self.source_note.pack(fill="x", pady=4)
        ttk.Button(self.source_note, text="Nguồn: Open-Meteo", command=lambda: webbrowser.open(SOURCE_PAGE)
                   ).pack(side="left", padx=(0, 8))
        ttk.Button(self.source_note, text="Dữ liệu: GeoNames", command=lambda: webbrowser.open(GEONAMES_PAGE)
                   ).pack(side="left")
        self.save_button.configure(text="Thêm điểm đã chọn", state="disabled")
        self.commit(self.save_selected, close=False)
        self.bind("<Destroy>", self.stop_poll, add="+")
        self.term.trace_add("write", lambda *_: self.update_save())
        self.query.focus_set()

    def stop_poll(self, event):
        if event.widget is self and self.poll_id is not None:
            self.after_cancel(self.poll_id)
            self.poll_id = None

    def update_save(self, _event=None):
        selected = self.table.tree.selection()
        current = self.term.get() == self.search_query
        valid = (not self.searching and selected and selected[0] in self.rows
                 and current)
        self.save_button.configure(state="normal" if valid else "disabled")
        if valid:
            row = self.rows[selected[0]]
            note = f"{row['name']} · {row['province']} · {row['code']}\n{row.get('description', '')}"
        elif self.rows and not current:
            note = "Tên tìm kiếm đã đổi. Nhấn Enter để tải kết quả mới."
        elif self.rows:
            note = "Chọn một dòng để kiểm tra địa danh trước khi thêm."
        else:
            note = ""
        self.selection_info.configure(text=note)

    def search(self):
        if self.searching:
            return "break"
        self.search_query = self.query.get()
        self.rows.clear()
        self.table.empty_text = "Đang tra cứu…"
        self.table.fill([])
        self.error.configure(text="")
        self.searching = True
        self.update_save()
        self.query.configure(state="readonly")
        self.search_button.configure(state="disabled")
        self.summary.configure(text="Đang gửi tên địa danh đến Open-Meteo…")
        query = self.search_query

        def worker():
            try:
                self.results.put((self.service.search_online_destinations(query), None))
            except Exception as exc:
                self.results.put((None, exc))

        Thread(target=worker, daemon=True).start()
        self.poll_id = self.after(50, self.poll)
        return "break"

    def poll(self):
        try:
            result, error = self.results.get_nowait()
        except Empty:
            self.poll_id = self.after(50, self.poll)
            return
        self.poll_id = None
        self.searching = False
        self.query.configure(state="normal")
        self.search_button.configure(state="normal")
        if error is not None:
            self.summary.configure(text="Tra cứu chưa hoàn tất. Danh mục được giữ nguyên.")
            self.table.note.configure(text="Kiểm tra tên hoặc kết nối rồi nhấn Enter để thử lại.")
            self.query.focus_set()
            self.error.configure(text=str(error) if isinstance(error, (ValueError, PermissionError))
                                 else "Không thể tra cứu. Hãy thử lại.")
        else:
            rows, skipped = result
            self.rows = {row["code"]: row for row in rows}
            self.table.empty_text = "Thử tên khác hoặc nhập thêm tên tỉnh, thành phố."
            self.table.fill([(r["code"], (r["name"], r["province"], r["code"])) for r in rows])
            status = f"{len(rows)} kết quả hợp lệ." if rows else "Không tìm thấy địa danh hợp lệ."
            if skipped:
                status += f" Bỏ qua {skipped} dòng thiếu, sai hoặc trùng dữ liệu."
            self.summary.configure(text=status)
        self.update_save()

    def save_selected(self):
        selection = self.table.tree.selection()
        if not selection or self.query.get() != self.search_query:
            raise ValueError("Tra cứu rồi chọn điểm đến muốn thêm.")
        row = self.rows[selection[0]]
        if not messagebox.askyesno("Thêm điểm đến từ API",
                                   f"Thêm {row['name']} · {row['province']} ({row['code']})?\n"
                                   "Không ghi đè điểm đến đã có.", parent=self):
            return
        self.service.save_destination(**row)
        self.refresh_catalog()
        self.rows.pop(row["code"])
        self.table.empty_text = "Đã thêm kết quả vừa chọn. Bạn có thể tra cứu địa danh khác."
        self.table.fill([(item["code"], (item["name"], item["province"], item["code"]))
                         for item in self.rows.values()])
        self.summary.configure(text=f"Đã lưu {row['name']} vào danh mục.")
        self.update_save()
