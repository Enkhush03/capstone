/* ============================================================
   EarlySense — AI Insights
   Загварын үнэлгээ, сурагчийн эрсдэл, SHAP тайлбар,
   глобал SHAP, загварын харьцуулалт, confusion matrix.
   ============================================================ */

document.addEventListener("DOMContentLoaded", async () => {
  let globalShapChart = null;
  let insightData = null;
  let studentId = ES.queryParam("id");

  const select = document.getElementById("student-select");
  const riskCard = document.getElementById("risk-card");
  const shapList = document.getElementById("shap-list");
  const shapNote = document.getElementById("shap-note");

  /** Загварын ерөнхий мэдээллийг ачаална (сурагчгүй). */
  async function loadModelOverview() {
    try {
      insightData = await ES.api.get("/api/insights");
      renderModel(insightData.model);
      renderComparison(insightData.model);
      renderConfusion(insightData.model);
      renderMethod(insightData.model, insightData.risk_bands, insightData.risk_band_stats);
      shapNote.textContent = insightData.explanation_note_mn || "";
      if (window.lucide) window.lucide.createIcons();
    } catch (error) {
      ES.toast(error.message, "error");
      document.getElementById("model-kpis").innerHTML =
        `<div class="callout callout-danger" style="grid-column:1/-1"><i data-lucide="alert-triangle" class="icon"></i><span>${ES.escapeHtml(error.message)}</span></div>`;
      if (window.lucide) window.lucide.createIcons();
    }
  }

  /** Бүх сурагчийг 2 хуудаснаас нэгтгэж select-д хийнэ. */
  async function loadStudents() {
    try {
      const [first, second] = await Promise.all([
        ES.api.get("/api/students?page=1&page_size=50&sort=risk_desc"),
        ES.api.get("/api/students?page=2&page_size=50&sort=risk_desc"),
      ]);
      const items = [...first.items, ...second.items];
      select.innerHTML = items.map((s) =>
        `<option value="${ES.escapeHtml(s.id)}">${ES.escapeHtml(s.full_name)} · ${ES.escapeHtml(s.student_code)} · ${ES.escapeHtml(s.course_code)}</option>`
      ).join("");
      if (!items.length) {
        select.innerHTML = `<option value="">Сурагч байхгүй</option>`;
        return;
      }
      const valid = items.some((s) => s.id === studentId);
      if (!valid) studentId = items[0].id;
      select.value = studentId;
      await loadStudent();
    } catch (error) {
      ES.toast(error.message, "error");
    }
  }

  /** Сонгосон сурагчийн эрсдэл + SHAP. */
  async function loadStudent() {
    if (!studentId) return;
    riskCard.innerHTML = `<div class="loading-block"><div class="skeleton" style="height:240px"></div></div>`;
    shapList.innerHTML = `<div class="loading-block"><div class="skeleton" style="height:36px"></div><div class="skeleton" style="height:36px"></div><div class="skeleton" style="height:36px"></div></div>`;
    try {
      const data = await ES.api.get(`/api/insights?student_id=${encodeURIComponent(studentId)}`);
      renderRisk(data);
      renderShap(data.risk);
      if (window.lucide) window.lucide.createIcons();
    } catch (error) {
      ES.errorState(riskCard, error.message, loadStudent);
      shapList.innerHTML = "";
      ES.toast(error.message, "error");
    }
  }

  /** 4 KPI: ROC-AUC, Recall, Precision, F1. */
  function renderModel(model) {
    const box = document.getElementById("model-kpis");
    if (!model || !model.available) {
      box.innerHTML = `<div class="callout callout-warn" style="grid-column:1/-1"><i data-lucide="alert-triangle" class="icon"></i><span>${ES.escapeHtml(model?.message || "Загвар ачаалагдаагүй байна.")}</span></div>`;
      return;
    }
    const cards = [
      { term: "roc_auc", label: "ROC-AUC", value: Number(model.roc_auc).toFixed(4), icon: "activity", tone: "sage", note: "Тестийн хуваалт" },
      { term: "recall", label: "Эрсдэл илрүүлэх", value: ES.formatPercent(Number(model.recall) * 100, 1), icon: "target", tone: "navy", note: "Эрсдэлтэйг илрүүлэх чадвар" },
      { term: "precision", label: "Нарийвчлал", value: ES.formatPercent(Number(model.precision) * 100, 1), icon: "crosshair", tone: "warm", note: "Таамаглалын нарийвчлал" },
      { term: "f1", label: "F1 оноо", value: Number(model.f1).toFixed(4), icon: "scale", tone: "rose", note: "Эрсдэл илрүүлэх + нарийвчлал" },
    ];
    box.innerHTML = cards.map((c) => `
      <article class="card kpi fade-up">
        <span class="kpi-accent" aria-hidden="true"></span>
        <div class="kpi-top">
          <span class="kpi-label" data-term="${c.term}">${ES.escapeHtml(c.label)}</span>
          <span class="kpi-icon ${c.tone}"><i data-lucide="${c.icon}" class="icon"></i></span>
        </div>
        <div class="kpi-value">${ES.escapeHtml(c.value)}</div>
        <div class="kpi-meta"><i data-lucide="info" class="icon"></i>${ES.escapeHtml(c.note)}</div>
      </article>`).join("");

    renderGlobalShap(model.global_shap_top || []);
  }

  /** Глобал SHAP: хэвтээ багана график. */
  function renderGlobalShap(items) {
    const wrap = document.getElementById("global-shap-chart");
    if (!window.Chart || !items.length) {
      wrap.innerHTML = `<div class="chart-fallback">SHAP өгөгдөл байхгүй</div>`;
      return;
    }
    globalShapChart = ES.destroyChart(globalShapChart);
    globalShapChart = ES.mountChart(wrap, {
      type: "bar",
      data: {
        labels: items.map((i) => i.label_mn || i.feature),
        datasets: [{
          label: "Дундаж |SHAP|",
          data: items.map((i) => Number(i.mean_abs_shap)),
          backgroundColor: items.map((_, idx) => idx < 3 ? "#0E1B26" : "rgba(120,149,168,.72)"),
          borderRadius: 5,
          maxBarThickness: 17,
        }],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { label: (ctx) => ` Дундаж нөлөө: ${Number(ctx.raw).toFixed(4)}` } },
        },
        scales: {
          x: { beginAtZero: true, grid: { color: "rgba(220,227,232,.6)" } },
          y: { grid: { display: false }, ticks: { font: { size: 10.5 } } },
        },
      },
    });
  }

  /** RF vs XGBoost харьцуулалтын хүснэгт. */
  function renderComparison(model) {
    const body = document.querySelector("#comparison-table tbody");
    if (!model || !model.comparison) {
      body.innerHTML = `<tr><td colspan="6" class="muted">Харьцуулалтын мэдээлэл байхгүй.</td></tr>`;
      return;
    }
    const names = { logistic_regression: "Logistic Regression (baseline)", random_forest: "Random Forest", xgboost: "XGBoost" };
    const selected = String(model.name || "").toLowerCase().includes("xgboost") ? "xgboost" : "random_forest";
    const fmt = (v) => (v === null || v === undefined || Number.isNaN(Number(v)) ? "—" : Number(v).toFixed(4));
    body.innerHTML = Object.entries(model.comparison).map(([key, value]) => `
      <tr style="${key === selected ? "background:#F1F6F2;font-weight:600" : ""}">
        <td>${ES.escapeHtml(names[key] || key)} ${key === selected ? '<span class="badge badge-live" style="margin-left:6px">Сонгосон</span>' : ""}</td>
        <td class="num">${fmt(value.roc_auc)}</td>
        <td class="num">${fmt(value.recall)}</td>
        <td class="num">${fmt(value.precision)}</td>
        <td class="num">${fmt(value.f1)}</td>
      </tr>`).join("");
  }

  /** Confusion matrix хайрцагнууд. */
  function renderConfusion(model) {
    const grid = document.getElementById("confusion-grid");
    const note = document.getElementById("cm-note");
    const sub = document.getElementById("cm-sub");
    if (!model || !model.confusion_matrix) {
      grid.innerHTML = `<div class="muted" style="grid-column:1/-1">Confusion matrix байхгүй.</div>`;
      return;
    }
    const cm = model.confusion_matrix;
    const total = cm.tn + cm.fp + cm.fn + cm.tp;
    const tiles = [
      { key: "tn", label: "Зөв сөрөг (TN)", value: cm.tn, desc: "Эрсдэлгүй гэж зөв таасан", tone: "var(--risk-low)" },
      { key: "fp", label: "Хуурамч эерэг (FP)", value: cm.fp, desc: "Хэт сэрэмжлэл", tone: "var(--risk-moderate)" },
      { key: "fn", label: "Алдсан эерэг (FN)", value: cm.fn, desc: "Алдсан эрсдэл", tone: "var(--risk-high)" },
      { key: "tp", label: "Зөв эерэг (TP)", value: cm.tp, desc: "Эрсдэлтэй гэж зөв таасан", tone: "var(--sage-dark)" },
    ];
    grid.innerHTML = tiles.map((t) => `
      <div class="metric-tile" style="border-left:3px solid ${t.tone}">
        <p class="metric-tile-label">${t.label}</p>
        <p class="metric-tile-value">${ES.formatNumber(t.value)}</p>
        <p class="hint">${t.desc} · ${((t.value / total) * 100).toFixed(1)}%</p>
      </div>`).join("");
    sub.textContent = `Нийт ${ES.formatNumber(total)} тестийн мөр · босго ${model.threshold}`;
    note.innerHTML =
      `Эерэг (эрсдэлтэй) ангийн бодит тоо: <strong>${ES.formatNumber(cm.tp + cm.fn)}</strong>. ` +
      `Сөрөг ангийн бодит тоо: <strong>${ES.formatNumber(cm.tn + cm.fp)}</strong>. ` +
      "Энэ нь <strong>зөвхөн тестийн хуваалт</strong> дээрх үр дүн; бодит сургуулийн гүйцэтгэлийг батлахгүй.";
  }

  /** Арга зүй, хязгаарлалтын жагсаалт. */
  function renderMethod(model, bands, stats) {
    const list = document.getElementById("method-list");
    if (!model || !model.available) return;
    const target = typeof model.target_definition === "string"
      ? model.target_definition
      : JSON.stringify(model.target_definition || "");
    list.innerHTML = `
      <div><dt>Загвар</dt><dd>${ES.escapeHtml(model.name)}</dd></div>
      <div><dt>Сургасан огноо</dt><dd>${ES.formatDate(model.trained_at, true)}</dd></div>
      <div><dt>Өгөгдөл</dt><dd>OULAD · ${ES.formatNumber(model.dataset_rows)} мөр</dd></div>
      <div><dt>Шинжийн тоо</dt><dd>${ES.formatNumber(model.feature_count)}</dd></div>
      <div><dt>Таамаглах цонх</dt><dd>Эхний ${model.window_days} хоног</dd></div>
      <div><dt>Шийдвэрийн босго</dt><dd>${model.threshold}</dd></div>
      <div><dt>Эрсдэлийн зурвас</dt><dd>Бага ${ES.escapeHtml(bands?.low)} · Дунд ${ES.escapeHtml(bands?.moderate)} · Өндөр ${ES.escapeHtml(bands?.high)}</dd></div>
      ${stats?.holdout ? `<div><dt>Бодит эрсдэл (шалгалт)</dt><dd>Бага ${Math.round(stats.holdout.low.actual_risk_rate * 100)}% · Дунд ${Math.round(stats.holdout.moderate.actual_risk_rate * 100)}% · Өндөр ${Math.round(stats.holdout.high.actual_risk_rate * 100)}%</dd></div>` : ""}
      <div><dt>Target</dt><dd style="max-width:280px;text-align:right">${ES.escapeHtml(target)}</dd></div>
      ${(model.limitations || []).map((l) => `<div><dt>Хязгаар</dt><dd style="max-width:280px;text-align:right;font-weight:500;color:var(--ink-soft)">${ES.escapeHtml(l)}</dd></div>`).join("")}`;
  }

  /** Сурагчийн эрсдэлийн hero. */
  function renderRisk(data) {
    const risk = data.risk || {};
    const student = data.student || {};
    const score = Number(risk.risk_score);
    const category = risk.risk_category || "low";
    const scoreText = Number.isFinite(score) ? `${(score * 100).toFixed(0)}%` : "—";
    const marker = Number.isFinite(score) ? Math.max(2, Math.min(98, score * 100)) : 50;
    const cut = data.risk_cutoffs || { moderate_at: 0.35, high_at: 0.6 };
    const m = cut.moderate_at;
    const h = cut.high_at;
    const desc = {
      low: "Загварын дохиогоор одоогоор бага түвшинд байна. Ердийн ажиглалтаа үргэлжлүүлнэ.",
      moderate: "Загварын дохио дунд түвшинд байна. Идэвх, үнэлгээг илүү ойр ажиглах нь зүйтэй.",
      high: "Загварын дохио өндөр түвшинд байна. Багшийн шалгалт, харилцааны эхний алхам хийх нь зүйтэй.",
    }[category];
    const limit = risk.threshold;
    const delta = Number.isFinite(score) && Number.isFinite(Number(limit))
      ? (score - Number(limit)) : null;

    riskCard.innerHTML = `
      <div class="risk-hero risk-${category}">
        <div class="risk-hero-top">
          <div>
            <p class="risk-hero-label">Одоогийн эрсдэлийн оноо</p>
            <div class="risk-hero-score">
              <strong>${scoreText}</strong>
              <span>таамагласан магадлал</span>
            </div>
            <p class="risk-hero-desc">${ES.escapeHtml(desc || "")}</p>
            <div class="row" style="margin-top:14px;gap:8px">
              ${ES.riskPill(category)}
            </div>
          </div>
          <div style="text-align:right">
            <p class="risk-hero-label">Сурагч</p>
            <p style="font-size:15px;font-weight:650;color:#fff;margin-top:4px">${ES.escapeHtml(student.display_name || "")}</p>
            <p style="font-size:11px;color:rgba(255,255,255,.5)">${ES.escapeHtml(student.student_code || "")} · ${ES.escapeHtml(student.course_code || "")}</p>
          </div>
        </div>
        <div class="band" aria-hidden="true">
          <div class="band-track" style="background:linear-gradient(90deg, var(--risk-low) 0 ${m * 100}%, var(--risk-moderate) ${m * 100}% ${h * 100}%, var(--risk-high) ${h * 100}% 100%)"><span class="band-marker" style="left:${marker}%"></span></div>
          <div class="band-labels"><span style="flex:${m}">Бага</span><span style="flex:${h - m}">Дунд ${Math.round(m * 100)}–${Math.round(h * 100)}%</span><span style="flex:${1 - h};text-align:right">Өндөр ${Math.round(h * 100)}%+</span></div>
        </div>
      </div>
      <div class="callout callout-info mt-4">
        <i data-lucide="info" class="icon"></i>
        <span>
          <strong>Босго ${ES.escapeHtml(limit ?? "—")}:</strong>
          ${delta === null ? "Босго тодорхойгүй." : delta >= 0
            ? `оноо босгоос <strong>${(delta * 100).toFixed(1)}%-иар өндөр</strong> — эрсдэлтэй гэж ангилагдсан.`
            : `оноо босгоос <strong>${(Math.abs(delta) * 100).toFixed(1)}%-иар доогуур</strong> — эрсдэлгүй гэж ангилагдсан.`}
        </span>
      </div>
      <div class="row mt-4" style="gap:8px">
        <a class="btn btn-secondary btn-sm" href="/pages/student.html?id=${encodeURIComponent(student.id)}">
          <i data-lucide="user-round" class="icon"></i>Профайл
        </a>
        <a class="btn btn-secondary btn-sm" href="/pages/assistant.html?id=${encodeURIComponent(student.id)}">
          <i data-lucide="sparkles" class="icon"></i>AI туслах
        </a>
        <span class="hint" style="margin-left:auto">Таамагласан: ${ES.formatDate(risk.prediction_date, true)}</span>
      </div>
      <p class="method-note mt-4">
        <strong>Санамж:</strong> энэ оноо нь статистик магадлал. Сурагчийн тухай эцсийн дүгнэлт,
        онош, шошго биш. Багш нэмэлт мэдээлэлтэй хамт шийднэ.
      </p>`;
  }

  /** Бүрэн SHAP жагсаалт. */
  function renderShap(risk) {
    const features = (risk && risk.contributing_features) || [];
    if (!features.length) {
      ES.emptyState(shapList, {
        icon: "scan-search", title: "SHAP мэдээлэл байхгүй",
        text: "Энэ сурагчийн таамаглалд тайлбар хадгалагдаагүй байна.",
      });
      return;
    }
    const max = Math.max(...features.map((f) => Math.abs(Number(f.shap))), 0.0001);
    shapList.innerHTML = `<div class="shap-list">${features.slice(0, 10).map((f) => {
      const isIncrease = f.direction === "increase";
      const width = Math.max(2, (Math.abs(Number(f.shap)) / max) * 50);
      return `<div class="shap-row">
        <div class="shap-top">
          <span class="shap-name">
            ${ES.escapeHtml(f.label_mn || f.feature)}
            <span class="text-xs muted"> = ${ES.formatNumber(f.value)}</span>
          </span>
          <span class="shap-value" style="color:${isIncrease ? "var(--risk-high)" : "var(--sage-dark)"}">
            ${isIncrease ? "+" : "−"}${Math.abs(Number(f.shap)).toFixed(3)}
          </span>
        </div>
        <div class="shap-track" role="img"
             aria-label="${ES.escapeHtml(f.label_mn || f.feature)}: ${isIncrease ? "эрсдэлийг нэмэгдүүлнэ" : "эрсдэлийг бууруулна"}">
          <span class="shap-fill ${isIncrease ? "increase" : "decrease"}" style="width:${width}%"></span>
        </div>
      </div>`;
    }).join("")}</div>`;
  }

  select.addEventListener("change", () => {
    studentId = select.value;
    const url = new URL(window.location.href);
    if (studentId) url.searchParams.set("id", studentId);
    window.history.replaceState({}, "", url);
    const askLink = document.getElementById("ask-ai-link");
    if (askLink && studentId) askLink.href = `/pages/assistant.html?id=${encodeURIComponent(studentId)}`;
    loadStudent();
  });

  await loadModelOverview();
  await loadStudents();
});

