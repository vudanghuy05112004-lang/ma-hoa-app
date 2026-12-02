"""Thuật toán mã hóa Hill (ma trận n×n trên Z26)."""

import random
from math import gcd

from tien_ich import CryptoError

MOD = 26
PAD_CHAR = "X"
MAX_N = 12  # cỡ ma trận Hill tối đa


def det_mod_p(M, p):
    """Định thức mod p (p nguyên tố) bằng khử Gauss."""
    A = [[v % p for v in row] for row in M]
    n, det = len(A), 1
    for c in range(n):
        piv = next((r for r in range(c, n) if A[r][c]), None)
        if piv is None:
            return 0
        if piv != c:
            A[c], A[piv] = A[piv], A[c]
            det = (-det) % p
        det = det * A[c][c] % p
        inv = pow(A[c][c], -1, p)
        for r in range(c + 1, n):
            f = A[r][c] * inv % p
            if f:
                for k in range(c, n):
                    A[r][k] = (A[r][k] - f * A[c][k]) % p
    return det % p


def inv_mod_p(M, p):
    """Ma trận nghịch đảo mod p (Gauss-Jordan); None nếu suy biến."""
    n = len(M)
    A = [
        [v % p for v in row] + [1 if i == j else 0 for j in range(n)]
        for i, row in enumerate(M)
    ]
    for c in range(n):
        piv = next((r for r in range(c, n) if A[r][c]), None)
        if piv is None:
            return None
        A[c], A[piv] = A[piv], A[c]
        inv = pow(A[c][c], -1, p)
        A[c] = [v * inv % p for v in A[c]]
        for r in range(n):
            if r != c and A[r][c]:
                f = A[r][c]
                A[r] = [(a - f * b) % p for a, b in zip(A[r], A[c])]
    return [row[n:] for row in A]


def crt26(a, b):
    """Ghép (a mod 2, b mod 13) thành giá trị mod 26."""
    return (13 * a + 14 * b) % 26


def det_mod26(M):
    return crt26(det_mod_p(M, 2), det_mod_p(M, 13))


def check_invertible(M):
    """Trả về det mod 26 nếu khả nghịch, ngược lại ném CryptoError nêu rõ lý do."""
    d2, d13 = det_mod_p(M, 2), det_mod_p(M, 13)
    d = crt26(d2, d13)
    if d2 == 0 and d13 == 0:
        raise CryptoError("Khóa KHÔNG khả nghịch: định thức ≡ 0 (mod 26).")
    if d2 == 0:
        raise CryptoError(
            f"Khóa KHÔNG khả nghịch: định thức ≡ {d} (mod 26) là số chẵn, "
            "có ước chung 2 với 26."
        )
    if d13 == 0:
        raise CryptoError(
            "Khóa KHÔNG khả nghịch: định thức ≡ 13 (mod 26), "
            "có ước chung 13 với 26."
        )
    return d


def inverse_mod(M):
    check_invertible(M)
    i2, i13 = inv_mod_p(M, 2), inv_mod_p(M, 13)
    n = len(M)
    return [[crt26(i2[i][j], i13[i][j]) for j in range(n)] for i in range(n)]


def identity(n):
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]


def random_key(n, rng=random):
    while True:
        M = [[rng.randrange(MOD) for _ in range(n)] for _ in range(n)]
        if gcd(det_mod26(M), MOD) == 1:
            return M


def hill(text, M, keep_format=True):
    """Áp dụng ma trận M lên các chữ cái của text. Trả về (kết quả, số ký tự đệm)."""
    n = len(M)
    letters = [c for c in text if c.isascii() and c.isalpha()]
    nums = [ord(c.upper()) - 65 for c in letters]
    pad = (-len(nums)) % n
    nums += [ord(PAD_CHAR) - 65] * pad

    out_letters = []
    for b in range(0, len(nums), n):
        block = nums[b:b + n]
        for i in range(n):
            out_letters.append(chr(sum(M[i][j] * block[j] for j in range(n)) % MOD + 65))

    if not keep_format:
        return "".join(out_letters), pad

    result, idx = [], 0
    for ch in text:
        if ch.isascii() and ch.isalpha():
            o = out_letters[idx]
            result.append(o if ch.isupper() else o.lower())
            idx += 1
        else:
            result.append(ch)
    result.extend(out_letters[idx:])  # phần đệm nối vào cuối
    return "".join(result), pad
