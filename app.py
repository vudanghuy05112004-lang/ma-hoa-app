"""Điểm khởi chạy ứng dụng Web Python (Flask) cho Chương trình mã hóa tổng hợp."""

import os

from flask import Flask, jsonify, render_template, request

from giao_dien_web.xu_ly_api import (
    api_caesar_brute_force,
    api_caesar_run,
    api_columnar_check_key,
    api_columnar_run,
    api_des_random_key,
    api_des_run,
    api_dh_compute,
    api_dh_crypt,
    api_dh_parse_params,
    api_dh_randomize,
    api_hill_check,
    api_hill_default,
    api_hill_random,
    api_hill_run,
    api_hill_word,
    api_playfair_matrix,
    api_playfair_run,
    api_rsa_check_key,
    api_rsa_run,
    api_rsasign_calc_keys,
    api_rsasign_hash,
    api_rsasign_random_primes,
    api_rsasign_sign,
    api_rsasign_verify,
    api_vigenere_check_key,
    api_vigenere_run,
    decode_uploaded_bytes,
)
from thuat_toan.hill import MAX_N as HILL_MAX_N
from thuat_toan.playfair import ALPHABET as PLAYFAIR_ALPHABET
from tien_ich import CryptoError

app = Flask(
    __name__,
    template_folder="giao_dien_web/templates",
    static_folder="giao_dien_web/static",
)
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024  # 6 MB

SYSTEMS = [
    ("caesar", "🔑", "Caesar", "Dịch mỗi chữ cái đi k vị trí", "Mã cổ điển"),
    ("hill", "🧮", "Hill", "Mã theo khối bằng ma trận khóa n×n", "Mã cổ điển"),
    ("vigenere", "🗝", "Vigenère", "Cộng chữ cái với từ khóa lặp lại", "Mã cổ điển"),
    ("playfair", "🔤", "Playfair", "Mã hóa từng cặp chữ bằng ma trận 5×5", "Mã cổ điển"),
    ("columnar", "🧱", "Mã hàng", "Hoán vị cột theo khóa số", "Mã cổ điển"),
    ("des", "🔐", "DES", "Mã khối 64 bit, 16 vòng Feistel", "Mã khối"),
    ("rsa", "🔏", "RSA", "Mã hóa khóa công khai (n = p·q)", "Khóa công khai & trao đổi khóa"),
    (
        "rsasign",
        "✍",
        "Chữ ký số RSA",
        "Băm SHA-256 rồi ký bằng khóa bí mật",
        "Khóa công khai & trao đổi khóa",
    ),
    ("dh", "🤝", "Diffie-Hellman", "Trao đổi khóa chung K", "Khóa công khai & trao đổi khóa"),
]

GROUP_COLORS = {
    "Mã cổ điển": "#2563EB",
    "Mã khối": "#0D9488",
    "Khóa công khai & trao đổi khóa": "#7C3AED",
}


def _json_call(fn, *args, **kwargs):
    try:
        res = fn(*args, **kwargs)
        if isinstance(res, dict) and "error" in res and "output" not in res:
            return jsonify(res), 400
        return jsonify(res)
    except CryptoError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"{type(e).__name__}: {e}"}), 500


@app.get("/")
def index():
    return render_template(
        "index.html",
        systems=SYSTEMS,
        group_colors=GROUP_COLORS,
        hill_max_n=HILL_MAX_N,
        playfair_alphabet=list(PLAYFAIR_ALPHABET),
    )


@app.post("/api/read-file")
def route_read_file():
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify({"error": "Chưa chọn file đầu vào."}), 400
    return _json_call(decode_uploaded_bytes, f.read(), f.filename)


@app.post("/api/caesar/run")
def route_caesar_run():
    return _json_call(api_caesar_run, request.get_json(silent=True) or {})


@app.post("/api/caesar/brute-force")
def route_caesar_brute():
    return _json_call(api_caesar_brute_force, request.get_json(silent=True) or {})


@app.post("/api/hill/default")
def route_hill_default():
    return _json_call(api_hill_default, request.get_json(silent=True) or {})


@app.post("/api/hill/random")
def route_hill_random():
    return _json_call(api_hill_random, request.get_json(silent=True) or {})


@app.post("/api/hill/word")
def route_hill_word():
    return _json_call(api_hill_word, request.get_json(silent=True) or {})


@app.post("/api/hill/check")
def route_hill_check():
    return _json_call(api_hill_check, request.get_json(silent=True) or {})


@app.post("/api/hill/run")
def route_hill_run():
    return _json_call(api_hill_run, request.get_json(silent=True) or {})


@app.post("/api/vigenere/check-key")
def route_vigenere_check():
    return _json_call(api_vigenere_check_key, request.get_json(silent=True) or {})


@app.post("/api/vigenere/run")
def route_vigenere_run():
    return _json_call(api_vigenere_run, request.get_json(silent=True) or {})


@app.post("/api/playfair/matrix")
def route_playfair_matrix():
    return _json_call(api_playfair_matrix, request.get_json(silent=True) or {})


@app.post("/api/playfair/run")
def route_playfair_run():
    return _json_call(api_playfair_run, request.get_json(silent=True) or {})


@app.post("/api/columnar/check-key")
def route_columnar_check():
    return _json_call(api_columnar_check_key, request.get_json(silent=True) or {})


@app.post("/api/columnar/run")
def route_columnar_run():
    return _json_call(api_columnar_run, request.get_json(silent=True) or {})


@app.post("/api/des/random-key")
def route_des_random():
    return _json_call(api_des_random_key, request.get_json(silent=True) or {})


@app.post("/api/des/run")
def route_des_run():
    return _json_call(api_des_run, request.get_json(silent=True) or {})


@app.post("/api/rsa/check-key")
def route_rsa_check():
    return _json_call(api_rsa_check_key, request.get_json(silent=True) or {})


@app.post("/api/rsa/run")
def route_rsa_run():
    return _json_call(api_rsa_run, request.get_json(silent=True) or {})


@app.post("/api/rsasign/random-primes")
def route_rsasign_primes():
    return _json_call(api_rsasign_random_primes)


@app.post("/api/rsasign/calc-keys")
def route_rsasign_calc():
    return _json_call(api_rsasign_calc_keys, request.get_json(silent=True) or {})


@app.post("/api/rsasign/sign")
def route_rsasign_sign():
    return _json_call(api_rsasign_sign, request.get_json(silent=True) or {})


@app.post("/api/rsasign/hash")
def route_rsasign_hash():
    return _json_call(api_rsasign_hash, request.get_json(silent=True) or {})


@app.post("/api/rsasign/verify")
def route_rsasign_verify():
    return _json_call(api_rsasign_verify, request.get_json(silent=True) or {})


@app.post("/api/dh/randomize")
def route_dh_randomize():
    return _json_call(api_dh_randomize)


@app.post("/api/dh/compute")
def route_dh_compute():
    return _json_call(api_dh_compute, request.get_json(silent=True) or {})


@app.post("/api/dh/parse-params")
def route_dh_parse():
    f = request.files.get("file")
    if f is None or not f.filename:
        return jsonify({"error": "Chưa chọn file tham số."}), 400
    try:
        decoded = decode_uploaded_bytes(f.read(), f.filename)
        return jsonify(api_dh_parse_params(decoded["text"]))
    except CryptoError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"{type(e).__name__}: {e}"}), 500


@app.post("/api/dh/crypt")
def route_dh_crypt():
    return _json_call(api_dh_crypt, request.get_json(silent=True) or {})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
