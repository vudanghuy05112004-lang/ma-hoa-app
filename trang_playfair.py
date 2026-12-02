"""Trang giao diện cho mã hóa Playfair."""

import tkinter as tk
from tkinter import ttk

from giao_dien.thanh_phan import (
    BORDER,
    CARD,
    DANGER,
    F_BOLD,
    F_SMALL,
    MONO,
    MUTED,
    NAVY,
    SOFT,
    SUCCESS,
    TEXT,
    WARN,
    Outcome,
    label,
    make_check,
    make_entry,
)
from giao_dien.trang_co_ban import CipherPage
from thuat_toan.playfair import ALPHABET, build_matrix, normalize, playfair


class PlayfairPage(CipherPage):
    TITLE = "🔤 Mã Playfair"
    SUBTITLE = "Ma trận 5×5 dựng từ từ khóa (I và J dùng chung một ô); mã hóa theo từng cặp chữ cái."

    def build_settings(self, p):
        self.key_var = tk.StringVar(value="MONARCHY")
        self.strip_var = tk.BooleanVar(value=True)
        self.filler_var = tk.StringVar(value="X")
        left = tk.Frame(p, bg=CARD)
        left.pack(side="left", anchor="n", fill="x", expand=True)
        row = tk.Frame(left, bg=CARD)
        row.pack(fill="x")
        label(row, "Từ khóa:", bold=True).pack(side="left")
        make_entry(row, self.key_var, 22).pack(side="left", padx=10, ipady=4)
        label(row, "Ký tự chèn:", small=True, muted=True).pack(side="left", padx=(10, 4))
        ttk.Combobox(
            row,
            textvariable=self.filler_var,
            state="readonly",
            width=4,
            font=F_BOLD,
            values=list(ALPHABET),
        ).pack(side="left")
        self.lbl_key = tk.Label(left, text="", bg=CARD, font=F_SMALL, anchor="w", justify="left")
        self.lbl_key.pack(fill="x", pady=(6, 0))
        make_check(left, "Khi giải mã: tự gỡ ký tự chèn thêm", self.strip_var).pack(anchor="w", pady=(6, 0))
        label(
            left,
            "Tự bỏ dấu tiếng Việt; chỉ giữ các chữ cái A–Z. Ký tự chèn dùng khi hai chữ "
            "trong cặp giống nhau hoặc khi lẻ chữ.",
            muted=True,
            small=True,
            justify="left",
            wraplength=520,
        ).pack(anchor="w", pady=(4, 0))

        right = tk.Frame(p, bg=CARD)
        right.pack(side="right", padx=(20, 0))
        label(right, "Ma trận 5×5 (ô xanh = chữ thuộc từ khóa)", small=True, muted=True).pack(anchor="w")
        grid = tk.Frame(right, bg=BORDER, padx=1, pady=1)
        grid.pack(anchor="w", pady=(3, 0))
        self.cells = []
        for i in range(25):
            lb = tk.Label(grid, text="", width=3, font=(MONO, 11, "bold"), bg=SOFT, fg=TEXT, pady=4)
            lb.grid(row=i // 5, column=i % 5, padx=(0 if i % 5 == 0 else 1, 0), pady=(0 if i < 5 else 1, 0))
            self.cells.append(lb)
        self.key_var.trace_add("write", lambda *a: self._draw_matrix())
        self._draw_matrix()

    def _draw_matrix(self):
        key = self.key_var.get()
        letters, ignored = normalize(key)
        matrix, n_key = build_matrix(letters)
        for i, ch in enumerate(matrix):
            in_key = i < n_key
            self.cells[i].configure(text=ch, bg="#DBEAFE" if in_key else "#FFFFFF", fg="#1E40AF" if in_key else MUTED)
        if not key:
            self.lbl_key.configure(text="Hãy nhập từ khóa (VD: MONARCHY)", fg=MUTED)
        elif not letters:
            self.lbl_key.configure(text="✖ Từ khóa cần có ít nhất 1 chữ cái", fg=DANGER)
        else:
            extra = f" • bỏ {ignored} ký tự không phải chữ" if ignored else ""
            self.lbl_key.configure(text=f"✔ {n_key} chữ cái từ khóa{extra}", fg=WARN if ignored else SUCCESS)

    def hint(self, decrypt):
        if decrypt:
            return "Nhập bản mã Playfair (các chữ cái, có hoặc không có khoảng trắng)."
        return "Nhập văn bản (tiếng Việt có dấu được tự bỏ dấu). Kết quả là các cặp chữ."

    def sample(self):
        self.key_var.set("MONARCHY")
        return "Chào các bạn, hãy giữ bí mật thông điệp này!"

    def process(self, data, decrypt):
        r = playfair(data, self.key_var.get(), decrypt, self.strip_var.get(), self.filler_var.get())
        ok = (
            f"{'Giải mã' if decrypt else 'Mã hóa'} Playfair thành công – "
            f"{len(r.text.replace(' ', ''))} chữ cái."
        )
        return Outcome(r.text, r.detail, [("warn", w) for w in r.warnings], ok)
