"""Lỗi, đọc/ghi file văn bản và các hàm tiện ích dùng chung."""

import os
import re
import unicodedata


class CryptoError(ValueError):
    """Lỗi do người dùng nhập sai hoặc dữ liệu không hợp lệ.
    Thông điệp viết sẵn bằng tiếng Việt để hiển thị thẳng lên giao diện."""


MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def read_text_file(path):
    """Đọc file văn bản. Trả về (nội dung, [(mức, thông báo), ...]); ném CryptoError nếu lỗi."""
    notes = []
    path = (path or "").strip().strip('"')
    if not path:
        raise CryptoError("Chưa chọn file đầu vào.")
    if not os.path.exists(path):
        raise CryptoError(f"Không tìm thấy file:\n{path}")
    if os.path.isdir(path):
        raise CryptoError("Đường dẫn là một thư mục, không phải file.")
    try:
        size = os.path.getsize(path)
        if size == 0:
            raise CryptoError("File rỗng (0 byte), không có dữ liệu để xử lý.")
        if size > MAX_FILE_SIZE:
            raise CryptoError(
                f"File quá lớn ({size / 1024 / 1024:.1f} MB). "
                f"Giới hạn là {MAX_FILE_SIZE // 1024 // 1024} MB."
            )
        with open(path, "rb") as f:
            data = f.read()
    except PermissionError:
        raise CryptoError("Không có quyền đọc file này.")
    except OSError as e:
        raise CryptoError(f"Không thể đọc file: {e}")

    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            text = data.decode("utf-16")
        except UnicodeError:
            raise CryptoError("File UTF-16 bị lỗi, không đọc được.")
        notes.append(("info", "File mã hóa UTF-16, đã đọc bình thường."))
    else:
        if b"\x00" in data[:4096]:
            raise CryptoError("File có vẻ là file nhị phân (không phải văn bản thuần).")
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                text, enc = data.decode("cp1258"), "Windows-1258"
            except UnicodeDecodeError:
                text, enc = data.decode("latin-1"), "Latin-1"
            notes.append(
                (
                    "warn",
                    f"File không phải UTF-8, đã đọc bằng {enc}; "
                    "một số ký tự có thể hiển thị sai.",
                )
            )
    if not text.strip():
        notes.append(("warn", "File chỉ chứa khoảng trắng / dòng trống."))
    return text, notes


def write_text_file(path, text):
    try:
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    except PermissionError:
        raise CryptoError(f"Không có quyền ghi file:\n{path}")
    except OSError as e:
        raise CryptoError(f"Lỗi khi ghi file: {e}")


def strip_accents(s):
    """Bỏ dấu tiếng Việt: 'Đường' -> 'Duong'."""
    s = s.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", s)
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn")


def is_az(c):
    return ("A" <= c <= "Z") or ("a" <= c <= "z")


_SMALL_PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]


def is_prime(n):
    """Kiểm tra số nguyên tố bằng Miller-Rabin (chính xác với n < 3.3e24)."""
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in _SMALL_PRIMES:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def parse_positive_int(text, name):
    s = (text or "").strip()
    if s == "":
        raise CryptoError(f"Chưa nhập {name}.")
    if not re.fullmatch(r"[0-9]+", s):
        raise CryptoError(
            f"{name} phải là số nguyên dương (chỉ gồm các chữ số 0-9), "
            f"bạn đã nhập: '{s}'."
        )
    if len(s) > 1000:
        raise CryptoError(f"{name} quá dài (tối đa 1000 chữ số).")
    return int(s)


def count_chars(text):
    """Đếm: (chữ cái Latin, số, khoảng trắng, dấu câu ASCII, chữ có dấu/ngoài a-z, ký tự khác)."""
    letters = digits = spaces = punct = accented = other = 0
    for ch in text:
        if ch.isascii() and ch.isalpha():
            letters += 1
        elif ch.isascii() and ch.isdigit():
            digits += 1
        elif ch.isspace():
            spaces += 1
        elif ch.isalpha():
            accented += 1
        elif ch.isascii():
            punct += 1
        else:
            other += 1
    return letters, digits, spaces, punct, accented, other


def fmt_num(n, keep=24):
    """Rút gọn số quá dài khi hiển thị trong ô."""
    s = str(n)
    if len(s) <= keep:
        return s
    return "%s…%s (%d chữ số)" % (s[:10], s[-6:], len(s))


def show_char(ch):
    """Biểu diễn ký tự khoảng trắng/tab/xuống dòng khi hiển thị chi tiết."""
    return {" ": "·", "\n": "¶", "\t": "→"}.get(ch, ch)
