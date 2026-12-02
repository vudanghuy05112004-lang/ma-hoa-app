"""Thuật toán chữ ký số RSA + SHA-256 (RSA "sách giáo khoa", chỉ để học)."""

import hashlib
import secrets
from math import gcd

from tien_ich import CryptoError, is_prime


def random_prime(minimum=100_000, maximum=999_999):
    """Sinh số nguyên tố ngẫu nhiên trong khoảng."""
    while True:
        candidate = secrets.randbelow(maximum - minimum + 1) + minimum
        if candidate % 2 == 0:
            candidate += 1
        if candidate > maximum:
            candidate -= 2
        if is_prime(candidate):
            return candidate


def choose_e(phi):
    """Ưu tiên e = 65537; nếu không hợp lệ thì tìm e khác."""
    if 65537 < phi and gcd(65537, phi) == 1:
        return 65537
    for c in (17, 257, 3, 5, 7, 11, 13, 19, 23, 29, 31):
        if 1 < c < phi and gcd(c, phi) == 1:
            return c
    c = 3
    while c < phi:
        if gcd(c, phi) == 1:
            return c
        c += 2
    raise CryptoError("Không tìm được e hợp lệ (p, q quá nhỏ).")


def sha256_int(text):
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest, "big"), digest.hex()
