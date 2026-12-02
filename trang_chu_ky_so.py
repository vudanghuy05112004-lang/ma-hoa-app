"""Trang giao diện cho Chữ ký số RSA + SHA-256."""

import re
import tkinter as tk
from tkinter import messagebox

from giao_dien.thanh_phan import (
    ACCENT_D,
    BORDER,
    CARD,
    F_BOLD,
    F_SMALL,
    PRIMARY,
    SUCCESS,
    TEXT,
    FlatButton,
    card,
    get_text,
    label,
    make_entry,
    text_area,
)
from giao_dien.trang_co_ban import Page
from thuat_toan.chu_ky_so_rsa import choose_e, random_prime, sha256_int
from tien_ich import CryptoError, is_prime


class SignaturePage(Page):
    TITLE = "✍ Chữ ký số RSA + SHA-256"
    SUBTITLE = (
        "Tạo cặp khóa → ký: S = H(M)^d mod n → xác minh: S^e mod n so với H(M) mod n. "
        "Đây là RSA 'sách giáo khoa' trên giá trị băm, KHÔNG phải RSA-PSS dùng trong thực tế."
    )

    def __init__(self, parent, app):
        super().__init__(parent, app)
        v = lambda: tk.StringVar()
        self.p_var, self.q_var, self.n_var, self.phi_var = v(), v(), v(), v()
        self.e_var, self.d_var, self.public_var, self.private_var = v(), v(), v(), v()
        self.sign_hash_var, self.signature_var = v(), v()
        self.verify_hash_var, self.verify_signature_var, self.recovered_var = v(), v(), v()
        self.keys = None

        body = self.body
        body.columnconfigure(0, weight=0)
        body.columnconfigure(1, weight=1, uniform="c")
        body.columnconfigure(2, weight=1, uniform="c")
        body.rowconfigure(0, weight=1)

        # --- 1. tạo khóa
        c1, b1 = card(body, "1. Tạo cặp khóa", accent=PRIMARY)
        c1.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self._field(b1, "Số nguyên tố bí mật p =", self.p_var)
        self._field(b1, "Số nguyên tố bí mật q =", self.q_var)
        bt = tk.Frame(b1, bg=CARD)
        bt.pack(fill="x", pady=6)
        FlatButton(bt, "🎲 Ngẫu nhiên", self.generate_primes, "light", "small").pack(side="left", padx=(0, 6))
        FlatButton(bt, "Tính toán", self.calculate_keys, "primary", "small").pack(side="left")
        tk.Frame(b1, bg=BORDER, height=1).pack(fill="x", pady=6)
        for text, var in (
            ("Modulus n =", self.n_var),
            ("φ(n) =", self.phi_var),
            ("Số mũ công khai e =", self.e_var),
            ("Số mũ bí mật d =", self.d_var),
            ("Khóa public (n, e) =", self.public_var),
            ("Khóa private (n, d) =", self.private_var),
        ):
            self._field(b1, text, var, readonly=True)
        label(
            b1,
            "p, q phải là số nguyên tố khác nhau. e được chọn tự động.",
            muted=True,
            small=True,
            justify="left",
            wraplength=250,
        ).pack(anchor="w", pady=(8, 0))

        # --- 2. ký
        c2, b2 = card(body, "2. Ký số văn bản", accent=ACCENT_D)
        c2.grid(row=0, column=1, sticky="nsew", padx=4)
        self._pane(b2, "Dữ liệu gốc:", lambda: self.open_into(self.sign_text))
        bx, self.sign_text = text_area(b2, height=6)
        bx.pack(fill="both", expand=True, pady=(3, 6))
        FlatButton(b2, "KÝ SỐ", self.sign_message, "success").pack(anchor="e", pady=3)
        self._field(b2, "Kết quả băm (SHA-256)", self.sign_hash_var, readonly=True)
        self._field(b2, "Chữ ký số", self.signature_var, readonly=True)
        FlatButton(b2, "📄 Copy chữ ký", self.copy_signature, "light", "small").pack(anchor="e", pady=6)

        # --- 3. xác minh
        c3, b3 = card(body, "3. Xác minh chữ ký", accent=SUCCESS)
        c3.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        self._pane(b3, "Dữ liệu cần xác minh:", lambda: self.open_into(self.verify_text))
        bv, self.verify_text = text_area(b3, height=6)
        bv.pack(fill="both", expand=True, pady=(3, 6))
        FlatButton(b3, "BĂM", self.hash_verify_text, "light", "small").pack(anchor="e", pady=(0, 3))
        self._field(b3, "Kết quả băm (SHA-256)", self.verify_hash_var, readonly=True)
        self._field(b3, "Chữ ký số", self.verify_signature_var)
        br = tk.Frame(b3, bg=CARD)
        br.pack(anchor="e", pady=6)
        FlatButton(br, "Dán chữ ký vừa tạo", self.paste_signature, "light", "small").pack(side="left", padx=(0, 6))
        FlatButton(br, "XÁC MINH", self.verify_message, "primary", "small").pack(side="left")
        self._field(b3, "Giá trị S^e mod n sau khi kiểm tra", self.recovered_var, readonly=True)

        FlatButton(self.body, "⟲ Làm mới tất cả", self.reset, "light", "small").grid(
            row=1, column=0, columnspan=3, sticky="e", pady=(8, 0)
        )
        self.notify("info", "Sẵn sàng. Hãy tạo cặp khóa RSA (nhập p, q hoặc bấm 'Ngẫu nhiên' rồi 'Tính toán').")

    @staticmethod
    def _field(parent, text, var, readonly=False):
        tk.Label(parent, text=text, bg=CARD, fg=TEXT, font=F_SMALL, anchor="w").pack(anchor="w", pady=(5, 0))
        e = make_entry(parent, var, 30)
        e.pack(fill="x", ipady=3, pady=(2, 0))
        if readonly:
            e.config(state="readonly", readonlybackground="#F3F5F9")
        return e

    @staticmethod
    def _pane(parent, text, open_cmd):
        row = tk.Frame(parent, bg=CARD)
        row.pack(fill="x")
        tk.Label(row, text=text, bg=CARD, fg=TEXT, font=F_BOLD).pack(side="left")
        FlatButton(row, "📂 Tải file", open_cmd, "dark", "small").pack(side="right")

    # ---- khóa
    def generate_primes(self):
        p, q = random_prime(), random_prime()
        while q == p:
            q = random_prime()
        self.p_var.set(str(p))
        self.q_var.set(str(q))
        self.clear_log()
        self.notify("ok", "Đã tạo ngẫu nhiên hai số nguyên tố p, q khác nhau. Hãy bấm 'Tính toán'.")

    def clear_key_outputs(self):
        for var in (self.n_var, self.phi_var, self.e_var, self.d_var, self.public_var, self.private_var):
            var.set("")

    def calculate_keys(self):
        self.clear_log()
        try:
            p_text, q_text = self.p_var.get().strip(), self.q_var.get().strip()
            if not p_text or not q_text:
                raise CryptoError("Vui lòng nhập đầy đủ p và q.")
            if not p_text.isdigit() or not q_text.isdigit():
                raise CryptoError("p và q chỉ được chứa chữ số, không nhập chữ hoặc ký tự đặc biệt.")
            p, q = int(p_text), int(q_text)
            if p == q:
                raise CryptoError("p và q bị trùng nhau. Hãy nhập hai số nguyên tố khác nhau.")
            if not is_prime(p):
                raise CryptoError(f"p = {p} không phải số nguyên tố.")
            if not is_prime(q):
                raise CryptoError(f"q = {q} không phải số nguyên tố.")
            n, phi = p * q, (p - 1) * (q - 1)
            e = choose_e(phi)
            d = pow(e, -1, phi)
        except CryptoError as exc:
            self.keys = None
            self.clear_key_outputs()
            self.fail("Dữ liệu không hợp lệ", exc)
            return
        self.keys = (p, q, n, phi, e, d)
        self.n_var.set(str(n))
        self.phi_var.set(str(phi))
        self.e_var.set(str(e))
        self.d_var.set(str(d))
        self.public_var.set(f"({n}, {e})")
        self.private_var.set(f"({n}, {d})")
        self.signature_var.set("")
        self.verify_signature_var.set("")
        self.notify("ok", f"Tạo khóa thành công: n = {n}, φ(n) = {phi}, e = {e}, d = {d}.")
        if n.bit_length() < 256:
            self.notify(
                "warn",
                f"n chỉ có {n.bit_length()} bit, nhỏ hơn SHA-256 (256 bit): giá trị băm bị "
                "rút gọn mod n. Chỉ phù hợp để minh họa; thực tế cần n ≥ 2048 bit.",
            )

    # ---- ký / xác minh
    def sign_message(self):
        self.clear_log()
        if self.keys is None:
            self.notify("warn", "Chưa có khóa. Hãy nhập p, q và bấm 'Tính toán' trước.")
            return
        message = get_text(self.sign_text).rstrip("\r\n")
        if not message.strip():
            self.notify("err", "Văn bản cần ký đang để trống.")
            return
        _, _, n, _, _, d = self.keys
        digest_int, digest_hex = sha256_int(message)
        signature = pow(digest_int % n, d, n)
        self.sign_hash_var.set(digest_hex)
        self.signature_var.set(str(signature))
        self.notify("ok", "Ký số thành công: văn bản đã được băm SHA-256 và ký bằng khóa bí mật.")

    def hash_verify_text(self):
        self.clear_log()
        message = get_text(self.verify_text).rstrip("\r\n")
        if not message.strip():
            self.verify_hash_var.set("")
            self.notify("err", "Hãy nhập dữ liệu cần băm.")
            return
        self.verify_hash_var.set(sha256_int(message)[1])
        self.notify("ok", "Đã tính giá trị băm SHA-256 của dữ liệu cần xác minh.")

    def copy_signature(self):
        value = self.signature_var.get().strip()
        if not value:
            self.notify("warn", "Chưa có chữ ký. Hãy ký văn bản trước khi sao chép.")
            return
        self.clipboard_clear()
        self.clipboard_append(value)
        self.notify("ok", "Đã sao chép chữ ký số vào clipboard.")

    def paste_signature(self):
        value = self.signature_var.get().strip()
        if not value:
            self.notify("warn", "Chưa có chữ ký nào được tạo.")
            return
        self.verify_signature_var.set(value)
        self.notify("info", "Đã điền chữ ký vừa tạo vào ô xác minh.")

    def verify_message(self):
        self.clear_log()
        if self.keys is None:
            self.notify("warn", "Hãy tạo cặp khóa RSA trước khi xác minh.")
            return
        message = get_text(self.verify_text).rstrip("\r\n")
        sig_text = self.verify_signature_var.get().strip()
        if not message.strip():
            self.notify("err", "Dữ liệu cần xác minh đang để trống.")
            return
        if not sig_text:
            self.notify("err", "Vui lòng nhập chữ ký số.")
            return
        if not re.fullmatch(r"[0-9]+", sig_text):
            self.notify("err", "Chữ ký phải là một số nguyên không âm.")
            return
        n, e = self.keys[2], self.keys[4]
        signature = int(sig_text)
        if signature >= n:
            self.recovered_var.set("Không hợp lệ")
            self.fail("Chữ ký không hợp lệ", f"Chữ ký phải nhỏ hơn n = {n}.")
            return
        digest_int, digest_hex = sha256_int(message)
        recovered = pow(signature, e, n)
        self.verify_hash_var.set(digest_hex)
        self.recovered_var.set(str(recovered))
        if recovered == digest_int % n:
            self.notify("ok", "XÁC MINH THÀNH CÔNG: CHỮ KÝ HỢP LỆ.")
            messagebox.showinfo(
                "Xác minh thành công",
                "CHỮ KÝ HỢP LỆ!\nVăn bản khớp với chữ ký và cặp khóa đang dùng.",
            )
        else:
            self.notify("err", "XÁC MINH THẤT BẠI: CHỮ KÝ KHÔNG HỢP LỆ.")
            messagebox.showerror(
                "Xác minh thất bại",
                "CHỮ KÝ KHÔNG HỢP LỆ!\nVăn bản có thể đã bị sửa đổi, chữ ký sai, "
                "hoặc dùng sai cặp khóa.",
            )

    def reset(self):
        for w in (self.sign_text, self.verify_text):
            w.delete("1.0", "end")
        for var in (
            self.p_var,
            self.q_var,
            self.n_var,
            self.phi_var,
            self.e_var,
            self.d_var,
            self.public_var,
            self.private_var,
            self.sign_hash_var,
            self.signature_var,
            self.verify_hash_var,
            self.verify_signature_var,
            self.recovered_var,
        ):
            var.set("")
        self.keys = None
        self.clear_log()
        self.notify("info", "Đã làm mới chương trình. Hãy tạo cặp khóa mới.")
