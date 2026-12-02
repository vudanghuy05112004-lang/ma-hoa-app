"""Menu chính, danh sách hệ mật mã và cửa sổ ứng dụng Tkinter."""

import tkinter as tk
from tkinter import messagebox, ttk

from giao_dien.thanh_phan import (
    ACCENT_D,
    BG,
    BORDER,
    BORDER_SOFT,
    CARD,
    F_BASE,
    F_BOLD,
    F_SMALL,
    FONT,
    MUTED,
    PRIMARY,
    PURPLE,
    SOFT,
    TEXT,
    FlatButton,
)
from giao_dien.trang.trang_caesar import CaesarPage
from giao_dien.trang.trang_chu_ky_so import SignaturePage
from giao_dien.trang.trang_des import DesPage
from giao_dien.trang.trang_diffie_hellman import DiffieHellmanPage
from giao_dien.trang.trang_hill import HillPage
from giao_dien.trang.trang_ma_hang import ColumnarPage
from giao_dien.trang.trang_playfair import PlayfairPage
from giao_dien.trang.trang_rsa import RsaPage
from giao_dien.trang.trang_vigenere import VigenerePage
from giao_dien.trang_co_ban import CipherPage

# (khóa, biểu tượng, tên, mô tả, lớp trang, nhóm)
SYSTEMS = [
    ("caesar", "🔑", "Caesar", "Dịch mỗi chữ cái đi k vị trí", CaesarPage, "Mã cổ điển"),
    ("hill", "🧮", "Hill", "Mã theo khối bằng ma trận khóa n×n", HillPage, "Mã cổ điển"),
    ("vigenere", "🗝", "Vigenère", "Cộng chữ cái với từ khóa lặp lại", VigenerePage, "Mã cổ điển"),
    ("playfair", "🔤", "Playfair", "Mã hóa từng cặp chữ bằng ma trận 5×5", PlayfairPage, "Mã cổ điển"),
    ("columnar", "🧱", "Mã hàng", "Hoán vị cột theo khóa số", ColumnarPage, "Mã cổ điển"),
    ("des", "🔐", "DES", "Mã khối 64 bit, 16 vòng Feistel", DesPage, "Mã khối"),
    ("rsa", "🔏", "RSA", "Mã hóa khóa công khai (n = p·q)", RsaPage, "Khóa công khai & trao đổi khóa"),
    (
        "rsasign",
        "✍",
        "Chữ ký số RSA",
        "Băm SHA-256 rồi ký bằng khóa bí mật",
        SignaturePage,
        "Khóa công khai & trao đổi khóa",
    ),
    ("dh", "🤝", "Diffie-Hellman", "Trao đổi khóa chung K", DiffieHellmanPage, "Khóa công khai & trao đổi khóa"),
]

GROUP_COLORS = {
    "Mã cổ điển": PRIMARY,
    "Mã khối": ACCENT_D,
    "Khóa công khai & trao đổi khóa": PURPLE,
}


class MenuCard(tk.Frame):
    """Thẻ bấm được trên menu chính với dải màu nhấn theo nhóm và hiệu ứng rê chuột."""

    def __init__(self, parent, icon, name, desc, command, shortcut, accent=PRIMARY):
        super().__init__(
            parent,
            bg=CARD,
            highlightthickness=1,
            highlightbackground=BORDER,
            cursor="hand2",
        )
        self.strip = tk.Frame(self, bg=accent, height=3)
        self.strip.pack(fill="x")

        body = tk.Frame(self, bg=CARD)
        body.pack(fill="both", expand=True)

        row = tk.Frame(body, bg=CARD)
        row.pack(fill="x", padx=14, pady=(12, 0))
        icon_box = tk.Frame(row, bg=SOFT, highlightthickness=1, highlightbackground=BORDER_SOFT)
        icon_box.pack(side="left")
        a = tk.Label(icon_box, text=icon, bg=SOFT, font=(FONT, 16), padx=6, pady=2)
        a.pack()

        b = tk.Label(row, text=name, bg=CARD, fg=TEXT, font=(FONT, 12, "bold"))
        b.pack(side="left", padx=10)

        sc_box = tk.Frame(row, bg=SOFT, highlightthickness=1, highlightbackground=BORDER_SOFT)
        sc_box.pack(side="right")
        s = tk.Label(sc_box, text=f"Ctrl+{shortcut}", bg=SOFT, fg=MUTED, font=(FONT, 8, "bold"), padx=6, pady=2)
        s.pack()

        c = tk.Label(
            body,
            text=desc,
            bg=CARD,
            fg=MUTED,
            font=F_BASE,
            anchor="w",
            justify="left",
            wraplength=260,
        )
        c.pack(fill="x", padx=14, pady=(10, 14))

        self.bg_widgets = [self, body, row, b, c]
        for w in self.bg_widgets + [self.strip, icon_box, a, sc_box, s]:
            w.bind("<Button-1>", lambda e: command())
            w.bind("<Enter>", lambda e: self._paint("#F8FAFF", accent))
            w.bind("<Leave>", lambda e: self._paint(CARD, BORDER))

    def _paint(self, bg, border):
        self.configure(highlightbackground=border)
        for w in self.bg_widgets:
            w.configure(bg=bg)


class MenuPage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)

        # Khung cuộn dọc tự động khi cửa sổ nhỏ
        canvas = tk.Canvas(self, bg=BG, highlightthickness=0, borderwidth=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=BG)
        win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win_id, width=e.width))

        def _on_wheel(e):
            if e.delta:
                canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

        canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_wheel))
        canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

        tk.Label(
            inner,
            text="🔐 Chương trình mã hóa tổng hợp",
            bg=BG,
            fg=TEXT,
            font=(FONT, 22, "bold"),
        ).pack(pady=(26, 4))
        tk.Label(
            inner,
            text="Chọn hệ mã hóa bạn muốn thực hiện. Mọi hệ đều hỗ trợ nhập văn bản hoặc mở file .txt, "
            "xem chi tiết từng bước và báo lỗi bằng tiếng Việt.",
            bg=BG,
            fg=MUTED,
            font=F_BASE,
            wraplength=820,
            justify="center",
        ).pack(pady=(0, 14))

        grid = tk.Frame(inner, bg=BG)
        grid.pack(fill="x", padx=56)
        for c in range(3):
            grid.columnconfigure(c, weight=1, uniform="m")
        row, col, last = 0, 0, None
        for i, (key, icon, name, desc, _cls, group) in enumerate(SYSTEMS, 1):
            if group != last:
                if col:
                    row, col = row + 1, 0
                grp_bar = tk.Frame(grid, bg=BG)
                grp_bar.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(14, 4))
                accent = GROUP_COLORS.get(group, PRIMARY)
                tk.Frame(grp_bar, bg=accent, width=4, height=14).pack(side="left", padx=(0, 8))
                tk.Label(grp_bar, text=group.upper(), bg=BG, fg=MUTED, font=(FONT, 9, "bold")).pack(side="left")
                row, col, last = row + 1, 0, group
            MenuCard(
                grid,
                icon,
                name,
                desc,
                lambda k=key: app.show(k),
                i,
                accent=GROUP_COLORS.get(group, PRIMARY),
            ).grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
            col += 1
            if col == 3:
                row, col = row + 1, 0

        bottom = tk.Frame(inner, bg=BG)
        bottom.pack(pady=20)
        FlatButton(bottom, "Hướng dẫn sử dụng", app.help).pack(side="left", padx=6)
        FlatButton(bottom, "Thoát", app.destroy, "dark").pack(side="left", padx=6)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.configure(bg=BG)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1180, sw - 60), min(860, sh - 80)
        self.geometry("%dx%d+%d+%d" % (w, h, (sw - w) // 2, max(0, (sh - h) // 2 - 20)))
        self.minsize(min(1000, w), min(680, h))

        st = ttk.Style(self)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        for name, bg, tab_bg in (("Main", BG, "#E2E8F0"),):
            st.configure(name + ".TNotebook", background=bg, borderwidth=0)
            st.configure(
                name + ".TNotebook.Tab",
                padding=(16, 7),
                font=F_BOLD,
                background=tab_bg,
                foreground=MUTED,
                borderwidth=0,
            )
            st.map(name + ".TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", PRIMARY)])
        st.configure("TCombobox", padding=4, fieldbackground="white")
        st.map("TCombobox", fieldbackground=[("readonly", "white")], foreground=[("readonly", TEXT)])
        self.option_add("*TCombobox*Listbox.font", F_BASE)

        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)
        self.pages, self.current = {}, None

        menubar = tk.Menu(self)
        m_file = tk.Menu(menubar, tearoff=0)
        m_file.add_command(label="Về menu chính", command=self.show_menu, accelerator="Ctrl+M")
        m_file.add_separator()
        m_file.add_command(label="Thoát", command=self.destroy)
        menubar.add_cascade(label="Tệp", menu=m_file)
        m_sys = tk.Menu(menubar, tearoff=0)
        for i, (key, icon, name, *_rest) in enumerate(SYSTEMS, 1):
            m_sys.add_command(label=f"{name}", command=lambda k=key: self.show(k), accelerator=f"Ctrl+{i}")
            self.bind(f"<Control-Key-{i}>", lambda e, k=key: self.show(k))
        menubar.add_cascade(label="Hệ mật mã", menu=m_sys)
        m_help = tk.Menu(menubar, tearoff=0)
        m_help.add_command(label="Hướng dẫn sử dụng", command=self.help)
        menubar.add_cascade(label="Trợ giúp", menu=m_help)
        self.config(menu=menubar)
        self.bind("<Control-m>", lambda e: self.show_menu())
        self.bind("<Control-Return>", lambda e: self._run_current())
        self.show_menu()

    def _build(self, name):
        if name == "menu":
            return MenuPage(self.container, self)
        cls = next(s[4] for s in SYSTEMS if s[0] == name)
        return cls(self.container, self)

    def show(self, name):
        if self.current:
            self.pages[self.current].pack_forget()
        if name not in self.pages:
            self.pages[name] = self._build(name)
        self.pages[name].pack(fill="both", expand=True)
        self.current = name
        title = "Chương trình mã hóa tổng hợp"
        if name != "menu":
            title += " – " + next(s[2] for s in SYSTEMS if s[0] == name)
        self.title(title)

    def show_menu(self):
        self.show("menu")

    def _run_current(self):
        page = self.pages.get(self.current)
        if isinstance(page, CipherPage):
            page.run()

    def help(self):
        messagebox.showinfo(
            "Hướng dẫn sử dụng",
            "Chọn hệ mã hóa ở menu chính (hoặc menu 'Hệ mật mã', phím tắt Ctrl+1 … Ctrl+9).\n"
            "Nút '← Về menu' (hoặc Ctrl+M) để quay lại.\n\n"
            "Các hệ mã Caesar, Hill, Vigenère, Playfair, Mã hàng, DES, RSA:\n"
            "  1. Chọn Mã hóa hoặc Giải mã, nhập khóa ở khung 'Cài đặt'.\n"
            "  2. Nhập văn bản vào ô bên trái hoặc bấm 'Mở file…'.\n"
            "  3. Bấm THỰC HIỆN (Ctrl+Enter). Kết quả ở ô bên phải, từng bước ở tab 'Chi tiết thuật toán'.\n"
            "  4. 'Dùng kết quả làm đầu vào' giúp thử vòng khứ hồi mã hóa → giải mã.\n\n"
            "Chữ ký số RSA: tạo khóa → ký văn bản → xác minh chữ ký.\n"
            "Diffie-Hellman: bước 1 trao đổi khóa, bước 2 dùng khóa chung K để mã hóa / giải mã.\n\n"
            "Mọi thông báo, lưu ý và lỗi hiện ở khung 'Thông báo' phía dưới mỗi trang.",
        )
