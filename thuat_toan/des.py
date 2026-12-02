"""Thuật toán DES (theo bài giảng / chuẩn FIPS 46-3; bit số 1 là MSB)."""

import re

from tien_ich import CryptoError

# ==========================================================================
#  1. CÁC BẢNG (đánh số bit từ 1, tính từ bit trái nhất)
# ==========================================================================
IP = (
    58, 50, 42, 34, 26, 18, 10, 2, 60, 52, 44, 36, 28, 20, 12, 4,
    62, 54, 46, 38, 30, 22, 14, 6, 64, 56, 48, 40, 32, 24, 16, 8,
    57, 49, 41, 33, 25, 17, 9, 1, 59, 51, 43, 35, 27, 19, 11, 3,
    61, 53, 45, 37, 29, 21, 13, 5, 63, 55, 47, 39, 31, 23, 15, 7,
)

FP = (
    40, 8, 48, 16, 56, 24, 64, 32, 39, 7, 47, 15, 55, 23, 63, 31,
    38, 6, 46, 14, 54, 22, 62, 30, 37, 5, 45, 13, 53, 21, 61, 29,
    36, 4, 44, 12, 52, 20, 60, 28, 35, 3, 43, 11, 51, 19, 59, 27,
    34, 2, 42, 10, 50, 18, 58, 26, 33, 1, 41, 9, 49, 17, 57, 25,
)

PC1 = (
    57, 49, 41, 33, 25, 17, 9, 1, 58, 50, 42, 34, 26, 18,
    10, 2, 59, 51, 43, 35, 27, 19, 11, 3, 60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15, 7, 62, 54, 46, 38, 30, 22,
    14, 6, 61, 53, 45, 37, 29, 21, 13, 5, 28, 20, 12, 4,
)

PC2 = (
    14, 17, 11, 24, 1, 5, 3, 28, 15, 6, 21, 10,
    23, 19, 12, 4, 26, 8, 16, 7, 27, 20, 13, 2,
    41, 52, 31, 37, 47, 55, 30, 40, 51, 45, 33, 48,
    44, 49, 39, 56, 34, 53, 46, 42, 50, 36, 29, 32,
)

SHIFTS = (1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1)

P = (
    16, 7, 20, 21, 29, 12, 28, 17, 1, 15, 23, 26, 5, 18, 31, 10,
    2, 8, 24, 14, 32, 27, 3, 9, 19, 13, 30, 6, 22, 11, 4, 25,
)

# 8 hộp S, mỗi hộp 4 hàng x 16 cột (viết liền thành 64 phần tử)
SBOX = (
    (14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7,
     0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8,
     4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0,
     15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13),
    (15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10,
     3, 13, 4, 7, 15, 2, 8, 14, 12, 0, 1, 10, 6, 9, 11, 5,
     0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15,
     13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9),
    (10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8,
     13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1,
     13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7,
     1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12),
    (7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15,
     13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9,
     10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4,
     3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14),
    (2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9,
     14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6,
     4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14,
     11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3),
    (12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11,
     10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8,
     9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6,
     4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13),
    (4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1,
     13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6,
     1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2,
     6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12),
    (13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7,
     1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2,
     7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8,
     2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11),
)

# Khóa yếu / bán yếu của DES (so sánh bỏ qua bit chẵn lẻ)
_WEAK_RAW = (
    "0101010101010101", "FEFEFEFEFEFEFEFE", "E0E0E0E0F1F1F1F1", "1F1F1F1F0E0E0E0E",
    "01FE01FE01FE01FE", "FE01FE01FE01FE01", "1FE01FE00EF10EF1", "E01FE01FF10EF10E",
    "01E001E001F101F1", "E001E001F101F101", "1FFE1FFE0EFE0EFE", "FE1FFE1FFE0EFE0E",
    "011F011F010E010E", "1F011F010E010E01", "E0FEE0FEF1FEF1FE", "FEE0FEE0FEF1FEF1",
)
_PARITY_MASK = 0xFEFEFEFEFEFEFEFE
WEAK_KEYS = {int(k, 16) & _PARITY_MASK for k in _WEAK_RAW}

# Bảng mở rộng E: 32 bit -> 48 bit (có trong bài giảng)
E = (
    32, 1, 2, 3, 4, 5, 4, 5, 6, 7, 8, 9, 8, 9, 10, 11, 12, 13,
    12, 13, 14, 15, 16, 17, 16, 17, 18, 19, 20, 21, 20, 21, 22, 23, 24, 25,
    24, 25, 26, 27, 28, 29, 28, 29, 30, 31, 32, 1,
)


# ==========================================================================
#  2. HÀM CƠ BẢN
# ==========================================================================
def permute(value, table, nbits):
    """Hoán vị: bit thứ i của kết quả = bit số table[i] của `value` (rộng `nbits` bit)."""
    out = 0
    for pos in table:
        out = (out << 1) | ((value >> (nbits - pos)) & 1)
    return out


# ---- Bản "giáo khoa": làm đúng từng bước như slide, dễ đọc, dùng cho tab Chi tiết ----
def expand_e(r):
    """E(R): mở rộng 32 bit thành 48 bit."""
    return permute(r, E, 32)


def sbox_substitute(x48):
    """Chia 48 bit thành 8 nhóm 6 bit, mỗi nhóm qua một S-box cho ra 4 bit -> 32 bit.
    Với nhóm b1 b2 b3 b4 b5 b6: hàng = b1b6, cột = b2b3b4b5."""
    out = 0
    for i in range(8):
        six = (x48 >> (42 - 6 * i)) & 0x3F
        row = ((six >> 4) & 0b10) | (six & 1)
        col = (six >> 1) & 0xF
        out = (out << 4) | SBOX[i][row * 16 + col]
    return out


def f_reference(r, k):
    """f(R, K) = P( S( E(R) xor K ) )  – đúng công thức bài giảng."""
    return permute(sbox_substitute(expand_e(r) ^ k), P, 32)


# ---- Bản nhanh: kết quả y hệt f_reference ----
def _build_sp_tables():
    """Gộp 'S-box rồi hoán vị P' thành bảng tra sẵn để mỗi vòng chỉ cần 8 lần tra bảng."""
    tables = []
    for i, box in enumerate(SBOX):
        t = [0] * 64
        for six in range(64):
            row = ((six >> 4) & 0b10) | (six & 1)
            col = (six >> 1) & 0xF
            t[six] = permute(box[row * 16 + col] << (28 - 4 * i), P, 32)
        tables.append(t)
    return tables


_SP = _build_sp_tables()


def f_fast(r, k):
    # E(R) bằng phép dịch bit: ghép bit 32, bit 1..32, bit 1 thành 34 bit,
    # rồi nhóm i (6 bit) nằm ở vị trí dịch (28 - 4i).
    w = ((r & 1) << 33) | (r << 1) | (r >> 31)
    out = 0
    for i in range(8):
        six = ((w >> (28 - 4 * i)) & 0x3F) ^ ((k >> (42 - 6 * i)) & 0x3F)
        out |= _SP[i][six]
    return out


# ==========================================================================
#  3. SINH KHÓA CON, MÃ HÓA 1 KHỐI, CHẾ ĐỘ ECB
# ==========================================================================
def key_schedule_steps(key64):
    """Sinh lần lượt (C_i, D_i, K_i) cho i = 1..16: PC-1, dịch trái vòng, PC-2."""
    cd = permute(key64, PC1, 64)                       # 64 bit -> 56 bit
    c, d = cd >> 28, cd & 0xFFFFFFF                    # C0, D0 (mỗi nửa 28 bit)
    for s in SHIFTS:
        c = ((c << s) | (c >> (28 - s))) & 0xFFFFFFF
        d = ((d << s) | (d >> (28 - s))) & 0xFFFFFFF
        yield c, d, permute((c << 28) | d, PC2, 56)    # K_i: 48 bit


def key_schedule(key64):
    """Danh sách 16 khóa con K1..K16."""
    return [k for _, _, k in key_schedule_steps(key64)]


def des_block(block64, keys):
    """Mã hóa 1 khối 64 bit. Giải mã = dùng cùng hàm này với `keys` đảo ngược."""
    ip = permute(block64, IP, 64)
    left, right = ip >> 32, ip & 0xFFFFFFFF            # L0, R0
    for k in keys:                                     # 16 vòng Feistel
        left, right = right, left ^ f_fast(right, k)   # Li = R(i-1) ; Ri = L(i-1) xor f
    return permute((right << 32) | left, FP, 64)       # đảo R16L16 rồi hoán vị cuối


def des_ecb(data, key64, decrypt=False):
    """Mã hóa / giải mã nhiều khối (ECB). `data` phải có độ dài là bội của 8 byte."""
    if len(data) % 8:
        raise CryptoError("Độ dài dữ liệu phải là bội của 8 byte (64 bit).")
    keys = key_schedule(key64)
    if decrypt:
        keys.reverse()
    out = bytearray()
    for i in range(0, len(data), 8):
        block = int.from_bytes(data[i:i + 8], "big")
        out += des_block(block, keys).to_bytes(8, "big")
    return bytes(out)


# ==========================================================================
#  4. ĐỆM, ĐỌC KHÓA / HEX, KHÓA YẾU
# ==========================================================================
def pkcs7_pad(data):
    """Đệm cho đủ bội của 8 byte; mỗi byte đệm có giá trị bằng số byte đệm (luôn đệm ≥ 1 byte)."""
    n = 8 - len(data) % 8
    return data + bytes([n]) * n


def pkcs7_unpad(data):
    if not data or len(data) % 8:
        raise CryptoError("Bản mã không hợp lệ.")
    n = data[-1]
    if n < 1 or n > 8 or data[-n:] != bytes([n]) * n:
        raise CryptoError(
            "Giải mã thất bại: sai khóa hoặc bản mã đã bị sửa / cắt cụt "
            "(phần đệm PKCS#7 không hợp lệ)."
        )
    return data[:-n]


def parse_hex(text, what="Dữ liệu hex"):
    """Chuỗi hex (cho phép khoảng trắng, xuống dòng, tiền tố 0x) -> bytes."""
    s = re.sub(r"\s+", "", text)
    if s[:2].lower() == "0x":
        s = s[2:]
    if not s:
        raise CryptoError(f"{what} đang trống.")
    bad = re.search(r"[^0-9A-Fa-f]", s)
    if bad:
        raise CryptoError(
            f"{what} chứa ký tự không hợp lệ '{bad.group()}' ở vị trí {bad.start() + 1}.\n"
            "Chỉ chấp nhận chữ số 0-9 và chữ cái A-F (khoảng trắng / xuống dòng được bỏ qua)."
        )
    if len(s) % 2:
        raise CryptoError(f"{what} có số ký tự lẻ ({len(s)}). Mỗi byte cần đúng 2 ký tự hex.")
    return bytes.fromhex(s)


def parse_des_key(text, fmt):
    """fmt = 'hex' (16 ký tự hex) hoặc 'text' (8 ký tự ASCII). Trả về số nguyên 64 bit."""
    if fmt == "hex":
        s = re.sub(r"\s+", "", text)
        if not s:
            raise CryptoError("Chưa nhập khóa DES.")
        bad = re.search(r"[^0-9A-Fa-f]", s)
        if bad:
            raise CryptoError(f"Khóa chứa ký tự không phải hex '{bad.group()}' (vị trí {bad.start() + 1}).")
        if len(s) != 16:
            raise CryptoError(f"Khóa DES dạng hex phải đúng 16 ký tự (64 bit); hiện có {len(s)} ký tự.")
        return int(s, 16)
    if not text:
        raise CryptoError("Chưa nhập khóa DES.")
    if len(text) != 8:
        raise CryptoError(f"Khóa dạng văn bản phải đúng 8 ký tự (8 byte = 64 bit); hiện có {len(text)} ký tự.")
    if not text.isascii():
        raise CryptoError("Khóa dạng văn bản chỉ được dùng ký tự ASCII (không dấu) để đủ đúng 8 byte.")
    return int.from_bytes(text.encode("ascii"), "big")


def is_weak_key(key64):
    """Khóa yếu / bán yếu (bỏ qua 8 bit chẵn lẻ)."""
    return (key64 & _PARITY_MASK) in WEAK_KEYS


def group(s, n):
    """Chèn khoảng trắng sau mỗi n ký tự cho dễ nhìn."""
    return " ".join(s[i:i + n] for i in range(0, len(s), n))


def process_text(text, key64, decrypt):
    """Chế độ văn bản UTF-8: mã hóa -> hex ; giải mã: hex -> văn bản."""
    if not decrypt:
        raw = pkcs7_pad(text.encode("utf-8"))
        out = des_ecb(raw, key64)
        return group(out.hex().upper(), 16), raw[:8], len(raw) // 8
    cipher = parse_hex(text, "Bản mã")
    if len(cipher) % 8:
        raise CryptoError(
            f"Bản mã hex phải là bội của 16 ký tự (64 bit); hiện có {len(cipher) * 2} ký tự. "
            "Bản mã có thể bị cắt cụt hoặc sao chép thiếu."
        )
    plain = pkcs7_unpad(des_ecb(cipher, key64, True))
    try:
        return plain.decode("utf-8"), cipher[:8], len(cipher) // 8
    except UnicodeDecodeError:
        raise CryptoError(
            "Giải mã xong nhưng kết quả không phải văn bản UTF-8 hợp lệ.\n"
            "Nhiều khả năng sai khóa hoặc bản mã không phải do chương trình này tạo ra."
        )


def process_hex(text, key64, decrypt):
    """Chế độ hex thô: từng khối 64 bit, không đệm (dùng để đối chiếu với slide)."""
    raw = parse_hex(text, "Dữ liệu hex")
    if len(raw) % 8:
        raise CryptoError(
            f"Dữ liệu hex phải là bội của 16 ký tự (64 bit); hiện có {len(raw) * 2} ký tự "
            f"(thiếu {(8 - len(raw) % 8) * 2} ký tự).\nHãy bổ sung hoặc chuyển sang chế độ "
            "“Văn bản UTF-8” để chương trình tự đệm."
        )
    return group(des_ecb(raw, key64, decrypt).hex().upper(), 16), raw[:8], len(raw) // 8


# ==========================================================================
#  5. CHI TIẾT TỪNG BƯỚC CHO 1 KHỐI
# ==========================================================================
def _bits(value, nbits, size):
    return group(format(value, "0%db" % nbits), size)


def des_trace(block, key64, decrypt=False):
    """Trả về list[(văn_bản, tag)] mô tả đầy đủ 4 bước DES cho một khối."""
    out = []

    def add(text="", tag=None):
        out.append((text + "\n", tag))

    # --- Bước 1: khóa con
    add("BƯỚC 1 – SINH 16 KHÓA CON TỪ KHÓA K", "h")
    add(f"K  (hex)  = {key64:016X}")
    add(f"K  (nhị phân) = {_bits(key64, 64, 8)}")
    cd0 = permute(key64, PC1, 64)
    add(f"PC-1  →  C0 = {_bits(cd0 >> 28, 28, 4)}")
    add(f"        D0 = {_bits(cd0 & 0xFFFFFFF, 28, 4)}")
    keys = []
    for i, (c, d, k) in enumerate(key_schedule_steps(key64), 1):
        keys.append(k)
        add(f"Vòng {i:2d} (dịch trái {SHIFTS[i - 1]}):  C{i}={_bits(c, 28, 4)}  D{i}={_bits(d, 28, 4)}", "mut")
        add(f"           K{i:<2d} = {_bits(k, 48, 6)}", "key")
    add()
    if decrypt:
        keys.reverse()
        add("(Giải mã: dùng các khóa con theo thứ tự đảo ngược K16, K15, …, K1)", "mut")
        add()

    # --- Bước 2: IP
    add("BƯỚC 2 – HOÁN VỊ KHỞI ĐẦU IP", "h")
    add(f"Khối vào (hex)  = {block:016X}")
    add(f"Khối vào (bin)  = {_bits(block, 64, 4)}")
    ip = permute(block, IP, 64)
    left, right = ip >> 32, ip & 0xFFFFFFFF
    add(f"IP(M)           = {_bits(ip, 64, 4)}")
    add(f"L0 = {_bits(left, 32, 4)}")
    add(f"R0 = {_bits(right, 32, 4)}")
    add()

    # --- Bước 3: 16 vòng
    add("BƯỚC 3 – 16 VÒNG:  Li = Ri-1 ;  Ri = Li-1 ⊕ f(Ri-1, Ki)", "h")
    for i, k in enumerate(keys, 1):
        e = expand_e(right)
        x = e ^ k
        s_out = sbox_substitute(x)
        f_val = permute(s_out, P, 32)
        new_left, new_right = right, left ^ f_val
        name = f"K{17 - i}" if decrypt else f"K{i}"
        add(f"Vòng {i}  (dùng {name})", "sub")
        add(f"   E(R{i - 1})       = {_bits(e, 48, 6)}")
        add(f"   E(R{i - 1}) ⊕ {name:<3} = {_bits(x, 48, 6)}")
        add(f"   S1..S8        = {_bits(s_out, 32, 4)}")
        add(f"   f = P(S)      = {_bits(f_val, 32, 4)}")
        add(f"   L{i} = R{i - 1}      = {_bits(new_left, 32, 4)}")
        add(f"   R{i} = L{i - 1} ⊕ f  = {_bits(new_right, 32, 4)}")
        left, right = new_left, new_right
    add()

    # --- Bước 4: đảo + IP^-1
    add("BƯỚC 4 – ĐẢO R16L16 VÀ HOÁN VỊ KẾT THÚC IP⁻¹", "h")
    pre = (right << 32) | left
    result = permute(pre, FP, 64)
    add(f"R16L16 = {_bits(pre, 64, 4)}")
    add(f"IP⁻¹   = {_bits(result, 64, 4)}")
    add(f"Kết quả (hex) = {result:016X}", "res")
    return out
