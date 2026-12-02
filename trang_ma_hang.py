"""Trang giao diện cho Mã hàng (hoán vị cột)."""

import tkinter as tk

from giao_dien.thanh_phan import (
    CARD,
    DANGER,
    F_SMALL,
    MUTED,
    SUCCESS,
    WARN,
    Outcome,
    label,
    make_entry,
)
from giao_dien.trang_co_ban import CipherPage
from thuat_toan.ma_hang import columnar, parse_columnar_key
from tien_ich import CryptoError


class ColumnarPage(CipherPage):
    TITLE = "🧱 Mã hàng (hoán vị cột)"
    SUBTITLE = (
        "Viết bản rõ theo từng hàng vào bảng có m cột (m = số phần tử của khóa), rồi đọc các "
        "cột theo thứ tự số khóa tăng dần."
    )

    def build_settings(self, p):
        self.key_var = tk.StringVar(value="3, 6, 2, 1, 5, 4")
        row = tk.Frame(p, bg=CARD)
        row.pack(fill="x")
        label(row, "Khóa K (dãy số cách nhau bởi dấu phẩy):", bold=True).pack(side="left")
        ent = make_entry(row, self.key_var, 26)
        ent.pack(side="left", padx=10, ipady=4)
        ent.bind("<Return>", lambda e: self.run())
        self.key_hint = tk.Label(row, text="", bg=CARD, font=F_SMALL)
        self.key_hint.pack(side="left")
        self.key_var.trace_add("write", lambda *a: self._check_key())
        self._check_key()

    def _check_key(self):
        try:
            key = parse_columnar_key(self.key_var.get())
        except CryptoError as e:
            msg = str(e).split(".")[0]
            self.key_hint.config(text="✖ " + msg, fg=DANGER if self.key_var.get().strip() else MUTED)
            return
        if len(set(key)) < len(key):
            self.key_hint.config(text=f"⚠ {len(key)} cột, có số khóa trùng nhau", fg=WARN)
        else:
            self.key_hint.config(text=f"✔ {len(key)} cột", fg=SUCCESS)

    def hint(self, decrypt):
        return "Giữ nguyên mọi ký tự (kể cả khoảng trắng và tiếng Việt)."

    def sample(self):
        self.key_var.set("3, 6, 2, 1, 5, 4")
        return "ATTACK POSTPONED UNTIL TWO AM"

    def process(self, data, decrypt):
        text = data.rstrip("\n")
        if not text:
            raise CryptoError("Chưa nhập văn bản!")
        key = parse_columnar_key(self.key_var.get())
        notes = []
        if len(set(key)) < len(key):
            notes.append(
                (
                    "warn",
                    "Khóa có số trùng nhau: các cột trùng được xếp theo thứ tự cột "
                    "(trái → phải) để mã hóa và giải mã luôn khớp nhau.",
                )
            )
        if len(key) > len(text):
            notes.append(
                (
                    "info",
                    f"Khóa có {len(key)} cột nhiều hơn số ký tự ({len(text)}): "
                    "một số cột sẽ trống.",
                )
            )
        result, detail = columnar(text, key, decrypt)
        ok = f"{'Giải mã' if decrypt else 'Mã hóa'} xong {len(text)} ký tự với {len(key)} cột."
        return Outcome(result, detail, notes, ok)
