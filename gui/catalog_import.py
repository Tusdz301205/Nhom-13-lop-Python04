"""Admin xem trước toàn bộ lô rồi xác nhận nhập danh mục."""
import json
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from gui.widgets import DataTable, Dialog, field, wrapped_label


class CatalogImportDialog(Dialog):
    def __init__(self, view):
        self.view = view
        view.app.session.require("Admin")
        super().__init__(view.app, "Nhập danh mục CSV / Excel", 820)
        self.preview = None
        self.results = Queue()
        self.busy = False
        self.committing = False
        wrapped_label(self.body, "Nhập danh mục", style="Title.TLabel")
        wrapped_label(self.body, "Chọn tệp để xem trước. Nếu có mã trùng hoặc dòng lỗi, cả lô sẽ được giữ lại để bạn sửa.")
        self.kind = field(self.body, "Loại dữ liệu", choices=["Điểm đến", "Tour và bảng liên kết"])
        self.kind.bind("<<ComboboxSelected>>", lambda event: self.invalidate())
        self.path = field(self.body, "Tệp CSV hoặc .xlsx")
        self.path.configure(state="readonly")
        self.selected_path = tk.StringVar(self)
        self.path.configure(textvariable=self.selected_path)
        self.choose_button = ttk.Button(self.body, text="Chọn tệp và xem trước", command=self.choose)
        self.choose_button.pack(anchor="w", pady=6)
        self.summary = wrapped_label(self.body, "Chưa có lô đã xem trước.")
        notebook = ttk.Notebook(self.body)
        notebook.pack(fill="both", expand=True)
        self.preview_panel = ttk.Frame(notebook)
        notebook.add(self.preview_panel, text="Dữ liệu sẽ nhập")
        self.records_table = DataTable(self.preview_panel, [("kind", "Loại"), ("code", "Mã"),
                                      ("name", "Tên"), ("where", "Địa bàn"), ("row", "Dòng nguồn")], 8)
        self.records_table.pack(fill="both", expand=True)
        self.records_table.note.configure(text="Chọn tệp để xem các bản ghi.")
        self.errors_text = self.text_tab(notebook, "Các dòng lỗi")
        self.records_text = self.text_tab(notebook, "Chi tiết JSON")
        self.preview_tabs = notebook
        self.save_button.configure(text="Xác nhận nhập toàn bộ", command=self.confirm, state="disabled")
        self.poll_id = None
        self.bind("<Destroy>", self.cancel_poll, add="+")

    def request_close(self):
        if self.committing:
            self.summary.configure(text="Đang ghi danh mục. Vui lòng chờ kết quả trước khi đóng.")
            return "break"
        return super().request_close()

    def cancel_poll(self, event):
        if event.widget is self and self.poll_id is not None:
            self.after_cancel(self.poll_id)
            self.poll_id = None

    @staticmethod
    def text_tab(notebook, title):
        frame = ttk.Frame(notebook)
        notebook.add(frame, text=title)
        text = tk.Text(frame, wrap="word", height=12, state="disabled")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return text

    @staticmethod
    def replace_text(widget, value):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        widget.configure(state="disabled")

    def invalidate(self):
        self.preview = None
        self.records_table.fill([])
        self.records_table.note.configure(text="Chọn tệp để xem các bản ghi.")
        self.replace_text(self.records_text, "")
        self.replace_text(self.errors_text, "")
        self.error.configure(text="")
        self.save_button.configure(state="disabled")
        self.summary.configure(text="Chọn tệp để xem trước dữ liệu theo loại đã chọn.")

    def choose(self):
        if self.busy:
            return
        path = filedialog.askopenfilename(parent=self, title="Chọn Destinations.csv hoặc Tours.csv / workbook .xlsx",
                    filetypes=[("CSV / Excel", "*.csv *.xlsx")])
        if not path:
            return
        self.selected_path.set(path)
        self.load_preview()

    def load_preview(self):
        if self.busy:
            return
        self.invalidate()
        path = self.path.get().strip()
        kind = "destinations" if self.kind.get() == "Điểm đến" else "tours"
        self.start_job("preview", lambda: self.app.service.preview_import(path, kind))

    def start_job(self, operation, action):
        self.busy = True
        self.committing = operation == "commit"
        self.error.configure(text="")
        self.choose_button.configure(state="disabled")
        self.kind.configure(state="disabled")
        self.path.configure(state="disabled")
        self.save_button.configure(state="disabled")
        self.summary.configure(text="Đang kiểm tra dữ liệu…" if operation == "preview" else "Đang nhập nguyên lô…")
        def worker():
            try:
                self.results.put((operation, action(), None))
            except Exception as exc:
                # Luồng nền chuyển lỗi về Tk để hiển thị và khôi phục điều khiển.
                self.results.put((operation, None, exc))
        Thread(target=worker, daemon=True).start()
        self.poll_id = self.after(50, self.poll)

    def poll(self):
        self.poll_id = None
        try:
            operation, result, error = self.results.get_nowait()
        except Empty:
            self.poll_id = self.after(50, self.poll)
        else:
            self.busy = False
            self.committing = False
            self.choose_button.configure(state="normal")
            self.kind.configure(state="readonly")
            self.path.configure(state="readonly")
            if error is not None:
                self.invalidate()
                self.error.configure(text=str(error))
                self.summary.configure(text="Chưa nhập bản ghi nào. Hãy kiểm tra lỗi và xem trước lại.")
            elif operation == "preview":
                self.preview = result
                records = json.loads(result.records_json)
                count = len(records)
                self.records_table.fill((str(i), (
                    "Điểm đến" if item["table"] == "Destinations" else "Tour",
                    item["record"]["code"], item["record"]["name"],
                    item["record"].get("province") or item["record"].get("destination", ""), item["row"]))
                    for i, item in enumerate(records))
                if not records:
                    self.records_table.note.configure(text="Không có bản ghi hợp lệ để nhập.")
                if result.errors:
                    tables = json.loads(result.tables_json)
                    total = sum(len(tables.get(name, [])) for name in ("Destinations", "Tours"))
                    summary = f"{count} bản ghi hợp lệ · {len(result.errors)} lỗi. Từ chối cả lô {total} bản ghi."
                else:
                    summary = f"{count} bản ghi hợp lệ. Kiểm tra dữ liệu rồi nhấn Xác nhận nhập toàn bộ."
                self.summary.configure(text=summary)
                self.replace_text(self.records_text, result.records_json)
                self.replace_text(self.errors_text, "\n".join(result.errors) or "Không có lỗi.")
                self.preview_tabs.select(self.errors_text.master if result.errors else self.preview_panel)
                self.save_button.configure(state="disabled" if result.errors else "normal")
            else:
                self.preview = None
                self.summary.configure(text=f"Đã nhập {result['imported']} bản ghi · Từ chối {result['rejected']} bản ghi.")
                self.app.refresh()

    def confirm(self):
        if self.busy or self.preview is None or self.preview.errors:
            return
        count = len(json.loads(self.preview.records_json))
        filename = Path(self.path.get()).name
        if not messagebox.askyesno("Nhập toàn bộ lô",
                                   f"Nhập {count} bản ghi từ {filename} vào danh mục?\n"
                                   "Toàn bộ lô sẽ được kiểm tra lại trước khi ghi.",
                                   parent=self, default="no"):
            return
        preview = self.preview
        self.start_job("commit", lambda: self.app.service.commit_import(preview))
