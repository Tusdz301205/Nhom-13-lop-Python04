"""Màn đăng nhập Điều hành Tour với ảnh điểm đến và biểu mẫu gọn.

Hallmark · component: login · bố cục hai cột với ảnh bo góc và form sáng
"""

import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageTk
from ttkbootstrap import Style as BootstrapStyle

from gui.design import BODY_FONT, DANGER, MUTED_ON_SAND, PRIMARY, SELECTED, SURFACE, TEXT
from gui.travel_images import travel_photo


PHOTO_SHARE = .51
PHOTO_INSET = 18
PHOTO_RADIUS = 22
PHOTO_SHADE = "#132C2A"
PHOTO_LOCATION = "#E0ECE7"
FIELD_FILL = "#F7F9F7"
FIELD_EDGE = "#CBD7CF"
FIELD_FOCUS = "#527B66"


def _destination_panel(root):
    canvas = tk.Canvas(root, autostyle=False, bg=SURFACE, highlightthickness=0)
    canvas.place(x=PHOTO_INSET, y=PHOTO_INSET, relwidth=PHOTO_SHARE,
                 width=-PHOTO_INSET, relheight=1, height=-2 * PHOTO_INSET)
    photo = canvas.create_image(0, 0, anchor="nw")
    shade = canvas.create_image(0, 0, anchor="sw")
    title = canvas.create_text(0, 0, anchor="sw", text="Vịnh Hạ Long",
                               font=(BODY_FONT, 21, "bold"), fill=SURFACE)
    location = canvas.create_text(0, 0, anchor="sw", text="Việt Nam",
                                  font=(BODY_FONT, 10), fill=PHOTO_LOCATION)
    tint = Image.new("RGBA", (1, 128))
    ink = ImageColor.getrgb(PHOTO_SHADE)
    tint.putdata([(*ink, round(222 * (y / 127) ** 1.5)) for y in range(128)])
    pending = None

    def paint():
        nonlocal pending
        pending = None
        width, height = canvas.winfo_width(), canvas.winfo_height()
        if min(width, height) <= 2 * PHOTO_RADIUS:
            return
        canvas.itemconfigure(photo, image=travel_photo(canvas, "hero", (width, height), PHOTO_RADIUS))
        shade_height = height * 2 // 5
        scrim = tint.resize((width, shade_height), Image.Resampling.BILINEAR)
        mask = Image.new("L", (width, height))
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1),
                                               radius=PHOTO_RADIUS, fill=255)
        lower_mask = mask.crop((0, height - shade_height, width, height))
        scrim.putalpha(ImageChops.multiply(scrim.getchannel("A"), lower_mask))
        canvas.tint = ImageTk.PhotoImage(scrim, master=canvas)
        canvas.itemconfigure(shade, image=canvas.tint)
        canvas.coords(shade, 0, height)
        canvas.coords(title, 28, height - 50)
        canvas.coords(location, 30, height - 25)

    def resize(_event):
        nonlocal pending
        if pending is not None:
            canvas.after_cancel(pending)
        pending = canvas.after(35, paint)

    def cancel(_event):
        if pending is not None:
            canvas.after_cancel(pending)

    canvas.bind("<Configure>", resize)
    canvas.bind("<Destroy>", cancel)


def login_surface(root, setup):
    """Đặt form ở giữa cột phải, cạnh ảnh điểm đến."""
    panel = ttk.Frame(root, style="Surface.TFrame")
    panel.place(relwidth=1, relheight=1)
    _destination_panel(panel)
    body = ttk.Frame(panel, style="Surface.TFrame")
    body.place(relx=(1 + PHOTO_SHARE) / 2, rely=.5, anchor="center")
    max_width = round(root.winfo_fpixels("258p"))

    def fit_panel(event):
        available = round(event.width * (1 - PHOTO_SHARE)) - 74
        body.place_configure(width=min(max_width, max(1, available)))

    panel.bind("<Configure>", fit_panel)

    style = ttk.Style(root)
    button_style = "Login.Primary.TButton"
    BootstrapStyle.get_instance().configure(button_style)
    style.layout(button_style, style.layout("Primary.TButton"))
    style.configure(button_style, font=(BODY_FONT, 10, "bold"), background=SURFACE,
                    padding=style.lookup("Primary.TButton", "padding"))
    style.map(button_style, foreground=style.map("Primary.TButton", "foreground"),
              background=[("disabled", SURFACE), ("!disabled", SURFACE)])

    brand = ttk.Frame(body, style="Surface.TFrame")
    brand.pack(fill="x", pady=(0, 27))
    mark = tk.Canvas(brand, autostyle=False, width=38, height=38, bg=SURFACE, highlightthickness=0)
    mark.pack(side="left", padx=(0, 10))
    mark.create_oval(1, 1, 37, 37, fill=SELECTED, outline="")
    mark.create_polygon(26, 10, 22, 22, 12, 28, 16, 15, fill=PRIMARY)
    mark.create_oval(18, 17, 21, 20, fill=SURFACE, outline="")
    identity = ttk.Frame(brand, style="Surface.TFrame")
    identity.pack(side="left")
    ttk.Label(identity, text="Điều hành Tour", font=(BODY_FONT, 10, "bold"),
              style="Surface.TLabel").pack(anchor="w")
    ttk.Label(identity, text="Nhóm 13", font=(BODY_FONT, 9), foreground=MUTED_ON_SAND,
              style="Surface.TLabel").pack(anchor="w")

    ttk.Label(body, text="Thiết lập quản trị" if setup else "Đăng nhập",
              font=(BODY_FONT, 25, "bold"), style="Surface.TLabel").pack(anchor="w")
    hint = "Tạo tài khoản quản trị đầu tiên để bắt đầu." if setup else "Dùng tài khoản nội bộ để tiếp tục."
    ttk.Label(body, text=hint, foreground=MUTED_ON_SAND, style="Surface.TLabel").pack(
        anchor="w", pady=(4, 24)
    )
    return body


def _password_eye(parent, *, masked):
    scale = 3
    image = Image.new("RGBA", (24 * scale, 24 * scale))
    draw = ImageDraw.Draw(image)
    outline = [(2, 12), (4, 9), (6, 7), (9, 5.5), (12, 5), (15, 5.5),
               (18, 7), (20, 9), (22, 12), (20, 15), (18, 17), (15, 18.5),
               (12, 19), (9, 18.5), (6, 17), (4, 15), (2, 12)]
    draw.line([(round(x * scale), round(y * scale)) for x, y in outline],
              fill=PRIMARY, width=5, joint="curve")
    draw.ellipse((25, 25, 47, 47), outline=PRIMARY, width=5)
    if masked:
        slash = (4 * scale, 4 * scale, 20 * scale, 20 * scale)
        draw.line(slash, fill=(0, 0, 0, 0), width=11)
        draw.line(slash, fill=PRIMARY, width=5)
    size = round(parent.winfo_fpixels("13p"))
    return ImageTk.PhotoImage(image.resize((size, size), Image.Resampling.LANCZOS), master=parent)


def login_field(body, label, *, password=False):
    ttk.Label(body, text=label, style="Surface.TLabel", font=(BODY_FONT, 10, "bold")).pack(
        anchor="w", pady=(0, 6)
    )
    row = ttk.Frame(body, style="Surface.TFrame", height=round(body.winfo_fpixels("29p")))
    row.pack(fill="x", pady=(0, 14))
    row.pack_propagate(False)
    canvas = tk.Canvas(row, autostyle=False, bg=SURFACE, highlightthickness=0)
    canvas.place(relwidth=1, relheight=1)
    shape = canvas.create_image(0, 0, anchor="nw")
    entry = tk.Entry(row, autostyle=False, relief="flat", highlightthickness=0, bg=FIELD_FILL,
                     fg=TEXT, insertbackground=PRIMARY, selectbackground=SELECTED, selectforeground=TEXT,
                     font=(BODY_FONT, 11), width=1, show="*" if password else "")
    entry.pack(side="left", fill="x", expand=True, padx=(13, 11))
    reveal = None

    def paint(_event):
        width, height = canvas.winfo_width(), canvas.winfo_height()
        focused = row.focus_get()
        active = focused is not None and focused in (entry, reveal)
        image = Image.new("RGB", (2 * width, 2 * height), SURFACE)
        ImageDraw.Draw(image).rounded_rectangle((0, 0, 2 * width - 1, 2 * height - 1),
                                               radius=20, fill=FIELD_FILL,
                                               outline=FIELD_FOCUS if active else FIELD_EDGE,
                                               width=4 if active else 2)
        canvas.skin = ImageTk.PhotoImage(image.resize((width, height), Image.Resampling.LANCZOS), master=canvas)
        canvas.itemconfigure(shape, image=canvas.skin)

    entry.bind("<FocusIn>", paint)
    entry.bind("<FocusOut>", paint)
    canvas.bind("<Configure>", paint)

    if password:
        eyes = {is_masked: _password_eye(row, masked=is_masked) for is_masked in (True, False)}

        def toggle():
            masked = not bool(entry.cget("show"))
            entry.configure(show="*" if masked else "")
            reveal.configure(image=eyes[masked], text="Hiện mật khẩu" if masked else "Ẩn mật khẩu")

        hit_size = round(row.winfo_fpixels("19p"))
        reveal = tk.Button(row, autostyle=False, text="Hiện mật khẩu", image=eyes[True], command=toggle,
                           width=hit_size, height=hit_size, padx=0, pady=0,
                           relief="flat", bd=0, takefocus=True, cursor="hand2",
                           bg=FIELD_FILL, activebackground=SELECTED,
                           highlightthickness=1, highlightbackground=FIELD_FILL, highlightcolor=FIELD_FOCUS,
                           compound="none")
        reveal.pack(side="right", padx=(0, 9))
        reveal.bind("<Return>", lambda _event: reveal.invoke())
        reveal.bind("<FocusIn>", paint)
        reveal.bind("<FocusOut>", paint)
    return entry, reveal


def login_feedback(body):
    row = ttk.Frame(body, style="Surface.TFrame", height=round(body.winfo_fpixels("24p")))
    row.pack(fill="x", pady=(8, 0))
    row.pack_propagate(False)
    error = ttk.Label(row, style="Surface.TLabel", foreground=DANGER)
    error.pack(anchor="w", fill="x")
    row.bind("<Configure>", lambda event: error.configure(wraplength=event.width))
    return error
