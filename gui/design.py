"""Sand & Sage styles for native Tk controls and photo-based travel workspaces."""
import tkinter as tk
from tkinter import ttk
from ttkbootstrap import Style as BootstrapStyle
from PIL import Image, ImageDraw, ImageTk

PRIMARY = "#344C42"
SECONDARY = "#8BA898"
BACKGROUND = "#F5F0E8"
SURFACE = "#FFFFFF"
TEXT = "#2D2A26"
MUTED = "#66786B"
MUTED_ON_SAND = "#58695D"
BORDER = "#DDD8CE"
HOVER = "#496557"
SUCCESS = "#298464"
WARNING = "#A86C14"
DANGER = "#B74B4B"
INFO = "#3C7FA1"
SELECTED = "#E4EEE6"
PALE = "#FAF8F4"
SIDEBAR_TEXT = "#DCE8DF"
DISPLAY_FONT = "Georgia"
BODY_FONT = "Segoe UI"
SPACE = (4, 8, 12, 16, 24, 32)


def _tile(root, fill, outline, radius=12, thickness=1):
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
                     "Primary.TButton", "Danger.TButton", "Title.TLabel", "Muted.TLabel",
                     "Surface.TFrame", "Surface.TLabel", "Paper.TFrame", "Paper.TLabel",
                     "Card.TFrame", "SurfaceTitle.TLabel",
                     *(tone+".Badge.TLabel" for tone in ("Success","Warning","Danger","Info","Neutral"))):
            bootstrap.configure(name)

    style.configure(".", font=(BODY_FONT, 10), background=BACKGROUND, foreground=TEXT)
    style.configure("TFrame", background=BACKGROUND)
    style.configure("TLabel", background=BACKGROUND, foreground=TEXT)
    style.configure("Title.TLabel", font=(DISPLAY_FONT, 18, "bold"), foreground=PRIMARY)
    style.configure("Muted.TLabel", foreground=MUTED_ON_SAND)
    for name, background in (("Surface", SURFACE), ("Paper", PALE)):
        style.configure(name+".TFrame", background=background)
        style.configure(name+".TLabel", background=background, foreground=TEXT)
    style.configure("SurfaceTitle.TLabel", background=SURFACE, foreground=PRIMARY, font=(BODY_FONT, 12, "bold"))
    # Native ttk state bindings retain Space, traversal and screen-reader roles.
    if "Sand.normal" not in style.element_names():
        root._sand_tiles = []
        layouts = (
            ("normal", "TButton", SURFACE, BORDER, SELECTED, PRIMARY, TEXT),
            ("primary", "Primary.TButton", PRIMARY, PRIMARY, HOVER, SECONDARY, SURFACE),
            ("danger", "Danger.TButton", "#FFF8F6", "#E1BDB6", "#F6E4DE", DANGER, "#963C39"),
        )
        # Keep the target near 40 pixels at the three supported Tk scales.
        scale = float(root.tk.call("tk", "scaling"))
        button_y = max(5, min(11, round(8 - 8 * (scale - 5 / 3))))
        for name, target, base, edge, hover, focus_edge, fg in layouts:
            states = [_tile(root, base, edge), _tile(root, "#EBE8E2", BORDER),
                      _tile(root, HOVER if name=="primary" else "#D4E1D5", focus_edge, thickness=2),
                      _tile(root, hover, focus_edge, thickness=2), _tile(root, hover, edge)]
            root._sand_tiles.extend(states)
            element = "Sand."+name
            style.element_create(element, "image", states[0], ("disabled", states[1]),
                                 ("pressed", states[2]), ("focus", states[3]), ("active", states[4]),
                                 border=13, width=26, height=26, padding=(2, 1), sticky="nswe")
            style.layout(target, [(element, {"sticky": "nswe", "children": [
                ("Button.padding", {"sticky": "nswe", "children": [("Button.label", {"sticky": "nswe"})]})]})])
            style.configure(target, foreground=fg, padding=(16, button_y), borderwidth=0, anchor="center", background=BACKGROUND)
            style.map(target, foreground=[("disabled", MUTED_ON_SAND), ("!disabled", fg)], background=[("!disabled", BACKGROUND), ("disabled", BACKGROUND)])
        card = _tile(root, SURFACE, BORDER, 16)
        root._sand_tiles.append(card)
        style.element_create("Sand.card", "image", card, border=17, width=34, height=34, padding=1, sticky="nswe")
        style.layout("Card.TFrame", [("Sand.card", {"sticky": "nswe"})])
    style.configure("Card.TFrame", background=BACKGROUND)
    for target in ("TEntry", "TCombobox"):
        style.configure(target, fieldbackground=SURFACE, foreground=TEXT, padding=(8, 7), bordercolor=BORDER)
        style.map(target, bordercolor=[("focus", PRIMARY)], fieldbackground=[("readonly", SURFACE)],
                  lightcolor=[("focus", PRIMARY), ("!focus", BORDER)], darkcolor=[("focus", PRIMARY), ("!focus", BORDER)])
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
    style.configure("Treeview", rowheight=32, background=SURFACE, fieldbackground=SURFACE, bordercolor=BORDER)
    style.configure("Treeview.Heading", background=SELECTED, foreground=PRIMARY, font=(BODY_FONT,10,"bold"), padding=8)
    style.map("Treeview", background=[("selected",SELECTED)], foreground=[("selected",TEXT)])
    style.configure("Horizontal.TProgressbar", background=SUCCESS, troughcolor=SELECTED)
    for tone, fill, ink in (("success", SELECTED, PRIMARY), ("warning", "#FAEDD6", "#805014"),
                             ("danger", "#F9E5E1", "#913D39"), ("info", "#E3EDF1", "#366075"),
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
    line = ttk.Frame(row)
    line.pack(fill="x")
    lens = tk.Canvas(line, autostyle=False, width=20, height=22, background=BACKGROUND, highlightthickness=0)
    lens.pack(side="left", padx=(0, 4))
    lens.create_oval(2, 3, 13, 14, outline=MUTED, width=2)
    lens.create_line(12, 13, 18, 19, fill=MUTED, width=2)
    value = tk.StringVar(master=row)
    entry = ttk.Entry(line, textvariable=value, width=12)
    entry.pack(side="left", fill="x", expand=True)
    def clear():
        value.set("")
        entry.focus_set()
    ttk.Button(line, text="×", width=3, command=clear, takefocus=True).pack(side="left", padx=(3, 0))
    # Tcl traces run before the native entry has redrawn its text.
    entry.get = value.get
    entry.clear_search = clear
    entry.search_variable = value
    value.trace_add("write", lambda *_: on_change())
    return entry
