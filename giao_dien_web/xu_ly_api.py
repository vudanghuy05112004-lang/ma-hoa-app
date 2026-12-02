"""Các hàm xử lý API web, tái sử dụng trực tiếp toàn bộ thuật toán trong `thuat_toan/`."""

import io
import os
import re
import secrets

from thuat_toan.caesar import caesar, parse_int_key
from thuat_toan.chu_ky_so_rsa import choose_e, random_prime, sha256_int
from thuat_toan.des import (
    des_trace,
    is_weak_key,
    parse_des_key,
    process_hex,
    process_text,
)
from thuat_toan.diffie_hellman import (
    dh_decrypt,
    dh_encrypt,
    dh_exchange,
    dh_random_params,
    dh_validate,
)
from thuat_toan.hill import (
    MAX_N,
    MOD,
    PAD_CHAR,
    check_invertible,
    det_mod26,
    hill,
    identity,
    inverse_mod,
    random_key,
)
from thuat_toan.ma_hang import columnar, parse_columnar_key
from thuat_toan.playfair import ALPHABET as PLAYFAIR_ALPHABET, build_matrix, normalize, playfair
from thuat_toan.rsa import rsa_params
from thuat_toan.vigenere import (
    format_vigenere_steps,
    vigenere_check_key,
    vigenere_process,
)
from tien_ich import MAX_FILE_SIZE, CryptoError, count_chars, fmt_num, is_az, is_prime, show_char

HILL_DEFAULTS = {
    2: [[3, 3], [2, 5]],
    3: [[6, 24, 1], [13, 16, 10], [20, 17, 15]],
}
DES_SAMPLE_KEY = "133457799BBCDFF1"
DES_SAMPLE_MSG = "0123456789ABCDEF"
DES_SAMPLE_OUT = "85E813540F0AB405"
DES_MAX_CHARS = 200_000
RSA_MAX_DETAIL = 300


def decode_uploaded_bytes(data: bytes, filename: str = ""):
    """Giải mã bytes từ file .txt upload trên web, giữ nguyên logic của `tien_ich.read_text_file`."""
    notes = []
    if len(data) == 0:
        raise CryptoError("File rỗng (0 byte), không có dữ liệu để xử lý.")
    if len(data) > MAX_FILE_SIZE:
        raise CryptoError(
            f"File quá lớn ({len(data) / 1024 / 1024:.1f} MB). "
            f"Giới hạn là {MAX_FILE_SIZE // 1024 // 1024} MB."
        )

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
    return {"text": text, "notes": notes, "filename": filename, "length": len(text)}


# ==========================================================================
#  1. CAESAR
# ==========================================================================
def api_caesar_run(payload):
    data = payload.get("data", "")
    key_raw = payload.get("key", "")
    decrypt = bool(payload.get("decrypt", False))

    k_raw = parse_int_key(key_raw)
    if data == "":
        raise CryptoError("Văn bản đầu vào đang trống.")
    k = k_raw % 26
    notes = []
    if k_raw < 0:
        notes.append(("warn", f"Khóa âm ({k_raw}) được quy về k = {k} (mod 26)."))
    elif k_raw > 25:
        notes.append(("warn", f"Khóa {k_raw} nằm ngoài 0-25, được quy về k = {k} (mod 26)."))
    if k == 0:
        notes.append(("warn", "k ≡ 0 (mod 26): văn bản KHÔNG bị thay đổi."))
    if k == 13:
        notes.append(("info", "k = 13 (ROT13): mã hóa và giải mã cho cùng một kết quả."))

    shifted, digits, spaces, punct, accented, other = count_chars(data)
    if not data.strip():
        notes.append(("warn", "Văn bản chỉ gồm khoảng trắng / xuống dòng."))
    if shifted == 0:
        notes.append(("warn", "Không có chữ cái Latin (a-z, A-Z) nên kết quả giống hệt đầu vào."))
    if accented:
        notes.append(
            (
                "warn",
                f"Có {accented} chữ cái có dấu / không thuộc a-z (á, ơ, đ, ñ…). "
                "Các ký tự này được GIỮ NGUYÊN, không bị dịch.",
            )
        )
    if other:
        notes.append(("info", f"Có {other} ký tự đặc biệt/biểu tượng (emoji, ký hiệu…) được giữ nguyên."))
    if digits:
        notes.append(("info", f"Có {digits} chữ số được giữ nguyên."))
    if punct:
        notes.append(("info", f"Có {punct} dấu câu/ký hiệu ASCII được giữ nguyên."))

    result = caesar(data, k_raw, decrypt)
    shift = (-k if decrypt else k) % 26
    plain = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    formula = "P = (C − k) mod 26" if decrypt else "C = (P + k) mod 26"
    detail = [
        (f"BẢNG ĐỔI CHỮ CÁI  ({formula},  k = {k})\n", "h"),
        (("Bản mã : " if decrypt else "Bản rõ : ") + plain + "\n", "key"),
        (("Bản rõ : " if decrypt else "Bản mã : ") + plain[shift:] + plain[:shift] + "\n\n", "key"),
        ("Từng chữ cái (tối đa 20 chữ cái đầu):\n", "sub"),
    ]
    shown = 0
    for ch in data:
        if is_az(ch) and shown < 20:
            x = ord(ch.upper()) - 65
            y = (x + shift) % 26
            detail.append(
                (
                    f"   {ch} ({x:2d}) {'−' if decrypt else '+'} {k} = {y:2d}  →  "
                    f"{chr(y + 65) if ch.isupper() else chr(y + 97)}\n",
                    None,
                )
            )
            shown += 1
    action = "Giải mã" if decrypt else "Mã hóa"
    ok = (
        f"{action} xong với k = {k}: đã dịch {shifted} chữ cái, giữ nguyên "
        f"{len(data) - shifted} ký tự khác (tổng {len(data)} ký tự)."
    )
    return {"output": result, "detail": detail, "notes": notes, "ok": ok}


def api_caesar_brute_force(payload):
    text = payload.get("data", "")
    if not text.strip():
        raise CryptoError("Cần có bản mã ở ô đầu vào để thử các khóa.")
    notes = []
    if not any(c.isascii() and c.isalpha() for c in text):
        notes.append(("warn", "Văn bản không có chữ cái Latin nên mọi khóa cho cùng kết quả."))
    preview = text[:2000]
    if len(text) > 2000:
        notes.append(("info", "Văn bản dài: cửa sổ thử khóa chỉ hiển thị 2000 ký tự đầu."))
    rows = [{"k": k, "text": caesar(preview, k, decrypt=True)} for k in range(26)]
    return {"rows": rows, "notes": notes}


# ==========================================================================
#  2. HILL
# ==========================================================================
def _hill_read_cells(cells):
    n = len(cells)
    if not 2 <= n <= MAX_N:
        raise CryptoError(f"Cỡ ma trận phải từ 2 đến {MAX_N}.")
    M, errors, out_of_range = [], [], 0
    for i in range(n):
        row = []
        for j in range(n):
            raw = str(cells[i][j]).strip()
            pos = f"hàng {i + 1}, cột {j + 1}"
            if not raw:
                errors.append(f"Ô {pos} đang để trống.")
                row.append(0)
                continue
            try:
                val = int(raw)
            except ValueError:
                try:
                    float(raw)
                    errors.append(f"Ô {pos} = '{raw}' là số thập phân; cần số nguyên.")
                except ValueError:
                    errors.append(f"Ô {pos} = '{raw}' không phải là số.")
                row.append(0)
                continue
            if val < 0 or val > 25:
                out_of_range += 1
            row.append(val % MOD)
        M.append(row)
    notes = []
    if errors:
        for msg in errors[:10]:
            notes.append(("err", msg))
        if len(errors) > 10:
            notes.append(("err", f"… và {len(errors) - 10} ô lỗi khác."))
        return None, notes, CryptoError(f"Có {len(errors)} ô khóa không hợp lệ, vui lòng sửa lại.")
    if out_of_range:
        notes.append(
            (
                "warn",
                f"Có {out_of_range} ô nằm ngoài 0-25 (âm hoặc > 25); đã quy về 0-25 (mod 26).",
            )
        )
    return M, notes, None


def _hill_key_info(M):
    d = det_mod26(M)
    lines = [f"det ≡ {d} (mod 26)"]
    try:
        inv = inverse_mod(M)
    except CryptoError:
        lines.append("→ Không khả nghịch")
        return None, lines, False
    lines.append(f"det⁻¹ ≡ {pow(d, -1, MOD)} (mod 26)")
    lines.append("K⁻¹ =")
    lines += ["  " + " ".join(f"{v:2d}" for v in r) for r in inv]
    return inv, lines, True


def api_hill_default(payload):
    n = int(payload.get("n", 2))
    if not 2 <= n <= MAX_N:
        raise CryptoError(f"Cỡ ma trận phải từ 2 đến {MAX_N}.")
    M = HILL_DEFAULTS.get(n) or random_key(n)
    return {"matrix": M}


def api_hill_random(payload):
    n = int(payload.get("n", 2))
    if not 2 <= n <= MAX_N:
        raise CryptoError(f"Cỡ ma trận phải từ 2 đến {MAX_N}.")
    M = random_key(n)
    inv, lines, ok_flag = _hill_key_info(M)
    notes = [("ok", f"Đã tạo ma trận {n}×{n} ngẫu nhiên và khả nghịch.")]
    notes.append(("ok", "Khóa hợp lệ và khả nghịch trong Z26."))
    if M == identity(n):
        notes.append(("warn", "Khóa là ma trận đơn vị: văn bản KHÔNG bị thay đổi."))
    elif inv == M:
        notes.append(("info", "Khóa tự nghịch đảo (K = K⁻¹): mã hóa và giải mã cho cùng kết quả."))
    return {"matrix": M, "info_lines": lines, "info_ok": ok_flag, "notes": notes}


def api_hill_word(payload):
    n = int(payload.get("n", 2))
    w = (payload.get("word") or "").strip()
    if not w:
        raise CryptoError("Chưa nhập khóa bằng chữ.")
    if any(c.isspace() for c in w):
        raise CryptoError("Khóa bằng chữ không được chứa khoảng trắng.")
    if not all(c.isascii() and c.isalpha() for c in w):
        raise CryptoError(
            "Khóa bằng chữ chỉ được gồm chữ cái a-z / A-Z (không số, dấu câu, chữ có dấu)."
        )
    if len(w) != n * n:
        raise CryptoError(f"Ma trận {n}×{n} cần đúng {n * n} chữ cái, nhưng bạn nhập {len(w)}.")
    nums = [ord(c.upper()) - 65 for c in w]
    M = [nums[i * n : (i + 1) * n] for i in range(n)]
    notes = [("ok", f"Đã điền ma trận từ khóa '{w.upper()}' (theo từng hàng).")]
    inv, lines, ok_flag = _hill_key_info(M)
    try:
        check_invertible(M)
        notes.append(("ok", "Khóa hợp lệ và khả nghịch trong Z26."))
        if M == identity(n):
            notes.append(("warn", "Khóa là ma trận đơn vị: văn bản KHÔNG bị thay đổi."))
        elif inv == M:
            notes.append(("info", "Khóa tự nghịch đảo (K = K⁻¹): mã hóa và giải mã cho cùng kết quả."))
    except CryptoError as e:
        notes.append(("err", str(e)))
    return {"matrix": M, "info_lines": lines, "info_ok": ok_flag, "notes": notes}


def api_hill_check(payload):
    cells = payload.get("cells", [])
    M, notes, err = _hill_read_cells(cells)
    if err is not None:
        return {"valid": False, "info_lines": [], "info_ok": None, "notes": notes + [("err", str(err))]}
    inv, lines, ok_flag = _hill_key_info(M)
    try:
        check_invertible(M)
    except CryptoError as e:
        return {"valid": False, "info_lines": lines, "info_ok": False, "notes": notes + [("err", str(e))]}
    notes.append(("ok", "Khóa hợp lệ và khả nghịch trong Z26."))
    if M == identity(len(M)):
        notes.append(("warn", "Khóa là ma trận đơn vị: văn bản KHÔNG bị thay đổi."))
    elif inv == M:
        notes.append(("info", "Khóa tự nghịch đảo (K = K⁻¹): mã hóa và giải mã cho cùng kết quả."))
    return {"valid": True, "info_lines": lines, "info_ok": True, "notes": notes}


def api_hill_run(payload):
    cells = payload.get("cells", [])
    data = payload.get("data", "")
    keep = bool(payload.get("keep", True))
    decrypt = bool(payload.get("decrypt", False))

    M, read_notes, err = _hill_read_cells(cells)
    if err is not None:
        return {"error": str(err), "notes": read_notes}

    n = len(M)
    inv, lines, ok_flag = _hill_key_info(M)
    try:
        check_invertible(M)
    except CryptoError as e:
        return {
            "error": str(e),
            "info_lines": lines,
            "info_ok": False,
            "notes": read_notes + [("info", "Hãy đổi khóa (hoặc bấm 'Khóa ngẫu nhiên') rồi thử lại.")],
        }

    notes = list(read_notes)
    if M == identity(n):
        notes.append(("warn", "Khóa là ma trận đơn vị: văn bản KHÔNG bị thay đổi."))
    elif inv == M:
        notes.append(("info", "Khóa tự nghịch đảo (K = K⁻¹): mã hóa và giải mã cho cùng kết quả."))

    if data == "":
        return {"error": "Văn bản đầu vào đang trống.", "info_lines": lines, "info_ok": True, "notes": notes}

    letters, digits, spaces, punct, accented, other = count_chars(data)
    if not data.strip():
        notes.append(("warn", "Văn bản chỉ gồm khoảng trắng / xuống dòng."))
    if letters == 0:
        return {
            "error": "Không có chữ cái Latin (a-z, A-Z) nào để mã hóa/giải mã.",
            "info_lines": lines,
            "info_ok": True,
            "notes": notes,
        }
    if accented:
        notes.append(
            (
                "warn",
                f"Có {accented} chữ cái có dấu / không thuộc a-z (á, ơ, đ…): "
                "KHÔNG được mã hóa và coi như ký tự không phải chữ cái.",
            )
        )
    if other:
        notes.append(("info", f"Có {other} ký tự đặc biệt/biểu tượng (emoji, ký hiệu…)."))
    if digits:
        notes.append(("info", f"Có {digits} chữ số (không được mã hóa)."))
    if punct:
        notes.append(("info", f"Có {punct} dấu câu/ký hiệu ASCII (không được mã hóa)."))
    if not keep and (digits or spaces or punct or accented or other):
        notes.append(
            (
                "warn",
                "Đang TẮT 'Giữ nguyên ký tự khác': khoảng trắng, số, dấu câu… bị loại bỏ, "
                "kết quả viết hoa toàn bộ và không thể khôi phục định dạng gốc.",
            )
        )
    if letters % n:
        missing = (-letters) % n
        if decrypt:
            return {
                "error": (
                    f"Bản mã có {letters} chữ cái, không chia hết cho n = {n}. Bản mã Hill "
                    f"hợp lệ phải có số chữ cái là bội của n (thiếu {missing}). "
                    "Hãy kiểm tra lại bản mã hoặc cỡ ma trận."
                ),
                "info_lines": lines,
                "info_ok": True,
                "notes": notes,
            }
        notes.append(
            (
                "info",
                f"Có {letters} chữ cái, không chia hết cho n = {n}: đã đệm thêm {missing} "
                f"ký tự '{PAD_CHAR}' vào cuối. Bản mã sẽ dài hơn bản rõ.",
            )
        )
    if letters < n and not decrypt:
        notes.append(("info", f"Số chữ cái ít hơn một khối ({n}); chỉ có 1 khối được xử lý."))

    use = inv if decrypt else M
    result, pad = hill(data, use, keep)
    if decrypt:
        notes.append(
            (
                "info",
                f"Nếu lúc mã hóa văn bản đã được đệm '{PAD_CHAR}', các ký tự đệm có thể "
                "còn nằm ở cuối kết quả giải mã.",
            )
        )

    nums = [ord(c.upper()) - 65 for c in data if c.isascii() and c.isalpha()]
    nums += [ord(PAD_CHAR) - 65] * ((-len(nums)) % n)
    blocks = len(nums) // n
    let = lambda v: "".join(chr(x + 65) for x in v)
    detail = [("MA TRẬN " + ("NGHỊCH ĐẢO K⁻¹" if decrypt else "KHÓA K") + f"  ({n}×{n}, mod 26)\n", "h")]
    detail += [("   " + " ".join(f"{v:2d}" for v in row) + "\n", "key") for row in use]
    detail.append(
        (
            f"\nCÁC KHỐI ({n} chữ cái / khối)  –  " + ("P = K⁻¹·C" if decrypt else "C = K·P") + "\n",
            "h",
        )
    )
    for b in range(min(blocks, 8)):
        blk = nums[b * n : (b + 1) * n]
        res = [sum(use[i][j] * blk[j] for j in range(n)) % MOD for i in range(n)]
        detail.append((f"Khối {b + 1}: {let(blk)} {blk}  →  {let(res)} {res}\n", None))
    if blocks > 8:
        detail.append((f"… (chỉ hiển thị 8/{blocks} khối đầu)\n", "mut"))
    action = "Giải mã" if decrypt else "Mã hóa"
    ok = (
        f"{action} xong: {blocks} khối {n} chữ cái, {letters} chữ cái được xử lý"
        f"{f', đệm {pad}' if pad else ''}."
    )
    return {
        "output": result,
        "detail": detail,
        "notes": notes,
        "ok": ok,
        "info_lines": lines,
        "info_ok": True,
    }


# ==========================================================================
#  3. VIGENÈRE
# ==========================================================================
def api_vigenere_check_key(payload):
    k = payload.get("key", "")
    if k.strip() == "":
        return {"status": "empty", "text": "Nhập từ khóa gồm các chữ cái A-Z"}
    try:
        cleaned = vigenere_check_key(k)
        return {"status": "ok", "text": f"Từ khóa hợp lệ (d = {len(cleaned)})"}
    except CryptoError:
        return {
            "status": "err",
            "text": "Chỉ dùng chữ cái A-Z (không số, khoảng trắng, ký tự đặc biệt)",
        }


def api_vigenere_run(payload):
    data = payload.get("data", "")
    key = payload.get("key", "")
    decrypt = bool(payload.get("decrypt", False))
    keep = bool(payload.get("keep", True))
    remove_accent = bool(payload.get("remove_accent", True))

    result, steps, warns = vigenere_process(data, key, decrypt, keep, remove_accent)
    detail = [("BẢNG TÍNH TỪNG BƯỚC (Z26)\n", "h"), (format_vigenere_steps(steps, decrypt) + "\n", None)]
    name = "Giải mã" if decrypt else "Mã hóa"
    ok = f"{name} xong {len(steps)} chữ cái với từ khóa {vigenere_check_key(key)}."
    return {"output": result, "detail": detail, "notes": [("warn", w) for w in warns], "ok": ok}


# ==========================================================================
#  4. PLAYFAIR
# ==========================================================================
def api_playfair_matrix(payload):
    key = payload.get("key", "")
    letters, ignored = normalize(key)
    matrix, n_key = build_matrix(letters)
    if not key:
        status, msg = "empty", "Hãy nhập từ khóa (VD: MONARCHY)"
    elif not letters:
        status, msg = "err", "✖ Từ khóa cần có ít nhất 1 chữ cái"
    else:
        extra = f" • bỏ {ignored} ký tự không phải chữ" if ignored else ""
        status = "warn" if ignored else "ok"
        msg = f"✔ {n_key} chữ cái từ khóa{extra}"
    return {
        "matrix": matrix,
        "n_key": n_key,
        "status": status,
        "message": msg,
        "alphabet": list(PLAYFAIR_ALPHABET),
    }


def api_playfair_run(payload):
    data = payload.get("data", "")
    key = payload.get("key", "")
    decrypt = bool(payload.get("decrypt", False))
    strip_pad = bool(payload.get("strip_pad", True))
    filler = payload.get("filler", "X")

    r = playfair(data, key, decrypt, strip_pad, filler)
    ok = (
        f"{'Giải mã' if decrypt else 'Mã hóa'} Playfair thành công – "
        f"{len(r.text.replace(' ', ''))} chữ cái."
    )
    return {"output": r.text, "detail": r.detail, "notes": [("warn", w) for w in r.warnings], "ok": ok}


# ==========================================================================
#  5. MÃ HÀNG (COLUMNAR)
# ==========================================================================
def api_columnar_check_key(payload):
    raw = payload.get("key", "")
    try:
        key = parse_columnar_key(raw)
    except CryptoError as e:
        msg = str(e).split(".")[0]
        return {"status": "err" if raw.strip() else "empty", "text": "✖ " + msg}
    if len(set(key)) < len(key):
        return {"status": "warn", "text": f"⚠ {len(key)} cột, có số khóa trùng nhau"}
    return {"status": "ok", "text": f"✔ {len(key)} cột"}


def api_columnar_run(payload):
    data = payload.get("data", "")
    key_raw = payload.get("key", "")
    decrypt = bool(payload.get("decrypt", False))

    text = data.rstrip("\n")
    if not text:
        raise CryptoError("Chưa nhập văn bản!")
    key = parse_columnar_key(key_raw)
    notes = []
    if len(set(key)) < len(key):
        notes.append(
            (
                "warn",
                "Khóa có số trùng nhau: các cột trùng được xếp theo thứ tự cột "
                "(trái → phải) để mã hóa và giải mã luôn khớp nhau.",
            )
        )
    if len(key) > len(text):
        notes.append(
            (
                "info",
                f"Khóa có {len(key)} cột nhiều hơn số ký tự ({len(text)}): một số cột sẽ trống.",
            )
        )
    result, detail = columnar(text, key, decrypt)
    ok = f"{'Giải mã' if decrypt else 'Mã hóa'} xong {len(text)} ký tự với {len(key)} cột."
    return {"output": result, "detail": detail, "notes": notes, "ok": ok}


# ==========================================================================
#  6. DES
# ==========================================================================
def api_des_random_key(payload):
    fmt = payload.get("key_format", "hex")
    if fmt == "hex":
        key = secrets.token_hex(8).upper()
    else:
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"
        key = "".join(secrets.choice(alphabet) for _ in range(8))
    return {"key": key, "note": "Đã sinh khóa ngẫu nhiên. Hãy ghi nhớ / lưu khóa để giải mã sau này."}


def api_des_run(payload):
    data = payload.get("data", "")
    key_raw = payload.get("key", "")
    key_format = payload.get("key_format", "hex")
    hex_mode = bool(payload.get("hex_mode", False))
    trace_on = bool(payload.get("trace_on", True))
    decrypt = bool(payload.get("decrypt", False))
    confirm_weak = bool(payload.get("confirm_weak", False))

    key = parse_des_key(key_raw, key_format)
    if not data.strip():
        raise CryptoError("Chưa có dữ liệu đầu vào.\nHãy nhập nội dung hoặc mở một file .txt.")
    if len(data) > DES_MAX_CHARS:
        raise CryptoError(
            f"Dữ liệu quá dài ({len(data):,} ký tự). Giới hạn của bản minh họa là "
            f"{DES_MAX_CHARS:,} ký tự để giao diện không bị treo."
        )
    if is_weak_key(key) and not confirm_weak:
        return {
            "weak_warning": True,
            "title": "Cảnh báo: khóa yếu",
            "message": (
                "Khóa này là KHÓA YẾU / BÁN YẾU của DES (mã hóa hai lần có thể trả lại bản rõ).\n"
                "Chỉ nên dùng để thử nghiệm. Vẫn tiếp tục?"
            ),
        }

    output, first_block, n_blocks = (process_hex if hex_mode else process_text)(data, key, decrypt)
    detail = [
        (
            f"Tổng số khối 64 bit: {n_blocks}  –  bên dưới là chi tiết khối đầu tiên "
            "(chế độ ECB: các khối độc lập nhau).\n\n",
            "mut",
        )
    ]
    if trace_on:
        detail += des_trace(int.from_bytes(first_block, "big"), key, decrypt)
    else:
        detail.append(("Tính năng ghi chi tiết đang tắt (bật ở ô cài đặt phía trên).\n", "mut"))
    ok = (
        f"{'Giải mã' if decrypt else 'Mã hóa'} DES thành công – {n_blocks} khối 64 bit, "
        f"{len(output):,} ký tự kết quả."
    )
    if (
        hex_mode
        and not decrypt
        and n_blocks == 1
        and key == int(DES_SAMPLE_KEY, 16)
        and output == DES_SAMPLE_OUT
        and first_block == bytes.fromhex(DES_SAMPLE_MSG)
    ):
        ok = f"Thành công – KẾT QUẢ KHỚP với ví dụ trong bài giảng: {DES_SAMPLE_OUT} ✔"
    return {"output": output, "detail": detail, "notes": [], "ok": ok}


# ==========================================================================
#  7. RSA
# ==========================================================================
def api_rsa_check_key(payload):
    texts = [(payload.get(k) or "").strip() for k in ("p", "q", "e")]
    if any(len(t) > 30 for t in texts):
        return {"status": "muted", "text": "Số quá lớn – sẽ kiểm tra khi bấm THỰC HIỆN."}
    try:
        p, q, e, n, phi, d = rsa_params(*texts)
    except CryptoError as ex:
        return {"status": "err", "text": "✖ " + " ".join(str(ex).split())}
    return {
        "status": "ok",
        "text": (
            f"✔ n = {n}   φ(n) = {phi}   d = {d}\n"
            f"   KU = {{e: {e}, n: {n}}}    KR = {{d: {d}, n: {n}}}"
        ),
    }


def api_rsa_run(payload):
    data = payload.get("data", "")
    decrypt = bool(payload.get("decrypt", False))
    p, q, e, n, phi, d = rsa_params(payload.get("p", ""), payload.get("q", ""), payload.get("e", ""))
    if not data.strip():
        raise CryptoError("Vui lòng nhập nội dung văn bản.")
    notes = [("info", "RSA mã hóa từng ký tự riêng lẻ nên không an toàn thực tế; chỉ để minh họa thuật toán.")]
    detail = [
        ("BƯỚC 1: TẠO KHÓA RSA\n", "h"),
        (
            f"- Chọn 2 số nguyên tố p = {p}, q = {q}\n"
            f"- Tính n = p·q = {n}\n"
            f"- Tính φ(n) = (p−1)(q−1) = {phi}\n"
            f"- Chọn e = {e}  (1 < e < φ và gcd(e, φ) = 1)\n"
            f"- Tính d: e·d ≡ 1 (mod φ)  ⇒  d = {d}\n",
            None,
        ),
        (f">> Khóa công khai KU = {{e: {e}, n: {n}}}\n>> Khóa riêng tư  KR = {{d: {d}, n: {n}}}\n", "key"),
    ]

    if not decrypt:
        text = data.rstrip("\r\n")
        codes = [ord(c) for c in text]
        big = max(codes)
        if big >= n:
            bad = chr(big)
            raise CryptoError(
                f"n = {n} quá nhỏ: ký tự '{bad}' có mã {big} ≥ n. Hãy chọn p, q lớn hơn (cần n > {big})."
            )
        cipher = [pow(m, e, n) for m in codes]
        output = " ".join(map(str, cipher))
        detail.append(("\nBƯỚC 2: MÃ HÓA  C = M^e mod n\n", "h"))
        for ch, m, c in list(zip(text, codes, cipher))[:RSA_MAX_DETAIL]:
            detail.append((f" Ký tự '{show_char(ch)}' (mã {m}) → C = {m}^{e} mod {n} = {c}\n", None))
        if len(text) > RSA_MAX_DETAIL:
            detail.append((f" … (chỉ hiển thị {RSA_MAX_DETAIL}/{len(text)} ký tự đầu)\n", "mut"))
        ok = f"Mã hóa RSA xong {len(text)} ký tự."
    else:
        vals = []
        for i, t in enumerate(data.split(), 1):
            if not re.fullmatch(r"[0-9]+", t):
                raise CryptoError(
                    f"Giá trị thứ {i} ('{t[:20]}') không phải số nguyên không âm. "
                    "Bản mã RSA là dãy số cách nhau bởi khoảng trắng."
                )
            v = int(t)
            if v >= n:
                raise CryptoError(
                    f"Giá trị thứ {i} = {v} ≥ n = {n}: sai bản mã hoặc sai khóa (n khác lúc mã hóa)."
                )
            vals.append(v)
        chars, detail_lines = [], []
        for i, c in enumerate(vals, 1):
            m = pow(c, d, n)
            if m > 0x10FFFF or 0xD800 <= m <= 0xDFFF:
                raise CryptoError(
                    f"Giá trị thứ {i} giải ra mã ký tự {m} không hợp lệ: "
                    "nhiều khả năng sai khóa (p, q, e) hoặc bản mã bị sửa."
                )
            chars.append(chr(m))
            if i <= RSA_MAX_DETAIL:
                detail_lines.append((f" C = {c} → M = {c}^{d} mod {n} = {m}  → '{show_char(chr(m))}'\n", None))
        output = "".join(chars)
        detail.append(("\nBƯỚC 2: GIẢI MÃ  M = C^d mod n\n", "h"))
        detail += detail_lines
        if len(vals) > RSA_MAX_DETAIL:
            detail.append((f" … (chỉ hiển thị {RSA_MAX_DETAIL}/{len(vals)} giá trị đầu)\n", "mut"))
        ok = f"Giải mã RSA xong {len(vals)} giá trị."
    return {"output": output, "detail": detail, "notes": notes, "ok": ok}


# ==========================================================================
#  8. CHỮ KÝ SỐ RSA + SHA-256
# ==========================================================================
def api_rsasign_random_primes():
    p, q = random_prime(), random_prime()
    while q == p:
        q = random_prime()
    return {
        "p": str(p),
        "q": str(q),
        "ok": "Đã tạo ngẫu nhiên hai số nguyên tố p, q khác nhau. Hãy bấm 'Tính toán'.",
    }


def api_rsasign_calc_keys(payload):
    p_text = (payload.get("p") or "").strip()
    q_text = (payload.get("q") or "").strip()
    if not p_text or not q_text:
        raise CryptoError("Vui lòng nhập đầy đủ p và q.")
    if not p_text.isdigit() or not q_text.isdigit():
        raise CryptoError("p và q chỉ được chứa chữ số, không nhập chữ hoặc ký tự đặc biệt.")
    p, q = int(p_text), int(q_text)
    if p == q:
        raise CryptoError("p và q bị trùng nhau. Hãy nhập hai số nguyên tố khác nhau.")
    if not is_prime(p):
        raise CryptoError(f"p = {p} không phải số nguyên tố.")
    if not is_prime(q):
        raise CryptoError(f"q = {q} không phải số nguyên tố.")
    n, phi = p * q, (p - 1) * (q - 1)
    e = choose_e(phi)
    d = pow(e, -1, phi)

    notes = [("ok", f"Tạo khóa thành công: n = {n}, φ(n) = {phi}, e = {e}, d = {d}.")]
    if n.bit_length() < 256:
        notes.append(
            (
                "warn",
                f"n chỉ có {n.bit_length()} bit, nhỏ hơn SHA-256 (256 bit): giá trị băm bị "
                "rút gọn mod n. Chỉ phù hợp để minh họa; thực tế cần n ≥ 2048 bit.",
            )
        )
    return {
        "keys": {
            "p": str(p),
            "q": str(q),
            "n": str(n),
            "phi": str(phi),
            "e": str(e),
            "d": str(d),
            "public": f"({n}, {e})",
            "private": f"({n}, {d})",
        },
        "notes": notes,
    }


def api_rsasign_sign(payload):
    keys = payload.get("keys")
    if not keys:
        raise CryptoError("Chưa có khóa. Hãy nhập p, q và bấm 'Tính toán' trước.")
    message = (payload.get("message") or "").rstrip("\r\n")
    if not message.strip():
        raise CryptoError("Văn bản cần ký đang để trống.")
    n, d = int(keys["n"]), int(keys["d"])
    digest_int, digest_hex = sha256_int(message)
    signature = pow(digest_int % n, d, n)
    return {
        "hash": digest_hex,
        "signature": str(signature),
        "ok": "Ký số thành công: văn bản đã được băm SHA-256 và ký bằng khóa bí mật.",
    }


def api_rsasign_hash(payload):
    message = (payload.get("message") or "").rstrip("\r\n")
    if not message.strip():
        raise CryptoError("Hãy nhập dữ liệu cần băm.")
    return {
        "hash": sha256_int(message)[1],
        "ok": "Đã tính giá trị băm SHA-256 của dữ liệu cần xác minh.",
    }


def api_rsasign_verify(payload):
    keys = payload.get("keys")
    if not keys:
        raise CryptoError("Hãy tạo cặp khóa RSA trước khi xác minh.")
    message = (payload.get("message") or "").rstrip("\r\n")
    sig_text = (payload.get("signature") or "").strip()
    if not message.strip():
        raise CryptoError("Dữ liệu cần xác minh đang để trống.")
    if not sig_text:
        raise CryptoError("Vui lòng nhập chữ ký số.")
    if not re.fullmatch(r"[0-9]+", sig_text):
        raise CryptoError("Chữ ký phải là một số nguyên không âm.")
    n, e = int(keys["n"]), int(keys["e"])
    signature = int(sig_text)
    if signature >= n:
        return {
            "valid": False,
            "recovered": "Không hợp lệ",
            "verify_hash": None,
            "notes": [("err", f"Chữ ký phải nhỏ hơn n = {n}.")],
            "popup_title": "Chữ ký không hợp lệ",
            "popup_msg": f"Chữ ký phải nhỏ hơn n = {n}.",
        }
    digest_int, digest_hex = sha256_int(message)
    recovered = pow(signature, e, n)
    valid = recovered == (digest_int % n)
    if valid:
        return {
            "valid": True,
            "recovered": str(recovered),
            "verify_hash": digest_hex,
            "notes": [("ok", "XÁC MINH THÀNH CÔNG: CHỮ KÝ HỢP LỆ.")],
            "popup_title": "Xác minh thành công",
            "popup_msg": "CHỮ KÝ HỢP LỆ!\nVăn bản khớp với chữ ký và cặp khóa đang dùng.",
        }
    return {
        "valid": False,
        "recovered": str(recovered),
        "verify_hash": digest_hex,
        "notes": [("err", "XÁC MINH THẤT BẠI: CHỮ KÝ KHÔNG HỢP LỆ.")],
        "popup_title": "Xác minh thất bại",
        "popup_msg": (
            "CHỮ KÝ KHÔNG HỢP LỆ!\nVăn bản có thể đã bị sửa đổi, chữ ký sai, "
            "hoặc dùng sai cặp khóa."
        ),
    }


# ==========================================================================
#  9. DIFFIE-HELLMAN
# ==========================================================================
def api_dh_randomize():
    q, a, xa, xb = dh_random_params()
    return {"q": str(q), "a": str(a), "xa": str(xa), "xb": str(xb)}


def api_dh_compute(payload):
    q, a, xa, xb, warns = dh_validate(
        payload.get("q", ""),
        payload.get("a", ""),
        payload.get("xa", ""),
        payload.get("xb", ""),
    )
    ya, yb, ka, kb = dh_exchange(q, a, xa, xb)
    same = ka == kb
    detail_text = "\n".join(
        [
            "Tham số chung : q = %d, α = %d" % (q, a),
            "Khóa riêng    : X_A = %d (Alice), X_B = %d (Bob)" % (xa, xb),
            "Khóa công khai: Y_A = α^X_A mod q = %d^%d mod %d = %d" % (a, xa, q, ya),
            "                Y_B = α^X_B mod q = %d^%d mod %d = %d" % (a, xb, q, yb),
            "Khóa chung    : Alice: K = Y_B^X_A mod q = %d^%d mod %d = %d" % (yb, xa, q, ka),
            "                Bob  : K = Y_A^X_B mod q = %d^%d mod %d = %d" % (ya, xb, q, kb),
        ]
    )
    notes = [("ok", "Trao đổi khóa xong, K = %s." % fmt_num(ka, 40))]
    notes += [("warn", w) for w in warns]
    return {
        "ya": fmt_num(ya),
        "yb": fmt_num(yb),
        "ka": fmt_num(ka),
        "kb": fmt_num(kb),
        "ka_raw": str(ka),
        "kb_raw": str(kb),
        "ka_fmt40": fmt_num(ka, 40),
        "same": same,
        "verdict": (
            "Hai bên cùng có khóa chung K, trao đổi khóa thành công."
            if same
            else "Hai khóa khác nhau, có lỗi!"
        ),
        "detail_text": detail_text,
        "notes": notes,
    }


def api_dh_parse_params(content: str):
    alias = {"q": "q", "alpha": "a", "α": "a", "a": "a", "xa": "xa", "x_a": "xa", "xb": "xb", "x_b": "xb"}
    found = {}
    for line in content.splitlines():
        m = re.fullmatch(r"\s*([A-Za-zα_]+)\s*[=:]\s*(\S+)\s*", line)
        if m and m.group(1).lower() in alias:
            found[alias[m.group(1).lower()]] = m.group(2)
    if not found:
        raise CryptoError("Không tìm thấy tham số nào. Mỗi dòng cần có dạng:\nq=353\nalpha=3\nxa=97\nxb=233")
    missing = [k for k in ("q", "a", "xa", "xb") if k not in found]
    notes = []
    if missing:
        notes.append(("warn", "File thiếu tham số: " + ", ".join(missing) + ". Hãy nhập bổ sung."))
    else:
        notes.append(("ok", "Đã nạp tham số từ file. Bấm 'Tính trao đổi khóa'."))
    return {"params": found, "notes": notes}


def api_dh_crypt(payload):
    ka_raw = payload.get("ka")
    kb_raw = payload.get("kb")
    if ka_raw is None or kb_raw is None or ka_raw == "" or kb_raw == "":
        raise CryptoError("Hãy trao đổi khóa ở bước 1 (với tham số hợp lệ) trước.")
    decrypt = bool(payload.get("decrypt", False))
    text = payload.get("text", "")
    k = int(kb_raw) if decrypt else int(ka_raw)
    res = dh_decrypt(text, k) if decrypt else dh_encrypt(text, k)
    return {
        "output": res,
        "ok": "Giải mã xong." if decrypt else "Mã hóa xong (kết quả dạng hex).",
    }
