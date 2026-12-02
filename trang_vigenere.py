"""Trang giao diện cho mã hóa Vigenère."""

import tkinter as tk

from giao_dien.thanh_phan import (
    BORDER,
    CARD,
    DANGER,
    F_SMALL,
    MUTED,
    SUCCESS,
    Outcome,
    label,
    make_check,
    make_entry,
)
from giao_dien.trang_co_ban import CipherPage
from thuat_toan.vigenere import (
    format_vigenere_steps,
    vigenere_check_key,
    vigenere_process,
)
from tien_ich import CryptoError


class VigenerePage(CipherPage):
    TITLE = "🗝 Mã Vigenère"
    SUBTITLE = "Mã hóa và giải mã văn bản bằng một từ khóa lặp lại (cộng/trừ từng chữ cái trên Z26)."

    def build_settings(self, p):
        self.key_var = tk.StringVar(value="CIPHER")
        self.keep_var = tk.BooleanVar(value=True)
        self.acc_var = tk.BooleanVar(value=True)
        row = tk.Frame(p, bg=CARD)
        row.pack(fill="x")
        label(row, "Từ khóa:", bold=True).pack(side="left")
        self.key_entry = make_entry(row, self.key_var, 22)
        self.key_entry.pack(side="left", padx=10, ipady=4)
        self.key_hint = tk.Label(row, text="", bg=CARD, font=F_SMALL)
        self.key_hint.pack(side="left")
        make_check(p, "Giữ nguyên chữ hoa/thường, khoảng trắng, dấu câu", self.keep_var).pack(anchor="w", pady=(8, 0))
        make_check(p, "Bỏ dấu tiếng Việt trước khi mã hóa", self.acc_var).pack(anchor="w")
        self.key_var.trace_add("write", lambda *a: self.check_key())
        self.check_key()

    def check_key(self):
        k = self.key_var.get()
        if k.strip() == "":
            text, color, border = "Nhập từ khóa gồm các chữ cái A-Z", MUTED, BORDER
        else:
            try:
                text, color, border = "Từ khóa hợp lệ (d = %d)" % len(vigenere_check_key(k)), SUCCESS, BORDER
            except CryptoError:
                text, color, border = (
                    "Chỉ dùng chữ cái A-Z (không số, khoảng trắng, ký tự đặc biệt)",
                    DANGER,
                    DANGER,
                )
        self.key_hint.config(text=text, fg=color)
        self.key_entry.config(highlightbackground=border)

    def hint(self, decrypt):
        return "x = (y − k) mod 26" if decrypt else "y = (x + k) mod 26"

    def sample(self):
        self.key_var.set("CIPHER")
        return "meet me at sunset"

    def process(self, data, decrypt):
        result, steps, warns = vigenere_process(
            data,
            self.key_var.get(),
            decrypt,
            self.keep_var.get(),
            self.acc_var.get(),
        )
        detail = [("BẢNG TÍNH TỪNG BƯỚC (Z26)\n", "h"), (format_vigenere_steps(steps, decrypt) + "\n", None)]
        name = "Giải mã" if decrypt else "Mã hóa"
        ok = "%s xong %d chữ cái với từ khóa %s." % (name, len(steps), vigenere_check_key(self.key_var.get()))
        return Outcome(result, detail, [("warn", w) for w in warns], ok)
