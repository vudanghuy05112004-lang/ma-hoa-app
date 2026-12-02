"""Thuật toán mã hóa Caesar."""

from tien_ich import CryptoError


def caesar(text, key, decrypt=False):
    """Dịch chữ cái Latin a-z/A-Z đi key vị trí; ký tự khác giữ nguyên."""
    shift = (-key if decrypt else key) % 26
    out = []
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr((ord(ch) - 97 + shift) % 26 + 97))
        elif "A" <= ch <= "Z":
            out.append(chr((ord(ch) - 65 + shift) % 26 + 65))
        else:
            out.append(ch)
    return "".join(out)


def parse_int_key(raw):
    raw = (raw or "").strip()
    if not raw:
        raise CryptoError("Chưa nhập khóa k.")
    try:
        return int(raw)
    except ValueError:
        try:
            float(raw)
        except ValueError:
            raise CryptoError(f"Khóa '{raw}' không phải là số. Khóa phải là số nguyên.")
        raise CryptoError(f"Khóa '{raw}' là số thập phân. Khóa phải là số nguyên.")
