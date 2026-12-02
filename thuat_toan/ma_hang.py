"""Thuật toán Mã hàng (hoán vị cột).

Viết bản rõ theo từng hàng vào bảng m cột, rồi đọc các cột theo thứ tự số của khóa.
Các cột trùng số khóa được xếp theo thứ tự cột (để giải mã luôn đúng).
"""

import math
import re

from tien_ich import CryptoError, show_char


def parse_columnar_key(text):
    """'3, 6, 2, 1, 5, 4' -> [3, 6, 2, 1, 5, 4]."""
    parts = [x for x in re.split(r"[,;\s]+", (text or "").strip()) if x]
    if not parts:
        raise CryptoError(
            "Chưa nhập khóa K. Khóa là dãy số cách nhau bởi dấu phẩy, "
            "ví dụ: 3, 6, 2, 1, 5, 4."
        )
    try:
        key = [int(x) for x in parts]
    except ValueError:
        bad = next(x for x in parts if not re.fullmatch(r"[+-]?\d+", x))
        raise CryptoError(
            f"Khóa phải là dãy số nguyên cách nhau bởi dấu phẩy; "
            f"'{bad}' không hợp lệ."
        )
    if len(key) > 500:
        raise CryptoError("Khóa quá dài (tối đa 500 cột).")
    return key


def columnar(text, key, decrypt=False, max_rows=40):
    """Mã hóa / giải mã hoán vị cột. Trả về (kết_quả, detail[(văn_bản, tag)])."""
    m = len(key)
    order = [i for _, i in sorted(zip(key, range(m)))]      # thứ tự đọc các cột
    rows = math.ceil(len(text) / m)
    detail = [
        ("BẢNG PHÂN TÍCH %s\n" % ("GIẢI MÃ" if decrypt else "MÃ HÓA"), "h"),
        ("Khóa K (cột): " + "   ".join(map(str, key)) + "\n", "key"),
        (
            "Thứ tự đọc các cột (theo số khóa tăng dần): "
            + ", ".join(f"cột {i + 1}" for i in order)
            + "\n\n",
            "mut",
        ),
    ]

    if decrypt:
        base, rem = divmod(len(text), m)
        lengths = [base + 1 if i < rem else base for i in range(m)]
        cols, pos = {}, 0
        for idx in order:
            cols[idx] = text[pos:pos + lengths[idx]]
            pos += lengths[idx]
        result = "".join(cols[i][r] for r in range(rows) for i in range(m) if r < len(cols[i]))
        grid = [[cols[i][r] if r < len(cols[i]) else "*" for i in range(m)] for r in range(rows)]
    else:
        grid = [
            [text[r * m + c] if r * m + c < len(text) else "*" for c in range(m)]
            for r in range(rows)
        ]
        cols = [text[i::m] for i in range(m)]
        result = "".join(cols[i] for i in order)

    detail.append(
        (
            "Bảng (" + ("đã khôi phục" if decrypt else "viết theo hàng") + ", * = ô trống):\n",
            "sub",
        )
    )
    for row in grid[:max_rows]:
        detail.append(("      " + "   ".join(show_char(ch) for ch in row) + "\n", None))
    if rows > max_rows:
        detail.append((f"      … (chỉ hiển thị {max_rows}/{rows} hàng đầu)\n", "mut"))
    if not decrypt:
        detail.append(("\nĐọc theo cột:\n", "sub"))
        for i in order[:40]:
            detail.append(
                (f"   cột {i + 1} (k={key[i]}): " + "".join(show_char(c) for c in cols[i]) + "\n", None)
            )
    return result, detail
