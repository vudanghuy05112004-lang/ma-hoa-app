"""Trang giao diện cho mã hóa RSA."""

import re
import tkinter as tk

from giao_dien.thanh_phan import (
    CARD,
    DANGER,
    F_MONO,
    MUTED,
    SUCCESS,
    Outcome,
    label,
    make_entry,
)
from giao_dien.trang_co_ban import CipherPage
from thuat_toan.rsa import rsa_params
from tien_ich import CryptoError, show_char


class RsaPage(CipherPage):
    TITLE = "🔑 RSA – mã hóa khóa công khai"
    SUBTITLE = (
        "Mã hóa từng ký tự: C = M^e mod n;  giải mã: M = C^d mod n. Bản mã là dãy số nguyên "
        "cách nhau bởi khoảng trắng. (RSA 'sách giáo khoa' – chỉ dùng để học.)"
    )
    MAX_DETAIL = 300

    def build_settings(self, p):
        self.p_var, self.q_var, self.e_var = (tk.StringVar(value=v) for v in ("61", "53", "17"))
        row = tk.Frame(p, bg=CARD)
        row.pack(fill="x")
        for text, var in (
            ("Số nguyên tố p:", self.p_var),
            ("Số nguyên tố q:", self.q_var),
            ("Khóa công khai e:", self.e_var),
        ):
            f = tk.Frame(row, bg=CARD)
            f.pack(side="left", padx=(0, 16))
            label(f, text, small=True, muted=True).pack(anchor="w")
            make_entry(f, var, 16).pack(ipady=3)
            var.trace_add("write", lambda *a: self._refresh_keys())
        self.lbl_keys = tk.Label(p, text="", bg=CARD, font=F_MONO, justify="left", anchor="w", wraplength=1000)
        self.lbl_keys.pack(fill="x", pady=(8, 0))
        self._refresh_keys()

    def _refresh_keys(self):
        texts = [v.get().strip() for v in (self.p_var, self.q_var, self.e_var)]
        if any(len(t) > 30 for t in texts):
            self.lbl_keys.config(text="Số quá lớn – sẽ kiểm tra khi bấm THỰC HIỆN.", fg=MUTED)
            return
        try:
            p, q, e, n, phi, d = rsa_params(*texts)
        except CryptoError as ex:
            self.lbl_keys.config(text="✖ " + " ".join(str(ex).split()), fg=DANGER)
            return
        self.lbl_keys.config(
            text=(
                f"✔ n = {n}   φ(n) = {phi}   d = {d}\n"
                f"   KU = {{e: {e}, n: {n}}}    KR = {{d: {d}, n: {n}}}"
            ),
            fg=SUCCESS,
        )

    def hint(self, decrypt):
        return "Nhập dãy số bản mã, cách nhau bởi khoảng trắng." if decrypt else "Nhập văn bản (mã hóa từng ký tự)."

    def sample(self):
        self.p_var.set("61")
        self.q_var.set("53")
        self.e_var.set("17")
        return "HI"

    def process(self, data, decrypt):
        p, q, e, n, phi, d = rsa_params(self.p_var.get(), self.q_var.get(), self.e_var.get())
        if not data.strip():
            raise CryptoError("Vui lòng nhập nội dung văn bản.")
        notes = [("info", "RSA mã hóa từng ký tự riêng lẻ nên không an toàn thực tế; chỉ để minh họa thuật toán.")]
        detail = [
            ("BƯỚC 1: TẠO KHÓA RSA\n", "h"),
            (
                f"- Chọn 2 số nguyên tố p = {p}, q = {q}\n"
                f"- Tính n = p·q = {n}\n"
                f"- Tính φ(n) = (p−1)(q−1) = {phi}\n"
                f"- Chọn e = {e}  (1 < e < φ và gcd(e, φ) = 1)\n"
                f"- Tính d: e·d ≡ 1 (mod φ)  ⇒  d = {d}\n",
                None,
            ),
            (f">> Khóa công khai KU = {{e: {e}, n: {n}}}\n>> Khóa riêng tư  KR = {{d: {d}, n: {n}}}\n", "key"),
        ]

        if not decrypt:
            text = data.rstrip("\r\n")
            codes = [ord(c) for c in text]
            big = max(codes)
            if big >= n:
                bad = chr(big)
                raise CryptoError(
                    f"n = {n} quá nhỏ: ký tự '{bad}' có mã {big} ≥ n. Hãy chọn p, q lớn hơn "
                    f"(cần n > {big})."
                )
            cipher = [pow(m, e, n) for m in codes]
            output = " ".join(map(str, cipher))
            detail.append(("\nBƯỚC 2: MÃ HÓA  C = M^e mod n\n", "h"))
            for ch, m, c in list(zip(text, codes, cipher))[:self.MAX_DETAIL]:
                detail.append((f" Ký tự '{show_char(ch)}' (mã {m}) → C = {m}^{e} mod {n} = {c}\n", None))
            if len(text) > self.MAX_DETAIL:
                detail.append((f" … (chỉ hiển thị {self.MAX_DETAIL}/{len(text)} ký tự đầu)\n", "mut"))
            ok = f"Mã hóa RSA xong {len(text)} ký tự."
        else:
            vals = []
            for i, t in enumerate(data.split(), 1):
                if not re.fullmatch(r"[0-9]+", t):
                    raise CryptoError(
                        f"Giá trị thứ {i} ('{t[:20]}') không phải số nguyên không âm. "
                        "Bản mã RSA là dãy số cách nhau bởi khoảng trắng."
                    )
                v = int(t)
                if v >= n:
                    raise CryptoError(
                        f"Giá trị thứ {i} = {v} ≥ n = {n}: sai bản mã hoặc sai khóa "
                        "(n khác lúc mã hóa)."
                    )
                vals.append(v)
            chars, detail_lines = [], []
            for i, c in enumerate(vals, 1):
                m = pow(c, d, n)
                if m > 0x10FFFF or 0xD800 <= m <= 0xDFFF:
                    raise CryptoError(
                        f"Giá trị thứ {i} giải ra mã ký tự {m} không hợp lệ: "
                        "nhiều khả năng sai khóa (p, q, e) hoặc bản mã bị sửa."
                    )
                chars.append(chr(m))
                if i <= self.MAX_DETAIL:
                    detail_lines.append((f" C = {c} → M = {c}^{d} mod {n} = {m}  → '{show_char(chr(m))}'\n", None))
            output = "".join(chars)
            detail.append(("\nBƯỚC 2: GIẢI MÃ  M = C^d mod n\n", "h"))
            detail += detail_lines
            if len(vals) > self.MAX_DETAIL:
                detail.append((f" … (chỉ hiển thị {self.MAX_DETAIL}/{len(vals)} giá trị đầu)\n", "mut"))
            ok = f"Giải mã RSA xong {len(vals)} giá trị."
        return Outcome(output, detail, notes, ok)
