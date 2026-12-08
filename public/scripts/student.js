/* ============================================================
   EarlySense — Student profile
   Профайл, долоо хоногийн идэвх, үнэлгээ, SHAP, тэмдэглэл,
   интервенцийн түүх болон шинэ интервенц үүсгэх.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  const studentId = ES.queryParam("id");
  if (!studentId) {
    window.location.replace("/pages/students.html");
    return;
  }

  let student = null;
  let weeklyChart = null;
  const content = document.getElementById("profile-content");
  const modal = document.getElementById("intervention-modal");

  function load() {
    ES.setLoading(content, "Сурагчийн профайл ачаалж байна…");
    ES.api.get(`/api/students/${encodeURIComponent(studentId)}`)
      .then((data) => {
        student = data;
        render(data);
      })
      .catch((error) => {
        ES.errorState(content, error.message, load);
        ES.toast(error.message, "error");
      });
  }

  function render(s) {
    const risk = s.prediction || {};
    const features = s.features || {};
    const assessment = s.assessment_summary || {};
    const riskCat = risk.risk_category || "low";
    const score = Number(risk.risk_score);
    const scoreText = Number.isFinite(score) ? `${(score * 100).toFixed(0)}%` : "—";
    const activeDays = Number(features.active_days || 0);
    const attendance = activeDays ? Math.round((activeDays / 28) * 100) : 0;

    content.innerHTML = `
      <section class="profile-hero fade-up" aria-label="Сурагчийн товч мэдээлэл">
        <div class="profile-identity">
          <span class="avatar lg">${ES.escapeHtml(ES.initials(s.full_name))}</span>
          <div>
            <h2 class="profile-name">${ES.escapeHtml(s.full_name)}</h2>
            <div class="profile-sub">
              <span>${ES.escapeHtml(s.student_code)}</span>
              <span class="dot-sep"></span>
              <span>${ES.escapeHtml(s.course_name)}</span>
              <span class="dot-sep"></span>
              <span>${ES.escapeHtml(s.enrollment_date || "Бүртгэлийн огноо байхгүй")}</span>
            </div>
            <div class="row" style="margin-top:10px">
              ${ES.riskPill(riskCat, { withScore: true, score })}
              <span class="badge badge-outline"><i data-lucide="clock" class="icon"></i>${ES.formatDate(risk.prediction_date)}</span>
            </div>
          </div>
        </div>
        <div class="profile-actions">
          <a class="btn btn-secondary btn-sm" href="/pages/insights.html?id=${encodeURIComponent(s.id)}">
            <i data-lucide="brain-circuit" class="icon"></i>SHAP тайлбар
          </a>
          <a class="btn btn-secondary btn-sm" href="/pages/assistant.html?id=${encodeURIComponent(s.id)}">
            <i data-lucide="sparkles" class="icon"></i>AI туслах
          </a>
          <button class="btn btn-primary btn-sm" type="button" id="open-iv">
            <i data-lucide="hand-heart" class="icon"></i>Интервенц бүртгэх
          </button>
        </div>
      </section>

      <section class="card mt-4" aria-label="Гол үзүүлэлтүүд">
        <div class="mini-stats">
          <div class="mini-stat">
            <p class="mini-stat-label">Эрсдэлийн оноо</p>
            <p class="mini-stat-value">${scoreText}</p>
            <p class="mini-stat-sub">Загварын дохио, онош биш</p>
          </div>
          <div class="mini-stat">
            <p class="mini-stat-label">Нийт үйлдэл</p>
            <p class="mini-stat-value">${ES.formatNumber(s.total_activity)}</p>
            <p class="mini-stat-sub">28 хоногийн VLE үйлдэл</p>
          </div>
          <div class="mini-stat">
            <p class="mini-stat-label">Үнэлгээ илгээсэн</p>
            <p class="mini-stat-value">${assessment.completed || 0}<small> / ${assessment.total || 0}</small></p>
            <p class="mini-stat-sub">${assessment.missed || 0} хоцорсон</p>
          </div>
          <div class="mini-stat">
            <p class="mini-stat-label">Идэвхтэй өдөр</p>
            <p class="mini-stat-value">${activeDays}<small> / 28</small></p>
            <p class="mini-stat-sub">Ирцийн proxy: ${attendance}%</p>
          </div>
        </div>
      </section>

      <div class="grid grid-main profile-cols mt-6">
        <div class="stack">
          <article class="card">
            <div class="card-head">
              <div>
                <h2 class="card-title">Долоо хоногийн идэвх</h2>
                <p class="card-sub">Үйлдлийн тоо ба идэвхтэй өдрийн тоо</p>
              </div>
              <span class="badge badge-neutral">1–4 долоо хоног</span>
            </div>
            <div class="chart-box" id="student-weekly-chart"></div>
            <p class="method-note mt-4">
              <strong>Чиглэл:</strong> ${s.trend === "down" ? "сүүлийн долоо хоногт идэвх буурсан." : s.trend === "up" ? "сүүлийн долоо хоногт идэвх өссөн." : "идэвх харьцангуй тогтвортой."}
              Энэ нь шалтгааныг биш, зөвхөн өөрчлөлтийг харуулна.
            </p>
          </article>

          <article class="card">
            <div class="card-head">
              <div>
                <h2 class="card-title">Үнэлгээний явц</h2>
                <p class="card-sub">Эхний 28 хоногт дуусах үнэлгээ</p>
              </div>
              <span class="badge badge-outline">${assessment.completion_rate || 0}% биелэлт</span>
            </div>
            <div class="table-wrap">
              <table class="table">
                <thead><tr><th>Долоо хоног</th><th class="num">Илгээсэн</th><th class="num">Хоцорсон</th><th>Биелэлт</th><th>Идэвхтэй өдөр</th></tr></thead>
                <tbody>
                  ${(s.weekly_activity || []).map((w) => {
                    const total = w.completed_assessments + w.missed_assessments;
                    const rate = total ? Math.round((w.completed_assessments / total) * 100) : 0;
                    const tone = total === 0 ? "" : rate < 50 ? "danger" : rate < 80 ? "warn" : "";
                    return `<tr>
                      <td><strong>${w.week_number}</strong>-р долоо хоног</td>
                      <td class="num">${w.completed_assessments}</td>
                      <td class="num">${w.missed_assessments}</td>
                      <td>${total ? `<div class="meter-row"><div class="meter-label"><span>${rate}%</span></div><div class="progress ${tone}"><span style="width:${rate}%"></span></div></div>` : '<span class="muted text-xs">Үнэлгээ байхгүй</span>'}</td>
                      <td>${w.login_count} / 7 <span class="muted text-xs">(${w.attendance_rate}%)</span></td>
                    </tr>`;
                  }).join("")}
                </tbody>
              </table>
            </div>
            <p class="method-note mt-4">${ES.escapeHtml(s.attendance_note)}</p>
          </article>

          <article class="card">
            <div class="card-head">
              <div>
                <h2 class="card-title">Багшийн тэмдэглэл</h2>
                <p class="card-sub">Зөвхөн танд харагдах ажиглалт</p>
              </div>
              <span class="badge badge-outline">${(s.notes || []).length} тэмдэглэл</span>
            </div>
            <div class="note-list" id="notes-list"></div>
            <form class="note-form" id="note-form">
              <label class="sr-only" for="note-input">Тэмдэглэл</label>
              <textarea class="textarea" id="note-input" maxlength="4000" minlength="2"
                        placeholder="Ажиглалт, ярилцлагын дүгнэлт, дараагийн алхмаа бичнэ үү…" required></textarea>
              <div class="row-between">
                <p class="hint">Хувийн мэдээлэл, онош, эмнэлгийн мэдээлэл бүү бичээрэй.</p>
                <button class="btn btn-sm btn-primary" type="submit"><i data-lucide="plus" class="icon"></i>Нэмэх</button>
              </div>
            </form>
          </article>
        </div>

        <div class="stack">
          <article class="card card-explain">
            <div class="card-head">
              <div>
                <h2 class="card-title">Эрсдэлийн тайлбар</h2>
                <p class="card-sub">Загварын хамгийн чухал шинжүүд</p>
              </div>
            </div>
            <div class="feature-preview" id="feature-preview"></div>
            <a class="btn btn-secondary btn-sm btn-block mt-4" href="/pages/insights.html?id=${encodeURIComponent(s.id)}">
              <i data-lucide="scan-search" class="icon"></i>Бүрэн SHAP тайлбар
            </a>
            <div class="callout callout-plain mt-4">
              <i data-lucide="info" class="icon"></i>
              <span>Эдгээр шинж нь статистик холбоо. Шалтгаан эсвэл онош биш.</span>
            </div>
          </article>

          <article class="card">
            <div class="card-head">
              <div>
                <h2 class="card-title">Интервенцийн түүх</h2>
                <p class="card-sub">Өмнөх болон одоогийн дэмжлэг</p>
              </div>
            </div>
            <div class="intervention-mini" id="intervention-list"></div>
            <button class="btn btn-secondary btn-sm btn-block mt-4" type="button" id="open-iv-2">
              <i data-lucide="plus" class="icon"></i>Шинэ интервенц
            </button>
          </article>

          <article class="card card-cream">
            <div class="card-head">
              <h2 class="card-title">Мэдээллийн хязгаар</h2>
            </div>
            <ul class="text-sm soft" style="line-height:1.6;padding-left:18px">
              <li>OULAD-д жинхэнэ ирц, гэр бүл, эрүүл мэндийн мэдээлэл байхгүй.</li>
              <li>Ирц гэсэн үзүүлэлт нь идэвхтэй өдрийн proxy юм.</li>
              <li>Загвар 2020 оноос өмнөх нээлттэй их сургуулийн өгөгдлөөр суралцсан.</li>
              <li>Оноо нь Монголын сургуулийн сурагчийн бодит эрсдэлийг батлахгүй.</li>
            </ul>
          </article>
        </div>
      </div>`;

    renderNotes(s.notes || []);
    renderInterventions(s.interventions || []);
    renderFeatures(s.contributing_features || []);
    renderChart(s.weekly_activity || []);
    bindEvents(s);

    if (window.lucide) window.lucide.createIcons({ nodes: [content] });
  }

  function renderChart(weekly) {
    const wrap = document.getElementById("student-weekly-chart");
    if (!window.Chart || !weekly.length) {
      wrap.innerHTML = `<div class="chart-fallback">Графикийн өгөгдөл байхгүй</div>`;
      return;
    }
    weeklyChart = ES.destroyChart(weeklyChart);
    weeklyChart = ES.mountChart(wrap, {
      data: {
        labels: weekly.map((w) => `${w.week_number}-р долоо хоног`),
        datasets: [
          {
            type: "bar", label: "Үйлдлийн тоо",
            data: weekly.map((w) => w.activity_count),
            backgroundColor: "rgba(168,201,181,.8)", borderRadius: 7,
            maxBarThickness: 44, borderSkipped: false, yAxisID: "y",
          },
          {
            type: "line", label: "Идэвхтэй өдөр",
            data: weekly.map((w) => w.login_count),
            borderColor: "#142D4E", backgroundColor: "#142D4E",
            tension: .35, pointRadius: 3, borderWidth: 2, yAxisID: "y1",
          },
        ],
      },
      options: {
        responsive: true, maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: { legend: { position: "bottom" } },
        scales: {
          x: { grid: { display: false } },
          y: { beginAtZero: true, grid: { color: "rgba(228,224,210,.6)" } },
          y1: { beginAtZero: true, position: "right", grid: { drawOnChartArea: false }, ticks: { stepSize: 1 } },
        },
      },
    });
  }

  function renderFeatures(features) {
    const box = document.getElementById("feature-preview");
    if (!features.length) {
      ES.emptyState(box, { icon: "scan-search", title: "SHAP мэдээлэл байхгүй", text: "Загварын тайлбар олдсонгүй." });
      return;
    }
    const top = features.slice(0, 6);
    const max = Math.max(...top.map((f) => Math.abs(Number(f.shap))), 0.0001);
    const names = (list) => list.map((f) => f.label_mn || f.feature);
    const up = top.filter((f) => f.direction === "increase");
    const down = top.filter((f) => f.direction !== "increase");

    // Эхлээд энгийн хэлээр дүгнэнэ, дараа нь нарийвчилсан зурвас.
    const summary = [
      up.length ? `Эрсдэлийг голчлон нэмэгдүүлсэн: <strong>${ES.escapeHtml(names(up).slice(0, 3).join(", "))}</strong>.` : "",
      down.length ? `Бууруулсан: ${ES.escapeHtml(names(down).slice(0, 2).join(", "))}.` : "",
    ].filter(Boolean).join(" ");

    const rows = top.map((f) => {
      const isUp = f.direction === "increase";
      // Төвөөс хоёр тийш: нэмэгдүүлсэн нь баруун, бууруулсан нь зүүн. Өргөн = нөлөөний хувь / 2.
      const half = Math.max(2, Math.round((Math.abs(Number(f.shap)) / max) * 50));
      const label = f.label_mn || f.feature;
      const effect = isUp ? "эрсдэлийг нэмэгдүүлсэн" : "эрсдэлийг бууруулсан";
      return `<li class="driver ${isUp ? "up" : "down"}">
        <div class="driver-head">
          <span class="driver-name"><i data-lucide="${isUp ? "arrow-up-right" : "arrow-down-right"}" class="icon" aria-hidden="true"></i>${ES.escapeHtml(label)}</span>
          <span class="driver-value">${Number(f.value).toLocaleString("mn-MN")}</span>
        </div>
        <div class="driver-track" role="img" aria-label="${ES.escapeHtml(label)}: ${effect}, нөлөө ${Math.abs(Number(f.shap)).toFixed(2)}">
          <span class="driver-fill" style="width:${half}%"></span>
        </div>
      </li>`;
    }).join("");

    box.innerHTML = `
      <p class="driver-summary">${summary}</p>
      <ul class="driver-list">${rows}</ul>
      <p class="driver-legend">
        <span><i class="legend-swatch down"></i>Эрсдэлийг бууруулсан</span>
        <span><i class="legend-swatch up"></i>Эрсдэлийг нэмэгдүүлсэн</span>
        <span class="muted">Баганы утга = шинжийн бодит утга</span>
      </p>`;
    if (window.lucide) window.lucide.createIcons({ nodes: [box] });
  }

  function renderNotes(notes) {
    const box = document.getElementById("notes-list");
    if (!notes.length) {
      ES.emptyState(box, { icon: "notebook-pen", title: "Тэмдэглэл байхгүй", text: "Эхний ажиглалтаа нэмж эхэлнэ үү." });
      return;
    }
    box.innerHTML = notes.map((n) => `
      <div class="note-item">
        <p class="note-text">${ES.escapeHtml(n.note)}</p>
        <div class="note-meta"><i data-lucide="clock" style="width:12px;height:12px"></i>${ES.formatDate(n.created_at, true)}</div>
      </div>`).join("");
    if (window.lucide) window.lucide.createIcons({ nodes: [box] });
  }

  function renderInterventions(items) {
    const box = document.getElementById("intervention-list");
    if (!items.length) {
      ES.emptyState(box, { icon: "hand-heart", title: "Интервенц байхгүй", text: "Дэмжлэгийн эхний алхмаа бүртгэнэ үү." });
      return;
    }
    box.innerHTML = items.map((i) => `
      <div class="intervention-mini-item">
        <span class="intervention-mini-icon"><i data-lucide="hand-heart" class="icon"></i></span>
        <div style="min-width:0;flex:1">
          <div class="row-between" style="gap:8px">
            <p class="intervention-mini-title">${ES.escapeHtml(i.intervention_type)}</p>
            ${ES.statusPill(i.status)}
          </div>
          <p class="intervention-mini-sub">${ES.escapeHtml(i.description)}</p>
          <p class="intervention-mini-sub" style="margin-top:4px">
            ${i.follow_up_date ? `Follow-up: ${ES.formatDate(i.follow_up_date)}` : "Follow-up товлоогүй"}
          </p>
        </div>
      </div>`).join("");
    if (window.lucide) window.lucide.createIcons({ nodes: [box] });
  }

  function bindEvents(s) {
    document.getElementById("open-iv")?.addEventListener("click", () => openModal(s));
    document.getElementById("open-iv-2")?.addEventListener("click", () => openModal(s));

    document.getElementById("note-form")?.addEventListener("submit", async (event) => {
      event.preventDefault();
      const input = document.getElementById("note-input");
      const note = input.value.trim();
      if (note.length < 2) { ES.toast("Тэмдэглэлээ бичнэ үү.", "error"); return; }
      const button = event.target.querySelector("button[type=submit]");
      button.disabled = true;
      try {
        await ES.api.post(`/api/students/${encodeURIComponent(s.id)}/notes`, { note });
        ES.toast("Тэмдэглэл хадгалагдлаа.", "success");
        load();
      } catch (error) {
        ES.toast(error.message, "error");
        button.disabled = false;
      }
    });
  }

  function openModal(s) {
    document.getElementById("intervention-modal-sub").textContent =
      `${s.full_name} (${s.student_code}) — дэмжлэгийн арга хэмжээг тодорхойлно.`;
    document.getElementById("iv-desc").value = "";
    document.getElementById("iv-error").textContent = "";
    const nextWeek = new Date(Date.now() + 7 * 86400000);
    document.getElementById("iv-date").value = nextWeek.toISOString().slice(0, 10);
    modal.classList.add("open");
    document.body.classList.add("modal-open");
    setTimeout(() => document.getElementById("iv-type").focus(), 50);
  }

  function closeModal() {
    modal.classList.remove("open");
    document.body.classList.remove("modal-open");
  }

  modal.querySelectorAll("[data-close-modal]").forEach((btn) => btn.addEventListener("click", closeModal));
  modal.addEventListener("click", (event) => { if (event.target === modal) closeModal(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeModal(); });

  document.getElementById("intervention-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const errorBox = document.getElementById("iv-error");
    const description = document.getElementById("iv-desc").value.trim();
    if (description.length < 5) {
      errorBox.textContent = "Тайлбар дор хаяж 5 тэмдэгт байна.";
      return;
    }
    const button = document.getElementById("iv-submit");
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Хадгалж байна…';
    try {
      await ES.api.post("/api/interventions", {
        student_id: studentId,
        intervention_type: document.getElementById("iv-type").value,
        description,
        status: document.getElementById("iv-status").value,
        follow_up_date: document.getElementById("iv-date").value || null,
      });
      ES.toast("Интервенц бүртгэгдлээ.", "success");
      closeModal();
      load();
    } catch (error) {
      errorBox.textContent = error.message;
      ES.toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.innerHTML = '<i data-lucide="check" class="icon"></i>Хадгалах';
      if (window.lucide) window.lucide.createIcons({ nodes: [button] });
    }
  });

  load();
});

