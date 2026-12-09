/* ============================================================
   EarlySense — "Өнөөдөр" (dashboard)
   Нэг мессеж + эхлэх дараалал + хоёр жижиг самбар.
   Backend-ийн одоо байгаа /api/dashboard, /api/students, /api/meta-г ашиглана.
   ============================================================ */

document.addEventListener("DOMContentLoaded", async () => {
  const user = ES.getUser();
  if (!user) return;

  const hour = new Date().getHours();
  const hello = hour < 12 ? "Өглөөний мэнд" : hour < 18 ? "Өдрийн мэнд" : "Оройн мэнд";
  document.getElementById("greeting").textContent = `${hello}, ${user.full_name.split(" ")[0]}`;

  let weeklyChart = null;
  const QUEUE_SIZE = 5;

  try {
    const [dash, list, meta] = await Promise.all([
      ES.api.get("/api/dashboard"),
      ES.api.get(`/api/students?sort=risk_desc&page_size=${QUEUE_SIZE}`),
      ES.api.get("/api/meta"),
    ]);
    renderHeadline(dash);
    renderQueue(list.items, dash.risk_distribution);
    renderActivity(dash.weekly_trend || []);
    renderSupport(dash);
    renderModelFoot(meta.model || {});
    wireStart(list.items);
  } catch (error) {
    ES.toast(error.message, "error");
    ES.errorState(document.getElementById("queue"), error.message, () => location.reload());
  }
  if (window.lucide) window.lucide.createIcons();

  /** Том тоо + нэг өгүүлбэр + эрсдэлийн тууз. */
  function renderHeadline(data) {
    const dist = data.risk_distribution;
    const high = dist.high || 0;
    const h1 = document.getElementById("headline");
    if (high > 0) {
      h1.innerHTML = `<span class="today-num">${ES.formatNumber(high)}</span>
        <span class="today-text">сурагч таны анхаарлыг хүлээж байна</span>`;
    } else {
      h1.innerHTML = `<span class="today-text solo">Өнөөдөр яаралтай анхаарах сурагч алга</span>`;
    }

    const total = (dist.low || 0) + (dist.moderate || 0) + (dist.high || 0);
    const parts = [
      { key: "high", label: "Өндөр", n: dist.high || 0 },
      { key: "moderate", label: "Дунд", n: dist.moderate || 0 },
      { key: "low", label: "Бага", n: dist.low || 0 },
    ];
    document.getElementById("risk-bar-wrap").innerHTML = total === 0 ? "" : `
      <div class="risk-bar" role="img"
           aria-label="${parts.map((p) => `${p.label} ${p.n}`).join(", ")}">
        ${parts.filter((p) => p.n).map((p) =>
          `<span class="seg ${p.key}" style="flex:${p.n}"></span>`).join("")}
      </div>
      <ul class="risk-legend">
        ${parts.map((p) => `<li><a href="/pages/students.html?risk=${p.key}">
          <span class="dot ${p.key}" aria-hidden="true"></span><strong>${ES.formatNumber(p.n)}</strong> ${p.label}</a></li>`).join("")}
      </ul>`;

    document.getElementById("queue-all").innerHTML =
      `Бүгд ${high ? `(${ES.formatNumber(high)})` : ""} <i data-lucide="arrow-right" class="icon"></i>`;
  }

  /** "Эхлэх" товч эхний сурагчийн профайл руу очно. */
  function wireStart(items) {
    const btn = document.getElementById("start-btn");
    if (items && items.length) btn.href = `/pages/student.html?id=${encodeURIComponent(items[0].id)}`;
  }

  /** Нэг мөрийн шалтгаан. Backend-ийн тайлбарыг давхардуулахгүй, өгөгдлөөс шууд гаргана. */
  function reasonOf(s) {
    const spark = s.spark || [];
    if (Number(s.activity_total) === 0) return { icon: "moon", text: "Огт идэвхгүй" };
    if (spark.length && Number(spark[spark.length - 1]) === 0) return { icon: "moon", text: "Сүүлийн долоо хоногт идэвхгүй" };
    if (s.trend === "down") return { icon: "trending-down", text: "Идэвх буурч байна" };
    return { icon: "activity", text: "Идэвх бага байна" };
  }

  function renderQueue(items, dist) {
    const box = document.getElementById("queue");
    if (!items.length) {
      box.outerHTML = `<div class="queue-empty"><i data-lucide="check-circle-2" class="icon"></i>
        Өнөөдөр дараалалд сурагч алга. Сайн ажил!</div>`;
      return;
    }
    box.innerHTML = items.map((s, i) => {
      const reason = reasonOf(s);
      const href = `/pages/student.html?id=${encodeURIComponent(s.id)}`;
      const cat = ["low", "moderate", "high"].includes(s.risk_category) ? s.risk_category : "low";
      return `<li class="queue-row risk-${cat}" style="--i:${i}">
        <span class="queue-rank" aria-hidden="true">${i + 1}</span>
        <div class="queue-who">
          <a class="queue-name" href="${href}">${ES.escapeHtml(s.full_name)}</a>
          <span class="queue-course">${ES.escapeHtml(s.course_code)}${ES.activityOnlyTag(s)}</span>
        </div>
        <span class="queue-reason"><i data-lucide="${reason.icon}" class="icon"></i>${reason.text}</span>
        <span class="queue-strip" title="Сүүлийн 4 долоо хоногийн идэвх">${ES.sparkline(s.spark, s.trend === "down" || Number((s.spark || [])[3]) === 0)}</span>
        ${ES.riskPill(cat)}
        <a class="btn btn-dark btn-sm queue-go" href="${href}" aria-label="${ES.escapeHtml(s.full_name)} — ярилцах">
          Ярилцах<i data-lucide="arrow-right" class="icon"></i>
        </a>
      </li>`;
    }).join("");
  }

  /** Ангийн идэвх — нэг цуваа, нэг өгүүлбэр. */
  function renderActivity(trend) {
    const wrap = document.getElementById("weekly-chart-wrap");
    const sentence = document.getElementById("activity-sentence");
    if (!window.Chart || trend.length === 0) {
      wrap.innerHTML = `<div class="chart-fallback">Идэвхийн өгөгдөл байхгүй</div>`;
      sentence.textContent = "";
      return;
    }
    const first = Number(trend[0].avg_activity);
    const last = Number(trend[trend.length - 1].avg_activity);
    if (first > 0) {
      const pct = Math.round(Math.abs((last - first) / first) * 100);
      sentence.textContent = last < first
        ? `1-р долоо хоногоос ${pct}% буурсан`
        : last > first ? `1-р долоо хоногоос ${pct}% өссөн` : "Долоо хоногуудад ижил түвшинд байна";
    } else {
      sentence.textContent = "Дундаж үйлдлийн тоо, долоо хоногоор";
    }

    weeklyChart = ES.destroyChart(weeklyChart);
    weeklyChart = ES.mountChart(wrap, {
      type: "bar",
      data: {
        labels: trend.map((t) => `${t.week_number}-р 7 хоног`),
        datasets: [{
          label: "Дундаж үйлдэл",
          data: trend.map((t) => Number(t.avg_activity)),
          backgroundColor: trend.map((_, i) => (i === trend.length - 1 ? "#0B7A75" : "#BFE3DE")),
          hoverBackgroundColor: "#0B7A75",
          borderRadius: 8,
          borderSkipped: false,
          maxBarThickness: 56,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false }, tooltip: { padding: 10 } },
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: { maxRotation: 0, autoSkip: false } },
          y: { beginAtZero: true, border: { display: false }, grid: { color: "rgba(220,227,232,.8)" }, ticks: { maxTicksLimit: 4 } },
        },
      },
    });
  }

  /** Дэмжлэг: том тоо + 4 төлөвийн хураангуй. */
  function renderSupport(data) {
    const box = document.getElementById("support-box");
    const labels = { planned: "Төлөвлөсөн", in_progress: "Явагдаж байна", completed: "Дууссан", requires_follow_up: "Дахин холбогдох" };
    const tones = { planned: "var(--muted-blue)", in_progress: "#3F6FA8", completed: "var(--risk-low)", requires_follow_up: "var(--risk-moderate)" };
    const entries = Object.entries(data.intervention_status || {});
    const total = entries.reduce((sum, [, n]) => sum + n, 0);
    const active = data.metrics.receiving_support || 0;
    document.getElementById("support-sentence").textContent =
      active ? `${ES.formatNumber(active)} сурагч одоо дэмжлэг авч байна` : "Одоогоор дэмжлэг бүртгэгдээгүй";

    if (total === 0) {
      ES.emptyState(box, {
        icon: "hand-heart", title: "Дэмжлэг бүртгээгүй",
        text: "Сурагчтай ярилцсаныхаа дараа алхмаа энд тэмдэглэнэ.",
      });
      return;
    }
    box.innerHTML = `
      <div class="support-bar" role="img" aria-label="${entries.map(([k, n]) => `${labels[k] || k} ${n}`).join(", ")}">
        ${entries.filter(([, n]) => n).map(([k, n]) => `<span style="flex:${n};background:${tones[k] || "var(--muted-blue)"}"></span>`).join("")}
      </div>
      <ul class="support-list">
        ${entries.map(([k, n]) => `<li>
          <span class="swatch" style="background:${tones[k] || "var(--muted-blue)"}" aria-hidden="true"></span>
          <span>${labels[k] || k}</span><strong>${ES.formatNumber(n)}</strong></li>`).join("")}
      </ul>`;
  }

  function renderModelFoot(model) {
    const el = document.getElementById("model-foot-text");
    el.textContent = model.name
      ? `${model.name}, ROC-AUC ${model.roc_auc ?? "—"}. Демо өгөгдөл (OULAD), оноо нь онош биш.`
      : "Загвар ачаалагдаагүй байна.";
  }
});
