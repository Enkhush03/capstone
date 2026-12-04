/* ============================================================
   EarlySense — Dashboard page logic
   API-аас KPI, график, анхааруулга, сүүлийн таамаг татаж render хийнэ.
   ============================================================ */

document.addEventListener("DOMContentLoaded", async () => {
  const user = ES.getUser();
  if (!user) return;

  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Өглөөний мэнд" : hour < 18 ? "Өдрийн мэнд" : "Оройн мэнд";
  document.getElementById("greeting").textContent = `${greeting}, ${user.full_name.split(" ")[0]}`;

  let riskChart = null;
  let weeklyChart = null;
  let interventionChart = null;

  try {
    const [data, meta] = await Promise.all([ES.api.get("/api/dashboard"), ES.api.get("/api/meta")]);
    renderMetrics(data);
    renderRiskChart(data);
    renderWeeklyChart(data);
    renderInterventionChart(data);
    renderAlerts(data.alerts);
    renderRecent(data.recent_predictions);
    renderModelStrip(meta);
    document.getElementById("prediction-count").textContent = `${data.recent_predictions.length} бичлэг`;
    if (data.demo_notice) {
      document.getElementById("demo-notice").innerHTML =
        `<i data-lucide="info" class="icon"></i><span><strong>Демо өгөгдөл:</strong> ${ES.escapeHtml(data.demo_notice)}</span>`;
    }
    if (window.lucide) window.lucide.createIcons();
  } catch (error) {
    ES.toast(error.message, "error");
    document.getElementById("alerts-list").innerHTML =
      `<div class="callout callout-danger"><i data-lucide="alert-triangle" class="icon"></i><span>${ES.escapeHtml(error.message)}</span></div>`;
    if (window.lucide) window.lucide.createIcons();
  }

  /** Дээд талын 4 KPI картыг бөглөнө. */
  function renderMetrics(data) {
    const m = data.metrics;
    const riskTotal = Object.values(data.risk_distribution).reduce((a, b) => a + b, 0);
    const monitoredPct = riskTotal ? Math.round((m.monitored / riskTotal) * 100) : 0;
    const cards = [
      {
        label: "Нийт сурагч", value: ES.formatNumber(m.total_students), icon: "users", tone: "navy",
        meta: `${data.courses.length} хичээл / модуль`,
      },
      {
        label: "Хянаж буй сурагч", value: ES.formatNumber(m.monitored), icon: "radar", tone: "warm",
        meta: `Нийт сурагчийн ${monitoredPct}% дунд/өндөр дохиотой`,
      },
      {
        label: "Дэмжлэг авч буй", value: ES.formatNumber(m.receiving_support), icon: "hand-heart", tone: "sage",
        meta: "Идэвхтэй интервенцийн тоо",
      },
      {
        label: "Одоогийн долоо хоног", value: m.current_week || "—", icon: "calendar-range", tone: "navy",
        meta: "28 хоногийн цонхны 4 дэх долоо хоног",
      },
    ];
    document.getElementById("kpi-grid").innerHTML = cards.map((c, i) => `
      <article class="card kpi" style="animation-delay:${i * 40}ms">
        <span class="kpi-accent" aria-hidden="true"></span>
        <div class="kpi-top">
          <span class="kpi-label">${ES.escapeHtml(c.label)}</span>
          <span class="kpi-icon ${c.tone}"><i data-lucide="${c.icon}" class="icon"></i></span>
        </div>
        <div class="kpi-value">${ES.escapeHtml(c.value)}</div>
        <div class="kpi-meta"><i data-lucide="info" class="icon"></i>${ES.escapeHtml(c.meta)}</div>
      </article>`).join("");
  }

  /** Эрсдэлийн doughnut график. Төвд нийт тоог бичнэ. */
  function renderRiskChart(data) {
    const wrap = document.getElementById("risk-chart-wrap");
    const dist = data.risk_distribution;
    const values = [dist.low, dist.moderate, dist.high];
    const total = values.reduce((a, b) => a + b, 0);

    document.getElementById("risk-legend").innerHTML = [
      ["Бага", "var(--risk-low)", dist.low],
      ["Дунд", "var(--risk-moderate)", dist.moderate],
      ["Өндөр", "var(--risk-high)", dist.high],
    ].map(([label, color, value]) => `
      <span class="legend-item">
        <span class="legend-swatch" style="background:${color}"></span>
        ${label}: <strong>${ES.formatNumber(value)}</strong>
      </span>`).join("");

    document.getElementById("risk-note").innerHTML =
      `Нийт <strong>${ES.formatNumber(total)}</strong> сурагчийн хамгийн сүүлийн таамаг. ` +
      "Эрсдэлийн түвшин нь онош биш, нэмэлт анхаарал шаардаж болзошгүй дохио.";

    if (!window.Chart || total === 0) {
      wrap.innerHTML = `<div class="chart-fallback">График харуулах өгөгдөл байхгүй</div>`;
      return;
    }

    const centerText = {
      id: "centerText",
      afterDraw(chart) {
        const { ctx, chartArea } = chart;
        const x = (chartArea.left + chartArea.right) / 2;
        const y = (chartArea.top + chartArea.bottom) / 2;
        ctx.save();
        ctx.textAlign = "center";
        ctx.fillStyle = "#142D4E";
        ctx.font = "700 28px Inter, sans-serif";
        ctx.fillText(String(total), x, y + 4);
        ctx.fillStyle = "#71808E";
        ctx.font = "500 11px Inter, sans-serif";
        ctx.fillText("сурагч", x, y + 22);
        ctx.restore();
      },
    };

    riskChart = ES.destroyChart(riskChart);
    riskChart = ES.mountChart(wrap, {
      type: "doughnut",
      data: {
        labels: ["Бага", "Дунд", "Өндөр"],
        datasets: [{
          data: values,
          backgroundColor: ["#6E9B7F", "#E9B978", "#D98282"],
          borderColor: "#FFFFFF",
          borderWidth: 3,
          hoverOffset: 4,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "70%",
        plugins: { legend: { display: false }, tooltip: { padding: 10 } },
      },
      plugins: [centerText],
    });
  }

  /** Долоо хоногийн дундаж идэвхийн bar + line график. */
  function renderWeeklyChart(data) {
    const wrap = document.getElementById("weekly-chart-wrap");
    const trend = data.weekly_trend || [];
    if (!window.Chart || trend.length === 0) {
      wrap.innerHTML = `<div class="chart-fallback">Идэвхийн өгөгдөл байхгүй</div>`;
      return;
    }
    weeklyChart = ES.destroyChart(weeklyChart);
    weeklyChart = ES.mountChart(wrap, {
      data: {
        labels: trend.map((t) => `${t.week_number}-р долоо хоног`),
        datasets: [
          {
            type: "bar",
            label: "Дундаж үйлдэл",
            data: trend.map((t) => Number(t.avg_activity)),
            backgroundColor: "rgba(168, 201, 181, .75)",
            hoverBackgroundColor: "#A8C9B5",
            borderRadius: 7,
            borderSkipped: false,
            maxBarThickness: 52,
            yAxisID: "y",
          },
          {
            type: "line",
            label: "Идэвхтэй өдөр (дундаж)",
            data: trend.map((t) => Number(t.avg_active_days)),
            borderColor: "#142D4E",
            backgroundColor: "#142D4E",
            borderWidth: 2,
            pointRadius: 3,
            pointHoverRadius: 5,
            tension: .35,
            yAxisID: "y1",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { position: "bottom" },
          tooltip: { padding: 11, displayColors: true },
        },
        scales: {
          x: { grid: { display: false }, ticks: { maxRotation: 0, autoSkip: false } },
          y: {
            beginAtZero: true,
            grid: { color: "rgba(228,224,210,.65)" },
            title: { display: true, text: "Үйлдлийн тоо", color: "#71808E", font: { size: 10 } },
          },
          y1: {
            beginAtZero: true, position: "right",
            grid: { drawOnChartArea: false },
            title: { display: true, text: "Идэвхтэй өдөр", color: "#71808E", font: { size: 10 } },
            ticks: { stepSize: 1 },
          },
        },
      },
    });
  }

  /** Интервенцийн статусын horizontal bar. */
  function renderInterventionChart(data) {
    const wrap = document.getElementById("intervention-chart-wrap");
    const labels = { planned: "Төлөвлөсөн", in_progress: "Явагдаж байна", completed: "Дууссан", requires_follow_up: "Дахин холбогдох" };
    const colors = ["#7895A8", "#4E6E9B", "#6E9B7F", "#E9B978"];
    const entries = Object.entries(data.intervention_status);
    const total = entries.reduce((sum, [, n]) => sum + n, 0);
    if (!window.Chart || total === 0) {
      wrap.innerHTML = `<div class="chart-fallback">Одоогоор интервенц бүртгэгдээгүй</div>`;
      return;
    }
    interventionChart = ES.destroyChart(interventionChart);
    interventionChart = ES.mountChart(wrap, {
      type: "bar",
      data: {
        labels: entries.map(([key]) => labels[key] || key),
        datasets: [{
          data: entries.map(([, n]) => n),
          backgroundColor: colors,
          borderRadius: 5,
          maxBarThickness: 18,
        }],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { padding: 9 } },
        scales: {
          x: { beginAtZero: true, grid: { color: "rgba(228,224,210,.6)" }, ticks: { precision: 0 } },
          y: { grid: { display: false } },
        },
      },
    });
  }

  /** Анхааруулгын жагсаалт. */
  function renderAlerts(alerts) {
    const box = document.getElementById("alerts-list");
    if (!alerts.length) {
      ES.emptyState(box, {
        icon: "check-circle-2", title: "Одоогоор анхааруулга байхгүй",
        text: "Дунд болон өндөр эрсдэлийн дохиотой сурагч бүртгэгдээгүй байна.",
      });
      return;
    }
    box.innerHTML = alerts.map((a) => `
      <div class="alert-item">
        <span class="avatar">${ES.escapeHtml(ES.initials(a.full_name))}</span>
        <div class="alert-main">
          <a class="alert-name" href="/pages/student.html?id=${encodeURIComponent(a.id)}">${ES.escapeHtml(a.full_name)}</a>
          <div class="alert-meta">
            <span>${ES.escapeHtml(a.course_code)}</span>
            <span class="dot-sep"></span>
            ${ES.riskPill(a.risk_category)}
            <span class="dot-sep"></span>
            <span>${ES.daysAgo(a.prediction_date)}</span>
          </div>
        </div>
        <div class="alert-score">${(Number(a.risk_score) * 100).toFixed(0)}%<small>оноо</small></div>
        <a class="icon-btn" href="/pages/student.html?id=${encodeURIComponent(a.id)}" aria-label="${ES.escapeHtml(a.full_name)}-ийн профайл">
          <i data-lucide="chevron-right" class="icon"></i>
        </a>
      </div>`).join("");
  }

  /** Сүүлийн таамаглалын хүснэгт. */
  function renderRecent(items) {
    const box = document.getElementById("recent-predictions");
    if (!items.length) {
      ES.emptyState(box, { icon: "inbox", title: "Таамаг байхгүй", text: "Загвар ажилласны дараа энд харагдана." });
      return;
    }
    box.innerHTML = `<div class="table-wrap">
      <table class="table">
        <thead><tr><th>Сурагч</th><th>Хичээл</th><th>Эрсдэл</th><th class="num">Оноо</th><th>Огноо</th><th></th></tr></thead>
        <tbody>
          ${items.map((r) => `<tr>
            <td><div class="student-cell">
              <span class="avatar sm">${ES.escapeHtml(ES.initials(r.full_name))}</span>
              <span><a class="table-link student-cell-name" href="/pages/student.html?id=${encodeURIComponent(r.id)}">${ES.escapeHtml(r.full_name)}</a>
              <span class="student-cell-code">${ES.escapeHtml(r.student_code)}</span></span>
            </div></td>
            <td>${ES.escapeHtml(r.course_code)}</td>
            <td>${ES.riskPill(r.risk_category)}</td>
            <td class="num">${(Number(r.risk_score) * 100).toFixed(0)}%</td>
            <td class="text-sm muted">${ES.formatDate(r.prediction_date)}</td>
            <td><a class="link-arrow" href="/pages/insights.html?id=${encodeURIComponent(r.id)}">Тайлбар <i data-lucide="arrow-up-right" class="icon"></i></a></td>
          </tr>`).join("")}
        </tbody>
      </table></div>`;
    if (window.lucide) window.lucide.createIcons({ nodes: [box] });
  }

  /** Загварын мэдээллийн тууз. */
  function renderModelStrip(meta) {
    const strip = document.getElementById("model-strip");
    const model = meta.model || {};
    strip.innerHTML = `
      <span class="model-strip-icon"><i data-lucide="brain-circuit" class="icon"></i></span>
      <div class="model-strip-main">
        <p class="model-strip-title">${ES.escapeHtml(model.name || "Загвар ачаалагдаагүй")}</p>
        <p class="model-strip-sub">${model.dataset || "OULAD"} · ${model.features || 0} шинж · 28 хоног</p>
      </div>
      <div class="model-strip-metrics">
        <div class="model-metric"><small>ROC-AUC</small><strong>${model.roc_auc ?? "—"}</strong></div>
        <div class="model-metric"><small>Recall</small><strong>${model.recall ?? "—"}</strong></div>
        <div class="model-metric"><small>Босго</small><strong>${model.threshold ?? "—"}</strong></div>
      </div>
      <a class="btn btn-sm" style="background:rgba(255,255,255,.1);border-color:rgba(255,255,255,.16);color:#fff"
         href="/pages/insights.html">
        <i data-lucide="scan-search" class="icon"></i>Загварын үнэлгээ
      </a>`;
    if (window.lucide) window.lucide.createIcons({ nodes: [strip] });
  }
});

