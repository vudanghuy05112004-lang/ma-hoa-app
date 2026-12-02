"""Trang giao diện cho mã hóa DES."""

import re
import secrets
import tkinter as tk
from tkinter import messagebox, ttk

from giao_dien.thanh_phan import (
    ACCENT_D,
    CARD,
    DANGER,
    F_BASE,
    F_SMALL,
    MUTED,
    SUCCESS,
    Outcome,
    label,
    make_check,
    make_entry,
)
from giao_dien.trang_co_ban import CipherPage
from thuat_toan.des import (
    des_trace,
    is_weak_key,
    parse_des_key,
    process_hex,
    process_text,
)
from tien_ich import CryptoError


class DesPage(CipherPage):
    TITLE = "🔐 DES – Data Encryption Standard"
    SUBTITLE = "Mã khối 64 bit, khóa 64 bit (56 bit hiệu dụng), 16 vòng Feistel, chế độ ECB."
    KEY_FORMATS = ["Hex – 16 ký tự (64 bit)", "Văn bản – 8 ký tự ASCII"]
    DATA_FORMATS = ["Văn bản UTF-8 (đệm PKCS#7)", "Hex – khối 64 bit (không đệm)"]
    SAMPLE_KEY, SAMPLE_MSG, SAMPLE_OUT = "133457799BBCDFF1", "0123456789ABCDEF", "85E813540F0AB405"
    MAX_CHARS = 200_000          # DES viết bằng Python thuần nên giới hạn để giao diện không bị treo

    def build_settings(self, p):
        self.key_var = tk.StringVar()
        self.trace_on = tk.BooleanVar(value=True)
        p.columnconfigure(1, weight=1)
        label(p, "Định dạng khóa", small=True, muted=True).grid(row=0, column=0, sticky="w")
        self.cb_key = ttk.Combobox(p, state="readonly", font=F_BASE, values=self.KEY_FORMATS, width=26)
        self.cb_key.current(0)
        self.cb_key.grid(row=1, column=0, sticky="w", pady=(2, 0))
        self.cb_key.bind("<<ComboboxSelected>>", lambda e: self._check_key())
        label(p, "Khóa K", small=True, muted=True).grid(row=0, column=1, sticky="w", padx=(14, 0))
        make_entry(p, self.key_var, 24).grid(row=1, column=1, sticky="ew", padx=(14, 0), ipady=4)
        label(p, "Định dạng dữ liệu", small=True, muted=True).grid(row=0, column=2, sticky="w", padx=(14, 0))
        self.cb_data = ttk.Combobox(p, state="readonly", font=F_BASE, values=self.DATA_FORMATS, width=30)
        self.cb_data.current(0)
        self.cb_data.grid(row=1, column=2, sticky="w", padx=(14, 0), pady=(2, 0))
        self.cb_data.bind("<<ComboboxSelected>>", lambda e: self._mode_changed())

        row = tk.Frame(p, bg=CARD)
        row.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(4, 0))
        self.lbl_count = tk.Label(row, text="", font=F_SMALL, bg=CARD)
        self.lbl_count.pack(side="left")
        link = tk.Label(row, text="🎲 Sinh khóa ngẫu nhiên", font=F_SMALL, bg=CARD, fg=ACCENT_D, cursor="hand2")
        link.pack(side="left", padx=16)
        link.bind("<Button-1>", lambda e: self._random_key())
        make_check(row, "Ghi chi tiết 16 vòng (cho khối đầu tiên)", self.trace_on).pack(side="right")
        self.key_var.trace_add("write", lambda *a: self._check_key())
        self._check_key()

    def _key_format(self):
        return "hex" if self.cb_key.current() == 0 else "text"

    def _hex_mode(self):
        return self.cb_data.current() == 1

    def _check_key(self):
        key = self.key_var.get()
        if self._key_format() == "hex":
            s = re.sub(r"\s+", "", key)
            ok = len(s) == 16 and re.fullmatch(r"[0-9A-Fa-f]+", s) is not None
            msg = f"{len(s)}/16 ký tự hex" + ("  – có ký tự không hợp lệ" if re.search(r"[^0-9A-Fa-f]", s) else "")
        else:
            ok = len(key) == 8 and key.isascii()
            msg = f"{len(key)}/8 ký tự" + ("  – chỉ ASCII" if not key.isascii() else "")
        if not key:
            self.lbl_count.configure(text="Chưa nhập khóa", fg=MUTED)
        else:
            self.lbl_count.configure(text=("✔ " if ok else "✖ ") + msg, fg=SUCCESS if ok else DANGER)

    def _random_key(self):
        if self._key_format() == "hex":
            self.key_var.set(secrets.token_hex(8).upper())
        else:
            alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"
            self.key_var.set("".join(secrets.choice(alphabet) for _ in range(8)))
        self.notify("info", "Đã sinh khóa ngẫu nhiên. Hãy ghi nhớ / lưu khóa để giải mã sau này.")

    def hint(self, decrypt):
        if self._hex_mode():
            return "Nhập chuỗi hex, độ dài là bội của 16 ký tự (VD: 0123456789ABCDEF)."
        if decrypt:
            return "Nhập bản mã dạng hex (đúng như kết quả khi mã hóa)."
        return "Nhập văn bản bất kỳ (hỗ trợ tiếng Việt). Kết quả là bản mã dạng hex."

    def sample(self):
        self.cb_key.current(0)
        self.cb_data.current(1)
        self.key_var.set(self.SAMPLE_KEY)
        self._check_key()
        self.notify(
            "info",
            f"Đã nạp ví dụ trong bài giảng: M = {self.SAMPLE_MSG}, K = {self.SAMPLE_KEY} "
            f"→ bản mã mong đợi {self.SAMPLE_OUT}.",
        )
        return self.SAMPLE_MSG

    def process(self, data, decrypt):
        key = parse_des_key(self.key_var.get(), self._key_format())
        if not data.strip():
            raise CryptoError("Chưa có dữ liệu đầu vào.\nHãy nhập nội dung hoặc mở một file .txt.")
        if len(data) > self.MAX_CHARS:
            raise CryptoError(
                f"Dữ liệu quá dài ({len(data):,} ký tự). Giới hạn của bản minh họa là "
                f"{self.MAX_CHARS:,} ký tự để giao diện không bị treo."
            )
        if is_weak_key(key) and not messagebox.askokcancel(
            "Cảnh báo: khóa yếu",
            "Khóa này là KHÓA YẾU / BÁN YẾU của DES (mã hóa hai lần có thể trả lại bản rõ).\n"
            "Chỉ nên dùng để thử nghiệm. Vẫn tiếp tục?",
        ):
            return None
        hex_mode = self._hex_mode()
        output, first_block, n_blocks = (process_hex if hex_mode else process_text)(data, key, decrypt)

        detail = [
            (
                f"Tổng số khối 64 bit: {n_blocks}  –  bên dưới là chi tiết khối đầu tiên "
                "(chế độ ECB: các khối độc lập nhau).\n\n",
                "mut",
            )
        ]
        if self.trace_on.get():
            detail += des_trace(int.from_bytes(first_block, "big"), key, decrypt)
        else:
            detail.append(("Tính năng ghi chi tiết đang tắt (bật ở ô cài đặt phía trên).\n", "mut"))
        ok = (
            f"{'Giải mã' if decrypt else 'Mã hóa'} DES thành công – {n_blocks} khối 64 bit, "
            f"{len(output):,} ký tự kết quả."
        )
        if (
            hex_mode
            and not decrypt
            and n_blocks == 1
            and key == int(self.SAMPLE_KEY, 16)
            and output == self.SAMPLE_OUT
            and first_block == bytes.fromhex(self.SAMPLE_MSG)
        ):
            ok = f"Thành công – KẾT QUẢ KHỚP với ví dụ trong bài giảng: {self.SAMPLE_OUT} ✔"
        return Outcome(output, detail, [], ok)
