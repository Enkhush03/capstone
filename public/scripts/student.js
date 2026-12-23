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
  const editModal = document.getElementById("student-edit-modal");
  const editForm = document.getElementById("student-edit-form");
  const editError = document.getElementById("se-error");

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
      <section class="pf-hero risk-${riskCat} fade-up" aria-label="Сурагчийн товч мэдээлэл">
        <div class="pf-id">
          <span class="avatar lg">${ES.escapeHtml(ES.initials(s.full_name))}</span>
          <div class="pf-id-text">
            <h1 class="pf-name">${ES.escapeHtml(s.full_name)}</h1>
            <p class="pf-course">${ES.escapeHtml(s.course_name)}</p>
            ${s.activity_only ? `<p class="pf-caution"><i data-lucide="circle-help" class="icon"></i>Энэ хичээлд эхний 28 хоногт үнэлгээ байхгүй. Дохио зөвхөн идэвхэд тулгуурласан тул илүү нягтлан шалгана уу.</p>` : ""}
          </div>
        </div>
        <div class="pf-risk">
          <span class="pf-risk-word" data-term="levels">${ES.riskLabel(riskCat)} эрсдэл</span>
          <span class="pf-risk-score" title="Загварын дохио, онош биш">${scoreText}</span>
        </div>
        <div class="pf-actions">
          <button class="btn btn-primary btn-lg" type="button" id="open-iv">
            <i data-lucide="hand-heart" class="icon"></i>Дэмжлэг бүртгэх
          </button>
          <a class="btn btn-secondary btn-lg" href="/pages/assistant.html?id=${encodeURIComponent(s.id)}">
            <i data-lucide="sparkles" class="icon"></i>Туслахаас асуух
          </a>
          <a class="btn btn-secondary btn-lg" href="/pages/predict.html?student_id=${encodeURIComponent(s.id)}">
            <i data-lucide="gauge" class="icon"></i>Үзүүлэлт оруулах
          </a>
          <button class="btn btn-ghost btn-lg" type="button" id="edit-student">
            <i data-lucide="pencil" class="icon"></i>Засах
          </button>
        </div>
      </section>

      <section class="card pf-stats mt-4" aria-label="Гол үзүүлэлтүүд">
        <div class="mini-stats">
          <div class="mini-stat">
            <p class="mini-stat-label" data-term="activity">Үйлдэл</p>
            <p class="mini-stat-value">${ES.formatNumber(s.total_activity)}</p>
            
          </div>
          <div class="mini-stat">
            <p class="mini-stat-label">Үнэлгээ</p>
            <p class="mini-stat-value">${assessment.completed || 0}<small> / ${assessment.total || 0}</small></p>
            <p class="mini-stat-sub">${assessment.missed || 0} хоцорсон</p>
          </div>
          <div class="mini-stat">
            <p class="mini-stat-label" data-term="active_days">Идэвхтэй өдөр</p>
            <p class="mini-stat-value">${activeDays}<small> / 28</small></p>
            
          </div>
        </div>
      </section>

      <div class="grid grid-main profile-cols mt-6">
        <div class="stack">
          <article class="card card-explain">
            <div class="card-head">
              <div>
                <h2 class="card-title" data-term="shap">Яагаад анхаарах вэ?</h2>
              </div>
            </div>
            <div class="feature-preview" id="feature-preview"></div>
            <a class="btn btn-secondary btn-sm btn-block mt-4" href="/pages/insights.html?id=${encodeURIComponent(s.id)}">
              <i data-lucide="scan-search" class="icon"></i>Дэлгэрэнгүй
            </a>
            <p class="method-note mt-4">Статистик холбоо, шалтгаан эсвэл онош биш.</p>
          </article>

          <article class="card whatif hidden" id="whatif" aria-labelledby="wi-title"></article>

          <article class="card">
            <div class="card-head">
              <div>
                <h2 class="card-title" data-term="intervention">Дэмжлэгийн түүх</h2>
              </div>
            </div>
            <div class="intervention-mini" id="intervention-list"></div>
            <button class="btn btn-secondary btn-sm btn-block mt-4" type="button" id="open-iv-2">
              <i data-lucide="plus" class="icon"></i>Шинэ дэмжлэг
            </button>
          </article>

          <article class="card">
            <div class="card-head">
              <div>
                <h2 class="card-title">Багшийн тэмдэглэл</h2>
              </div>
              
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
          <article class="card">
            <div class="card-head">
              <div>
                <h2 class="card-title">Долоо хоногийн идэвх</h2>
              </div>
              
            </div>
            <div class="chart-box" id="student-weekly-chart"></div>
            <p class="pf-trend" id="pf-trend"></p>
          </article>

          <details class="card fold">
            <summary class="fold-sum"><span>Үнэлгээний явц</span><span class="badge badge-outline">${assessment.completion_rate || 0}% биелэлт</span></summary>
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
          </details>
          <details class="card fold">
            <summary class="fold-sum"><span>Мэдээллийн хязгаар</span></summary>
            <ul class="text-sm soft" style="line-height:1.6;padding-left:18px">
              <li>OULAD-д жинхэнэ ирц, гэр бүл, эрүүл мэндийн мэдээлэл байхгүй.</li>
              <li>Ирц гэсэн үзүүлэлт нь идэвхтэй өдрийн proxy юм.</li>
              <li>Загвар 2020 оноос өмнөх нээлттэй их сургуулийн өгөгдлөөр суралцсан.</li>
              <li>Оноо нь Монголын сургуулийн сурагчийн бодит эрсдэлийг батлахгүй.</li>
            </ul>
          </details>
        </div>
      </div>`;

    renderNotes(s.notes || []);
    renderInterventions(s.interventions || []);
    renderFeatures(s.contributing_features || []);
    renderChart(s.weekly_activity || []);
    renderWhatIf(s);
    const trendEl = document.getElementById("pf-trend");
    if (trendEl) {
      trendEl.textContent = s.trend === "down" ? "Сүүлийн долоо хоногт идэвх буурсан."
        : s.trend === "up" ? "Сүүлийн долоо хоногт идэвх өссөн." : "Идэвх харьцангуй тогтвортой.";
      if (Number(s.total_activity) === 0) trendEl.textContent = "Эхний 28 хоногт огт идэвхгүй байсан.";
    }
    bindEvents(s);

    if (window.lucide) window.lucide.createIcons({ nodes: [content] });
  }

  /* ---------- «Хэрвээ» тооцоо ----------
     Сурагчийн feature-ийг өөрчилж /api/predict руу ЗӨВХӨН features илгээнэ
     (student_id илгээвэл DB-д шинэ таамаг хадгалагдана — энд хэрэггүй). */
  function renderWhatIf(s) {
    const box = document.getElementById("whatif");
    const base = s.features || {};
    const stored = Number((s.prediction || {}).risk_score);
    if (!box || typeof WhatIf === "undefined" || !Object.keys(base).length || !Number.isFinite(stored)) return;

    const lv = WhatIf.levers(base);
    const canDays = lv.days < 14;
    const canSubmit = lv.missed > 0;
    const canScore = lv.due > 0;
    if (!canDays && !canSubmit && !canScore) return;

    const pct = (v) => `${Math.round(v * 100)}%`;
    const cat = (s.prediction || {}).risk_category || "low";
    const missedText = lv.missed === 1 ? "Тасалсан даалгавраа" : `Тасалсан ${lv.missed} даалгавраа`;

    box.innerHTML = `
      <div class="card-head">
        <div>
          <h2 class="card-title" id="wi-title" data-term="whatif">Хэрвээ…</h2>
          <p class="card-sub">Өөрчлөлт гарвал оноо хэрхэн өөрчлөгдөх вэ</p>
        </div>
        <button class="btn btn-ghost btn-sm" type="button" id="wi-reset" disabled>
          <i data-lucide="rotate-ccw" class="icon"></i>Анхны байдал
        </button>
      </div>
      <div class="wi-result" aria-live="polite">
        <div class="wi-col">
          <span class="wi-label">Одоо</span>
          <span class="wi-score risk-${cat}" id="wi-now">${pct(stored)}</span>
        </div>
        <i data-lucide="arrow-right" class="icon wi-arrow" aria-hidden="true"></i>
        <div class="wi-col">
          <span class="wi-label">Хэрвээ</span>
          <span class="wi-score risk-${cat}" id="wi-score">${pct(stored)}</span>
        </div>
        <span class="wi-delta" id="wi-delta">Өөрчлөлтгүй</span>
      </div>
      <p class="wi-summary" id="wi-summary">Доорх утгыг өөрчилж үзнэ үү.</p>
      <div class="wi-controls">
        ${canDays ? `
        <div class="wi-control">
          <div class="wi-control-head">
            <label for="wi-days">Сүүлийн 2 долоо хоногт идэвхтэй өдөр</label>
            <output id="wi-days-out" for="wi-days">${lv.days} / 14</output>
          </div>
          <input class="wi-range" type="range" id="wi-days" min="${lv.days}" max="14" step="1" value="${lv.days}">
          <p class="wi-hint">Одоо ${lv.days} өдөр. Баруун тийш чирвэл илүү тогтмол нэвтэрсэн гэж үзнэ.</p>
        </div>` : ""}
        ${canSubmit ? `
        <label class="wi-check">
          <input type="checkbox" id="wi-submit">
          <span>${missedText} илгээвэл</span>
        </label>` : ""}
        ${canScore ? `
        <div class="wi-control">
          <div class="wi-control-head">
            <label for="wi-grade">Даалгаврын дундаж оноо</label>
            <output id="wi-grade-out" for="wi-grade">${lv.score}</output>
          </div>
          <input class="wi-range" type="range" id="wi-grade" min="0" max="100" step="1" value="${lv.score}">
          <p class="wi-hint" id="wi-grade-hint">${lv.submitted > 0 ? `Одоо ${lv.score} оноо.` : "Эхлээд даалгавраа илгээсэн гэж сонгоно уу."}</p>
        </div>` : ""}
      </div>
      <p class="method-note">Ойролцоо тооцоо: загвар бүх хослолыг жигд сураагүй тул оноо бага зэрэг хэлбэлзэж болно. Юу ч хадгалагдахгүй.</p>`;
    box.classList.remove("hidden");
    if (window.lucide) window.lucide.createIcons({ nodes: [box] });

    const days = document.getElementById("wi-days");
    const submit = document.getElementById("wi-submit");
    const grade = document.getElementById("wi-grade");
    const scoreEl = document.getElementById("wi-score");
    const deltaEl = document.getElementById("wi-delta");
    const summaryEl = document.getElementById("wi-summary");
    const resetBtn = document.getElementById("wi-reset");
    let seq = 0;
    // «Одоо»-г мөн загвараар тооцно: хадгалсан таамаг хуучин загвараас байсан ч харьцуулалт зөв гарна.
    let now = stored;
    let nowCat = cat;

    function state() {
      return {
        days: days ? Number(days.value) : lv.days,
        submitAll: submit ? submit.checked : false,
        score: grade ? Number(grade.value) : lv.score,
      };
    }

    function changed(st) {
      return st.days !== lv.days || st.submitAll || st.score !== lv.score;
    }

    function syncControls() {
      const st = state();
      if (days) document.getElementById("wi-days-out").textContent = `${st.days} / 14`;
      if (grade) {
        document.getElementById("wi-grade-out").textContent = String(st.score);
        // Илгээсэн ажилгүй бол оноо утгагүй.
        grade.disabled = lv.submitted === 0 && !st.submitAll;
      }
      resetBtn.disabled = !changed(st);
      return st;
    }

    function show(score, category) {
      const delta = Math.round((score - now) * 100);
      scoreEl.textContent = pct(score);
      scoreEl.className = `wi-score risk-${category}`;
      deltaEl.className = `wi-delta ${delta < 0 ? "down" : delta > 0 ? "up" : ""}`;
      deltaEl.textContent = delta === 0 ? "Өөрчлөлтгүй"
        : `${Math.abs(delta)}%-иар ${delta > 0 ? "өснө" : "буурна"}`;
      summaryEl.textContent = category !== nowCat
        ? `Түвшин: ${ES.riskLabel(nowCat)} → ${ES.riskLabel(category)}.`
        : `Түвшин хэвээр: ${ES.riskLabel(category)}.`;
    }

    const run = ES.debounce(async () => {
      const st = syncControls();
      if (!changed(st)) {
        show(now, nowCat);
        summaryEl.textContent = "Доорх утгыг өөрчилж үзнэ үү.";
        return;
      }
      const mine = ++seq;
      scoreEl.classList.add("is-busy");
      try {
        const result = await ES.api.post("/api/predict", { features: WhatIf.scenario(base, st) });
        if (mine !== seq) return;
        show(Number(result.risk_score), result.risk_category);
      } catch (error) {
        if (mine !== seq) return;
        summaryEl.textContent = error.status === 429 ? "Хэт олон хүсэлт. Түр хүлээнэ үү." : "Тооцоолж чадсангүй.";
      } finally {
        if (mine === seq) scoreEl.classList.remove("is-busy");
      }
    }, 250);

    [days, grade].forEach((el) => el?.addEventListener("input", () => { syncControls(); run(); }));
    submit?.addEventListener("change", run);
    resetBtn.addEventListener("click", () => {
      if (days) days.value = lv.days;
      if (grade) grade.value = lv.score;
      if (submit) submit.checked = false;
      run();
    });
    syncControls();
    ES.api.post("/api/predict", { features: WhatIf.scenario(base, {}) })
      .then((r) => {
        now = Number(r.risk_score);
        nowCat = r.risk_category;
        const nowEl = document.getElementById("wi-now");
        nowEl.textContent = pct(now);
        nowEl.className = `wi-score risk-${nowCat}`;
        run();
      })
      .catch(() => { /* хадгалсан оноогоор үргэлжилнэ */ });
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
        labels: weekly.map((w) => `${w.week_number}-р 7 хоног`),
        datasets: [
          {
            type: "bar", label: "Үйлдлийн тоо",
            data: weekly.map((w) => w.activity_count),
            backgroundColor: "#BFE3DE", borderRadius: 7,
            maxBarThickness: 44, borderSkipped: false, yAxisID: "y",
          },
          {
            type: "line", label: "Идэвхтэй өдөр",
            data: weekly.map((w) => w.login_count),
            borderColor: "#0E1B26", backgroundColor: "#0E1B26",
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
          y: { beginAtZero: true, grid: { color: "rgba(220,227,232,.6)" } },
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
    document.getElementById("edit-student")?.addEventListener("click", () => openEdit(s));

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

  // ---------- Сурагчийн мэдээлэл засах ----------
  function closeEditModal() {
    editModal.classList.remove("open");
    document.body.classList.remove("modal-open");
  }

  async function openEdit(s) {
    editError.textContent = "";
    document.getElementById("se-name").value = s.full_name || "";
    document.getElementById("se-code").value = s.student_code || "";
    document.getElementById("se-date").value = s.enrollment_date || "";
    document.getElementById("student-edit-sub").textContent =
      `${s.student_code} — мэдээллийг шинэчилнэ.`;

    const select = document.getElementById("se-course");
    select.innerHTML = `<option value="">Ачаалж байна…</option>`;
    editModal.classList.add("open");
    document.body.classList.add("modal-open");
    try {
      const data = await ES.api.get("/api/courses");
      select.innerHTML = data.items.length
        ? data.items.map((c) => `<option value="${ES.escapeHtml(c.id)}">${ES.escapeHtml(c.course_code)} — ${ES.escapeHtml(c.course_name)}</option>`).join("")
        : `<option value="">Хичээл байхгүй</option>`;
      select.value = s.course_id;
    } catch (error) {
      select.innerHTML = `<option value="">Ачаалж чадсангүй</option>`;
      editError.textContent = error.message;
    }
    setTimeout(() => document.getElementById("se-name").focus(), 60);
    if (window.lucide) window.lucide.createIcons({ nodes: [editModal] });
  }

  editModal.querySelectorAll("[data-close-modal]").forEach((btn) => btn.addEventListener("click", closeEditModal));
  editModal.addEventListener("click", (event) => { if (event.target === editModal) closeEditModal(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeEditModal(); });

  editForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    editError.textContent = "";
    const fullName = document.getElementById("se-name").value.trim();
    const code = document.getElementById("se-code").value.trim();
    const course = document.getElementById("se-course").value;
    const enrollment = document.getElementById("se-date").value.trim();

    if (fullName.length < 2) { editError.textContent = "Овог нэрийг бүрэн бичнэ үү."; return; }
    if (!/^[A-Za-z0-9_.-]{2,40}$/.test(code)) {
      editError.textContent = "Код 2–40 тэмдэгт: латин үсэг, тоо, _ . - байна.";
      return;
    }
    if (!course) { editError.textContent = "Хичээлээ сонгоно уу."; return; }

    const button = document.getElementById("se-submit");
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Хадгалж байна…';
    try {
      await ES.api.patch(`/api/students/${encodeURIComponent(studentId)}`, {
        full_name: fullName,
        student_code: code,
        course_id: course,
        enrollment_date: enrollment,
      });
      ES.toast("Сурагчийн мэдээлэл хадгалагдлаа.", "success");
      closeEditModal();
      load();
    } catch (error) {
      editError.textContent = error.message;
      ES.toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.innerHTML = '<i data-lucide="save" class="icon"></i>Хадгалах';
      if (window.lucide) window.lucide.createIcons({ nodes: [button] });
    }
  });

  load();
});

