"""Thuật toán mã hóa Playfair (ma trận 5x5, I và J dùng chung một ô).

Cách chơi: cùng hàng -> chữ bên phải; cùng cột -> chữ bên dưới; khác -> hình chữ nhật.
Giải mã làm ngược lại (sang trái / lên trên).
"""

import unicodedata
from typing import List, NamedTuple, Tuple

from tien_ich import CryptoError

ALPHABET = "ABCDEFGHIKLMNOPQRSTUVWXYZ"  # 25 chữ cái, đã bỏ J


class PlayfairResult(NamedTuple):
    text: str                         # kết quả để hiện ra ô đầu ra
    detail: List[Tuple[str, str]]     # chi tiết từng bước: (văn bản, tag định dạng)
    warnings: List[str]               # các lưu ý (ký tự bị bỏ, bản mã lẻ ...)


def normalize(text):
    """Văn bản -> (chuỗi chữ cái A–Z, số ký tự không phải chữ cái bị bỏ qua).
    Khoảng trắng không được tính là 'bị bỏ'."""
    s = text.replace("đ", "d").replace("Đ", "D")        # đ không tách dấu được bằng NFD
    s = unicodedata.normalize("NFD", s)                  # tách dấu: ế -> e + ̂ + ́
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")   # bỏ các dấu
    letters, ignored = [], 0
    for ch in s:
        u = ch.upper()
        if len(u) == 1 and "A" <= u <= "Z":
            letters.append("I" if u == "J" else u)
        elif not ch.isspace():
            ignored += 1
    return "".join(letters), ignored


def build_matrix(key_letters):
    """Trả về (danh sách 25 chữ theo hàng, số chữ cái khác nhau của từ khóa)."""
    seen, matrix = set(), []
    for ch in key_letters + ALPHABET:
        if ch not in seen:
            seen.add(ch)
            matrix.append(ch)
    return matrix, len(set(key_letters))


def _alt_filler(filler):
    """Ký tự dự phòng khi chữ cần ghép cặp trùng với ký tự chèn."""
    return "Q" if filler != "Q" else "X"


def split_digraphs(letters, filler="X"):
    """Tách bản rõ thành các cặp; chèn `filler` giữa 2 chữ giống nhau và khi lẻ chữ."""
    pairs, i, n = [], 0, len(letters)
    while i < n:
        a = letters[i]
        if i + 1 < n and letters[i + 1] != a:
            pairs.append((a, letters[i + 1]))
            i += 2
        else:                                            # trùng chữ hoặc chữ cuối lẻ
            pairs.append((a, filler if a != filler else _alt_filler(filler)))
            i += 1
    return pairs


def transform_pair(a, b, matrix, pos, decrypt):
    """Mã hóa / giải mã một cặp. Trả về (c, d, mô tả quy tắc đã dùng)."""
    step = -1 if decrypt else 1
    ra, ca = pos[a]
    rb, cb = pos[b]
    if ra == rb:                                         # cùng hàng
        return (
            matrix[ra * 5 + (ca + step) % 5],
            matrix[rb * 5 + (cb + step) % 5],
            "cùng hàng → " + ("lùi sang trái" if decrypt else "dịch sang phải"),
        )
    if ca == cb:                                         # cùng cột
        return (
            matrix[((ra + step) % 5) * 5 + ca],
            matrix[((rb + step) % 5) * 5 + cb],
            "cùng cột → " + ("lên trên" if decrypt else "xuống dưới"),
        )
    return matrix[ra * 5 + cb], matrix[rb * 5 + ca], "hình chữ nhật → đổi cột"


def strip_padding(text, filler="X"):
    """Gỡ ký tự chèn thêm sau khi giải mã (chỉ là phỏng đoán):
    ký tự chèn nằm cuối cặp, giữa hai chữ giống nhau, hoặc nằm cuối chuỗi."""
    alt = _alt_filler(filler)
    n, out = len(text), []
    for i, ch in enumerate(text):
        between_same = 0 < i < n - 1 and text[i - 1] == text[i + 1]
        if i % 2 == 1 and between_same and (
            (ch == filler and text[i - 1] != filler) or (ch == alt and text[i - 1] == filler)
        ):
            continue
        if i == n - 1 and n % 2 == 0 and ch in (filler, alt):
            continue
        out.append(ch)
    return "".join(out)


def _check_filler(filler):
    filler = (filler or "X").upper()
    filler = "I" if filler == "J" else filler
    if len(filler) != 1 or not ("A" <= filler <= "Z"):
        raise CryptoError("Ký tự chèn phải là đúng một chữ cái A–Z (J được tính là I).")
    return filler


def playfair(text, key, decrypt, strip_pad=True, filler="X"):
    """Mã hóa / giải mã Playfair. Ném CryptoError nếu dữ liệu không hợp lệ."""
    warnings = []
    filler = _check_filler(filler)

    # --- từ khóa
    if not key.strip():
        raise CryptoError("Chưa nhập từ khóa Playfair.")
    key_letters, key_ignored = normalize(key)
    if not key_letters:
        raise CryptoError(
            "Từ khóa phải chứa ít nhất một chữ cái (A–Z hoặc tiếng Việt).\n"
            "Chữ số và ký hiệu không được dùng trong từ khóa."
        )
    if key_ignored:
        warnings.append(f"từ khóa có {key_ignored} ký tự không phải chữ cái đã bị bỏ")
    matrix, n_key = build_matrix(key_letters)
    pos = {ch: divmod(i, 5) for i, ch in enumerate(matrix)}

    # --- dữ liệu
    if not text.strip():
        raise CryptoError("Chưa có dữ liệu đầu vào.\nHãy nhập văn bản hoặc mở một file .txt.")
    letters, ignored = normalize(text)
    if not letters:
        raise CryptoError(
            "Đầu vào không chứa chữ cái nào để xử lý "
            "(Playfair chỉ làm việc với các chữ cái A–Z)."
        )
    if ignored:
        warnings.append(f"{ignored} ký tự không phải chữ cái (số, dấu câu, ký hiệu…) đã bị bỏ qua")

    detail = [("MA TRẬN PLAYFAIR 5×5  (I và J dùng chung một ô)\n", "h")]
    detail += [("   " + "  ".join(matrix[r * 5:r * 5 + 5]) + "\n", "key") for r in range(5)]
    detail.append((f"Từ khóa chuẩn hóa: {key_letters}  →  {n_key} chữ cái khác nhau được xếp trước\n\n", "mut"))

    # --- tách cặp
    if decrypt:
        if len(letters) % 2:
            warnings.append(
                f"bản mã có số chữ cái lẻ ({len(letters)}), đã bù thêm '{filler}' ở cuối để đủ cặp "
                "– bản mã có thể bị thiếu/thừa ký tự"
            )
            letters += filler if letters[-1] != filler else _alt_filler(filler)
        pairs = [(letters[i], letters[i + 1]) for i in range(0, len(letters), 2)]
        for idx, (a, b) in enumerate(pairs, 1):
            if a == b:
                raise CryptoError(
                    f"Cặp thứ {idx} là '{a}{b}' (hai chữ giống nhau) – "
                    "không thể là bản mã Playfair hợp lệ.\nHãy kiểm tra lại bản mã."
                )
        detail.append(("TÁCH CẶP BẢN MÃ: " + " ".join(a + b for a, b in pairs) + "\n\n", "h"))
    else:
        pairs = split_digraphs(letters, filler)
        detail.append(
            (
                f"TÁCH CẶP BẢN RÕ (chèn '{filler}' nếu 2 chữ giống nhau / lẻ chữ): "
                + " ".join(a + b for a, b in pairs)
                + "\n\n",
                "h",
            )
        )

    # --- biến đổi từng cặp
    detail.append(("TỪNG CẶP\n", "h"))
    result_pairs = []
    for a, b in pairs:
        c, d, rule = transform_pair(a, b, matrix, pos, decrypt)
        result_pairs.append(c + d)
        detail.append((f"   {a}{b}  →  {c}{d}      ({rule})\n", None))
    result = "".join(result_pairs)

    # --- định dạng kết quả
    if not decrypt:
        return PlayfairResult(" ".join(result_pairs), detail, warnings)
    if strip_pad:
        stripped = strip_padding(result, filler)
        if stripped != result:
            detail.append((f"\nBản rõ thô: {result}\nSau khi gỡ ký tự chèn thêm: {stripped}\n", "mut"))
            result = stripped
    return PlayfairResult(result, detail, warnings)
