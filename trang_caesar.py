"""Trang giao diện cho mã hóa Caesar."""

import tkinter as tk

from giao_dien.thanh_phan import (
    CARD,
    F_MONO,
    TEXT,
    FlatButton,
    Outcome,
    get_text,
    label,
    make_entry,
)
from giao_dien.trang_co_ban import CipherPage
from thuat_toan.caesar import caesar, parse_int_key
from tien_ich import CryptoError, count_chars, is_az


class CaesarPage(CipherPage):
    TITLE = "🔑 Mã hóa Caesar"
    SUBTITLE = (
        "Dịch mỗi chữ cái đi k vị trí trong bảng chữ cái; chữ số, dấu câu và chữ có dấu "
        "được giữ nguyên. Mọi trường hợp đặc biệt được báo ở mục Thông báo."
    )

    def build_settings(self, p):
        self.key = tk.StringVar(value="3")
        row = tk.Frame(p, bg=CARD)
        row.pack(fill="x")
        label(row, "Khóa k:", bold=True).pack(side="left")
        ent = make_entry(row, self.key, 8)
        ent.pack(side="left", padx=8, ipady=3)
        ent.bind("<Return>", lambda e: self.run())
        label(row, "(số nguyên; được quy về 0–25)", muted=True, small=True).pack(side="left")
        alpha_box = tk.Frame(p, bg="#F8FAFC", highlightthickness=1, highlightbackground="#E2E8F0")
        alpha_box.pack(fill="x", pady=(8, 0))
        self.lbl_alpha = tk.Label(
            alpha_box, bg="#F8FAFC", fg=TEXT, font=F_MONO, justify="left", anchor="w", padx=10, pady=6
        )
        self.lbl_alpha.pack(fill="x")
        self.key.trace_add("write", lambda *a: self._update_alphabet())
        self._update_alphabet()

    def _update_alphabet(self):
        try:
            k = int(self.key.get().strip()) % 26
        except ValueError:
            self.lbl_alpha.config(text="")
            return
        plain = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        self.lbl_alpha.config(text=f"Gốc : {plain}\nMã  : {plain[k:] + plain[:k]}")

    def extra_buttons(self, bar):
        FlatButton(bar, "🔎 Thử mọi khóa", self.brute_force).pack(side="left")

    def hint(self, decrypt):
        return "C = (P + k) mod 26" if not decrypt else "P = (C − k) mod 26"

    def sample(self):
        self.key.set("3")
        return "Hello, World! Meet me at noon."

    def process(self, data, decrypt):
        k_raw = parse_int_key(self.key.get())
        if data == "":
            raise CryptoError("Văn bản đầu vào đang trống.")
        k = k_raw % 26
        notes = []
        if k_raw < 0:
            notes.append(("warn", f"Khóa âm ({k_raw}) được quy về k = {k} (mod 26)."))
        elif k_raw > 25:
            notes.append(("warn", f"Khóa {k_raw} nằm ngoài 0-25, được quy về k = {k} (mod 26)."))
        if k == 0:
            notes.append(("warn", "k ≡ 0 (mod 26): văn bản KHÔNG bị thay đổi."))
        if k == 13:
            notes.append(("info", "k = 13 (ROT13): mã hóa và giải mã cho cùng một kết quả."))
        shifted, digits, spaces, punct, accented, other = count_chars(data)
        if not data.strip():
            notes.append(("warn", "Văn bản chỉ gồm khoảng trắng / xuống dòng."))
        if shifted == 0:
            notes.append(("warn", "Không có chữ cái Latin (a-z, A-Z) nên kết quả giống hệt đầu vào."))
        if accented:
            notes.append(
                (
                    "warn",
                    f"Có {accented} chữ cái có dấu / không thuộc a-z (á, ơ, đ, ñ…). "
                    "Các ký tự này được GIỮ NGUYÊN, không bị dịch.",
                )
            )
        if other:
            notes.append(("info", f"Có {other} ký tự đặc biệt/biểu tượng (emoji, ký hiệu…) được giữ nguyên."))
        if digits:
            notes.append(("info", f"Có {digits} chữ số được giữ nguyên."))
        if punct:
            notes.append(("info", f"Có {punct} dấu câu/ký hiệu ASCII được giữ nguyên."))

        result = caesar(data, k_raw, decrypt)
        shift = (-k if decrypt else k) % 26
        plain = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        formula = "P = (C − k) mod 26" if decrypt else "C = (P + k) mod 26"
        detail = [
            (f"BẢNG ĐỔI CHỮ CÁI  ({formula},  k = {k})\n", "h"),
            (("Bản mã : " if decrypt else "Bản rõ : ") + plain + "\n", "key"),
            (("Bản rõ : " if decrypt else "Bản mã : ") + plain[shift:] + plain[:shift] + "\n\n", "key"),
            ("Từng chữ cái (tối đa 20 chữ cái đầu):\n", "sub"),
        ]
        shown = 0
        for ch in data:
            if is_az(ch) and shown < 20:
                x = ord(ch.upper()) - 65
                y = (x + shift) % 26
                detail.append(
                    (
                        f"   {ch} ({x:2d}) {'−' if decrypt else '+'} {k} = {y:2d}  →  "
                        f"{chr(y + 65) if ch.isupper() else chr(y + 97)}\n",
                        None,
                    )
                )
                shown += 1
        action = "Giải mã" if decrypt else "Mã hóa"
        ok = (
            f"{action} xong với k = {k}: đã dịch {shifted} chữ cái, giữ nguyên "
            f"{len(data) - shifted} ký tự khác (tổng {len(data)} ký tự)."
        )
        return Outcome(result, detail, notes, ok)

    def brute_force(self):
        self.clear_log()
        text = get_text(self.inp)
        if not text.strip():
            self.notify("err", "Cần có bản mã ở ô đầu vào để thử các khóa.")
            return
        if not any(c.isascii() and c.isalpha() for c in text):
            self.notify("warn", "Văn bản không có chữ cái Latin nên mọi khóa cho cùng kết quả.")
        preview = text[:2000]
        if len(text) > 2000:
            self.notify("info", "Văn bản dài: cửa sổ thử khóa chỉ hiển thị 2000 ký tự đầu.")
        win = tk.Toplevel(self)
        win.title("Thử toàn bộ 26 khóa (tấn công vét cạn)")
        win.geometry("700x520")
        box = tk.Text(win, font=F_MONO, wrap="word", padx=8, pady=8)
        box.pack(fill="both", expand=True)
        for k in range(26):
            box.insert("end", f"k = {k:2d}: {caesar(preview, k, decrypt=True)}\n\n")
        box.configure(state="disabled")
