/* ============================================================
   EarlySense — Эрсдэл таамаглах (гараар оруулах form)
   Багш 28 хоногийн үзүүлэлтийг оруулж, бодит joblib загвараар
   оноо авна. /api/predict/defaults → /api/predict.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("predict-form");
  const sections = document.getElementById("feature-sections");
  const resultBox = document.getElementById("predict-result");
  const errorBox = document.getElementById("predict-error");
  const submitBtn = document.getElementById("predict-btn");
  const modelFoot = document.getElementById("model-foot");

  let defaults = {};        // key -> сургалтын медиан
  let featuresMeta = [];    // [{key, label_mn}]
  let lastFeatures = null;  // амжилттай таамагласан оролт (хадгалахад ашиглана)
  let studentsLoaded = false;
  const presetStudentId = ES.queryParam("student_id");

  /** Урт бутархайг хялбар уншигдахуйц болгоно. */
  function tidy(value) {
    const n = Number(value);
    if (!Number.isFinite(n)) return "";
    return Number.isInteger(n) ? String(n) : String(Number(n.toFixed(4)));
  }

  function renderSections(data) {
    featuresMeta = data.features;
    defaults = {};
    data.features.forEach((f) => { defaults[f.key] = f.default; });

    const byKey = Object.fromEntries(data.features.map((f) => [f.key, f]));
    sections.innerHTML = data.groups.map((group) => {
      const fields = group.keys
        .map((key) => byKey[key])
        .filter(Boolean)
        .map((f) => `
          <div class="field">
            <label class="label" for="f-${f.key}">${ES.escapeHtml(f.label_mn)}</label>
            <input class="input" id="f-${f.key}" name="${f.key}" type="number" step="any"
                   inputmode="decimal" value="${tidy(f.default)}" autocomplete="off">
          </div>`)
        .join("");
      return `
        <section class="card predict-section" aria-labelledby="sec-${group.title}">
          <div class="card-head">
            <div>
              <h2 class="card-title" id="sec-${group.title}">${ES.escapeHtml(group.title)}</h2>
              <p class="card-sub">${ES.escapeHtml(group.hint || "")}</p>
            </div>
          </div>
          <div class="predict-grid">${fields}</div>
        </section>`;
    }).join("");

    modelFoot.textContent = data.available
      ? `Загвар бэлэн · шийдвэрийн босго ${((data.risk_cutoffs?.moderate_at ?? 0) * 100).toFixed(0)}%`
      : "Загвар ачаалагдаагүй — оноо тооцох боломжгүй.";

    if (!data.available) {
      errorBox.textContent = "Загвар ачаалагдаагүй байна. Админ `python -m ml.train_model` ажиллуулна уу.";
      submitBtn.disabled = true;
    }
    if (window.lucide) window.lucide.createIcons({ nodes: [sections, modelFoot] });
  }

  async function loadDefaults() {
    try {
      const data = await ES.api.get("/api/predict/defaults");
      renderSections(data);
      loadPreset();
    } catch (error) {
      ES.errorState(sections, error.message, loadDefaults);
      submitBtn.disabled = true;
    }
  }

  /** ?student_id=... өгөгдсөн бол тухайн сурагчийн одоогийн үзүүлэлтийг бөглөнө. */
  async function loadPreset() {
    if (!presetStudentId) return;
    try {
      const s = await ES.api.get(`/api/students/${encodeURIComponent(presetStudentId)}`);
      const features = s.features || {};
      featuresMeta.forEach((f) => {
        if (features[f.key] === undefined || features[f.key] === null) return;
        const input = document.getElementById(`f-${f.key}`);
        if (input) input.value = tidy(features[f.key]);
      });
      const hint = document.getElementById("save-hint");
      if (hint) hint.textContent = `${s.full_name} — энэ сурагчийн профайлд хадгална.`;
    } catch {
      /* Профайл олдоогүй бол медиан утгууд хэвээр үлдэнэ. */
    }
  }

  /** Form-оос зөвхөн бөглөгдсөн тоон утгуудыг цуглуулна. */
  function collectFeatures() {
    const features = {};
    featuresMeta.forEach((f) => {
      const input = document.getElementById(`f-${f.key}`);
      const raw = input ? input.value.trim() : "";
      if (raw !== "") {
        const n = Number(raw);
        if (Number.isFinite(n)) features[f.key] = n;
      }
    });
    return features;
  }

  function gaugeClass(category) {
    return category === "high" ? "high" : category === "moderate" ? "moderate" : "low";
  }

  function renderResult(result) {
    const pct = Math.round(Number(result.risk_score) * 100);
    const cat = result.risk_category || "low";
    const threshold = Number(result.threshold);
    const drivers = (result.contributing_features || []).slice(0, 6);
    const max = Math.max(...drivers.map((d) => Math.abs(Number(d.shap))), 0.0001);

    const rows = drivers.map((d) => {
      const up = d.direction === "increase";
      const half = Math.max(2, Math.round((Math.abs(Number(d.shap)) / max) * 50));
      return `
        <li class="driver ${up ? "up" : "down"}">
          <div class="driver-head">
            <span class="driver-name">
              <i data-lucide="${up ? "arrow-up-right" : "arrow-down-right"}" class="icon" aria-hidden="true"></i>
              ${ES.escapeHtml(d.label_mn || d.feature)}
            </span>
            <span class="driver-value">${ES.formatNumber(d.value)}</span>
          </div>
          <div class="driver-track" role="img" aria-label="Нөлөө ${Math.abs(Number(d.shap)).toFixed(2)}">
            <span class="driver-fill" style="width:${half}%"></span>
          </div>
        </li>`;
    }).join("");

    resultBox.innerHTML = `
      <div class="result-head">
        <div>
          <p class="result-eyebrow" data-term="risk">Эрсдэлийн оноо</p>
          <p class="result-score">${pct}%</p>
        </div>
        ${ES.riskPill(cat)}
      </div>
      <div class="gauge-wrap">
        <div class="gauge ${gaugeClass(cat)}" style="--pct:${pct}"
             role="img" aria-label="Эрсдэл ${pct} хувь, ${ES.riskLabel(cat)}">
          <div class="gauge-inner"><span>${pct}%</span><small>${ES.riskLabel(cat)}</small></div>
        </div>
      </div>
      <p class="result-threshold">
        Шийдвэрийн босго <strong>${Number.isFinite(threshold) ? `${(threshold * 100).toFixed(0)}%` : "—"}</strong>
        · Загвар <strong>${ES.escapeHtml(result.model_name || "—")}</strong>
      </p>
      ${drivers.length ? `<h3 class="result-sub">Гол нөлөөлөгчид</h3><ul class="driver-list">${rows}</ul>` : ""}
      <p class="method-note">Энэ оноо нь онош биш. Багш нэмэлт мэдээлэлтэй хамт үнэлнэ.</p>
      <div class="result-save">
        <label class="label" for="save-student">Профайлд хадгалах</label>
        <div class="result-save-row">
          <select class="select" id="save-student"><option value="">Сурагч сонгох…</option></select>
          <button class="btn btn-secondary btn-sm" id="save-btn" type="button" disabled>
            <i data-lucide="save" class="icon"></i>Хадгалах
          </button>
        </div>
        <p class="hint" id="save-hint">Сонгосон сурагчийн эрсдэлийн түүхэнд нэмэгдэнэ.</p>
      </div>`;

    if (window.lucide) window.lucide.createIcons({ nodes: [resultBox] });
    wireSave();
  }

  async function loadStudents() {
    if (studentsLoaded) return;
    studentsLoaded = true;
    try {
      const data = await ES.api.get("/api/students?page_size=50&sort=name_asc");
      const select = document.getElementById("save-student");
      if (!select) return;
      select.innerHTML = `<option value="">Сурагч сонгох…</option>` + data.items.map((s) =>
        `<option value="${ES.escapeHtml(s.id)}">${ES.escapeHtml(s.full_name)} · ${ES.escapeHtml(s.student_code)}</option>`
      ).join("");
      if (presetStudentId) {
        const has = Array.from(select.options).some((o) => o.value === presetStudentId);
        if (!has) {
          try {
            const s = await ES.api.get(`/api/students/${encodeURIComponent(presetStudentId)}`);
            select.appendChild(new Option(`${s.full_name} · ${s.student_code}`, s.id));
          } catch { /* үл тоомсорлоно */ }
        }
        select.value = presetStudentId;
        const saveBtn = document.getElementById("save-btn");
        if (saveBtn) saveBtn.disabled = !select.value;
        if (select.value) {
          const hint = document.getElementById("save-hint");
          if (hint) hint.textContent = "Энэ сурагчийн профайлд хадгална.";
        }
      }
    } catch {
      studentsLoaded = false;
    }
  }

  function wireSave() {
    const select = document.getElementById("save-student");
    const saveBtn = document.getElementById("save-btn");
    if (!select || !saveBtn) return;
    loadStudents();
    select.addEventListener("change", () => { saveBtn.disabled = !select.value; });
    saveBtn.addEventListener("click", async () => {
      if (!select.value || !lastFeatures) return;
      saveBtn.disabled = true;
      try {
        const saved = await ES.api.post("/api/predict", { student_id: select.value, features: lastFeatures });
        ES.toast("Таамаг сурагчийн профайлд хадгалагдлаа.", "success");
        const hint = document.getElementById("save-hint");
        if (hint) {
          hint.innerHTML = `<a href="/pages/student.html?id=${encodeURIComponent(select.value)}">Профайл нээх →</a>`;
        }
        if (saved && window.lucide) window.lucide.createIcons({ nodes: [hint] });
      } catch (error) {
        ES.toast(error.message, "error");
      } finally {
        saveBtn.disabled = false;
      }
    });
  }

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    errorBox.textContent = "";
    const features = collectFeatures();
    if (!Object.keys(features).length) {
      errorBox.textContent = "Дор хаяж нэг үзүүлэлт оруулна уу.";
      return;
    }
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner"></span> Тооцож байна…';
    try {
      const result = await ES.api.post("/api/predict", { features });
      lastFeatures = features;
      renderResult(result);
      resultBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (error) {
      errorBox.textContent = error.message;
      ES.toast(error.message, "error");
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = '<i data-lucide="gauge" class="icon"></i>Эрсдэл тооцох';
      if (window.lucide) window.lucide.createIcons({ nodes: [submitBtn] });
    }
  });

  document.getElementById("fill-defaults").addEventListener("click", () => {
    featuresMeta.forEach((f) => {
      const input = document.getElementById(`f-${f.key}`);
      if (input) input.value = tidy(defaults[f.key]);
    });
    errorBox.textContent = "";
    ES.toast("Медиан утгуудаар дүүргэлээ.", "info");
  });

  loadDefaults();
});
