"""Trang giao diện cho Trao đổi khóa Diffie-Hellman."""

import re
import tkinter as tk
from tkinter import filedialog, ttk

from giao_dien.thanh_phan import (
    ACCENT_D,
    BG,
    BORDER_SOFT,
    CARD,
    DANGER,
    F_BOLD,
    F_SMALL,
    FONT,
    MUTED,
    PRIMARY,
    SOFT,
    SUCCESS,
    TEXT,
    FlatButton,
    card,
    get_text,
    make_entry,
    set_text,
    text_area,
)
from giao_dien.trang_co_ban import Page
from thuat_toan.diffie_hellman import (
    dh_decrypt,
    dh_encrypt,
    dh_exchange,
    dh_random_params,
    dh_validate,
)
from tien_ich import CryptoError, fmt_num, read_text_file


class DiffieHellmanPage(Page):
    TITLE = "🤝 Trao đổi khóa Diffie-Hellman"
    SUBTITLE = (
        "Bước 1: hai bên tạo khóa bí mật chung K.  "
        "Bước 2: dùng K để mã hóa và giải mã thông điệp (mã dòng SHA-256 minh họa)."
    )

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.kA = self.kB = None
        self.nb = ttk.Notebook(self.body, style="Main.TNotebook")
        self.nb.pack(fill="both", expand=True)
        t1, t2 = tk.Frame(self.nb, bg=BG), tk.Frame(self.nb, bg=BG)
        self.nb.add(t1, text="  1. Trao đổi khóa  ")
        self.nb.add(t2, text="  2. Mã hóa thông điệp bằng K  ")
        self._build_tab1(t1)
        self._build_tab2(t2)
        for var in self.vars.values():
            var.trace_add("write", lambda *a: self.invalidate())
        self.sample(notify=False)

    def _build_tab1(self, tab):
        c1, b1 = card(tab, "Tham số", accent=PRIMARY)
        c1.pack(fill="x", pady=(10, 8))
        b1.columnconfigure(0, weight=1, uniform="f")
        b1.columnconfigure(1, weight=1, uniform="f")
        self.vars = {}
        fields = [
            ("q (số nguyên tố)", "q", "Ví dụ: 353"),
            ("α (căn nguyên thủy của q)", "a", "Điều kiện: 1 < α < q"),
            ("Khóa riêng X_A của Alice", "xa", "Điều kiện: 1 < X_A < q"),
            ("Khóa riêng X_B của Bob", "xb", "Điều kiện: 1 < X_B < q"),
        ]
        for i, (text, key, hint) in enumerate(fields):
            r, c = divmod(i, 2)
            padx = (0, 12) if c == 0 else (12, 0)
            tk.Label(b1, text=text, bg=CARD, fg=TEXT, font=F_BOLD).grid(
                row=r * 3, column=c, sticky="w", padx=padx, pady=(4 if r else 0, 0)
            )
            var = tk.StringVar()
            self.vars[key] = var
            make_entry(b1, var, 20).grid(row=r * 3 + 1, column=c, sticky="ew", padx=padx, ipady=4)
            tk.Label(b1, text=hint, bg=CARD, fg=MUTED, font=F_SMALL).grid(
                row=r * 3 + 2, column=c, sticky="w", padx=padx
            )
        bar = tk.Frame(b1, bg=CARD)
        bar.grid(row=6, column=0, columnspan=2, sticky="w", pady=(10, 0))
        FlatButton(bar, "Tính trao đổi khóa", self.compute, "primary", "big").pack(side="left")
        FlatButton(bar, "Ví dụ mẫu", self.sample).pack(side="left", padx=(10, 0))
        FlatButton(bar, "Sinh ngẫu nhiên", self.randomize).pack(side="left", padx=(6, 0))
        FlatButton(bar, "Mở file tham số...", self.open_params).pack(side="left", padx=(6, 0))

        c2, b2 = card(tab, "Kết quả", accent=ACCENT_D)
        c2.pack(fill="both", expand=True)
        tiles = tk.Frame(b2, bg=CARD)
        tiles.pack(fill="x")
        self.tiles = {}
        for i, (key, title) in enumerate([
            ("ya", "Y_A (Alice gửi Bob)"),
            ("yb", "Y_B (Bob gửi Alice)"),
            ("ka", "K của Alice"),
            ("kb", "K của Bob"),
        ]):
            tiles.columnconfigure(i, weight=1, uniform="t")
            t = tk.Frame(tiles, bg="#F1F5FE", highlightthickness=1, highlightbackground=BORDER_SOFT)
            t.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            tk.Label(t, text=title, bg="#F1F5FE", fg=MUTED, font=F_SMALL).pack(anchor="w", padx=10, pady=(8, 0))
            lb = tk.Label(t, text="—", bg="#F1F5FE", fg=PRIMARY, font=(FONT, 14, "bold"), anchor="w")
            lb.pack(anchor="w", padx=10, pady=(0, 8))
            self.tiles[key] = lb
        self.verdict = tk.Label(
            b2,
            text="Chưa tính. Nhập tham số rồi bấm 'Tính trao đổi khóa'.",
            bg=CARD,
            fg=MUTED,
            font=F_BOLD,
            anchor="w",
        )
        self.verdict.pack(fill="x", pady=(8, 6))
        box, self.result = text_area(b2, readonly=True, mono=True, height=6, wrap="none")
        box.pack(fill="both", expand=True)

    def _build_tab2(self, tab):
        self.k_info = tk.Label(tab, text="", bg=BG, font=F_BOLD, anchor="w")
        self.k_info.pack(fill="x", pady=(10, 6))
        c, b = card(tab)
        c.pack(fill="both", expand=True)
        b.columnconfigure(0, weight=1, uniform="pane")
        b.columnconfigure(1, weight=1, uniform="pane")
        b.rowconfigure(1, weight=1)
        h1 = tk.Frame(b, bg=CARD)
        h1.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 6))
        tk.Label(h1, text="Đầu vào (thông điệp hoặc bản mã hex)", bg=CARD, fg=TEXT, font=F_BOLD).pack(side="left")
        FlatButton(h1, "Xóa", lambda: set_text(self.msg_in, ""), "light", "small").pack(side="right", padx=(6, 0))
        FlatButton(h1, "Mở file...", lambda: self.open_into(self.msg_in), "dark", "small").pack(side="right")
        bi, self.msg_in = text_area(b, height=8)
        bi.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        h2 = tk.Frame(b, bg=CARD)
        h2.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=(0, 6))
        tk.Label(h2, text="Đầu ra", bg=CARD, fg=TEXT, font=F_BOLD).pack(side="left")
        FlatButton(h2, "Lưu file...", lambda: self.save_from(self.msg_out), "dark", "small").pack(side="right")
        FlatButton(h2, "Sao chép", lambda: self.copy_from(self.msg_out), "light", "small").pack(side="right", padx=6)
        bo, self.msg_out = text_area(b, readonly=True, height=8)
        bo.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        tk.Label(
            b,
            text="Mã hóa: Alice dùng K_A, kết quả là chuỗi hex. Giải mã: Bob dùng K_B để khôi phục thông điệp.",
            bg=CARD,
            fg=MUTED,
            font=F_SMALL,
            anchor="w",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))
        act = tk.Frame(tab, bg=BG)
        act.pack(fill="x", pady=(8, 0))
        FlatButton(act, "Mã hóa (Alice)", lambda: self.crypt(False), "primary", "big").pack(side="left")
        FlatButton(act, "Giải mã (Bob)", lambda: self.crypt(True), "success", "big").pack(side="left", padx=10)
        FlatButton(act, "Xóa", lambda: (set_text(self.msg_in, ""), set_text(self.msg_out, ""))).pack(side="right")
        FlatButton(
            act,
            "Dùng kết quả làm đầu vào",
            lambda: self.move_result(self.msg_out, self.msg_in),
        ).pack(side="right", padx=8)
        set_text(self.msg_in, "Xin chào Bob, đây là thông điệp bí mật!")

    def get_vars(self):
        return [self.vars[k].get() for k in ("q", "a", "xa", "xb")]

    def set_vars(self, q, a, xa, xb):
        for k, v in zip(("q", "a", "xa", "xb"), (q, a, xa, xb)):
            self.vars[k].set(str(v))

    def invalidate(self):
        """Tham số bị sửa -> khóa cũ không còn giá trị."""
        self.kA = self.kB = None
        for lb in self.tiles.values():
            lb.config(text="—")
        self.verdict.config(text="Tham số đã thay đổi. Bấm 'Tính trao đổi khóa'.", fg=MUTED)
        self.k_info.config(text="Chưa có khóa chung. Hãy trao đổi khóa ở bước 1.", fg=DANGER)

    def sample(self, notify=True):
        self.set_vars(353, 3, 97, 233)
        self.compute(quiet=not notify)

    def randomize(self):
        self.set_vars(*dh_random_params())
        self.compute()

    def compute(self, quiet=False):
        self.clear_log()
        try:
            q, a, xa, xb, warns = dh_validate(*self.get_vars())
        except CryptoError as e:
            self.invalidate()
            self.verdict.config(text="Tham số không hợp lệ.", fg=DANGER)
            set_text(self.result, "")
            self.fail("Tham số không hợp lệ", e)
            return
        ya, yb, ka, kb = dh_exchange(q, a, xa, xb)
        self.kA, self.kB = ka, kb
        for key, val in (("ya", ya), ("yb", yb), ("ka", ka), ("kb", kb)):
            self.tiles[key].config(text=fmt_num(val))
        same = ka == kb
        self.verdict.config(
            text=(
                "Hai bên cùng có khóa chung K, trao đổi khóa thành công."
                if same
                else "Hai khóa khác nhau, có lỗi!"
            ),
            fg=SUCCESS if same else DANGER,
        )
        set_text(
            self.result,
            "\n".join([
                "Tham số chung : q = %d, α = %d" % (q, a),
                "Khóa riêng    : X_A = %d (Alice), X_B = %d (Bob)" % (xa, xb),
                "Khóa công khai: Y_A = α^X_A mod q = %d^%d mod %d = %d" % (a, xa, q, ya),
                "                Y_B = α^X_B mod q = %d^%d mod %d = %d" % (a, xb, q, yb),
                "Khóa chung    : Alice: K = Y_B^X_A mod q = %d^%d mod %d = %d" % (yb, xa, q, ka),
                "                Bob  : K = Y_A^X_B mod q = %d^%d mod %d = %d" % (ya, xb, q, kb),
            ]),
        )
        self.k_info.config(text="Khóa chung K = %s (Alice và Bob đều có)" % fmt_num(ka, 40), fg=SUCCESS)
        if quiet:
            return
        self.notify("ok", "Trao đổi khóa xong, K = %s." % fmt_num(ka, 40))
        for w in warns:
            self.notify("warn", w)

    def open_params(self):
        path = filedialog.askopenfilename(
            title="Chọn file tham số (mỗi dòng dạng q=353)",
            filetypes=[("Văn bản", "*.txt"), ("Tất cả", "*.*")],
        )
        if not path:
            return
        try:
            content, _ = read_text_file(path)
        except CryptoError as e:
            self.fail("Không đọc được file", e)
            return
        alias = {"q": "q", "alpha": "a", "α": "a", "a": "a", "xa": "xa", "x_a": "xa", "xb": "xb", "x_b": "xb"}
        found = {}
        for line in content.splitlines():
            m = re.fullmatch(r"\s*([A-Za-zα_]+)\s*[=:]\s*(\S+)\s*", line)
            if m and m.group(1).lower() in alias:
                found[alias[m.group(1).lower()]] = m.group(2)
        if not found:
            self.fail(
                "Sai định dạng",
                "Không tìm thấy tham số nào. Mỗi dòng cần có dạng:\nq=353\nalpha=3\nxa=97\nxb=233",
            )
            return
        for k, val in found.items():
            self.vars[k].set(val)
        missing = [k for k in ("q", "a", "xa", "xb") if k not in found]
        self.clear_log()
        if missing:
            self.notify("warn", "File thiếu tham số: " + ", ".join(missing) + ". Hãy nhập bổ sung.")
        else:
            self.notify("ok", "Đã nạp tham số từ file. Bấm 'Tính trao đổi khóa'.")

    def crypt(self, decrypt):
        self.clear_log()
        if self.kA is None or self.kB is None:
            self.nb.select(0)
            self.fail("Chưa có khóa chung", "Hãy trao đổi khóa ở bước 1 (với tham số hợp lệ) trước.")
            return
        try:
            res = dh_decrypt(get_text(self.msg_in), self.kB) if decrypt else dh_encrypt(get_text(self.msg_in), self.kA)
        except CryptoError as e:
            self.fail("Không thể " + ("giải mã" if decrypt else "mã hóa"), e)
            return
        set_text(self.msg_out, res)
        self.notify("ok", "Giải mã xong." if decrypt else "Mã hóa xong (kết quả dạng hex).")
