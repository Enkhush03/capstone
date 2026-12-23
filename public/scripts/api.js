/* ============================================================
   EarlySense — Frontend API client ба нийтлэг туслах функцууд
   Бүх хуудас энэ файлыг ачаална. API-тай харилцах, форматлах,
   аюулгүй render хийх, toast, auth-ийн логик энд төвлөрнө.
   ============================================================ */

const ES = (() => {
  const TOKEN_KEY = "earlysense_token";
  const USER_KEY = "earlysense_user";
  const NAME_KEY = "earlysense_display_name";

  class ApiError extends Error {
    constructor(message, status) {
      super(message);
      this.name = "ApiError";
      this.status = status;
    }
  }

  /** localStorage-аас token авна. */
  function getToken() {
    return localStorage.getItem(TOKEN_KEY) || "";
  }

  /** Нэвтэрсэн хэрэглэгчийн мэдээлэл. */
  function getUser() {
    try {
      return JSON.parse(localStorage.getItem(USER_KEY) || "null");
    } catch {
      return null;
    }
  }

  function saveSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  /**
   * Багш нэвтрэхдээ бичсэн нэр. Зөвхөн тухайн хөтөч дээр хадгалагдана
   * (сервер дээрх профайлын full_name-ыг өөрчлөхгүй).
   */
  function getDisplayName() {
    return (localStorage.getItem(NAME_KEY) || "").trim();
  }

  function setDisplayName(name) {
    const value = String(name || "").trim().slice(0, 60);
    if (value) localStorage.setItem(NAME_KEY, value);
    else localStorage.removeItem(NAME_KEY);
  }

  /** UI-д харуулах нэр: багшийн бичсэн нэр → серверийн full_name. */
  function displayName(user) {
    return getDisplayName() || (user && user.full_name) || "Багш";
  }

  function firstName(user) {
    return String(displayName(user)).split(/\s+/)[0];
  }

  function logout() {
    clearSession();
    window.location.replace("/index.html");
  }

  /**
   * Нэвтрэлт шаардах. Token байхгүй бол login хуудас руу шилжүүлнэ.
   * Буцаах утга: хэрэглэгчийн объект.
   */
  function requireAuth() {
    const token = getToken();
    const user = getUser();
    if (!token || !user) {
      window.location.replace("/index.html");
      return null;
    }
    return user;
  }

  /* ---------- Демо сэргээлт ----------
     Vercel дээр демо DB сервер шинээр асах бүрд анхны байдалдаа буцдаг.
     Багшийн хийсэн өөрчлөлтийн (сурагч, дэмжлэг, тэмдэглэл, профайл)
     хуулбарыг энд хадгалж, сервер өөр seed тэмдэг (X-Demo-Seed) буцаамагц
     /api/demo/restore руу илгээн сэргээнэ. id-гаар upsert тул давхардахгүй. */
  const MIRROR_PREFIX = "earlysense_mirror:";
  const SEEDS_PREFIX = "earlysense_seeds:";
  const RESTORED_FLAG = "earlysense_restored";
  const RESTORE_PATH = "/api/demo/restore";
  const MIRROR_LIMIT = 300;
  const MIRROR_FIELDS = {
    students: ["id", "student_code", "full_name", "course_id", "enrollment_date", "created_at"],
    interventions: ["id", "student_id", "intervention_type", "description", "status",
      "follow_up_date", "outcome", "created_at"],
    notes: ["id", "student_id", "note", "created_at"],
  };
  let restoring = false;
  const failedSeeds = new Set();

  function userKey(prefix) {
    const user = getUser();
    return user && user.id ? prefix + user.id : null;
  }

  function readJson(key, fallback) {
    try {
      return (key && JSON.parse(localStorage.getItem(key) || "null")) || fallback;
    } catch {
      return fallback;
    }
  }

  function writeJson(key, value) {
    if (!key) return;
    try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* дүүрсэн бол алгасна */ }
  }

  function readMirror() {
    const m = readJson(userKey(MIRROR_PREFIX), {});
    return { students: m.students || {}, interventions: m.interventions || {}, notes: m.notes || {}, profile: m.profile || null };
  }

  function remember(kind, record) {
    if (!record || !record.id) return;
    const mirror = readMirror();
    const slim = {};
    MIRROR_FIELDS[kind].forEach((field) => { if (record[field] !== undefined) slim[field] = record[field]; });
    delete mirror[kind][record.id];          // шинэ нь төгсгөлд → хуучныг эхэлж хасна
    mirror[kind][record.id] = slim;
    const ids = Object.keys(mirror[kind]);
    ids.slice(0, Math.max(0, ids.length - MIRROR_LIMIT)).forEach((id) => delete mirror[kind][id]);
    writeJson(userKey(MIRROR_PREFIX), mirror);
  }

  function recordMutation(method, path, data) {
    if (method === "GET" || !data) return;
    const p = path.split("?")[0];
    if (data.student && (p === "/api/students" || /^\/api\/students\/[^/]+$/.test(p))) {
      remember("students", data.student);
    } else if (data.intervention && /^\/api\/interventions(\/[^/]+)?$/.test(p)) {
      remember("interventions", data.intervention);
    } else if (data.note && /^\/api\/students\/[^/]+\/notes$/.test(p)) {
      remember("notes", data.note);
    } else if (data.profile && p === "/api/settings/profile") {
      const mirror = readMirror();
      const { full_name, language, notify_risk } = data.profile;
      mirror.profile = { full_name, language, notify_risk };
      writeJson(userKey(MIRROR_PREFIX), mirror);
    }
  }

  function checkSeed(seed) {
    const key = userKey(SEEDS_PREFIX);
    if (!key || restoring || failedSeeds.has(seed)) return;
    const seen = readJson(key, []);
    if (seen.includes(seed)) return;
    const mirror = readMirror();
    const payload = {
      profile: mirror.profile,
      students: Object.values(mirror.students),
      interventions: Object.values(mirror.interventions),
      notes: Object.values(mirror.notes),
    };
    const empty = !payload.profile && !payload.students.length
      && !payload.interventions.length && !payload.notes.length;
    if (empty) {
      writeJson(key, [...seen, seed].slice(-20));
      return;
    }
    restoring = true;
    request(RESTORE_PATH, { method: "POST", body: payload })
      .then((result) => {
        const fresh = [...seen, seed];
        if (result && result.seed && !fresh.includes(result.seed)) fresh.push(result.seed);
        writeJson(key, fresh.slice(-20));
        sessionStorage.setItem(RESTORED_FLAG, "1");
        window.location.reload();
      })
      .catch(() => { failedSeeds.add(seed); })
      .finally(() => { restoring = false; });
  }

  document.addEventListener("DOMContentLoaded", () => {
    if (sessionStorage.getItem(RESTORED_FLAG)) {
      sessionStorage.removeItem(RESTORED_FLAG);
      setTimeout(() => toast("Демо сервер шинэчлэгдсэн тул таны өөрчлөлтийг сэргээлээ.", "success"), 500);
    }
  });

  /** API хүсэлт. 401 ирвэл session-ийг цэвэрлэж login руу шилжүүлнэ. */
  async function request(path, options = {}) {
    const headers = { Accept: "application/json", ...(options.headers || {}) };
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
    if (options.body && !(options.body instanceof FormData)) {
      headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(options.body);
    }

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 60000);
    let response;
    try {
      response = await fetch(path, { ...options, headers, signal: controller.signal });
    } catch (error) {
      clearTimeout(timer);
      if (error.name === "AbortError") throw new ApiError("Хүсэлт хэт удлаа. Дахин оролдоно уу.", 0);
      throw new ApiError("Сервертэй холбогдож чадсангүй. Интернэт эсвэл серверээ шалгана уу.", 0);
    }
    clearTimeout(timer);

    const isAuthAttempt =
      path.startsWith("/api/auth/login") ||
      path.startsWith("/api/auth/register") ||
      path.startsWith("/api/auth/demo-login");
    if (response.status === 401 && !isAuthAttempt) {
      clearSession();
      window.location.replace("/index.html");
      throw new ApiError("Нэвтрэлтийн хугацаа дууссан.", 401);
    }

    const contentType = response.headers.get("content-type") || "";
    const data = contentType.includes("application/json") ? await response.json() : null;
    if (response.ok) recordMutation((options.method || "GET").toUpperCase(), path, data);
    const seed = response.headers.get("X-Demo-Seed");
    if (seed && path !== RESTORE_PATH) checkSeed(seed);
    if (!response.ok) {
      let message = "Алдаа гарлаа. Дахин оролдоно уу.";
      if (data && data.detail) {
        if (typeof data.detail === "string") {
          message = data.detail;
        } else if (Array.isArray(data.detail) && data.detail[0] && data.detail[0].msg) {
          message = String(data.detail[0].msg).replace(/^Value error,\s*/i, "");
        } else {
          message = "Оролтын өгөгдөл буруу байна.";
        }
      }
      throw new ApiError(message, response.status);
    }
    return data;
  }

  const api = {
    get: (path) => request(path),
    post: (path, body) => request(path, { method: "POST", body }),
    patch: (path, body) => request(path, { method: "PATCH", body }),
    del: (path) => request(path, { method: "DELETE" }),
  };

  /** HTML injection-оос хамгаалах escaping. Бүх dynamic текстийг үүгээр дамжуулна. */
  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function formatNumber(value) {
    const n = Number(value);
    if (!Number.isFinite(n)) return "—";
    return new Intl.NumberFormat("mn-MN").format(n);
  }

  function formatPercent(value, digits = 0) {
    const n = Number(value);
    if (!Number.isFinite(n)) return "—";
    return `${n.toFixed(digits)}%`;
  }

  const MONTHS_MN = ["1-р сар", "2-р сар", "3-р сар", "4-р сар", "5-р сар", "6-р сар",
    "7-р сар", "8-р сар", "9-р сар", "10-р сар", "11-р сар", "12-р сар"];

  function formatDate(value, withTime = false) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
      // "Эхлэхээс 55 хоногийн өмнө" гэх мэт текст хэвээр.
      return String(value);
    }
    const base = `${date.getFullYear()} оны ${MONTHS_MN[date.getMonth()]} ${date.getDate()}`;
    if (!withTime) return base;
    const hh = String(date.getHours()).padStart(2, "0");
    const mm = String(date.getMinutes()).padStart(2, "0");
    return `${base}, ${hh}:${mm}`;
  }

  function daysAgo(value) {
    if (!value) return "—";
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return String(value);
    const diff = Math.floor((Date.now() - date.getTime()) / 86400000);
    if (diff <= 0) return "Өнөөдөр";
    if (diff === 1) return "Өчигдөр";
    return `${diff} хоногийн өмнө`;
  }

  function initials(name) {
    const parts = String(name || "?").trim().split(/\s+/).slice(0, 2);
    return parts.map((p) => p[0] || "").join("").toUpperCase() || "?";
  }

  const RISK_LABELS = { low: "Бага", moderate: "Дунд", high: "Өндөр" };
  const STATUS_LABELS = {
    planned: "Төлөвлөсөн",
    in_progress: "Явагдаж байна",
    completed: "Дууссан",
    requires_follow_up: "Дахин холбогдох",
  };

  function riskPill(category, { withScore, score } = {}) {
    const cat = ["low", "moderate", "high"].includes(category) ? category : "low";
    const extra = withScore && Number.isFinite(Number(score))
      ? ` · ${(Number(score) * 100).toFixed(0)}%` : "";
    return `<span class="risk-pill ${cat}"><span class="dot" aria-hidden="true"></span>${RISK_LABELS[cat]}${extra}</span>`;
  }

  /** Үнэлгээгүй хичээл: дохио зөвхөн идэвхэд тулгуурласан тул нягтлан шалгах тэмдэг. */
  function activityOnlyTag(student) {
    if (!student || !student.activity_only) return "";
    return `<span class="note-tag" title="Энэ хичээлд эхний 28 хоногт үнэлгээ байхгүй. Дохио зөвхөн идэвхэд тулгуурласан тул нягтлан шалгана уу.">` +
      `<i data-lucide="circle-help" class="icon"></i>Үнэлгээгүй</span>`;
  }

  function statusPill(status) {
    const safe = STATUS_LABELS[status] ? status : "planned";
    return `<span class="status-pill ${safe}"><span class="dot" aria-hidden="true"></span>${STATUS_LABELS[safe]}</span>`;
  }

  /** 4 утгаас жижиг sparkline SVG/HTML-bar үүсгэнэ. */
  function sparkline(values, down = false) {
    const vals = (values || []).map((v) => Math.max(0, Number(v) || 0));
    const max = Math.max(...vals, 1);
    return `<span class="spark ${down ? "down" : ""}" aria-hidden="true">${vals
      .map((v) => `<span style="height:${Math.max(3, Math.round((v / max) * 24))}px"></span>`)
      .join("")}</span>`;
  }

  /** Toast мэдэгдэл. Амжилт/алдааны төрөлтэй. */
  function toast(message, type = "info") {
    let region = document.getElementById("toast-region");
    if (!region) {
      region = document.createElement("div");
      region.id = "toast-region";
      region.className = "toast-region";
      region.setAttribute("aria-live", "polite");
      document.body.appendChild(region);
    }
    const icon = type === "error" ? "alert-circle" : type === "success" ? "check-circle-2" : "info";
    const node = document.createElement("div");
    node.className = `toast ${type}`;
    node.innerHTML = `<i data-lucide="${icon}" class="icon"></i><span>${escapeHtml(message)}</span>`;
    region.appendChild(node);
    if (window.lucide) window.lucide.createIcons({ nodes: [node] });
    setTimeout(() => {
      node.style.opacity = "0";
      node.style.transform = "translateY(6px)";
      setTimeout(() => node.remove(), 220);
    }, 4200);
  }

  function setLoading(container, text = "Ачаалж байна…") {
    if (!container) return;
    container.innerHTML = `<div class="loading-block" role="status" aria-live="polite">
      <div class="loading-row"><span class="spinner dark"></span>${escapeHtml(text)}</div>
      <div class="skeleton" style="height:58px"></div>
      <div class="skeleton" style="height:120px"></div>
    </div>`;
  }

  function errorState(container, message, retry) {
    if (!container) return;
    container.innerHTML = `<div class="empty" role="alert">
      <span class="empty-icon"><i data-lucide="wifi-off" class="icon"></i></span>
      <p class="empty-title">Мэдээлэл ачаалж чадсангүй</p>
      <p class="empty-text">${escapeHtml(message || "Дахин оролдоно уу.")}</p>
      ${retry ? '<button class="btn btn-secondary" id="retry-btn" type="button"><i data-lucide="refresh-cw" class="icon"></i>Дахин оролдох</button>' : ""}
    </div>`;
    if (window.lucide) window.lucide.createIcons({ nodes: [container] });
    if (retry) document.getElementById("retry-btn")?.addEventListener("click", retry);
  }

  function emptyState(container, { icon = "inbox", title, text, action = "" }) {
    if (!container) return;
    container.innerHTML = `<div class="empty">
      <span class="empty-icon"><i data-lucide="${escapeHtml(icon)}" class="icon"></i></span>
      <p class="empty-title">${escapeHtml(title || "Мэдээлэл байхгүй")}</p>
      <p class="empty-text">${escapeHtml(text || "")}</p>
      ${action}
    </div>`;
    if (window.lucide) window.lucide.createIcons({ nodes: [container] });
  }

  /** Энгийн debounce — хайлтын input-д ашиглана. */
  function debounce(fn, wait = 300) {
    let timer;
    return (...args) => {
      clearTimeout(timer);
      timer = setTimeout(() => fn(...args), wait);
    };
  }

  function queryParam(name, fallback = "") {
    return new URLSearchParams(window.location.search).get(name) || fallback;
  }

  /** Chart.js-ийн нийтлэг тохиргоо. */
  function chartTheme() {
    if (!window.Chart) return;
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    Chart.defaults.font.size = 11;
    Chart.defaults.color = "#586573";
    Chart.defaults.borderColor = "#DCE3E8";
    Chart.defaults.plugins.legend.labels.usePointStyle = true;
    Chart.defaults.plugins.legend.labels.boxWidth = 7;
    Chart.defaults.plugins.legend.labels.boxHeight = 7;
    Chart.defaults.plugins.legend.labels.padding = 14;
  }

  /** Chart устгах (дахин render хийхэд memory leak-аас сэргийлнэ). */
  function destroyChart(instance) {
    if (instance && typeof instance.destroy === "function") instance.destroy();
    return null;
  }

  /**
   * Chart-ийг шинэ canvas дээр зурна.
   * Яагаад: Chart.js-д container div шууд өгвөл хуучин loading skeleton
   * арилгүй үлддэг. Тиймээс эхлээд агуулгыг цэвэрлэж, шинэ canvas үүсгэнэ.
   */
  function mountChart(wrap, config) {
    if (!wrap || !window.Chart) return null;
    wrap.innerHTML = "";
    const canvas = document.createElement("canvas");
    canvas.setAttribute("role", "img");
    wrap.appendChild(canvas);
    return new Chart(canvas, config);
  }

  return {
    ApiError, api, getToken, getUser, saveSession, clearSession, logout, requireAuth,
    getDisplayName, setDisplayName, displayName, firstName,
    escapeHtml, formatNumber, formatPercent, formatDate, daysAgo, initials,
    riskPill, statusPill, activityOnlyTag, riskLabel: (c) => RISK_LABELS[c] || "—",
    statusLabel: (s) => STATUS_LABELS[s] || "—",
    sparkline, toast, setLoading, errorState, emptyState, debounce, queryParam,
    chartTheme, destroyChart, mountChart,
  };
})();
