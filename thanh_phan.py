"""Màu sắc, phông chữ và các widget dùng chung cho giao diện Tkinter."""

import tkinter as tk
from tkinter import ttk
from typing import List, NamedTuple, Tuple

BG = "#F1F5F9"
CARD = "#FFFFFF"
BORDER = "#CBD5E1"
BORDER_SOFT = "#E2E8F0"
SOFT = "#F8FAFC"

NAVY = "#0F172A"
NAVY2 = "#1E293B"
SIDEBAR_BG = "#0F172A"
SIDEBAR_HOVER = "#1E293B"
SIDEBAR_ACTIVE = "#2563EB"

PRIMARY = "#2563EB"
PRIMARY_D = "#1D4ED8"
SUCCESS = "#059669"
SUCCESS_D = "#047857"
ACCENT_D = "#0D9488"
PURPLE = "#7C3AED"
DANGER = "#DC2626"
WARN = "#D97706"
TEXT = "#0F172A"
MUTED = "#64748B"

FONT = "Segoe UI"
MONO = "Consolas"
F_BASE = (FONT, 10)
F_BOLD = (FONT, 10, "bold")
F_H = (FONT, 11, "bold")
F_SMALL = (FONT, 9)
F_TITLE = (FONT, 17, "bold")
F_MONO = (MONO, 10)

DETAIL_TAGS = {
    "h": dict(foreground=ACCENT_D, font=(MONO, 11, "bold"), spacing1=8, spacing3=3),
    "sub": dict(foreground=NAVY, font=(MONO, 10, "bold"), spacing1=6),
    "mut": dict(foreground=MUTED),
    "key": dict(foreground=PURPLE),
    "res": dict(foreground=SUCCESS, font=(MONO, 12, "bold"), spacing1=4),
}


class Outcome(NamedTuple):
    """Kết quả một lần mã hóa / giải mã, do từng trang trả về cho khung chung hiển thị."""

    output: str
    detail: List[Tuple[str, str]]       # [(văn bản, tag định dạng)]
    notes: List[Tuple[str, str]]        # [("info" | "warn", thông báo)]
    ok: str                             # câu thông báo thành công


class FlatButton(tk.Label):
    """Nút phẳng hiện đại, hỗ trợ rê chuột và điều hướng bàn phím."""

    KINDS = {
        "primary": (PRIMARY, PRIMARY_D, "white", PRIMARY),
        "success": (SUCCESS, SUCCESS_D, "white", SUCCESS),
        "light": ("#EEF2F7", "#E2E8F0", TEXT, BORDER),
        "dark": (NAVY2, NAVY, "white", NAVY2),
        "danger": (DANGER, "#B91C1C", "white", DANGER),
    }
    SIZES = {
        "big": ((FONT, 10, "bold"), 18, 8),
        "normal": ((FONT, 10), 13, 6),
        "small": ((FONT, 9), 10, 3),
    }

    def __init__(self, parent, text, command, kind="light", size="normal"):
        bg, hover, fg, border = self.KINDS[kind]
        font, padx, pady = self.SIZES[size]
        if kind != "light" and size == "normal":
            font = (FONT, 10, "bold")
        super().__init__(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            font=font,
            padx=padx,
            pady=pady,
            cursor="hand2",
            takefocus=1,
            highlightthickness=1,
            highlightbackground=border,
            highlightcolor=PRIMARY,
        )
        self._bg, self._hover, self._border = bg, hover, border
        self._cmd = command
        self.bind("<Enter>", lambda e: self.configure(bg=self._hover))
        self.bind("<Leave>", lambda e: self.configure(bg=self._bg))
        self.bind("<Button-1>", lambda e: self._cmd())
        self.bind("<Return>", lambda e: self._cmd())
        self.bind("<space>", lambda e: self._cmd())
        self.bind("<FocusIn>", lambda e: self.configure(highlightbackground=PRIMARY))
        self.bind("<FocusOut>", lambda e: self.configure(highlightbackground=self._border))


class Segmented(tk.Frame):
    """Nút chọn dạng phân đoạn hiện đại (thay cho radio button)."""

    def __init__(self, parent, items, var, font, command=None):
        super().__init__(parent, bg="#E2E8F0", padx=3, pady=3)
        self.var, self.command, self.buttons = var, command, {}
        for i, (text_lbl, value) in enumerate(items):
            b = tk.Label(self, text=text_lbl, font=font, padx=14, pady=5, cursor="hand2")
            b.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 2, 0))
            self.columnconfigure(i, weight=1, uniform="seg")
            b.bind("<Button-1>", lambda e, v=value: self._pick(v))
            b.bind("<Enter>", lambda e, v=value, btn=b: self._hover(v, btn, True))
            b.bind("<Leave>", lambda e, v=value, btn=b: self._hover(v, btn, False))
            self.buttons[value] = b
        var.trace_add("write", lambda *a: self.refresh())
        self.refresh()

    def _pick(self, value):
        self.var.set(value)
        if self.command:
            self.command()

    def _hover(self, value, btn, inside):
        if self.var.get() == value:
            return
        btn.configure(bg="#F1F5F9" if inside else "#E2E8F0")

    def refresh(self):
        for value, b in self.buttons.items():
            sel = self.var.get() == value
            b.configure(
                bg=PRIMARY if sel else "#E2E8F0",
                fg="white" if sel else MUTED,
            )


def card(parent, title=None, accent=None):
    """Khung thẻ trắng hiện đại có tùy chọn dải màu nhấn. Trả về (khung_ngoài, khung_nội_dung)."""
    outer = tk.Frame(
        parent,
        bg=CARD,
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=BORDER,
    )
    if accent:
        tk.Frame(outer, bg=accent, height=3).pack(fill="x")
    if title:
        hdr = tk.Frame(outer, bg=CARD)
        hdr.pack(fill="x", padx=14, pady=(10, 0))
        if accent:
            tk.Frame(hdr, bg=accent, width=4, height=16).pack(side="left", padx=(0, 8), pady=2)
        tk.Label(hdr, text=title, bg=CARD, fg=TEXT, font=F_H).pack(side="left", anchor="w")
        tk.Frame(outer, bg=BORDER_SOFT, height=1).pack(fill="x", padx=14, pady=(7, 0))
    body = tk.Frame(outer, bg=CARD)
    body.pack(fill="both", expand=True, padx=14, pady=10)
    return outer, body


def make_entry(parent, var, width=20):
    return tk.Entry(
        parent,
        textvariable=var,
        width=width,
        font=(FONT, 10),
        relief="flat",
        bg="white",
        fg=TEXT,
        insertbackground=TEXT,
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=PRIMARY,
    )


def make_check(parent, text, var, command=None):
    return tk.Checkbutton(
        parent,
        text=text,
        variable=var,
        bg=CARD,
        activebackground=CARD,
        fg=TEXT,
        font=F_BASE,
        anchor="w",
        selectcolor="white",
        cursor="hand2",
        command=command,
    )


def label(parent, text, bold=False, muted=False, small=False, **kw):
    font = F_SMALL if small else (F_BOLD if bold else F_BASE)
    return tk.Label(
        parent,
        text=text,
        bg=kw.pop("bg", CARD),
        fg=MUTED if muted else TEXT,
        font=font,
        **kw,
    )


def _readonly_key(e):
    """Cho phép di chuyển con trỏ và Ctrl+C / Ctrl+A, chặn mọi thao tác gõ."""
    if (e.state & 0x4) and e.keysym.lower() in ("c", "a"):
        return None
    if e.keysym in (
        "Left",
        "Right",
        "Up",
        "Down",
        "Home",
        "End",
        "Prior",
        "Next",
        "Shift_L",
        "Shift_R",
        "Control_L",
        "Control_R",
    ):
        return None
    return "break"


def text_area(parent, readonly=False, mono=False, height=8, wrap="word"):
    """Ô văn bản có thanh cuộn và viền focus xanh. Trả về (khung, text)."""
    box = tk.Frame(
        parent,
        bg="white",
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=PRIMARY,
    )
    txt = tk.Text(
        box,
        height=height,
        wrap=wrap,
        font=F_MONO if mono else (FONT, 10),
        relief="flat",
        bd=0,
        bg=SOFT if readonly else "white",
        fg=TEXT,
        insertbackground=TEXT,
        padx=10,
        pady=8,
        undo=not readonly,
        selectbackground="#BFDBFE",
        selectforeground=TEXT,
    )
    sby = ttk.Scrollbar(box, orient="vertical", command=txt.yview)
    txt.configure(yscrollcommand=sby.set)
    sby.pack(side="right", fill="y")
    if wrap == "none":
        sbx = ttk.Scrollbar(box, orient="horizontal", command=txt.xview)
        txt.configure(xscrollcommand=sbx.set)
        sbx.pack(side="bottom", fill="x")
    txt.pack(side="left", fill="both", expand=True)
    if readonly:
        txt.bind("<Key>", _readonly_key)
    else:
        txt.bind("<FocusIn>", lambda e: box.configure(highlightbackground=PRIMARY))
        txt.bind("<FocusOut>", lambda e: box.configure(highlightbackground=BORDER))
    txt.bind("<Control-a>", lambda e: (txt.tag_add("sel", "1.0", "end-1c"), "break")[1])
    return box, txt


def make_detail(parent):
    """Ô 'chi tiết thuật toán' có định dạng màu theo tag."""
    box, txt = text_area(parent, readonly=True, mono=True, wrap="none", height=10)
    for tag, opts in DETAIL_TAGS.items():
        txt.tag_configure(tag, **opts)
    return box, txt


def get_text(txt):
    return txt.get("1.0", "end-1c")


def set_text(txt, s):
    txt.delete("1.0", "end")
    txt.insert("1.0", s)
    txt.event_generate("<<TextUpdated>>")


def set_rich(txt, pieces):
    """Ghi nội dung có tag: pieces = [(văn_bản, tag hoặc None), ...]."""
    txt.delete("1.0", "end")
    for piece, tag in pieces:
        txt.insert("end", piece, tag) if tag else txt.insert("end", piece)
