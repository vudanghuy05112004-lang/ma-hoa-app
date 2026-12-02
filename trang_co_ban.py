"""Các lớp trang nền (Page, CipherPage) cho giao diện Tkinter."""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from giao_dien.thanh_phan import (
    ACCENT_D,
    BG,
    BORDER,
    BORDER_SOFT,
    CARD,
    F_BASE,
    F_BOLD,
    F_SMALL,
    F_TITLE,
    MUTED,
    NAVY,
    PRIMARY,
    SOFT,
    SUCCESS,
    TEXT,
    FlatButton,
    Segmented,
    card,
    get_text,
    make_detail,
    set_rich,
    set_text,
    text_area,
)
from tien_ich import CryptoError, read_text_file, write_text_file


class Page(tk.Frame):
    TITLE = ""
    SUBTITLE = ""
    ICONS = {"ok": "✔", "warn": "⚠", "err": "✖", "info": "ℹ"}
    COLORS = {"ok": "#15803D", "warn": "#B45309", "err": "#B91C1C", "info": "#1D4ED8"}
    LOG_BG = {"ok": "#ECFDF5", "warn": "#FFFBEB", "err": "#FEF2F2", "info": "#EFF6FF"}

    def __init__(self, parent, app):
        super().__init__(parent, bg=BG)
        self.app = app

        # Thanh tiêu đề trang hiện đại
        head_wrap = tk.Frame(self, bg=CARD)
        head_wrap.pack(fill="x")
        head = tk.Frame(head_wrap, bg=CARD)
        head.pack(fill="x", padx=22, pady=(12, 10))

        right_box = tk.Frame(head, bg=CARD)
        right_box.pack(side="right", anchor="n", padx=(12, 0))
        FlatButton(right_box, "← Về menu", app.show_menu, "light", "small").pack(side="right")

        title_row = tk.Frame(head, bg=CARD)
        title_row.pack(anchor="w", fill="x")
        tk.Frame(title_row, bg=PRIMARY, width=4, height=24).pack(side="left", padx=(0, 10), pady=2)
        tk.Label(title_row, text=self.TITLE, bg=CARD, fg=TEXT, font=F_TITLE).pack(side="left", anchor="w")

        tk.Label(
            head,
            text=self.SUBTITLE,
            bg=CARD,
            fg=MUTED,
            font=F_BASE,
            justify="left",
            wraplength=840,
        ).pack(anchor="w", padx=(14, 0), pady=(3, 0))
        tk.Frame(head_wrap, bg=BORDER_SOFT, height=1).pack(fill="x")

        # Khung thông báo ở đáy trang
        logf = tk.Frame(self, bg=BG)
        logf.pack(side="bottom", fill="x", padx=22, pady=(4, 12))
        tk.Label(logf, text="Thông báo", bg=BG, fg=MUTED, font=F_SMALL).pack(anchor="w")

        box = tk.Frame(logf, bg=CARD, highlightthickness=1, highlightbackground=BORDER)
        box.pack(fill="x")
        self.log = tk.Text(
            box,
            height=4,
            wrap="word",
            font=F_BASE,
            state="disabled",
            relief="flat",
            bg=CARD,
            padx=10,
            pady=5,
        )
        sb = ttk.Scrollbar(box, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="x", expand=True)
        for lvl, color in self.COLORS.items():
            self.log.tag_configure(
                lvl,
                foreground=color,
                background=self.LOG_BG[lvl],
                spacing1=2,
                spacing3=2,
                lmargin1=4,
                lmargin2=18,
            )

        self.body = tk.Frame(self, bg=BG)
        self.body.pack(fill="both", expand=True, padx=20, pady=(10, 4))

    # --- thông báo
    def notify(self, level, msg):
        self.log.configure(state="normal")
        self.log.insert("end", f"{self.ICONS[level]}  {msg}\n", level)
        self.log.configure(state="disabled")
        self.log.see("end")

    def clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def fail(self, title, err):
        msg = str(err)
        self.notify("err", " ".join(msg.split()))
        messagebox.showerror(title, msg)

    # --- file / clipboard
    def open_into(self, txt):
        path = filedialog.askopenfilename(
            title="Chọn file văn bản",
            filetypes=[("Văn bản", "*.txt"), ("Tất cả", "*.*")],
        )
        if not path:
            return
        try:
            text, notes = read_text_file(path)
        except CryptoError as e:
            self.fail("Không đọc được file", e)
            return
        set_text(txt, text)
        for lvl, msg in notes:
            self.notify(lvl, msg)
        self.notify("ok", f"Đã mở file ({len(text):,} ký tự): {path}")

    def save_from(self, txt):
        data = get_text(txt)
        if data.strip() == "":
            self.notify("warn", "Chưa có kết quả để lưu. Hãy bấm THỰC HIỆN trước.")
            return
        path = filedialog.asksaveasfilename(
            title="Lưu kết quả",
            defaultextension=".txt",
            filetypes=[("Văn bản", "*.txt"), ("Tất cả", "*.*")],
        )
        if not path:
            return
        try:
            write_text_file(path, data)
            self.notify("ok", "Đã lưu kết quả vào: " + path)
        except CryptoError as e:
            self.fail("Không ghi được file", e)

    def copy_from(self, txt):
        data = get_text(txt)
        if data.strip() == "":
            self.notify("warn", "Chưa có kết quả để sao chép.")
            return
        self.clipboard_clear()
        self.clipboard_append(data)
        self.notify("ok", "Đã sao chép kết quả vào clipboard.")

    def move_result(self, src, dst):
        data = get_text(src)
        if data.strip() == "":
            self.notify("warn", "Chưa có kết quả để chuyển sang ô đầu vào.")
            return
        set_text(dst, data)
        set_text(src, "")
        self.notify("info", "Đã chuyển kết quả sang ô đầu vào.")


class CipherPage(Page):
    """Trang mã hóa dạng 'văn bản vào -> văn bản ra' dùng chung.
    Lớp con chỉ cần: build_settings, hint, sample, process (và extra_buttons nếu muốn)."""

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.mode = tk.StringVar(value="enc")
        body = self.body

        oc, ic = card(body, "Cài đặt", accent=PRIMARY)
        oc.pack(fill="x", pady=(0, 8))
        bar = tk.Frame(ic, bg=CARD)
        bar.pack(fill="x", pady=(0, 8))
        Segmented(
            bar,
            [("🔒  Mã hóa", "enc"), ("🔓  Giải mã", "dec")],
            self.mode,
            F_BOLD,
            self._mode_changed,
        ).pack(side="left")

        hint_badge = tk.Frame(bar, bg=SOFT, highlightthickness=1, highlightbackground=BORDER_SOFT)
        hint_badge.pack(side="left", padx=12)
        self.lbl_hint = tk.Label(hint_badge, text="", bg=SOFT, fg=MUTED, font=F_SMALL, padx=10, pady=4)
        self.lbl_hint.pack()

        self.settings = tk.Frame(ic, bg=CARD)
        self.settings.pack(fill="x")
        self.build_settings(self.settings)

        act = tk.Frame(body, bg=BG)
        act.pack(fill="x", pady=(0, 8))
        FlatButton(act, "▶  THỰC HIỆN", self.run, "primary", "big").pack(side="left")
        FlatButton(act, "✨ Ví dụ mẫu", self.load_sample, "dark").pack(side="left", padx=8)
        self.extra_buttons(act)
        FlatButton(act, "🗑 Xóa tất cả", self.clear).pack(side="right")
        FlatButton(act, "⇅ Dùng kết quả làm đầu vào", self.swap).pack(side="right", padx=8)

        nb = ttk.Notebook(body, style="Main.TNotebook")
        nb.pack(fill="both", expand=True)
        tab_io, tab_detail = tk.Frame(nb, bg=BG), tk.Frame(nb, bg=BG)
        nb.add(tab_io, text="  ✍  Nhập / Xuất  ")
        nb.add(tab_detail, text="  🔬  Chi tiết thuật toán  ")

        c, b = card(tab_io)
        c.pack(fill="both", expand=True, pady=(6, 0))
        b.columnconfigure(0, weight=1, uniform="pane")
        b.columnconfigure(1, weight=1, uniform="pane")
        b.rowconfigure(1, weight=1)

        h1 = tk.Frame(b, bg=CARD)
        h1.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 6))
        self.lbl_in = tk.Label(h1, bg=CARD, fg=NAVY, font=F_BOLD)
        self.lbl_in.pack(side="left")
        FlatButton(h1, "Xóa", lambda: set_text(self.inp, ""), "light", "small").pack(side="right", padx=(6, 0))
        FlatButton(h1, "📂 Mở file…", lambda: self.open_into(self.inp), "dark", "small").pack(side="right")

        bi, self.inp = text_area(b, height=8)
        bi.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.inp.bind("<Control-Return>", lambda e: (self.run(), "break")[1])

        h2 = tk.Frame(b, bg=CARD)
        h2.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=(0, 6))
        self.lbl_out = tk.Label(h2, bg=CARD, fg=ACCENT_D, font=F_BOLD)
        self.lbl_out.pack(side="left")
        FlatButton(h2, "💾 Lưu file…", lambda: self.save_from(self.out), "dark", "small").pack(side="right")
        FlatButton(h2, "📄 Sao chép", lambda: self.copy_from(self.out), "light", "small").pack(side="right", padx=6)

        bo, self.out = text_area(b, readonly=True, height=8)
        bo.grid(row=1, column=1, sticky="nsew", padx=(8, 0))

        c3, b3 = card(tab_detail)
        c3.pack(fill="both", expand=True, pady=(6, 0))
        box, self.detail = make_detail(b3)
        box.pack(fill="both", expand=True)
        self._reset_detail()
        self._mode_changed()

    # --- các lớp con ghi đè
    def build_settings(self, parent):
        raise NotImplementedError

    def hint(self, decrypt):
        return ""

    def sample(self):
        return ""

    def extra_buttons(self, bar):
        pass

    def process(self, data, decrypt):
        raise NotImplementedError

    # --- thao tác chung
    @property
    def decrypt(self):
        return self.mode.get() == "dec"

    def _reset_detail(self):
        set_rich(
            self.detail,
            [("Chưa có dữ liệu. Hãy thực hiện mã hóa / giải mã để xem từng bước tại đây.\n", "mut")],
        )

    def _mode_changed(self):
        dec = self.decrypt
        self.lbl_in.configure(text="Bản mã (đầu vào)" if dec else "Bản rõ (đầu vào)")
        self.lbl_out.configure(text="Bản rõ (kết quả)" if dec else "Bản mã (kết quả)")
        self.lbl_hint.configure(text=self.hint(dec))

    def load_sample(self):
        self.clear_log()
        self.mode.set("enc")
        set_text(self.inp, self.sample())
        self._mode_changed()

    def run(self):
        self.clear_log()
        self.app.configure(cursor="watch")
        self.update_idletasks()
        try:
            oc = self.process(get_text(self.inp), self.decrypt)
        except CryptoError as e:
            self.app.configure(cursor="")
            self.fail("Lỗi", e)
            return
        except Exception as e:                                 # không để chương trình bị sập
            self.app.configure(cursor="")
            self.fail("Lỗi không mong đợi", f"{type(e).__name__}: {e}")
            return
        self.app.configure(cursor="")
        if oc is None:                                         # người dùng hủy
            return
        set_text(self.out, oc.output)
        set_rich(self.detail, oc.detail)
        for lvl, msg in oc.notes:
            self.notify(lvl, msg)
        self.notify("ok", oc.ok)

    def swap(self):
        out = get_text(self.out)
        self.clear_log()
        if not out.strip():
            self.notify("warn", "Chưa có kết quả để chuyển sang đầu vào.")
            return
        set_text(self.inp, out)
        set_text(self.out, "")
        self.mode.set("enc" if self.decrypt else "dec")
        self._mode_changed()
        self.notify(
            "info",
            "Đã chuyển kết quả thành đầu vào và đổi chế độ – "
            "bấm THỰC HIỆN để kiểm tra vòng khứ hồi.",
        )

    def clear(self):
        set_text(self.inp, "")
        set_text(self.out, "")
        self._reset_detail()
        self.clear_log()
        self.notify("info", "Đã xóa dữ liệu (cài đặt khóa được giữ lại).")
