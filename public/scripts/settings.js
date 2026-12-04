/* ============================================================
   EarlySense — Тохиргоо
   Профайл, хэл, мэдэгдэл, системийн төлөв, сесс.
   ============================================================ */

document.addEventListener("DOMContentLoaded", async () => {
  let profile = null;
  let meta = null;

  const nameInput = document.getElementById("full-name");
  const emailInput = document.getElementById("email-readonly");
  const language = document.getElementById("language");
  const notify = document.getElementById("notify-risk");

  async function load() {
    try {
      const [p, m, h] = await Promise.all([
        ES.api.get("/api/settings/profile"),
        ES.api.get("/api/meta"),
        ES.api.get("/api/health"),
      ]);
      profile = p;
      meta = m;
      renderProfile();
      renderSystem(m, h);
      if (window.lucide) window.lucide.createIcons();
    } catch (error) {
      ES.toast(error.message, "error");
      document.getElementById("system-list").innerHTML =
        `<div><dt>Алдаа</dt><dd style="color:var(--risk-high)">${ES.escapeHtml(error.message)}</dd></div>`;
    }
  }

  function renderProfile() {
    document.getElementById("settings-avatar").textContent = ES.initials(profile.full_name);
    document.getElementById("settings-name").textContent = profile.full_name;
    document.getElementById("settings-email").textContent = profile.email;
    document.getElementById("settings-role").textContent = profile.role === "admin" ? "Админ" : "Багш";
    nameInput.value = profile.full_name;
    emailInput.value = profile.email;
    language.value = profile.language || "mn";
    notify.checked = Boolean(profile.notify_risk);
  }

  function renderSystem(m, h) {
    const model = m.model || {};
    const genai = m.genai || {};
    const badge = document.getElementById("health-badge");
    badge.className = `badge ${h.status === "ok" ? "badge-live" : "badge-outline"}`;
    badge.innerHTML = `<i data-lucide="${h.status === "ok" ? "check-circle-2" : "alert-circle"}" class="icon"></i>${h.status === "ok" ? "Систем хэвийн" : "Шалгах шаардлагатай"}`;
    const modeLabel = genai.mode === "live" ? `GenAI live (${genai.provider})` : "Offline — дүрэмд суурилсан";
    document.getElementById("system-list").innerHTML = `
      <div><dt>Орчин</dt><dd>${ES.escapeHtml(m.environment || "development")}</dd></div>
      <div><dt>Өгөгдлийн сан</dt><dd>${h.database === "sqlite" ? "SQLite (демо)" : ES.escapeHtml(h.database)}</dd></div>
      <div><dt>ML загвар</dt><dd>${ES.escapeHtml(model.name || "Ачаалагдаагүй")}</dd></div>
      <div><dt>ROC-AUC</dt><dd>${model.roc_auc ?? "—"}</dd></div>
      <div><dt>Recall</dt><dd>${model.recall ?? "—"}</dd></div>
      <div><dt>Шийдвэрийн босго</dt><dd>${model.threshold ?? "—"}</dd></div>
      <div><dt>Шинжийн тоо</dt><dd>${model.features ?? "—"}</dd></div>
      <div><dt>Сургалтын өгөгдөл</dt><dd>${ES.formatNumber(model.dataset_rows)} мөр</dd></div>
      <div><dt>GenAI горим</dt><dd style="${genai.mode === "live" ? "" : "color:#8A5A17"}">${ES.escapeHtml(modeLabel)}</dd></div>
      <div><dt>Загвар сургасан</dt><dd>${ES.formatDate(model.trained_at, true)}</dd></div>`;
    if (window.lucide) window.lucide.createIcons({ nodes: [document.getElementById("system-list")] });
  }

  /** localStorage болон sidebar дахь нэрийг шинэчилнэ. */
  function syncUserName(name) {
    const user = ES.getUser();
    if (user) {
      user.full_name = name;
      localStorage.setItem("earlysense_user", JSON.stringify(user));
    }
    document.querySelector(".sidebar-user-name")?.replaceChildren(document.createTextNode(name));
    const topAvatar = document.querySelector(".topbar .avatar");
    if (topAvatar) topAvatar.textContent = ES.initials(name);
    const sideAvatar = document.querySelector(".sidebar-user .avatar");
    if (sideAvatar) sideAvatar.textContent = ES.initials(name);
    document.getElementById("settings-avatar").textContent = ES.initials(name);
    document.getElementById("settings-name").textContent = name;
  }

  document.getElementById("profile-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const errorBox = document.getElementById("profile-error");
    const name = nameInput.value.trim();
    if (name.length < 2) { errorBox.textContent = "Нэр дор хаяж 2 тэмдэгт байна."; return; }
    const button = document.getElementById("profile-save");
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Хадгалж байна…';
    try {
      const result = await ES.api.patch("/api/settings/profile", {
        full_name: name,
        language: language.value,
        notify_risk: notify.checked,
      });
      profile = { ...profile, ...result.profile };
      syncUserName(result.profile.full_name);
      errorBox.textContent = "";
      ES.toast("Профайл хадгалагдлаа.", "success");
    } catch (error) {
      errorBox.textContent = error.message;
      ES.toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.innerHTML = '<i data-lucide="save" class="icon"></i>Хадгалах';
      if (window.lucide) window.lucide.createIcons({ nodes: [button] });
    }
  });

  document.getElementById("preferences-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const errorBox = document.getElementById("preferences-error");
    const button = document.getElementById("preferences-save");
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Хадгалж байна…';
    try {
      const result = await ES.api.patch("/api/settings/profile", {
        full_name: profile.full_name,
        language: language.value,
        notify_risk: notify.checked,
      });
      profile = { ...profile, ...result.profile };
      errorBox.textContent = "";
      ES.toast("Тохиргоо хадгалагдлаа.", "success");
    } catch (error) {
      errorBox.textContent = error.message;
      ES.toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.innerHTML = '<i data-lucide="save" class="icon"></i>Хадгалах';
      if (window.lucide) window.lucide.createIcons({ nodes: [button] });
    }
  });

  document.getElementById("logout-btn").addEventListener("click", () => {
    ES.api.post("/api/auth/logout", {}).catch(() => {});
    ES.logout();
  });

  // Скролл хийхэд хэсгийн цэсийг идэвхжүүлнэ.
  const links = [...document.querySelectorAll(".settings-nav a")];
  const sections = links
    .map((a) => document.querySelector(a.getAttribute("href")))
    .filter(Boolean);
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          links.forEach((a) => a.classList.toggle("active", a.getAttribute("href") === `#${entry.target.id}`));
        }
      }
    }, { rootMargin: "-96px 0px -60% 0px", threshold: 0.1 });
    sections.forEach((s) => observer.observe(s));
  }

  await load();
});
