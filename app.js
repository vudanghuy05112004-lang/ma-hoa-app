(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const LOG_ICONS = { ok: "✔", warn: "⚠", err: "✖", info: "ℹ" };

  const CIPHER_META = {
    caesar: {
      title: "🔑 Mã hóa Caesar",
      subtitle:
        "Dịch mỗi chữ cái đi k vị trí trong bảng chữ cái; chữ số, dấu câu và chữ có dấu được giữ nguyên. Mọi trường hợp đặc biệt được báo ở mục Thông báo.",
    },
    hill: {
      title: "🧮 Mã hóa Hill",
      subtitle: `Mã hóa theo khối n chữ cái bằng ma trận khóa n×n (n = 2…${window.APP_META.hillMaxN}) trên Z26, A=0 … Z=25;  mã hóa C = K·P,  giải mã P = K⁻¹·C (mod 26).`,
    },
    vigenere: {
      title: "🗝 Mã Vigenère",
      subtitle: "Mã hóa và giải mã văn bản bằng một từ khóa lặp lại (cộng/trừ từng chữ cái trên Z26).",
    },
    playfair: {
      title: "🔤 Mã Playfair",
      subtitle: "Ma trận 5×5 dựng từ từ khóa (I và J dùng chung một ô); mã hóa theo từng cặp chữ cái.",
    },
    columnar: {
      title: "🧱 Mã hàng (hoán vị cột)",
      subtitle:
        "Viết bản rõ theo từng hàng vào bảng có m cột (m = số phần tử của khóa), rồi đọc các cột theo thứ tự số khóa tăng dần.",
    },
    des: {
      title: "🔐 DES – Data Encryption Standard",
      subtitle: "Mã khối 64 bit, khóa 64 bit (56 bit hiệu dụng), 16 vòng Feistel, chế độ ECB.",
    },
    rsa: {
      title: "🔑 RSA – mã hóa khóa công khai",
      subtitle:
        "Mã hóa từng ký tự: C = M^e mod n;  giải mã: M = C^d mod n. Bản mã là dãy số nguyên cách nhau bởi khoảng trắng. (RSA 'sách giáo khoa' – chỉ dùng để học.)",
    },
  };

  const state = {
    currentView: "menu",
    currentCipher: null,
    cipherPages: {}, // per-cipher saved UI state { mode, inp, out, detail, logs, activeTab }
    hillN: 2,
    rsasignKeys: null,
    dh: { ka: null, kb: null, initialized: false },
    fileCallback: null,
  };

  function defaultCipherState() {
    return {
      mode: "enc",
      inp: "",
      out: "",
      detail: [["Chưa có dữ liệu. Hãy thực hiện mã hóa / giải mã để xem từng bước tại đây.\n", "mut"]],
      logs: [],
      activeTab: "io",
    };
  }

  // =========================================================================
  //  Helpers: API, Logs, Modal, Clipboard, File Open/Save
  // =========================================================================
  async function apiPost(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {}),
    });
    const data = await res.json();
    if (!res.ok) {
      const err = new Error(data.error || "Đã xảy ra lỗi.");
      err.payload = data;
      throw err;
    }
    return data;
  }

  function renderLogEntries(boxId, entries) {
    const box = $(boxId);
    box.innerHTML = "";
    for (const [lvl, msg] of entries) {
      const div = document.createElement("div");
      div.className = `log-entry log-${lvl}`;
      div.textContent = `${LOG_ICONS[lvl] || "ℹ"}  ${msg}`;
      box.appendChild(div);
    }
    box.scrollTop = box.scrollHeight;
  }

  function appendLog(boxId, lvl, msg) {
    const box = $(boxId);
    const div = document.createElement("div");
    div.className = `log-entry log-${lvl}`;
    div.textContent = `${LOG_ICONS[lvl] || "ℹ"}  ${msg}`;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
    if (boxId === "cipher-log" && state.currentCipher) {
      state.cipherPages[state.currentCipher].logs.push([lvl, msg]);
    }
  }

  function clearLog(boxId) {
    $(boxId).innerHTML = "";
    if (boxId === "cipher-log" && state.currentCipher && state.cipherPages[state.currentCipher]) {
      state.cipherPages[state.currentCipher].logs = [];
    }
  }

  function openModal({ title, text, mono = false, buttons = null }) {
    $("modal-title").textContent = title;
    const body = $("modal-body");
    body.className = "modal-body" + (mono ? " mono" : "");
    body.textContent = text;
    const foot = $("modal-foot");
    foot.innerHTML = "";
    const list = buttons || [{ label: "Đóng", cls: "btn btn-primary", onClick: closeModal }];
    for (const b of list) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = b.cls || "btn btn-light";
      btn.textContent = b.label;
      btn.addEventListener("click", b.onClick);
      foot.appendChild(btn);
    }
    $("modal-backdrop").classList.remove("hidden");
  }

  function closeModal() {
    $("modal-backdrop").classList.add("hidden");
  }

  $("modal-close-x").addEventListener("click", closeModal);
  $("modal-backdrop").addEventListener("click", (e) => {
    if (e.target === $("modal-backdrop")) closeModal();
  });

  function showConfirm(title, message) {
    return new Promise((resolve) => {
      openModal({
        title,
        text: message,
        buttons: [
          {
            label: "Hủy",
            cls: "btn btn-light",
            onClick: () => {
              closeModal();
              resolve(false);
            },
          },
          {
            label: "Tiếp tục",
            cls: "btn btn-primary",
            onClick: () => {
              closeModal();
              resolve(true);
            },
          },
        ],
      });
    });
  }

  function showHelp() {
    openModal({
      title: "Hướng dẫn sử dụng",
      text:
        "Chọn hệ mã hóa ở menu chính (hoặc menu 'Hệ mật mã', phím tắt Ctrl+1 … Ctrl+9).\n" +
        "Nút '← Về menu' (hoặc Ctrl+M) để quay lại.\n\n" +
        "Các hệ mã Caesar, Hill, Vigenère, Playfair, Mã hàng, DES, RSA:\n" +
        "  1. Chọn Mã hóa hoặc Giải mã, nhập khóa ở khung 'Cài đặt'.\n" +
        "  2. Nhập văn bản vào ô bên trái hoặc bấm 'Mở file…'.\n" +
        "  3. Bấm THỰC HIỆN (Ctrl+Enter). Kết quả ở ô bên phải, từng bước ở tab 'Chi tiết thuật toán'.\n" +
        "  4. 'Dùng kết quả làm đầu vào' giúp thử vòng khứ hồi mã hóa → giải mã.\n\n" +
        "Chữ ký số RSA: tạo khóa → ký văn bản → xác minh chữ ký.\n" +
        "Diffie-Hellman: bước 1 trao đổi khóa, bước 2 dùng khóa chung K để mã hóa / giải mã.\n\n" +
        "Mọi thông báo, lưu ý và lỗi hiện ở khung 'Thông báo' phía dưới mỗi trang.",
    });
  }

  function copyText(text, logId, emptyMsg, okMsg) {
    if (!text.trim()) {
      appendLog(logId, "warn", emptyMsg);
      return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        () => appendLog(logId, "ok", okMsg),
        () => fallbackCopy(text, logId, okMsg)
      );
    } else {
      fallbackCopy(text, logId, okMsg);
    }
  }

  function fallbackCopy(text, logId, okMsg) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
    appendLog(logId, "ok", okMsg);
  }

  function downloadText(text, filename, logId) {
    if (!text.trim()) {
      appendLog(logId, "warn", "Chưa có kết quả để lưu. Hãy bấm THỰC HIỆN trước.");
      return;
    }
    const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    appendLog(logId, "ok", `Đã tải xuống kết quả: ${filename}`);
  }

  const fileInput = $("hidden-file-input");
  function pickFile(cb) {
    state.fileCallback = cb;
    fileInput.value = "";
    fileInput.click();
  }

  fileInput.addEventListener("change", async () => {
    const f = fileInput.files && fileInput.files[0];
    if (!f || !state.fileCallback) return;
    const cb = state.fileCallback;
    state.fileCallback = null;
    await cb(f);
  });

  async function openTextFileInto(file, logId, onLoaded) {
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await fetch("/api/read-file", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Không đọc được file");
      onLoaded(data.text);
      for (const [lvl, msg] of data.notes || []) {
        appendLog(logId, lvl, msg);
      }
      appendLog(
        logId,
        "ok",
        `Đã mở file (${Number(data.length).toLocaleString("en-US")} ký tự): ${data.filename}`
      );
    } catch (err) {
      const msg = err.message || String(err);
      appendLog(logId, "err", msg.replace(/\s+/g, " ").trim());
      openModal({ title: "Không đọc được file", text: msg });
    }
  }

  // =========================================================================
  //  Navigation & Menubar
  // =========================================================================
  document.querySelectorAll(".menu-trigger").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const parent = btn.closest(".menu-item");
      const wasOpen = parent.classList.contains("open");
      document.querySelectorAll(".menu-item").forEach((m) => m.classList.remove("open"));
      if (!wasOpen) parent.classList.add("open");
    });
  });

  document.addEventListener("click", () => {
    document.querySelectorAll(".menu-item").forEach((m) => m.classList.remove("open"));
  });

  function saveCurrentCipherState() {
    if (!state.currentCipher) return;
    const st = state.cipherPages[state.currentCipher];
    if (!st) return;
    st.inp = $("txt-in").value;
    st.out = $("txt-out").value;
  }

  function showView(key) {
    document.querySelectorAll(".menu-item").forEach((m) => m.classList.remove("open"));
    saveCurrentCipherState();

    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    if (key === "menu") {
      $("view-menu").classList.add("active");
      state.currentView = "menu";
      state.currentCipher = null;
      document.title = "Chương trình mã hóa tổng hợp";
      return;
    }

    const sysInfo = window.APP_META.systems.find((s) => s[0] === key);
    document.title = "Chương trình mã hóa tổng hợp – " + (sysInfo ? sysInfo[2] : key);

    if (key === "rsasign") {
      $("view-rsasign").classList.add("active");
      state.currentView = "rsasign";
      state.currentCipher = null;
      if ($("sig-log").children.length === 0) {
        appendLog(
          "sig-log",
          "info",
          "Sẵn sàng. Hãy tạo cặp khóa RSA (nhập p, q hoặc bấm 'Ngẫu nhiên' rồi 'Tính toán')."
        );
      }
      return;
    }

    if (key === "dh") {
      $("view-dh").classList.add("active");
      state.currentView = "dh";
      state.currentCipher = null;
      if (!state.dh.initialized) {
        state.dh.initialized = true;
        dhCompute(true);
      }
      return;
    }

    // Standard CipherPage
    state.currentView = "cipher";
    state.currentCipher = key;
    if (!state.cipherPages[key]) {
      state.cipherPages[key] = defaultCipherState();
    }
    const st = state.cipherPages[key];

    const meta = CIPHER_META[key];
    $("cipher-title").textContent = meta.title;
    $("cipher-subtitle").textContent = meta.subtitle;

    document.querySelectorAll(".settings-pane").forEach((p) => p.classList.remove("active"));
    $(`settings-${key}`).classList.add("active");

    $("btn-caesar-brute").classList.toggle("hidden", key !== "caesar");

    $("txt-in").value = st.inp;
    $("txt-out").value = st.out;
    setCipherMode(st.mode, false);
    renderRichDetail(st.detail);
    renderLogEntries("cipher-log", st.logs);
    setCipherTab(st.activeTab);

    $("view-cipher").classList.add("active");
  }

  $("menu-go-home").addEventListener("click", () => showView("menu"));
  $("menu-open-help").addEventListener("click", showHelp);
  $("btn-menu-help").addEventListener("click", showHelp);
  document.querySelectorAll(".btn-back-menu").forEach((b) =>
    b.addEventListener("click", () => showView("menu"))
  );
  document.querySelectorAll(".menu-card, .menu-sys-btn").forEach((b) =>
    b.addEventListener("click", () => showView(b.dataset.sys))
  );

  // Global keyboard shortcuts matching Tkinter
  document.addEventListener("keydown", (e) => {
    if (!e.ctrlKey || e.altKey) return;
    if (e.key >= "1" && e.key <= "9") {
      e.preventDefault();
      const idx = parseInt(e.key, 10) - 1;
      const sys = window.APP_META.systems[idx];
      if (sys) showView(sys[0]);
    } else if (e.key.toLowerCase() === "m") {
      e.preventDefault();
      showView("menu");
    } else if (e.key === "Enter" && state.currentView === "cipher") {
      e.preventDefault();
      runCurrentCipher();
    }
  });

  // =========================================================================
  //  CipherPage Common Logic (7 algorithms)
  // =========================================================================
  function getCipherHint(sys, dec) {
    switch (sys) {
      case "caesar":
        return dec ? "P = (C − k) mod 26" : "C = (P + k) mod 26";
      case "hill":
        return dec ? "P = K⁻¹·C (mod 26)" : "C = K·P (mod 26)";
      case "vigenere":
        return dec ? "x = (y − k) mod 26" : "y = (x + k) mod 26";
      case "playfair":
        return dec
          ? "Nhập bản mã Playfair (các chữ cái, có hoặc không có khoảng trắng)."
          : "Nhập văn bản (tiếng Việt có dấu được tự bỏ dấu). Kết quả là các cặp chữ.";
      case "columnar":
        return "Giữ nguyên mọi ký tự (kể cả khoảng trắng và tiếng Việt).";
      case "des":
        if ($("des-data-fmt").value === "hex") {
          return "Nhập chuỗi hex, độ dài là bội của 16 ký tự (VD: 0123456789ABCDEF).";
        }
        return dec
          ? "Nhập bản mã dạng hex (đúng như kết quả khi mã hóa)."
          : "Nhập văn bản bất kỳ (hỗ trợ tiếng Việt). Kết quả là bản mã dạng hex.";
      case "rsa":
        return dec
          ? "Nhập dãy số bản mã, cách nhau bởi khoảng trắng."
          : "Nhập văn bản (mã hóa từng ký tự).";
      default:
        return "";
    }
  }

  function setCipherMode(mode, save = true) {
    const sys = state.currentCipher;
    if (!sys) return;
    if (save && state.cipherPages[sys]) {
      state.cipherPages[sys].mode = mode;
    }
    const dec = mode === "dec";
    document.querySelectorAll("#cipher-mode .seg-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.mode === mode);
    });
    $("lbl-in").textContent = dec ? "Bản mã (đầu vào)" : "Bản rõ (đầu vào)";
    $("lbl-out").textContent = dec ? "Bản rõ (kết quả)" : "Bản mã (kết quả)";
    $("cipher-hint").textContent = getCipherHint(sys, dec);
  }

  document.querySelectorAll("#cipher-mode .seg-btn").forEach((btn) => {
    btn.addEventListener("click", () => setCipherMode(btn.dataset.mode));
  });

  function setCipherTab(tab) {
    if (state.currentCipher && state.cipherPages[state.currentCipher]) {
      state.cipherPages[state.currentCipher].activeTab = tab;
    }
    document.querySelectorAll("#view-cipher .tab-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.tab === tab);
    });
    $("tab-io").classList.toggle("active", tab === "io");
    $("tab-detail").classList.toggle("active", tab === "detail");
  }

  document.querySelectorAll("#view-cipher .tab-btn").forEach((b) => {
    b.addEventListener("click", () => setCipherTab(b.dataset.tab));
  });

  function renderRichDetail(pieces) {
    const box = $("detail-box");
    box.innerHTML = "";
    for (const [text, tag] of pieces || []) {
      if (!tag) {
        box.appendChild(document.createTextNode(text));
      } else {
        const span = document.createElement("span");
        span.className = `tag-${tag}`;
        span.textContent = text;
        box.appendChild(span);
      }
    }
  }

  $("btn-open-in").addEventListener("click", () => {
    pickFile((file) =>
      openTextFileInto(file, "cipher-log", (text) => {
        $("txt-in").value = text;
        if (state.currentCipher) state.cipherPages[state.currentCipher].inp = text;
      })
    );
  });
  $("btn-clear-in").addEventListener("click", () => {
    $("txt-in").value = "";
    if (state.currentCipher) state.cipherPages[state.currentCipher].inp = "";
  });
  $("btn-copy-out").addEventListener("click", () =>
    copyText(
      $("txt-out").value,
      "cipher-log",
      "Chưa có kết quả để sao chép.",
      "Đã sao chép kết quả vào clipboard."
    )
  );
  $("btn-save-out").addEventListener("click", () =>
    downloadText($("txt-out").value, `${state.currentCipher || "ket_qua"}_ket_qua.txt`, "cipher-log")
  );

  $("btn-swap").addEventListener("click", () => {
    const sys = state.currentCipher;
    const out = $("txt-out").value;
    clearLog("cipher-log");
    if (!out.trim()) {
      appendLog("cipher-log", "warn", "Chưa có kết quả để chuyển sang đầu vào.");
      return;
    }
    $("txt-in").value = out;
    $("txt-out").value = "";
    state.cipherPages[sys].inp = out;
    state.cipherPages[sys].out = "";
    const nextMode = state.cipherPages[sys].mode === "dec" ? "enc" : "dec";
    setCipherMode(nextMode);
    appendLog(
      "cipher-log",
      "info",
      "Đã chuyển kết quả thành đầu vào và đổi chế độ – bấm THỰC HIỆN để kiểm tra vòng khứ hồi."
    );
  });

  $("btn-clear").addEventListener("click", () => {
    const sys = state.currentCipher;
    $("txt-in").value = "";
    $("txt-out").value = "";
    const defDetail = [["Chưa có dữ liệu. Hãy thực hiện mã hóa / giải mã để xem từng bước tại đây.\n", "mut"]];
    state.cipherPages[sys].inp = "";
    state.cipherPages[sys].out = "";
    state.cipherPages[sys].detail = defDetail;
    renderRichDetail(defDetail);
    clearLog("cipher-log");
    appendLog("cipher-log", "info", "Đã xóa dữ liệu (cài đặt khóa được giữ lại).");
  });

  $("btn-sample").addEventListener("click", loadSampleForCurrent);
  $("btn-run").addEventListener("click", () => runCurrentCipher());

  async function loadSampleForCurrent() {
    const sys = state.currentCipher;
    clearLog("cipher-log");
    setCipherMode("enc");
    let sampleText = "";
    if (sys === "caesar") {
      $("caesar-key").value = "3";
      updateCaesarAlpha();
      sampleText = "Hello, World! Meet me at noon.";
    } else if (sys === "hill") {
      $("hill-size").value = "2";
      await buildHillGrid(2, [
        [3, 3],
        [2, 5],
      ]);
      sampleText = "Meet me at noon";
    } else if (sys === "vigenere") {
      $("vig-key").value = "CIPHER";
      checkVigenereKey();
      sampleText = "meet me at sunset";
    } else if (sys === "playfair") {
      $("pf-key").value = "MONARCHY";
      await updatePlayfairMatrix();
      sampleText = "Chào các bạn, hãy giữ bí mật thông điệp này!";
    } else if (sys === "columnar") {
      $("col-key").value = "3, 6, 2, 1, 5, 4";
      checkColumnarKey();
      sampleText = "ATTACK POSTPONED UNTIL TWO AM";
    } else if (sys === "des") {
      $("des-key-fmt").value = "hex";
      $("des-data-fmt").value = "hex";
      $("des-key").value = "133457799BBCDFF1";
      checkDesKey();
      setCipherMode("enc");
      appendLog(
        "cipher-log",
        "info",
        "Đã nạp ví dụ trong bài giảng: M = 0123456789ABCDEF, K = 133457799BBCDFF1 → bản mã mong đợi 85E813540F0AB405."
      );
      sampleText = "0123456789ABCDEF";
    } else if (sys === "rsa") {
      $("rsa-p").value = "61";
      $("rsa-q").value = "53";
      $("rsa-e").value = "17";
      checkRsaKey();
      sampleText = "HI";
    }
    $("txt-in").value = sampleText;
    state.cipherPages[sys].inp = sampleText;
  }

  async function runCurrentCipher(extra = {}) {
    const sys = state.currentCipher;
    if (!sys) return;
    clearLog("cipher-log");
    const st = state.cipherPages[sys];
    const dec = st.mode === "dec";
    const data = $("txt-in").value;
    st.inp = data;

    try {
      let res;
      if (sys === "caesar") {
        res = await apiPost("/api/caesar/run", {
          data,
          key: $("caesar-key").value,
          decrypt: dec,
        });
      } else if (sys === "hill") {
        res = await apiPost("/api/hill/run", {
          data,
          cells: readHillCells(),
          keep: $("hill-keep").checked,
          decrypt: dec,
        });
        if (res.info_lines) setHillInfo(res.info_lines, res.info_ok);
      } else if (sys === "vigenere") {
        res = await apiPost("/api/vigenere/run", {
          data,
          key: $("vig-key").value,
          decrypt: dec,
          keep: $("vig-keep").checked,
          remove_accent: $("vig-acc").checked,
        });
      } else if (sys === "playfair") {
        res = await apiPost("/api/playfair/run", {
          data,
          key: $("pf-key").value,
          decrypt: dec,
          strip_pad: $("pf-strip").checked,
          filler: $("pf-filler").value,
        });
      } else if (sys === "columnar") {
        res = await apiPost("/api/columnar/run", {
          data,
          key: $("col-key").value,
          decrypt: dec,
        });
      } else if (sys === "des") {
        res = await apiPost("/api/des/run", {
          data,
          key: $("des-key").value,
          key_format: $("des-key-fmt").value,
          hex_mode: $("des-data-fmt").value === "hex",
          trace_on: $("des-trace").checked,
          decrypt: dec,
          confirm_weak: Boolean(extra.confirm_weak),
        });
        if (res.weak_warning) {
          const proceed = await showConfirm(res.title, res.message);
          if (proceed) {
            return runCurrentCipher({ confirm_weak: true });
          }
          return;
        }
      } else if (sys === "rsa") {
        res = await apiPost("/api/rsa/run", {
          data,
          p: $("rsa-p").value,
          q: $("rsa-q").value,
          e: $("rsa-e").value,
          decrypt: dec,
        });
      }

      $("txt-out").value = res.output;
      st.out = res.output;
      st.detail = res.detail || [];
      renderRichDetail(st.detail);
      for (const [lvl, msg] of res.notes || []) {
        appendLog("cipher-log", lvl, msg);
      }
      appendLog("cipher-log", "ok", res.ok);
    } catch (err) {
      const payload = err.payload || {};
      if (payload.info_lines) setHillInfo(payload.info_lines, payload.info_ok);
      for (const [lvl, msg] of payload.notes || []) {
        appendLog("cipher-log", lvl, msg);
      }
      const msg = err.message || String(err);
      appendLog("cipher-log", "err", msg.replace(/\s+/g, " ").trim());
      openModal({ title: "Lỗi", text: msg });
    }
  }

  // =========================================================================
  //  1. Caesar live UI & Brute Force
  // =========================================================================
  function updateCaesarAlpha() {
    const raw = $("caesar-key").value.trim();
    if (!/^[+-]?\d+$/.test(raw)) {
      $("caesar-alpha").textContent = "";
      return;
    }
    const k = ((parseInt(raw, 10) % 26) + 26) % 26;
    const plain = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    $("caesar-alpha").textContent = `Gốc : ${plain}\nMã  : ${plain.slice(k) + plain.slice(0, k)}`;
  }
  $("caesar-key").addEventListener("input", updateCaesarAlpha);
  $("caesar-key").addEventListener("keydown", (e) => {
    if (e.key === "Enter") runCurrentCipher();
  });
  updateCaesarAlpha();

  $("btn-caesar-brute").addEventListener("click", async () => {
    clearLog("cipher-log");
    try {
      const res = await apiPost("/api/caesar/brute-force", { data: $("txt-in").value });
      for (const [lvl, msg] of res.notes || []) {
        appendLog("cipher-log", lvl, msg);
      }
      const lines = res.rows
        .map((r) => `k = ${String(r.k).padStart(2, " ")}: ${r.text}`)
        .join("\n\n");
      openModal({
        title: "Thử toàn bộ 26 khóa (tấn công vét cạn)",
        text: lines,
        mono: true,
      });
    } catch (err) {
      appendLog("cipher-log", "err", err.message);
    }
  });

  // =========================================================================
  //  2. Hill UI
  // =========================================================================
  function renderHillGrid(M) {
    const n = M.length;
    state.hillN = n;
    const grid = $("hill-matrix");
    grid.innerHTML = "";
    grid.style.gridTemplateColumns = `repeat(${n}, 44px)`;
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < n; j++) {
        const inp = document.createElement("input");
        inp.type = "text";
        inp.className = "hill-cell";
        inp.value = String(M[i][j]);
        inp.dataset.r = String(i);
        inp.dataset.c = String(j);
        grid.appendChild(inp);
      }
    }
    setHillInfo([], null);
  }

  function readHillCells() {
    const n = state.hillN;
    const M = Array.from({ length: n }, () => Array(n).fill("0"));
    $("hill-matrix")
      .querySelectorAll(".hill-cell")
      .forEach((inp) => {
        M[parseInt(inp.dataset.r, 10)][parseInt(inp.dataset.c, 10)] = inp.value;
      });
    return M;
  }

  function setHillInfo(lines, okFlag) {
    const box = $("hill-key-info");
    box.textContent = (lines || []).join("\n");
    box.classList.remove("good", "bad");
    if (okFlag === true) box.classList.add("good");
    else if (okFlag === false) box.classList.add("bad");
  }

  async function buildHillGrid(n, values = null) {
    if (values) {
      renderHillGrid(values);
      return;
    }
    const res = await apiPost("/api/hill/default", { n });
    renderHillGrid(res.matrix);
  }

  async function onHillSizeChange() {
    const raw = $("hill-size").value.trim();
    const cur = state.hillN;
    const maxN = window.APP_META.hillMaxN;
    const n = /^[+-]?\d+$/.test(raw) ? parseInt(raw, 10) : NaN;
    if (Number.isNaN(n) || n < 2 || n > maxN) {
      clearLog("cipher-log");
      appendLog(
        "cipher-log",
        "err",
        `Cỡ ma trận '${raw}' không hợp lệ: phải là số nguyên từ 2 đến ${maxN}. Giữ nguyên cỡ ${cur}×${cur}.`
      );
      $("hill-size").value = String(cur);
      return;
    }
    if (n === cur) return;
    clearLog("cipher-log");
    await buildHillGrid(n);
    appendLog(
      "cipher-log",
      "info",
      `Đã đổi cỡ ma trận thành ${n}×${n}: mỗi khối gồm ${n} chữ cái. Khóa cũ bị thay bằng khóa mặc định (khả nghịch).`
    );
    if (n > 6) {
      appendLog(
        "cipher-log",
        "info",
        `Ma trận lớn: dùng thanh cuộn để xem/sửa các ô; khóa bằng chữ cần đúng ${n * n} chữ cái.`
      );
    }
  }

  $("hill-size").addEventListener("change", onHillSizeChange);
  $("hill-random").addEventListener("click", async () => {
    clearLog("cipher-log");
    const res = await apiPost("/api/hill/random", { n: state.hillN });
    renderHillGrid(res.matrix);
    setHillInfo(res.info_lines, res.info_ok);
    for (const [lvl, msg] of res.notes) appendLog("cipher-log", lvl, msg);
  });
  $("hill-check").addEventListener("click", async () => {
    clearLog("cipher-log");
    const res = await apiPost("/api/hill/check", { cells: readHillCells() });
    setHillInfo(res.info_lines, res.info_ok);
    for (const [lvl, msg] of res.notes) appendLog("cipher-log", lvl, msg);
  });
  $("hill-apply-word").addEventListener("click", applyHillWord);
  $("hill-word").addEventListener("keydown", (e) => {
    if (e.key === "Enter") applyHillWord();
  });

  async function applyHillWord() {
    clearLog("cipher-log");
    try {
      const res = await apiPost("/api/hill/word", {
        n: state.hillN,
        word: $("hill-word").value,
      });
      renderHillGrid(res.matrix);
      setHillInfo(res.info_lines, res.info_ok);
      for (const [lvl, msg] of res.notes) appendLog("cipher-log", lvl, msg);
    } catch (err) {
      appendLog("cipher-log", "err", err.message);
    }
  }

  renderHillGrid([
    [3, 3],
    [2, 5],
  ]);

  // =========================================================================
  //  3. Vigenère live check
  // =========================================================================
  async function checkVigenereKey() {
    const res = await apiPost("/api/vigenere/check-key", { key: $("vig-key").value });
    const hint = $("vig-key-hint");
    const inp = $("vig-key");
    hint.textContent = res.text;
    hint.className = "lbl-small " + (res.status === "ok" ? "txt-ok" : res.status === "err" ? "txt-err" : "txt-muted");
    inp.classList.toggle("input-err", res.status === "err");
  }
  $("vig-key").addEventListener("input", checkVigenereKey);
  checkVigenereKey();

  // =========================================================================
  //  4. Playfair live 5x5 matrix
  // =========================================================================
  async function updatePlayfairMatrix() {
    const res = await apiPost("/api/playfair/matrix", { key: $("pf-key").value });
    const grid = $("pf-matrix");
    grid.innerHTML = "";
    res.matrix.forEach((ch, idx) => {
      const cell = document.createElement("div");
      cell.className = "pf-cell" + (idx < res.n_key ? " in-key" : "");
      cell.textContent = ch;
      grid.appendChild(cell);
    });
    const hint = $("pf-key-hint");
    hint.textContent = res.message;
    const cls =
      res.status === "ok"
        ? "txt-ok"
        : res.status === "warn"
        ? "txt-warn"
        : res.status === "err"
        ? "txt-err"
        : "txt-muted";
    hint.className = "lbl-small mt-6 " + cls;
  }
  $("pf-key").addEventListener("input", updatePlayfairMatrix);
  updatePlayfairMatrix();

  // =========================================================================
  //  5. Columnar live check
  // =========================================================================
  async function checkColumnarKey() {
    const res = await apiPost("/api/columnar/check-key", { key: $("col-key").value });
    const hint = $("col-key-hint");
    hint.textContent = res.text;
    const cls =
      res.status === "ok"
        ? "txt-ok"
        : res.status === "warn"
        ? "txt-warn"
        : res.status === "err"
        ? "txt-err"
        : "txt-muted";
    hint.className = "lbl-small " + cls;
  }
  $("col-key").addEventListener("input", checkColumnarKey);
  $("col-key").addEventListener("keydown", (e) => {
    if (e.key === "Enter") runCurrentCipher();
  });
  checkColumnarKey();

  // =========================================================================
  //  6. DES live check & random key
  // =========================================================================
  function checkDesKey() {
    const fmt = $("des-key-fmt").value;
    const key = $("des-key").value;
    const lbl = $("des-key-hint");
    if (!key) {
      lbl.textContent = "Chưa nhập khóa";
      lbl.className = "lbl-small txt-muted";
      return;
    }
    let ok = false;
    let msg = "";
    if (fmt === "hex") {
      const s = key.replace(/\s+/g, "");
      ok = s.length === 16 && /^[0-9A-Fa-f]+$/.test(s);
      const bad = /[^0-9A-Fa-f]/.test(s) ? "  – có ký tự không hợp lệ" : "";
      msg = `${s.length}/16 ký tự hex${bad}`;
    } else {
      const ascii = /^[\x00-\x7F]*$/.test(key);
      ok = key.length === 8 && ascii;
      msg = `${key.length}/8 ký tự${ascii ? "" : "  – chỉ ASCII"}`;
    }
    lbl.textContent = (ok ? "✔ " : "✖ ") + msg;
    lbl.className = "lbl-small " + (ok ? "txt-ok" : "txt-err");
  }
  $("des-key").addEventListener("input", checkDesKey);
  $("des-key-fmt").addEventListener("change", checkDesKey);
  $("des-data-fmt").addEventListener("change", () => {
    if (state.currentCipher === "des") {
      setCipherMode(state.cipherPages.des.mode, false);
    }
  });
  $("des-random-key").addEventListener("click", async () => {
    const res = await apiPost("/api/des/random-key", { key_format: $("des-key-fmt").value });
    $("des-key").value = res.key;
    checkDesKey();
    appendLog("cipher-log", "info", res.note);
  });
  checkDesKey();

  // =========================================================================
  //  7. RSA live check
  // =========================================================================
  async function checkRsaKey() {
    const res = await apiPost("/api/rsa/check-key", {
      p: $("rsa-p").value,
      q: $("rsa-q").value,
      e: $("rsa-e").value,
    });
    const info = $("rsa-key-info");
    info.textContent = res.text;
    info.className =
      "rsa-key-info " + (res.status === "ok" ? "txt-ok" : res.status === "err" ? "txt-err" : "txt-muted");
  }
  ["rsa-p", "rsa-q", "rsa-e"].forEach((id) => $(id).addEventListener("input", checkRsaKey));
  checkRsaKey();

  // =========================================================================
  //  8. Chữ ký số RSA (rsasign)
  // =========================================================================
  $("sig-random").addEventListener("click", async () => {
    clearLog("sig-log");
    const res = await apiPost("/api/rsasign/random-primes");
    $("sig-p").value = res.p;
    $("sig-q").value = res.q;
    appendLog("sig-log", "ok", res.ok);
  });

  $("sig-calc").addEventListener("click", async () => {
    clearLog("sig-log");
    try {
      const res = await apiPost("/api/rsasign/calc-keys", {
        p: $("sig-p").value,
        q: $("sig-q").value,
      });
      const k = res.keys;
      state.rsasignKeys = k;
      $("sig-n").value = k.n;
      $("sig-phi").value = k.phi;
      $("sig-e").value = k.e;
      $("sig-d").value = k.d;
      $("sig-pub").value = k.public;
      $("sig-priv").value = k.private;
      $("sig-signature").value = "";
      $("sig-verify-sig").value = "";
      for (const [lvl, msg] of res.notes) appendLog("sig-log", lvl, msg);
    } catch (err) {
      state.rsasignKeys = null;
      ["sig-n", "sig-phi", "sig-e", "sig-d", "sig-pub", "sig-priv"].forEach((id) => ($(id).value = ""));
      appendLog("sig-log", "err", err.message);
      openModal({ title: "Dữ liệu không hợp lệ", text: err.message });
    }
  });

  $("sig-open-sign").addEventListener("click", () => {
    pickFile((f) => openTextFileInto(f, "sig-log", (t) => ($("sig-sign-text").value = t)));
  });
  $("sig-open-verify").addEventListener("click", () => {
    pickFile((f) => openTextFileInto(f, "sig-log", (t) => ($("sig-verify-text").value = t)));
  });

  $("sig-btn-sign").addEventListener("click", async () => {
    clearLog("sig-log");
    try {
      const res = await apiPost("/api/rsasign/sign", {
        keys: state.rsasignKeys,
        message: $("sig-sign-text").value,
      });
      $("sig-sign-hash").value = res.hash;
      $("sig-signature").value = res.signature;
      appendLog("sig-log", "ok", res.ok);
    } catch (err) {
      const lvl = err.message.includes("Chưa có khóa") ? "warn" : "err";
      appendLog("sig-log", lvl, err.message);
    }
  });

  $("sig-btn-hash").addEventListener("click", async () => {
    clearLog("sig-log");
    try {
      const res = await apiPost("/api/rsasign/hash", { message: $("sig-verify-text").value });
      $("sig-verify-hash").value = res.hash;
      appendLog("sig-log", "ok", res.ok);
    } catch (err) {
      $("sig-verify-hash").value = "";
      appendLog("sig-log", "err", err.message);
    }
  });

  $("sig-copy").addEventListener("click", () =>
    copyText(
      $("sig-signature").value.trim(),
      "sig-log",
      "Chưa có chữ ký. Hãy ký văn bản trước khi sao chép.",
      "Đã sao chép chữ ký số vào clipboard."
    )
  );

  $("sig-paste").addEventListener("click", () => {
    const val = $("sig-signature").value.trim();
    if (!val) {
      appendLog("sig-log", "warn", "Chưa có chữ ký nào được tạo.");
      return;
    }
    $("sig-verify-sig").value = val;
    appendLog("sig-log", "info", "Đã điền chữ ký vừa tạo vào ô xác minh.");
  });

  $("sig-btn-verify").addEventListener("click", async () => {
    clearLog("sig-log");
    try {
      const res = await apiPost("/api/rsasign/verify", {
        keys: state.rsasignKeys,
        message: $("sig-verify-text").value,
        signature: $("sig-verify-sig").value,
      });
      if (res.verify_hash !== null) $("sig-verify-hash").value = res.verify_hash;
      $("sig-recovered").value = res.recovered;
      for (const [lvl, msg] of res.notes) appendLog("sig-log", lvl, msg);
      openModal({ title: res.popup_title, text: res.popup_msg });
    } catch (err) {
      const lvl = err.message.includes("Hãy tạo cặp khóa") ? "warn" : "err";
      appendLog("sig-log", lvl, err.message);
    }
  });

  $("sig-reset").addEventListener("click", () => {
    [
      "sig-p",
      "sig-q",
      "sig-n",
      "sig-phi",
      "sig-e",
      "sig-d",
      "sig-pub",
      "sig-priv",
      "sig-sign-text",
      "sig-sign-hash",
      "sig-signature",
      "sig-verify-text",
      "sig-verify-hash",
      "sig-verify-sig",
      "sig-recovered",
    ].forEach((id) => ($(id).value = ""));
    state.rsasignKeys = null;
    clearLog("sig-log");
    appendLog("sig-log", "info", "Đã làm mới chương trình. Hãy tạo cặp khóa mới.");
  });

  // =========================================================================
  //  9. Diffie-Hellman (dh)
  // =========================================================================
  function setDhTab(tabNum) {
    document.querySelectorAll("[data-dh-tab]").forEach((b) => {
      b.classList.toggle("active", b.dataset.dhTab === String(tabNum));
    });
    $("dh-tab-1").classList.toggle("active", String(tabNum) === "1");
    $("dh-tab-2").classList.toggle("active", String(tabNum) === "2");
  }
  document.querySelectorAll("[data-dh-tab]").forEach((b) =>
    b.addEventListener("click", () => setDhTab(b.dataset.dhTab))
  );

  function dhInvalidate() {
    state.dh.ka = null;
    state.dh.kb = null;
    ["dh-tile-ya", "dh-tile-yb", "dh-tile-ka", "dh-tile-kb"].forEach((id) => ($(id).textContent = "—"));
    const v = $("dh-verdict");
    v.textContent = "Tham số đã thay đổi. Bấm 'Tính trao đổi khóa'.";
    v.className = "dh-verdict muted";
    const ki = $("dh-k-info");
    ki.textContent = "Chưa có khóa chung. Hãy trao đổi khóa ở bước 1.";
    ki.className = "dh-k-info txt-err";
  }

  ["dh-q", "dh-a", "dh-xa", "dh-xb"].forEach((id) => $(id).addEventListener("input", dhInvalidate));

  async function dhCompute(quiet = false) {
    clearLog("dh-log");
    try {
      const res = await apiPost("/api/dh/compute", {
        q: $("dh-q").value,
        a: $("dh-a").value,
        xa: $("dh-xa").value,
        xb: $("dh-xb").value,
      });
      state.dh.ka = res.ka_raw;
      state.dh.kb = res.kb_raw;
      $("dh-tile-ya").textContent = res.ya;
      $("dh-tile-yb").textContent = res.yb;
      $("dh-tile-ka").textContent = res.ka;
      $("dh-tile-kb").textContent = res.kb;
      const v = $("dh-verdict");
      v.textContent = res.verdict;
      v.className = "dh-verdict " + (res.same ? "ok" : "err");
      $("dh-result").value = res.detail_text;
      const ki = $("dh-k-info");
      ki.textContent = `Khóa chung K = ${res.ka_fmt40} (Alice và Bob đều có)`;
      ki.className = "dh-k-info txt-ok";
      if (!quiet) {
        for (const [lvl, msg] of res.notes) appendLog("dh-log", lvl, msg);
      }
    } catch (err) {
      dhInvalidate();
      const v = $("dh-verdict");
      v.textContent = "Tham số không hợp lệ.";
      v.className = "dh-verdict err";
      $("dh-result").value = "";
      appendLog("dh-log", "err", err.message.replace(/\s+/g, " ").trim());
      openModal({ title: "Tham số không hợp lệ", text: err.message });
    }
  }

  $("dh-compute").addEventListener("click", () => dhCompute(false));
  $("dh-sample").addEventListener("click", () => {
    $("dh-q").value = "353";
    $("dh-a").value = "3";
    $("dh-xa").value = "97";
    $("dh-xb").value = "233";
    dhCompute(false);
  });
  $("dh-random").addEventListener("click", async () => {
    const res = await apiPost("/api/dh/randomize");
    $("dh-q").value = res.q;
    $("dh-a").value = res.a;
    $("dh-xa").value = res.xa;
    $("dh-xb").value = res.xb;
    await dhCompute(false);
  });

  $("dh-open-params").addEventListener("click", () => {
    pickFile(async (file) => {
      const fd = new FormData();
      fd.append("file", file);
      try {
        const res = await fetch("/api/dh/parse-params", { method: "POST", body: fd });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || "Không đọc được file");
        const p = data.params || {};
        if (p.q !== undefined) $("dh-q").value = p.q;
        if (p.a !== undefined) $("dh-a").value = p.a;
        if (p.xa !== undefined) $("dh-xa").value = p.xa;
        if (p.xb !== undefined) $("dh-xb").value = p.xb;
        dhInvalidate();
        clearLog("dh-log");
        for (const [lvl, msg] of data.notes || []) appendLog("dh-log", lvl, msg);
      } catch (err) {
        appendLog("dh-log", "err", err.message.replace(/\s+/g, " ").trim());
        openModal({ title: "Sai định dạng", text: err.message });
      }
    });
  });

  $("dh-open-in").addEventListener("click", () => {
    pickFile((f) => openTextFileInto(f, "dh-log", (t) => ($("dh-msg-in").value = t)));
  });
  $("dh-clear-in").addEventListener("click", () => ($("dh-msg-in").value = ""));
  $("dh-copy-out").addEventListener("click", () =>
    copyText(
      $("dh-msg-out").value,
      "dh-log",
      "Chưa có kết quả để sao chép.",
      "Đã sao chép kết quả vào clipboard."
    )
  );
  $("dh-save-out").addEventListener("click", () =>
    downloadText($("dh-msg-out").value, "diffie_hellman_ket_qua.txt", "dh-log")
  );
  $("dh-swap").addEventListener("click", () => {
    const data = $("dh-msg-out").value;
    if (!data.trim()) {
      appendLog("dh-log", "warn", "Chưa có kết quả để chuyển sang ô đầu vào.");
      return;
    }
    $("dh-msg-in").value = data;
    $("dh-msg-out").value = "";
    appendLog("dh-log", "info", "Đã chuyển kết quả sang ô đầu vào.");
  });
  $("dh-clear-both").addEventListener("click", () => {
    $("dh-msg-in").value = "";
    $("dh-msg-out").value = "";
  });

  async function dhCrypt(decrypt) {
    clearLog("dh-log");
    if (!state.dh.ka || !state.dh.kb) {
      setDhTab(1);
      const msg = "Hãy trao đổi khóa ở bước 1 (với tham số hợp lệ) trước.";
      appendLog("dh-log", "err", msg);
      openModal({ title: "Chưa có khóa chung", text: msg });
      return;
    }
    try {
      const res = await apiPost("/api/dh/crypt", {
        ka: state.dh.ka,
        kb: state.dh.kb,
        text: $("dh-msg-in").value,
        decrypt,
      });
      $("dh-msg-out").value = res.output;
      appendLog("dh-log", "ok", res.ok);
    } catch (err) {
      appendLog("dh-log", "err", err.message.replace(/\s+/g, " ").trim());
      openModal({
        title: "Không thể " + (decrypt ? "giải mã" : "mã hóa"),
        text: err.message,
      });
    }
  }
  $("dh-encrypt").addEventListener("click", () => dhCrypt(false));
  $("dh-decrypt").addEventListener("click", () => dhCrypt(true));
})();
