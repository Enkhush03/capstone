/* ============================================================
   EarlySense — Students list
   Хайлт, курс, эрсдэл, эрэмбэ, хуудаслалт. Desktop table + mobile card.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  const state = {
    search: "",
    course: ES.queryParam("course"),
    risk: ES.queryParam("risk"),
    sort: "risk_desc",
    page: 1,
    page_size: 12,
  };
  let coursesLoaded = false;

  const searchInput = document.getElementById("search-input");
  const courseFilter = document.getElementById("course-filter");
  const riskFilter = document.getElementById("risk-filter");
  const sortFilter = document.getElementById("sort-filter");
  const tableBox = document.getElementById("students-table");
  const cardsBox = document.getElementById("students-cards");
  const summary = document.getElementById("list-summary");
  const pagination = document.getElementById("pagination");
  const resultsNote = document.getElementById("results-note");

  // URL-аас ирсэн утгуудыг талбарт тусгана.
  searchInput.value = state.search;
  riskFilter.value = state.risk;
  sortFilter.value = state.sort;

  const debouncedLoad = ES.debounce(() => {
    state.search = searchInput.value.trim();
    state.page = 1;
    load();
  }, 320);

  searchInput.addEventListener("input", debouncedLoad);
  courseFilter.addEventListener("change", () => { state.course = courseFilter.value; state.page = 1; load(); });
  const riskTabs = document.querySelectorAll("#risk-tabs .tab");
  function syncTabs() {
    riskTabs.forEach((t) => {
      const on = t.dataset.risk === state.risk;
      t.classList.toggle("active", on);
      t.setAttribute("aria-pressed", String(on));
    });
  }
  riskTabs.forEach((t) => t.addEventListener("click", () => {
    state.risk = t.dataset.risk; riskFilter.value = state.risk; state.page = 1; syncTabs(); load();
  }));
  syncTabs();
  riskFilter.addEventListener("change", () => { state.risk = riskFilter.value; state.page = 1; syncTabs(); load(); });
  sortFilter.addEventListener("change", () => { state.sort = sortFilter.value; state.page = 1; load(); });
  document.getElementById("reset-filters").addEventListener("click", () => {
    state.search = ""; state.course = ""; state.risk = ""; state.sort = "risk_desc"; state.page = 1;
    searchInput.value = ""; courseFilter.value = ""; riskFilter.value = ""; sortFilter.value = "risk_desc"; syncTabs();
    load();
  });

  async function load() {
    ES.setLoading(tableBox, "Сурагчдын мэдээлэл ачаалж байна…");
    summary.textContent = "Ачаалж байна…";
    try {
      const params = new URLSearchParams({
        search: state.search, course_id: state.course, risk: state.risk,
        sort: state.sort, page: String(state.page), page_size: String(state.page_size),
      });
      const data = await ES.api.get(`/api/students?${params.toString()}`);
      if (!coursesLoaded) {
        populateCourses(data.courses || []);
        coursesLoaded = true;
      }
      renderTable(data.items);
      renderCards(data.items);
      renderPagination(data);
      summary.innerHTML = `<strong>${ES.formatNumber(data.total)}</strong> сурагч олдлоо`;
      resultsNote.textContent = data.total
        ? `${data.page}-р хуудас · нийт ${data.pages} хуудас`
        : "Шүүлтэд тохирох сурагч байхгүй";
      if (window.lucide) window.lucide.createIcons();
    } catch (error) {
      ES.errorState(tableBox, error.message, load);
      cardsBox.innerHTML = "";
      summary.textContent = "Алдаа гарлаа";
      ES.toast(error.message, "error");
    }
  }

  function populateCourses(courses) {    const current = state.course;
    courseFilter.innerHTML = `<option value="">Бүх хичээл</option>` + courses.map((c) =>
      `<option value="${ES.escapeHtml(c.id)}">${ES.escapeHtml(c.course_code)} — ${ES.escapeHtml(c.course_name)}</option>`
    ).join("");
    courseFilter.value = current;
  }

  function trendCell(item) {
    const map = {
      down: ["", "Буурсан", "trending-down", "var(--risk-high)"],
      up: ["", "Өссөн", "trending-up", "var(--risk-low)"],
      stable: ["", "Тогтвортой", "minus", "var(--ink-muted)"],
    };
    const [, label, icon, color] = map[item.trend] || map.stable;
    return `<span class="row" style="gap:6px;flex-wrap:nowrap">
      ${ES.sparkline(item.spark, item.trend === "down")}
      <span class="text-xs" style="color:${color};display:inline-flex;align-items:center;gap:3px">
        <i data-lucide="${icon}" style="width:13px;height:13px"></i>${label}
      </span>
    </span>`;
  }

  function renderTable(items) {
    if (!items.length) {
      ES.emptyState(tableBox, {
        icon: "search-x", title: "Сурагч олдсонгүй",
        text: "Хайлт эсвэл шүүлтээ өөрчилж дахин оролдоно уу.",
      });
      return;
    }
    tableBox.innerHTML = `<div class="table-wrap">
      <table class="table">
        <thead>
          <tr>
            <th>Сурагч</th><th>Хичээл</th><th>Идэвх (4 долоо хоног)</th>
            <th>Чиглэл</th><th>Эрсдэл</th><th class="num">Оноо</th><th></th>
          </tr>
        </thead>
        <tbody>
          ${items.map((s) => `<tr>
            <td>
              <div class="student-cell">
                <span class="avatar sm">${ES.escapeHtml(ES.initials(s.full_name))}</span>
                <span>
                  <a class="table-link student-cell-name" href="/pages/student.html?id=${encodeURIComponent(s.id)}">${ES.escapeHtml(s.full_name)}</a>
                  <span class="student-cell-code">${ES.escapeHtml(s.student_code)}</span>
                </span>
              </div>
            </td>
            <td><span class="tag">${ES.escapeHtml(s.course_code)}</span> ${ES.activityOnlyTag(s)}</td>
            <td><span class="mono">${ES.formatNumber(s.activity_total)}</span> <span class="text-xs muted">үйлдэл</span></td>
            <td>${trendCell(s)}</td>
            <td>${ES.riskPill(s.risk_category || "low")}</td>
            <td class="num">${Number.isFinite(Number(s.risk_score)) ? `${(Number(s.risk_score) * 100).toFixed(0)}%` : "—"}</td>
            <td><a class="link-arrow" href="/pages/student.html?id=${encodeURIComponent(s.id)}">Профайл <i data-lucide="arrow-right" class="icon"></i></a></td>
          </tr>`).join("")}
        </tbody>
      </table>
    </div>`;
  }

  function renderCards(items) {
    if (!items.length) { cardsBox.innerHTML = ""; return; }
    cardsBox.innerHTML = items.map((s) => `
      <article class="student-card">
        <div class="student-card-top">
          <div class="student-cell">
            <span class="avatar">${ES.escapeHtml(ES.initials(s.full_name))}</span>
            <span>
              <a class="table-link student-cell-name" href="/pages/student.html?id=${encodeURIComponent(s.id)}">${ES.escapeHtml(s.full_name)}</a>
              <span class="student-cell-code">${ES.escapeHtml(s.student_code)}</span>
            </span>
          </div>
          ${ES.riskPill(s.risk_category || "low")}
        </div>
        <div class="student-card-meta">
          <span class="tag">${ES.escapeHtml(s.course_code)}</span>${ES.activityOnlyTag(s)}
          <span>${ES.formatNumber(s.activity_total)} үйлдэл</span>
          <span class="dot-sep"></span>
          <span>${s.last_week ? `${s.last_week}-р долоо хоног` : "—"}</span>
        </div>
        <div class="student-card-foot">
          <span class="row" style="gap:7px">${ES.sparkline(s.spark, s.trend === "down")}
            <span class="text-xs muted">${s.trend === "down" ? "Буурсан" : s.trend === "up" ? "Өссөн" : "Тогтвортой"}</span>
          </span>
          <a class="btn btn-sm btn-secondary" href="/pages/student.html?id=${encodeURIComponent(s.id)}">Профайл</a>
        </div>
      </article>`).join("");
  }

  function renderPagination(data) {
    if (data.pages <= 1) { pagination.innerHTML = ""; return; }
    const pages = [];
    const start = Math.max(1, Math.min(data.page - 2, data.pages - 4));
    const end = Math.min(data.pages, start + 4);
    for (let p = start; p <= end; p += 1) pages.push(p);
    pagination.innerHTML = `
      <button class="page-btn" type="button" data-page="${data.page - 1}" ${data.page <= 1 ? "disabled" : ""} aria-label="Өмнөх хуудас">
        <i data-lucide="chevron-left" style="width:15px;height:15px"></i>
      </button>
      ${pages.map((p) => `<button class="page-btn ${p === data.page ? "active" : ""}" type="button" data-page="${p}" ${p === data.page ? 'aria-current="page"' : ""}>${p}</button>`).join("")}
      <button class="page-btn" type="button" data-page="${data.page + 1}" ${data.page >= data.pages ? "disabled" : ""} aria-label="Дараагийн хуудас">
        <i data-lucide="chevron-right" style="width:15px;height:15px"></i>
      </button>`;
    pagination.querySelectorAll("button[data-page]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const page = Number(btn.dataset.page);
        if (page >= 1 && page <= data.pages) {
          state.page = page;
          load();
          window.scrollTo({ top: 0, behavior: "smooth" });
        }
      });
    });
    if (window.lucide) window.lucide.createIcons({ nodes: [pagination] });
  }

  // ---------- Шинэ сурагч нэмэх ----------
  const modal = document.getElementById("student-modal");
  const studentForm = document.getElementById("student-form");
  const stError = document.getElementById("st-error");
  const stSubmit = document.getElementById("st-submit");

  function closeStudentModal() {
    modal.classList.remove("open");
    document.body.classList.remove("modal-open");
  }

  async function openStudentModal() {
    studentForm.reset();
    stError.textContent = "";
    modal.classList.add("open");
    document.body.classList.add("modal-open");

    const select = document.getElementById("st-course");
    select.innerHTML = `<option value="">Ачаалж байна…</option>`;
    try {
      const data = await ES.api.get("/api/courses");
      select.innerHTML = data.items.length
        ? data.items.map((c) => `<option value="${ES.escapeHtml(c.id)}">${ES.escapeHtml(c.course_code)} — ${ES.escapeHtml(c.course_name)}</option>`).join("")
        : `<option value="">Хичээл бүртгэгдээгүй</option>`;
      if (state.course) select.value = state.course;
    } catch (error) {
      select.innerHTML = `<option value="">Ачаалж чадсангүй</option>`;
      stError.textContent = error.message;
    }
    setTimeout(() => document.getElementById("st-name").focus(), 60);
    if (window.lucide) window.lucide.createIcons({ nodes: [modal] });
  }

  document.getElementById("add-student").addEventListener("click", openStudentModal);
  modal.querySelectorAll("[data-close-modal]").forEach((btn) => btn.addEventListener("click", closeStudentModal));
  modal.addEventListener("click", (event) => { if (event.target === modal) closeStudentModal(); });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeStudentModal(); });

  studentForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    stError.textContent = "";
    const fullName = document.getElementById("st-name").value.trim();
    const code = document.getElementById("st-code").value.trim();
    const course = document.getElementById("st-course").value;
    const enrollment = document.getElementById("st-date").value.trim();

    if (fullName.length < 2) { stError.textContent = "Овог нэрийг бүрэн бичнэ үү."; return; }
    if (!/^[A-Za-z0-9_.-]{2,40}$/.test(code)) {
      stError.textContent = "Код 2–40 тэмдэгт: латин үсэг, тоо, _ . - байна.";
      return;
    }
    if (!course) { stError.textContent = "Хичээлээ сонгоно уу."; return; }

    stSubmit.disabled = true;
    stSubmit.innerHTML = '<span class="spinner"></span> Хадгалж байна…';
    try {
      const result = await ES.api.post("/api/students", {
        student_code: code,
        full_name: fullName,
        course_id: course,
        enrollment_date: enrollment || null,
      });
      ES.toast("Сурагч нэмэгдлээ.", "success");
      closeStudentModal();
      window.location.href = `/pages/student.html?id=${encodeURIComponent(result.student.id)}`;
    } catch (error) {
      stError.textContent = error.message;
      ES.toast(error.message, "error");
    } finally {
      stSubmit.disabled = false;
      stSubmit.innerHTML = '<i data-lucide="user-plus" class="icon"></i>Нэмэх';
      if (window.lucide) window.lucide.createIcons({ nodes: [stSubmit] });
    }
  });

  load();
});
