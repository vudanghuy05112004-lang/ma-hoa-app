"""Thuật toán RSA (mã hóa – giải mã từng ký tự)."""

from math import gcd

from tien_ich import CryptoError, is_prime, parse_positive_int


def rsa_params(p_text, q_text, e_text):
    """Kiểm tra p, q, e và sinh khóa. Trả về (p, q, e, n, phi, d)."""
    p = parse_positive_int(p_text, "p")
    q = parse_positive_int(q_text, "q")
    e = parse_positive_int(e_text, "khóa e")
    if not is_prime(p) or not is_prime(q):
        bad = "p" if not is_prime(p) else "q"
        raise CryptoError(
            f"{bad} = {p if bad == 'p' else q} không phải số nguyên tố! "
            "p và q bắt buộc phải là các số nguyên tố."
        )
    if p == q:
        raise CryptoError("p và q phải là hai số nguyên tố phân biệt (khác nhau)!")
    n, phi = p * q, (p - 1) * (q - 1)
    if not 1 < e < phi:
        raise CryptoError(f"Khóa e phải thỏa 1 < e < φ(n) = {phi}.")
    if gcd(e, phi) != 1:
        raise CryptoError(f"Khóa e = {e} không nguyên tố cùng nhau với φ(n) = {phi} (gcd ≠ 1).")
    return p, q, e, n, phi, pow(e, -1, phi)
