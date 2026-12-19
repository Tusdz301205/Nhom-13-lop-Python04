"""Màu sắc và thành phần dùng chung của TourDesk trên Tk/ttk."""
import tkinter as tk
from tkinter import ttk
from ttkbootstrap import Style as BootstrapStyle
from PIL import Image, ImageDraw, ImageTk

NAV_BG = "#10283B"
NAV_ACTIVE = "#116D6A"
NAV_OVER = "#1E4156"
PRIMARY = "#08756C"
SECONDARY = "#48C7B5"
BACKGROUND = "#F2F6FA"
SURFACE = "#FFFFFF"
TEXT = "#142B40"
MUTED = "#51667A"
MUTED_ON_SAND = MUTED
BORDER = "#D6E0EB"
HOVER = "#075D58"
SUCCESS = "#087B62"
WARNING = "#9D5809"
DANGER = "#B03342"
INFO = "#2C61B0"
SELECTED = "#DCF4EE"
PALE = "#F4F8FC"
SIDEBAR_TEXT = "#D6E6F3"
BODY_FONT = "Segoe UI"
DISPLAY_FONT = BODY_FONT
SPACE = (4, 8, 12, 16, 24, 32)


def _tile(root, fill, outline, radius=9, thickness=1):
    # Oversample the corners. Tk stretches only the middle nine-slice segments.
    scale = 3
    # Tk tiles (rather than stretches) the flat centre. A large centre
    # keeps repaint work bounded for full-height detail panels on Windows.
    side = (radius * 2 + 128) * scale
    image = Image.new("RGBA", (side, side))
    ImageDraw.Draw(image).rounded_rectangle(
        (1, 1, side-2, side-2), radius=radius*scale, fill=fill,
        outline=outline, width=thickness*scale)
    return ImageTk.PhotoImage(image.resize((side//scale, side//scale), Image.Resampling.LANCZOS), master=root)


def install_theme(root):
    root = root._root()
    style = ttk.Style(root)
    # Let ttkbootstrap build the native base elements and register our exact
    # style names before installing layouts. Its constructor resolves names lazily.
    bootstrap = BootstrapStyle.get_instance()
    if bootstrap is not None:
        for name in ("TButton", "TFrame", "TLabel", "TEntry", "TCombobox", "TMenubutton",
                     "TNotebook", "Treeview", "Horizontal.TProgressbar", "TCheckbutton",
                     "Vertical.TScrollbar", "Horizontal.TScrollbar",
                     "Primary.TButton", "Danger.TButton", "Title.TLabel", "Muted.TLabel",
                     "Surface.TFrame", "Surface.TLabel", "Paper.TFrame", "Paper.TLabel",
                     "Card.TFrame", "SurfaceTitle.TLabel", "Quiet.TButton", "Bar.TButton", "Search.TEntry",
                     *(tone+".Badge.TLabel" for tone in ("Success","Warning","Danger","Info","Neutral"))):
            bootstrap.configure(name)

    style.configure(".", font=(BODY_FONT, 10), background=BACKGROUND, foreground=TEXT)
    style.configure("TFrame", background=BACKGROUND)
    style.configure("TLabel", background=BACKGROUND, foreground=TEXT)
    style.configure("Title.TLabel", font=(DISPLAY_FONT, 18, "bold"), foreground=TEXT)
    style.configure("Muted.TLabel", foreground=MUTED_ON_SAND)
    for name, background in (("Surface", SURFACE), ("Paper", PALE)):
        style.configure(name+".TFrame", background=background)
        style.configure(name+".TLabel", background=background, foreground=TEXT)
    style.configure("SurfaceTitle.TLabel", background=SURFACE, foreground=TEXT, font=(BODY_FONT, 12, "bold"))
    # Native ttk state bindings retain Space, traversal and screen-reader roles.
    if "Sand.normal" not in style.element_names():
        root._sand_tiles = []
        layouts = (
            ("normal", "TButton", SURFACE, BORDER, SELECTED, PRIMARY, TEXT),
            ("primary", "Primary.TButton", PRIMARY, PRIMARY, HOVER, SECONDARY, SURFACE),
            ("danger", "Danger.TButton", "#FFF7F8", "#F4CDD3", "#FFE5EA", DANGER, DANGER),
            ("quiet", "Quiet.TButton", SURFACE, SURFACE, SELECTED, PRIMARY, PRIMARY),
            ("bar", "Bar.TButton", PALE, BORDER, SELECTED, PRIMARY, MUTED),
        )
        # Keep the target near 40 pixels at the three supported Tk scales.
        scale = float(root.tk.call("tk", "scaling"))
        button_y = max(5, min(11, round(8 - 8 * (scale - 5 / 3))))
        for name, target, base, edge, hover, focus_edge, fg in layouts:
            states = [_tile(root, base, edge), _tile(root, "#ECF1F6", BORDER),
                      _tile(root, HOVER if name=="primary" else "#CDE8E7", focus_edge, thickness=2),
                      _tile(root, hover, focus_edge, thickness=2), _tile(root, hover, edge)]
            root._sand_tiles.extend(states)
            element = "Sand."+name
            style.element_create(element, "image", states[0], ("disabled", states[1]),
                                 ("pressed", states[2]), ("focus", states[3]), ("active", states[4]),
                                 border=13, width=26, height=26, padding=(2, 1), sticky="nswe")
            style.layout(target, [(element, {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})]})])
            back = SURFACE if name in ("quiet", "bar") else BACKGROUND
            pad = (9, 4) if name == "quiet" else (12, button_y)
            style.configure(target, foreground=fg, padding=pad, borderwidth=0, anchor="center", background=back,
                            font=(BODY_FONT, 10, "bold" if name == "primary" else "normal"))
            style.map(target, foreground=[("disabled", MUTED_ON_SAND), ("!disabled", fg)], background=[("!disabled", back), ("disabled", back)])
        card = _tile(root, SURFACE, BORDER, 13)
        root._sand_tiles.append(card)
        style.element_create("Sand.card", "image", card, border=17, width=34, height=34, padding=1, sticky="nswe")
        style.layout("Card.TFrame", [("Sand.card", {"sticky": "nswe"})])
        # Keep ttk thumb / trough hit testing and native drag bindings.
        shades = [_tile(root, fill, fill, radius=4) for fill in (BORDER, "#9DB3C4", PRIMARY, "#E8EFF5")]
        root._sand_tiles.extend(shades)
        for orientation, side in (("Vertical", "top"), ("Horizontal", "left")):
            target = orientation + ".TScrollbar"
            thumb = "Desk." + orientation + ".Scrollbar.thumb"
            style.element_create(thumb, "image", shades[0], ("disabled", shades[3]),
                                 ("pressed", shades[2]), ("active", shades[1]),
                                 border=4, width=10, height=10, sticky="nswe")
            style.layout(target, [(orientation + ".Scrollbar.trough", {"sticky": "nswe", "children": [
                (thumb, {"sticky": "nswe", "side": side, "expand": 1})]})])
            style.configure(target, troughcolor=BACKGROUND, bordercolor=BACKGROUND, borderwidth=0,
                            relief="flat", arrowsize=10)
    style.configure("Card.TFrame", background=BACKGROUND)
    for target in ("TEntry", "TCombobox"):
        style.configure(target, fieldbackground=SURFACE, foreground=TEXT, padding=(8, 7), bordercolor=BORDER)
        style.map(target, bordercolor=[("focus", PRIMARY)], fieldbackground=[("readonly", SURFACE)],
                  lightcolor=[("focus", PRIMARY), ("!focus", BORDER)], darkcolor=[("focus", PRIMARY), ("!focus", BORDER)])
    style.layout("Search.TEntry", [("Entry.padding", {"sticky": "nswe", "children": [
        ("Entry.textarea", {"sticky": "nswe"})]})])
    style.configure("Search.TEntry", background=SURFACE, fieldbackground=SURFACE, padding=(4, 6))
    style.configure("TMenubutton", background=SELECTED, foreground=PRIMARY, arrowcolor=PRIMARY,
                    bordercolor=BORDER, darkcolor=BORDER, lightcolor=BORDER, padding=(10, 6))
    edge_states = [("focus", PRIMARY), ("active", HOVER), ("!disabled", BORDER)]
    ink_states = [("disabled", MUTED), ("active", SURFACE), ("!disabled", PRIMARY)]
    style.map("TMenubutton", background=[("active", HOVER), ("!disabled", SELECTED)],
              foreground=ink_states, arrowcolor=ink_states, bordercolor=edge_states,
              lightcolor=edge_states, darkcolor=edge_states)
    style.configure("TCheckbutton", padding=(3, 5), font=(BODY_FONT, 10))
    style.configure("TNotebook", background=BACKGROUND, bordercolor=BORDER)
    style.configure("TNotebook.Tab", padding=(12, 8), background=BACKGROUND, foreground=MUTED_ON_SAND)
    style.map("TNotebook.Tab", foreground=[("selected", PRIMARY)], background=[("selected", SURFACE),("active", SELECTED)])
    style.configure("Treeview", rowheight=max(32, round(root.winfo_fpixels("1p") * 18)),
                    font=(BODY_FONT, 10), foreground=TEXT, background=SURFACE,
                    fieldbackground=SURFACE, bordercolor=BORDER)
    style.configure("Treeview.Heading", background=SELECTED, foreground=PRIMARY, font=(BODY_FONT,10,"bold"), padding=8)
    style.map("Treeview", background=[("selected",SELECTED)], foreground=[("selected",TEXT)])
    style.configure("Horizontal.TProgressbar", background=SUCCESS, troughcolor=SELECTED)
    for tone, fill, ink in (("success", SELECTED, PRIMARY), ("warning", "#FFF0D7", "#805014"),
                             ("danger", "#F9E5E1", "#913D39"), ("info", "#E5EFFF", "#2C5796"),
                             ("neutral", PALE, MUTED)):
        name = "Badge."+tone
        if name not in style.element_names():
            tile = _tile(root, fill, fill, 10)
            root._sand_tiles.append(tile)
            style.element_create(name, "image", tile, border=11, width=22, height=22, padding=1, sticky="nswe")
        target = tone.capitalize()+".Badge.TLabel"
        style.layout(target, [(name, {"sticky":"nswe", "children":[("Label.padding", {"sticky":"nswe",
                                "children":[("Label.label", {"sticky":"nswe"})]})]})])
        style.configure(target, foreground=ink, background=SURFACE, padding=(11, 4), font=(BODY_FONT, 9, "bold"))
    def activate_button(event):
        widget = event.widget
        if not widget.instate(["disabled"]):
            widget.invoke()
        return "break"
    root.bind_class("TButton", "<Return>", activate_button)
    return style


def status_badge(parent, text, tone="info"):
    return ttk.Label(parent, text=text, style=tone.capitalize()+".Badge.TLabel")


def search_bar(parent, label, on_change):
    """Pack a labelled searchable entry with a real keyboard-operable clear action."""
    row = ttk.Frame(parent)
    row.pack(fill="x")
    ttk.Label(row, text=label, style="Muted.TLabel").pack(anchor="w", pady=(0, 3))
    line = tk.Frame(row, autostyle=False, bg=SURFACE, padx=6, pady=1,
                    highlightthickness=1, highlightbackground=BORDER)
    line.pack(fill="x")
    lens = tk.Canvas(line, autostyle=False, width=20, height=22, background=SURFACE, highlightthickness=0)
    lens.pack(side="left", padx=(0, 4))
    lens.create_oval(2, 3, 13, 14, outline=MUTED, width=2)
    lens.create_line(12, 13, 18, 19, fill=MUTED, width=2)
    value = tk.StringVar(master=row)
    entry = ttk.Entry(line, textvariable=value, width=10, style="Search.TEntry")
    entry.bind("<FocusIn>", lambda e: line.configure(highlightbackground=PRIMARY))
    entry.bind("<FocusOut>", lambda e: line.configure(highlightbackground=BORDER))
    entry.pack(side="left", fill="x", expand=True)
    def clear():
        value.set("")
        entry.focus_set()
    ttk.Button(line, text="×", width=2, style="Quiet.TButton", command=clear, takefocus=True).pack(side="left", padx=(3, 0))
    # Tcl traces run before the native entry has redrawn its text.
    entry.get = value.get
    entry.clear_search = clear
    entry.search_variable = value
    value.trace_add("write", lambda *_: on_change())
    return entry
