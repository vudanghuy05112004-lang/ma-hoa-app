"""Trang giao diện cho mã hóa Hill."""

import random
import tkinter as tk
from tkinter import ttk

from giao_dien.thanh_phan import (
    BORDER,
    CARD,
    F_MONO,
    FONT,
    PRIMARY,
    FlatButton,
    Outcome,
    label,
    make_check,
    make_entry,
)
from giao_dien.trang_co_ban import CipherPage
from thuat_toan.hill import (
    MAX_N,
    MOD,
    PAD_CHAR,
    check_invertible,
    det_mod26,
    hill,
    identity,
    inverse_mod,
    random_key,
)
from tien_ich import CryptoError, count_chars


class HillPage(CipherPage):
    TITLE = "🧮 Mã hóa Hill"
    SUBTITLE = (
        f"Mã hóa theo khối n chữ cái bằng ma trận khóa n×n (n = 2…{MAX_N}) trên Z26, "
        "A=0 … Z=25;  mã hóa C = K·P,  giải mã P = K⁻¹·C (mod 26)."
    )
    DEFAULTS = {2: [[3, 3], [2, 5]], 3: [[6, 24, 1], [13, 16, 10], [20, 17, 15]]}

    def build_settings(self, p):
        self.size = tk.StringVar(value="2")
        self.keep = tk.BooleanVar(value=True)
        self.word = tk.StringVar()
        self.cells = []
        self._rng = random.Random(2024)

        top = tk.Frame(p, bg=CARD)
        top.pack(fill="x")
        label(top, f"Cỡ ma trận n (2-{MAX_N}):", bold=True).pack(side="left")
        sp = ttk.Spinbox(
            top,
            from_=2,
            to=MAX_N,
            width=4,
            textvariable=self.size,
            command=self.on_size_change,
            justify="center",
        )
        sp.pack(side="left", padx=8)
        sp.bind("<Return>", lambda e: self.on_size_change())
        sp.bind("<FocusOut>", lambda e: self.on_size_change())
        make_check(top, "Giữ nguyên ký tự không phải chữ cái", self.keep).pack(side="left", padx=(24, 0))

        kf = tk.Frame(p, bg=CARD)
        kf.pack(fill="x", pady=(8, 0))
        left = tk.Frame(kf, bg=CARD)
        left.pack(side="left", anchor="n")
        label(left, "Ma trận khóa K", bold=True).pack(anchor="w")
        box = tk.Frame(left, bg=CARD)
        box.pack(anchor="w")
        self.canvas = tk.Canvas(box, highlightthickness=0, background=CARD, width=100, height=60)
        self.vsb = ttk.Scrollbar(box, orient="vertical", command=self.canvas.yview)
        self.hsb = ttk.Scrollbar(box, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.vsb.set, xscrollcommand=self.hsb.set)
        self.canvas.grid(row=0, column=0)
        self.vsb.grid(row=0, column=1, sticky="ns")
        self.hsb.grid(row=1, column=0, sticky="ew")
        self.grid_frame = tk.Frame(self.canvas, bg=CARD)
        self.canvas.create_window((0, 0), window=self.grid_frame, anchor="nw")

        wf = tk.Frame(left, bg=CARD)
        wf.pack(fill="x", pady=(6, 0))
        label(wf, "Hoặc khóa bằng chữ:", small=True).pack(side="left")
        we = make_entry(wf, self.word, 18)
        we.pack(side="left", padx=4, ipady=2)
        we.bind("<Return>", lambda e: self.apply_word())
        FlatButton(wf, "Áp dụng", self.apply_word, "light", "small").pack(side="left")
        bf = tk.Frame(left, bg=CARD)
        bf.pack(fill="x", pady=(6, 0))
        FlatButton(bf, "🎲 Khóa ngẫu nhiên", self.random_key_ui, "light", "small").pack(side="left")
        FlatButton(bf, "🔍 Kiểm tra khóa", self.check_key_ui, "light", "small").pack(side="left", padx=6)

        infof = tk.Frame(kf, bg=CARD)
        infof.pack(side="left", padx=(24, 0), anchor="n", fill="x", expand=True)
        label(infof, "Định thức và ma trận nghịch đảo", bold=True).pack(anchor="w")
        self.key_info = tk.Text(
            infof,
            width=44,
            height=8,
            font=F_MONO,
            wrap="none",
            state="disabled",
            relief="flat",
            background=CARD,
            padx=4,
            pady=2,
        )
        self.key_info.pack(anchor="w", fill="x")
        self.key_info.tag_configure("good", foreground="#2E7D32")
        self.key_info.tag_configure("bad", foreground="#C62828")
        self.build_grid(2, self.DEFAULTS[2])

    # ---- ma trận khóa
    def build_grid(self, n, values=None):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        self.cells = []
        for i in range(n):
            row = []
            for j in range(n):
                v = tk.StringVar(value=str(values[i][j]) if values else "0")
                tk.Entry(
                    self.grid_frame,
                    textvariable=v,
                    width=4,
                    justify="center",
                    font=(FONT, 10),
                    relief="flat",
                    highlightthickness=1,
                    highlightbackground=BORDER,
                    highlightcolor=PRIMARY,
                ).grid(row=i, column=j, padx=2, pady=2, ipady=2)
                row.append(v)
            self.cells.append(row)
        self.update_idletasks()
        w, h = self.grid_frame.winfo_reqwidth(), self.grid_frame.winfo_reqheight()
        cw, ch = min(w, 520), min(h, 150)
        self.canvas.configure(width=cw, height=ch, scrollregion=(0, 0, w, h))
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)
        self.vsb.grid() if h > ch else self.vsb.grid_remove()
        self.hsb.grid() if w > cw else self.hsb.grid_remove()
        self.set_key_info([])

    def set_key_info(self, lines, ok=None):
        self.key_info.configure(state="normal")
        self.key_info.delete("1.0", "end")
        tag = "good" if ok else ("bad" if ok is False else "")
        self.key_info.insert("1.0", "\n".join(lines), tag)
        self.key_info.configure(state="disabled")

    def on_size_change(self):
        raw = self.size.get().strip()
        cur = len(self.cells)
        try:
            n = int(raw)
        except ValueError:
            n = None
        if n is None or not 2 <= n <= MAX_N:
            self.clear_log()
            self.notify(
                "err",
                f"Cỡ ma trận '{raw}' không hợp lệ: phải là số nguyên từ 2 đến "
                f"{MAX_N}. Giữ nguyên cỡ {cur}×{cur}.",
            )
            self.size.set(str(cur))
            return
        if n == cur:
            return
        self.clear_log()
        self.build_grid(n, self.DEFAULTS.get(n) or random_key(n, self._rng))
        self.notify(
            "info",
            f"Đã đổi cỡ ma trận thành {n}×{n}: mỗi khối gồm {n} chữ cái. "
            "Khóa cũ bị thay bằng khóa mặc định (khả nghịch).",
        )
        if n > 6:
            self.notify(
                "info",
                f"Ma trận lớn: dùng thanh cuộn để xem/sửa các ô; "
                f"khóa bằng chữ cần đúng {n * n} chữ cái.",
            )

    def set_matrix(self, M):
        for i, row in enumerate(M):
            for j, v in enumerate(row):
                self.cells[i][j].set(str(v))

    def read_key(self):
        """Đọc ma trận từ các ô, báo các ô lỗi; ném CryptoError nếu có ô lỗi."""
        n = len(self.cells)
        M, errors, out_of_range = [], [], 0
        for i in range(n):
            row = []
            for j in range(n):
                raw = self.cells[i][j].get().strip()
                pos = f"hàng {i + 1}, cột {j + 1}"
                if not raw:
                    errors.append(f"Ô {pos} đang để trống.")
                    row.append(0)
                    continue
                try:
                    val = int(raw)
                except ValueError:
                    try:
                        float(raw)
                        errors.append(f"Ô {pos} = '{raw}' là số thập phân; cần số nguyên.")
                    except ValueError:
                        errors.append(f"Ô {pos} = '{raw}' không phải là số.")
                    row.append(0)
                    continue
                if val < 0 or val > 25:
                    out_of_range += 1
                row.append(val % MOD)
            M.append(row)
        if errors:
            for msg in errors[:10]:
                self.notify("err", msg)
            if len(errors) > 10:
                self.notify("err", f"… và {len(errors) - 10} ô lỗi khác.")
            raise CryptoError(f"Có {len(errors)} ô khóa không hợp lệ, vui lòng sửa lại.")
        if out_of_range:
            self.notify(
                "warn",
                f"Có {out_of_range} ô nằm ngoài 0-25 (âm hoặc > 25); "
                "đã quy về 0-25 (mod 26).",
            )
        return M

    def apply_word(self):
        self.clear_log()
        n = len(self.cells)
        w = self.word.get().strip()
        if not w:
            self.notify("err", "Chưa nhập khóa bằng chữ.")
        elif any(c.isspace() for c in w):
            self.notify("err", "Khóa bằng chữ không được chứa khoảng trắng.")
        elif not all(c.isascii() and c.isalpha() for c in w):
            self.notify(
                "err",
                "Khóa bằng chữ chỉ được gồm chữ cái a-z / A-Z "
                "(không số, dấu câu, chữ có dấu).",
            )
        elif len(w) != n * n:
            self.notify("err", f"Ma trận {n}×{n} cần đúng {n * n} chữ cái, nhưng bạn nhập {len(w)}.")
        else:
            nums = [ord(c.upper()) - 65 for c in w]
            self.set_matrix([nums[i * n:(i + 1) * n] for i in range(n)])
            self.notify("ok", f"Đã điền ma trận từ khóa '{w.upper()}' (theo từng hàng).")
            self.check_key_ui(clear=False)

    def random_key_ui(self):
        self.clear_log()
        n = len(self.cells)
        self.set_matrix(random_key(n))
        self.notify("ok", f"Đã tạo ma trận {n}×{n} ngẫu nhiên và khả nghịch.")
        self.check_key_ui(clear=False)

    def show_key_info(self, M):
        d = det_mod26(M)
        lines = [f"det ≡ {d} (mod 26)"]
        try:
            inv = inverse_mod(M)
        except CryptoError:
            lines.append("→ Không khả nghịch")
            self.set_key_info(lines, ok=False)
            return None
        lines.append(f"det⁻¹ ≡ {pow(d, -1, MOD)} (mod 26)")
        lines.append("K⁻¹ =")
        lines += ["  " + " ".join(f"{v:2d}" for v in r) for r in inv]
        self.set_key_info(lines, ok=True)
        return inv

    def check_key_ui(self, clear=True):
        if clear:
            self.clear_log()
        try:
            M = self.read_key()
        except CryptoError as e:
            self.notify("err", str(e))
            return None
        try:
            check_invertible(M)
        except CryptoError as e:
            self.show_key_info(M)
            self.notify("err", str(e))
            return None
        inv = self.show_key_info(M)
        self.notify("ok", "Khóa hợp lệ và khả nghịch trong Z26.")
        if M == identity(len(M)):
            self.notify("warn", "Khóa là ma trận đơn vị: văn bản KHÔNG bị thay đổi.")
        elif inv == M:
            self.notify("info", "Khóa tự nghịch đảo (K = K⁻¹): mã hóa và giải mã cho cùng kết quả.")
        return M

    # ---- giao diện chung
    def hint(self, decrypt):
        return "P = K⁻¹·C (mod 26)" if decrypt else "C = K·P (mod 26)"

    def sample(self):
        self.size.set("2")
        self.build_grid(2, self.DEFAULTS[2])
        return "Meet me at noon"

    def process(self, data, decrypt):
        n = len(self.cells)
        M = self.read_key()
        try:
            check_invertible(M)
        except CryptoError:
            self.show_key_info(M)
            self.notify("info", "Hãy đổi khóa (hoặc bấm 'Khóa ngẫu nhiên') rồi thử lại.")
            raise
        inv = self.show_key_info(M)
        notes = []
        if M == identity(n):
            notes.append(("warn", "Khóa là ma trận đơn vị: văn bản KHÔNG bị thay đổi."))
        elif inv == M:
            notes.append(("info", "Khóa tự nghịch đảo (K = K⁻¹): mã hóa và giải mã cho cùng kết quả."))

        if data == "":
            raise CryptoError("Văn bản đầu vào đang trống.")
        letters, digits, spaces, punct, accented, other = count_chars(data)
        if not data.strip():
            notes.append(("warn", "Văn bản chỉ gồm khoảng trắng / xuống dòng."))
        if letters == 0:
            raise CryptoError("Không có chữ cái Latin (a-z, A-Z) nào để mã hóa/giải mã.")
        if accented:
            notes.append(
                (
                    "warn",
                    f"Có {accented} chữ cái có dấu / không thuộc a-z (á, ơ, đ…): "
                    "KHÔNG được mã hóa và coi như ký tự không phải chữ cái.",
                )
            )
        if other:
            notes.append(("info", f"Có {other} ký tự đặc biệt/biểu tượng (emoji, ký hiệu…)."))
        if digits:
            notes.append(("info", f"Có {digits} chữ số (không được mã hóa)."))
        if punct:
            notes.append(("info", f"Có {punct} dấu câu/ký hiệu ASCII (không được mã hóa)."))
        keep = self.keep.get()
        if not keep and (digits or spaces or punct or accented or other):
            notes.append(
                (
                    "warn",
                    "Đang TẮT 'Giữ nguyên ký tự khác': khoảng trắng, số, dấu câu… bị loại bỏ, "
                    "kết quả viết hoa toàn bộ và không thể khôi phục định dạng gốc.",
                )
            )
        if letters % n:
            missing = (-letters) % n
            if decrypt:
                raise CryptoError(
                    f"Bản mã có {letters} chữ cái, không chia hết cho n = {n}. Bản mã Hill "
                    f"hợp lệ phải có số chữ cái là bội của n (thiếu {missing}). "
                    "Hãy kiểm tra lại bản mã hoặc cỡ ma trận."
                )
            notes.append(
                (
                    "info",
                    f"Có {letters} chữ cái, không chia hết cho n = {n}: đã đệm thêm {missing} "
                    f"ký tự '{PAD_CHAR}' vào cuối. Bản mã sẽ dài hơn bản rõ.",
                )
            )
        if letters < n and not decrypt:
            notes.append(("info", f"Số chữ cái ít hơn một khối ({n}); chỉ có 1 khối được xử lý."))

        use = inv if decrypt else M
        result, pad = hill(data, use, keep)
        if decrypt:
            notes.append(
                (
                    "info",
                    f"Nếu lúc mã hóa văn bản đã được đệm '{PAD_CHAR}', các ký tự đệm có thể "
                    "còn nằm ở cuối kết quả giải mã.",
                )
            )

        # chi tiết: ma trận dùng + vài khối đầu
        nums = [ord(c.upper()) - 65 for c in data if c.isascii() and c.isalpha()]
        nums += [ord(PAD_CHAR) - 65] * ((-len(nums)) % n)
        blocks = len(nums) // n
        let = lambda v: "".join(chr(x + 65) for x in v)
        detail = [("MA TRẬN " + ("NGHỊCH ĐẢO K⁻¹" if decrypt else "KHÓA K") + f"  ({n}×{n}, mod 26)\n", "h")]
        detail += [("   " + " ".join(f"{v:2d}" for v in row) + "\n", "key") for row in use]
        detail.append(
            (
                f"\nCÁC KHỐI ({n} chữ cái / khối)  –  "
                + ("P = K⁻¹·C" if decrypt else "C = K·P")
                + "\n",
                "h",
            )
        )
        for b in range(min(blocks, 8)):
            blk = nums[b * n:(b + 1) * n]
            res = [sum(use[i][j] * blk[j] for j in range(n)) % MOD for i in range(n)]
            detail.append((f"Khối {b + 1}: {let(blk)} {blk}  →  {let(res)} {res}\n", None))
        if blocks > 8:
            detail.append((f"… (chỉ hiển thị 8/{blocks} khối đầu)\n", "mut"))
        action = "Giải mã" if decrypt else "Mã hóa"
        ok = (
            f"{action} xong: {blocks} khối {n} chữ cái, {letters} chữ cái được xử lý"
            f"{f', đệm {pad}' if pad else ''}."
        )
        return Outcome(result, detail, notes, ok)
