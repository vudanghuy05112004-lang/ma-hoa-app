"""Thuật toán mã hóa Vigenère trên Z26."""

from tien_ich import CryptoError, is_az, strip_accents


def vigenere_check_key(key):
    """Kiểm tra từ khóa, trả về chuỗi khóa viết HOA (A-Z). Ném CryptoError nếu sai."""
    if key is None or key.strip() == "":
        raise CryptoError("Chưa nhập từ khóa (keyword).")
    key = strip_accents(key.strip())
    bad = sorted(set(c for c in key if not is_az(c)))
    if bad:
        shown = " ".join(repr(c) if c != " " else "'khoảng trắng'" for c in bad)
        raise CryptoError(
            "Từ khóa chỉ được gồm các chữ cái A-Z (không dấu, không "
            "khoảng trắng, không số, không ký tự đặc biệt).\n"
            "Ký tự không hợp lệ: %s" % shown
        )
    return key.upper()


def vigenere_process(text, key, decrypt=False, keep_format=True, remove_accent=True):
    """Mã hóa y = (x + k) mod 26 / giải mã x = (y - k) mod 26.
    Trả về (kết_quả, danh_sách_bước, danh_sách_cảnh_báo)."""
    if text is None or text.strip() == "":
        raise CryptoError("Chưa có dữ liệu đầu vào (nhập văn bản hoặc mở file).")
    key = vigenere_check_key(key)
    kvals = [ord(c) - 65 for c in key]
    d = len(kvals)

    warnings = []
    if remove_accent:
        text = strip_accents(text)

    out, steps = [], []
    idx = 0                # chỉ số trong từ khóa (chỉ tăng khi gặp chữ cái)
    ignored = 0            # số ký tự không phải chữ cái A-Z
    non_ascii_letters = 0  # chữ cái có dấu / ngoài bảng A-Z
    for c in text:
        if is_az(c):
            base = 65 if c.isupper() else 97
            x = ord(c) - base
            k = kvals[idx % d]
            y = (x - k) % 26 if decrypt else (x + k) % 26
            oc = chr(base + y)
            out.append(oc if keep_format else oc.upper())
            steps.append((c.upper(), x, key[idx % d], k, y, oc.upper()))
            idx += 1
        else:
            ignored += 1
            if c.isalpha():
                non_ascii_letters += 1
            if keep_format:
                out.append(c)

    if idx == 0:
        raise CryptoError("Văn bản đầu vào không chứa chữ cái A-Z nào để xử lý.")
    if non_ascii_letters:
        if keep_format:
            warnings.append(
                "Có %d chữ cái ngoài bảng A-Z (ví dụ chữ có dấu) được giữ "
                "nguyên, không mã hóa. Hãy bật 'Bỏ dấu tiếng Việt'." % non_ascii_letters
            )
        else:
            warnings.append(
                "Có %d chữ cái ngoài bảng A-Z (ví dụ chữ có dấu) đã bị loại bỏ. "
                "Hãy bật 'Bỏ dấu tiếng Việt' nếu muốn mã hóa chúng." % non_ascii_letters
            )
    other_ignored = ignored - non_ascii_letters
    if other_ignored and not keep_format:
        warnings.append(
            "Đã loại bỏ %d ký tự không phải chữ cái (khoảng trắng, số, "
            "dấu câu...)." % other_ignored
        )
    if d > idx:
        warnings.append(
            "Từ khóa (%d ký tự) dài hơn văn bản (%d chữ cái): chỉ dùng "
            "một phần từ khóa." % (d, idx)
        )
    if d == 1:
        warnings.append("Từ khóa 1 ký tự: Vigenère suy biến thành mã Caesar, rất yếu.")
    return "".join(out), steps, warnings


def format_vigenere_steps(steps, decrypt, limit=48, per_row=16):
    """Dựng bảng tính từng bước giống slide bài giảng (dạng văn bản)."""
    if decrypt:
        names = ("Bản mã - C", "y_i", "Khóa - K", "k_i", "x_i=(y_i-k_i)mod26", "Bản rõ - P")
    else:
        names = ("Bản rõ - P", "x_i", "Khóa - K", "k_i", "y_i=(x_i+k_i)mod26", "Bản mã - C")
    shown = steps[:limit]
    lines = []
    w = max(len(n) for n in names) + 2
    for start in range(0, len(shown), per_row):
        chunk = shown[start:start + per_row]
        rows = [
            [s[0] for s in chunk],
            [str(s[1]) for s in chunk],
            [s[2] for s in chunk],
            [str(s[3]) for s in chunk],
            [str(s[4]) for s in chunk],
            [s[5] for s in chunk],
        ]
        for n, r in zip(names, rows):
            lines.append(n.ljust(w) + "".join(v.rjust(4) for v in r))
        lines.append("")
    if len(steps) > limit:
        lines.append("... (chỉ hiển thị %d / %d chữ cái đầu tiên)" % (limit, len(steps)))
    return "\n".join(lines)
