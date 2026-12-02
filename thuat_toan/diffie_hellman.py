"""Thuật toán trao đổi khóa Diffie-Hellman và mã dòng minh họa SHA-256."""

import hashlib
import math
import random
import re

from tien_ich import CryptoError, is_prime, parse_positive_int


def _pollard_rho(n):
    if n % 2 == 0:
        return 2
    while True:
        c = random.randrange(1, n)
        x = y = random.randrange(0, n)
        d = 1
        while d == 1:
            x = (x * x + c) % n
            y = (y * y + c) % n
            y = (y * y + c) % n
            d = math.gcd(abs(x - y), n)
        if d != n:
            return d


def prime_factors(n):
    """Tập các ước nguyên tố của n."""
    res = set()
    for p in range(2, 1000):
        if n % p == 0:
            res.add(p)
            while n % p == 0:
                n //= p
    stack = [n] if n > 1 else []
    while stack:
        m = stack.pop()
        if m == 1:
            continue
        if is_prime(m):
            res.add(m)
            continue
        f = _pollard_rho(m)
        stack.extend([f, m // f])
    return res


def is_primitive_root(a, q):
    """a là căn nguyên thủy của số nguyên tố q <=> a^((q-1)/p) != 1 với mọi ước nguyên tố p của q-1."""
    if a % q == 0:
        return False
    return all(pow(a, (q - 1) // p, q) != 1 for p in prime_factors(q - 1))


def dh_validate(q_text, a_text, xa_text, xb_text):
    """Kiểm tra tham số, trả về (q, alpha, XA, XB, cảnh_báo). Ném CryptoError nếu sai."""
    q = parse_positive_int(q_text, "q")
    a = parse_positive_int(a_text, "α (alpha)")
    xa = parse_positive_int(xa_text, "khóa riêng X_A")
    xb = parse_positive_int(xb_text, "khóa riêng X_B")
    warnings = []
    if q < 3:
        raise CryptoError("q phải là số nguyên tố lớn hơn hoặc bằng 3.")
    if not is_prime(q):
        raise CryptoError("q = %d không phải là số nguyên tố." % q)
    if not (1 < a < q):
        raise CryptoError("α phải thỏa mãn 1 < α < q (q = %d)." % q)
    if q.bit_length() <= 64:
        if not is_primitive_root(a, q):
            raise CryptoError("α = %d không phải là căn nguyên thủy của q = %d." % (a, q))
    else:
        warnings.append(
            "q quá lớn (> 64 bit) nên chương trình bỏ qua bước kiểm tra "
            "α có là căn nguyên thủy hay không."
        )
    if not (1 < xa < q):
        raise CryptoError("Khóa riêng X_A phải thỏa mãn 1 < X_A < q (q = %d)." % q)
    if not (1 < xb < q):
        raise CryptoError("Khóa riêng X_B phải thỏa mãn 1 < X_B < q (q = %d)." % q)
    if xa == xb:
        warnings.append(
            "X_A = X_B: hai bên chọn trùng khóa riêng (vẫn tính được nhưng "
            "không nên dùng thực tế)."
        )
    if q.bit_length() < 512:
        warnings.append(
            "q chỉ có %d bit: chỉ phù hợp để minh họa. Thực tế cần q >= "
            "2048 bit." % q.bit_length()
        )
    return q, a, xa, xb, warnings


def dh_exchange(q, a, xa, xb):
    ya = pow(a, xa, q)   # khóa công khai của Alice
    yb = pow(a, xb, q)   # khóa công khai của Bob
    ka = pow(yb, xa, q)  # Alice tính K
    kb = pow(ya, xb, q)  # Bob tính K
    return ya, yb, ka, kb


def dh_keystream_xor(data, k):
    """Mã dòng minh họa: keystream = SHA-256(K || counter), XOR với dữ liệu."""
    kb = k.to_bytes(max(1, (k.bit_length() + 7) // 8), "big")
    out = bytearray()
    counter = 0
    while len(out) < len(data):
        out += hashlib.sha256(kb + counter.to_bytes(8, "big")).digest()
        counter += 1
    return bytes(d ^ s for d, s in zip(data, out))


def dh_encrypt(text, k):
    if text is None or text.strip() == "":
        raise CryptoError("Chưa có thông điệp để mã hóa.")
    return dh_keystream_xor(text.encode("utf-8"), k).hex()


def dh_decrypt(hex_text, k):
    s = re.sub(r"\s+", "", hex_text or "")
    if s == "":
        raise CryptoError("Chưa có bản mã để giải mã.")
    if not re.fullmatch(r"[0-9a-fA-F]+", s) or len(s) % 2 != 0:
        raise CryptoError(
            "Bản mã không hợp lệ: phải là chuỗi hex (0-9, a-f) có độ dài "
            "chẵn - đúng định dạng do chương trình này tạo ra."
        )
    raw = dh_keystream_xor(bytes.fromhex(s), k)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise CryptoError(
            "Giải mã thất bại: khóa chung K không khớp hoặc bản mã đã bị "
            "thay đổi (kết quả không phải văn bản UTF-8 hợp lệ)."
        )


def dh_random_params():
    """Sinh q nguyên tố ~32 bit, α là căn nguyên thủy nhỏ nhất và 2 khóa riêng."""
    rng = random.SystemRandom()
    while True:
        q = rng.getrandbits(32) | (1 << 31) | 1
        if is_prime(q):
            break
    a = 2
    while not is_primitive_root(a, q):
        a += 1
    return q, a, rng.randrange(2, q - 1), rng.randrange(2, q - 1)
