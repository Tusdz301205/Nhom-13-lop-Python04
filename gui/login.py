"""Màn hình xác thực TourDesk, dùng chung cho đăng nhập và tạo Admin đầu tiên."""
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageTk
from ttkbootstrap import Style as BootstrapStyle

from gui.design import BODY_FONT, DANGER, MUTED_ON_SAND, PRIMARY, SELECTED, SURFACE, TEXT
from gui.travel_images import ASSETS
from gui.widgets import navigation_icon


FIELD_FILL = "#F8FBFB"
FIELD_EDGE = "#B4C7CC"
FIELD_FOCUS = PRIMARY
ARTWORK = ASSETS / "halong-poster.png"


def _ticket(canvas, width, height, header):
    """Nền vé có hai khuyết trong suốt, bóng đổ và đường xé."""
    padding = 32
    w, h = 2 * width, 2 * height
    radius = min(58, w // 7)
    mask = Image.new("L", (w, h))
    cut = ImageDraw.Draw(mask)
    cut.rounded_rectangle((0, 0, w - 1, h - 1), radius, fill=255)
    for x in (0, w):
        cut.ellipse((x - 20, 2 * header - 20, x + 20, 2 * header + 20), fill=0)
    mask = mask.resize((width, height), Image.Resampling.LANCZOS)
    size = width + 2 * padding, height + 2 * padding
    shadow = Image.new("L", size)
    shadow.paste(72, (padding, padding + 8, padding + width, padding + height + 8), mask)
    ticket = Image.new("RGBA", size, "#052C39")
    ticket.putalpha(shadow.filter(ImageFilter.GaussianBlur(13)))
    ticket.paste(SURFACE, (padding, padding, width + padding, height + padding), mask)
    line = ImageDraw.Draw(ticket)
    for x in range(padding + 18, padding + width - 21, 10):
        line.line((x, header + padding, x + 5, header + padding), fill="#B7CDCB")
    return ImageTk.PhotoImage(ticket, master=canvas)


def _flight_path(canvas, width):
    """Nét bay trên cuống vé, độc lập với cỡ chữ của hệ thống."""
    art = Image.new("RGBA", (540, 180))
    pen = ImageDraw.Draw(art)
    # Đường cong Bézier có một vòng lượn.
    segments = [((3, 120), (85, 130), (196, 28), (272, 66)),
                ((272, 66), (341, 104), (258, 185), (234, 127)),
                ((234, 127), (213, 72), (342, 130), (430, 70))]
    for points in segments:
        for i in range(0, 100, 2):
            t = i / 100
            weights = ((1 - t)**3, 3 * t * (1 - t)**2, 3 * t**2 * (1 - t), t**3)
            x, y = (sum(p * k for p, k in zip(axis, weights)) for axis in zip(*points))
            if i and (i // 2) % 4 < 2:
                pen.line((last, (x, y)), fill="#79B8B1", width=5)
            last = (x, y)
    pen.polygon([(442, 68), (456, 58), (445, 29), (455, 24), (484, 42),
                 (512, 24), (527, 21), (532, 29), (521, 42), (493, 60),
                 (496, 95), (485, 102), (468, 73), (450, 82), (446, 96),
                 (439, 100), (435, 79), (418, 67), (425, 62)], fill=PRIMARY)
    return ImageTk.PhotoImage(art.resize((width, width // 3), Image.Resampling.LANCZOS), master=canvas)


def _destination_panel(canvas, body):
    # Tách lớp trang trí ra khỏi các điều khiển thật để giữ thứ tự Tab và focus.
    background = canvas.create_image(0, 0, anchor="nw")
    shade = canvas.create_image(0, 0, anchor="sw")
    title = canvas.create_text(0, 0, text="Vịnh Hạ Long", anchor="sw", fill=SURFACE)
    location = canvas.create_text(0, 0, text="QUẢNG NINH    ·    VIỆT NAM", anchor="w",
                                  fill="#FCECD0")
    rule = canvas.create_line(0, 0, 0, 0, fill="#FFB96F", width=3)
    card = canvas.create_image(0, 0, anchor="nw")
    logo = canvas.create_image(0, 0, anchor="w")
    brand = canvas.create_text(0, 0, text="TourDesk", anchor="w", fill=TEXT)
    flight = canvas.create_image(0, 0, anchor="e")
    dpi = canvas.winfo_fpixels("1i") / 96
    with Image.open(ARTWORK if ARTWORK.exists() else ASSETS / "halong.jpg") as source:
        panorama = source.convert("RGB")
    tint = Image.new("RGBA", (1, 128))
    tint.putdata([(3, 31, 48, round(196 * (y / 127) ** .9)) for y in range(128)])
    last = None
    pending = None

    def layout():
        nonlocal last, pending
        pending = None
        w, h = canvas.winfo_width(), canvas.winfo_height()
        content_height = body.winfo_reqheight()
        if min(w, h, content_height) < 10 or last == (w, h, content_height):
            return
        last = (w, h, content_height)
        width = min(max(432, round(w * .415)), round(max(462 * dpi, w * .345)), 590)
        pad = round(width * .095)
        header = min(round(width * .205), max(65, h - content_height - 82))
        top_pad = min(30, max(14, (h - content_height - header - 46) // 2))
        height = header + top_pad + content_height + 8
        x = round(w * .735 - width / 2)
        y = (h - height) // 2
        body.place(x=x + pad, y=y + header + top_pad, width=width - 2 * pad)
        # Giữ thuyền ở bên trái cả khi cửa sổ hẹp.
        view = ImageOps.fit(panorama, (w, h), Image.Resampling.BILINEAR, centering=(.27, .70))
        canvas.view = ImageTk.PhotoImage(view, master=canvas)
        canvas.shadow = ImageTk.PhotoImage(tint.resize((w, round(h * .31))), master=canvas)
        canvas.itemconfigure(background, image=canvas.view)
        canvas.itemconfigure(shade, image=canvas.shadow)
        canvas.coords(shade, 0, h)
        left, base = round(w * .06), round(h * .92)
        canvas.itemconfigure(title, font=("Cambria", -min(80, round(h * .076), round(w * .05)), "bold"))
        canvas.coords(title, left - 3, base - round(h * .021))
        canvas.itemconfigure(location, font=(BODY_FONT, -min(19, max(13, round(h * .018))), "bold"))
        canvas.coords(location, left + 52, base)
        canvas.coords(rule, left, base + 1, left + 39, base + 1)

        canvas.ticket = _ticket(canvas, width, height, header)
        canvas.itemconfigure(card, image=canvas.ticket)
        canvas.coords(card, x - 32, y - 32)
        mid = y + header // 2
        mark_size = min(header - 22, round(width * .092))
        canvas.mark = navigation_icon(10, size=mark_size)
        canvas.itemconfigure(logo, image=canvas.mark)
        canvas.coords(logo, x + pad, mid)
        canvas.itemconfigure(brand, font=(BODY_FONT, -round(mark_size * .61), "bold"))
        canvas.coords(brand, x + pad + mark_size + 10, mid - 1)
        canvas.route = _flight_path(canvas, round(width * .30))
        canvas.itemconfigure(flight, image=canvas.route)
        canvas.coords(flight, x + width - pad, mid)

    def resize(_event):
        nonlocal pending
        if pending is not None:
            canvas.after_cancel(pending)
        pending = canvas.after_idle(layout)

    def cancel(_event):
        if pending is not None:
            canvas.after_cancel(pending)

    canvas.bind("<Configure>", resize)
    body.bind("<Configure>", resize)
    canvas.bind("<Destroy>", cancel)


def login_surface(root, setup):
    panel = tk.Canvas(root, autostyle=False, bg="#0B5660", highlightthickness=0)
    panel.place(relwidth=1, relheight=1)
    body = ttk.Frame(panel, style="Surface.TFrame")
    _destination_panel(panel, body)

    style = ttk.Style(root)
    button_style = "Login.Primary.TButton"
    BootstrapStyle.get_instance().configure(button_style)
    style.layout(button_style, style.layout("Primary.TButton"))
    style.configure(button_style, font=(BODY_FONT, 10, "bold"), background=SURFACE,
                    padding=style.lookup("Primary.TButton", "padding"))
    style.map(button_style, foreground=style.map("Primary.TButton", "foreground"),
              background=[("disabled", SURFACE), ("!disabled", SURFACE)])

    heading = "Tạo tài khoản Admin" if setup else "Đăng nhập"
    hint = "Thiết lập quản trị viên đầu tiên." if setup else "Chào mừng bạn trở lại!"
    title_size = (min(31, round(root.winfo_fpixels("21p"))) if setup
                  else min(39, round(root.winfo_fpixels("24p"))))
    ttk.Label(body, text=heading, font=(BODY_FONT, -title_size, "bold"),
              style="Surface.TLabel").pack(anchor="w")
    ttk.Label(body, text=hint, font=(BODY_FONT, -min(17, round(root.winfo_fpixels("11p")))),
              foreground=MUTED_ON_SAND, style="Surface.TLabel").pack(anchor="w", pady=(4, 24))
    return body


def _input_icon(parent, kind, size, color):
    icon = Image.new("RGBA", (96, 96))
    draw = ImageDraw.Draw(icon)
    if kind == "lock":
        draw.arc((28, 9, 68, 55), 180, 360, fill=color, width=7)
        draw.line((31, 30, 31, 43), fill=color, width=7)
        draw.line((65, 30, 65, 43), fill=color, width=7)
        draw.rounded_rectangle((16, 39, 80, 87), 11, outline=color, width=7)
        draw.line((48, 57, 48, 68), fill=color, width=7)
    elif kind == "person":
        draw.ellipse((28, 8, 68, 48), outline=color, width=7)
        draw.rounded_rectangle((13, 56, 83, 111), 26, outline=color, width=7)
        draw.rectangle((0, 84, 95, 95), fill=(0, 0, 0, 0))
    else:
        draw.line((14, 48, 81, 48), fill=color, width=8)
        draw.line((53, 19, 82, 48, 53, 77), fill=color, width=8, joint="curve")
    return ImageTk.PhotoImage(icon.resize((size, size), Image.Resampling.LANCZOS), master=parent)


def login_button(body, title, command):
    arrow = _input_icon(body, "arrow", 18, SURFACE)
    button = ttk.Button(body, text=title, style="Login.Primary.TButton", command=command,
                        image=arrow, compound="right", cursor="hand2")
    button.arrow = arrow
    button.pack(fill="x", pady=(6, 0))
    return button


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
    label_size = min(21, round(body.winfo_fpixels("10p")))
    ttk.Label(body, text=label, style="Surface.TLabel", font=(BODY_FONT, -label_size, "bold")).pack(
        anchor="w", pady=(0, 6)
    )
    row = ttk.Frame(body, style="Surface.TFrame", height=min(60, max(46, round(body.winfo_fpixels("31p")))))
    row.pack(fill="x", pady=(0, 14))
    row.pack_propagate(False)
    canvas = tk.Canvas(row, autostyle=False, bg=SURFACE, highlightthickness=0)
    canvas.place(relwidth=1, relheight=1)
    shape = canvas.create_image(0, 0, anchor="nw")
    entry = tk.Entry(row, autostyle=False, relief="flat", highlightthickness=0, bg=FIELD_FILL,
                     fg=TEXT, insertbackground=PRIMARY, selectbackground=SELECTED, selectforeground=TEXT,
                     font=(BODY_FONT, 11), width=1, show="*" if password else "")
    entry.pack(side="left", fill="x", expand=True, padx=(46, 10))
    size = min(24, max(18, round(body.winfo_fpixels("13p"))))
    icon = "lock" if password else "person"
    symbols = [_input_icon(row, icon, size, color) for color in (MUTED_ON_SAND, PRIMARY)]
    glyph = canvas.create_image(24, 0, image=symbols[0])
    canvas.bind("<Button-1>", lambda _e: entry.focus_set())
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
        canvas.coords(glyph, 24, height // 2)
        canvas.itemconfigure(glyph, image=symbols[active])

    entry.bind("<FocusIn>", paint)
    entry.bind("<FocusOut>", paint)
    canvas.bind("<Configure>", paint)

    if password:
        eyes = {is_masked: _password_eye(row, masked=is_masked) for is_masked in (True, False)}

        def toggle():
            masked = not bool(entry.cget("show"))
            entry.configure(show="*" if masked else "")
            reveal.configure(image=eyes[masked], text="Hiện mật khẩu" if masked else "Ẩn mật khẩu")

        hit_size = min(42, max(36, round(row.winfo_fpixels("22p"))))
        reveal = tk.Button(row, autostyle=False, text="Hiện mật khẩu", image=eyes[True], command=toggle,
                           width=hit_size, height=hit_size, padx=0, pady=0,
                           relief="flat", bd=0, takefocus=True, cursor="hand2",
                           bg=FIELD_FILL, activebackground=SELECTED,
                           highlightthickness=1, highlightbackground=FIELD_FILL, highlightcolor=FIELD_FOCUS,
                           compound="none")
        reveal.pack(side="right", padx=(0, 6))
        reveal.bind("<Return>", lambda _event: reveal.invoke())
        reveal.bind("<FocusIn>", paint)
        reveal.bind("<FocusOut>", paint)
    return entry, reveal


def login_feedback(body):
    row = ttk.Frame(body, style="Surface.TFrame", height=min(56, round(body.winfo_fpixels("28p"))))
    row.pack(fill="x", pady=(8, 0))
    row.pack_propagate(False)
    error = ttk.Label(row, style="Surface.TLabel", foreground=DANGER,
                      font=(BODY_FONT, -min(17, round(body.winfo_fpixels("10p")))))
    error.pack(anchor="w", fill="x")
    row.bind("<Configure>", lambda event: error.configure(wraplength=event.width))
    return error
