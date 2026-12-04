/* ============================================================
   EarlySense — Интервенцийн хяналт
   Kanban самбар, шинэ интервенц үүсгэх, статус/үр дүн шинэчлэх.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  const COLUMNS = [
    { key: "planned", title: "Төлөвлөсөн", icon: "calendar-clock" },
    { key: "in_progress", title: "Явагдаж байна", icon: "loader-circle" },
    { key: "requires_follow_up", title: "Дахин холбогдох", icon: "repeat-2" },
    { key: "completed", title: "Дууссан", icon: "check-circle-2" },
  ];

  let data = { items: [], counts: {} };
  let view = "all";
  let current = null;
  let studentsLoaded = false;

  const kanban = document.getElementById("kanban");
  const createModal = document.getElementById("create-modal");
  const detailModal = document.getElementById("detail-modal");

  function openModal(node) {
    node.classList.add("open");
    document.body.classList.add("modal-open");
  }
  function closeModal(node) {
    node.classList.remove("open");
    document.body.classList.remove("modal-open");
  }

  async function load() {
    kanban.innerHTML = `<div class="kanban-col" style="grid-column:1/-1"><div class="loading-block"><div class="skeleton" style="height:80px"></div><div class="skeleton" style="height:80px"></div></div></div>`;
    try {
      data = await ES.api.get("/api/interventions");
      renderKpis();
      renderBoard();
      const total = data.items.length;
      const open = total - (data.counts.completed || 0);
      document.getElementById("board-note").innerHTML =
        `Нийт <strong>${total}</strong> интервенц · <strong>${open}</strong> нээлттэй · <strong>${data.counts.completed || 0}</strong> дууссан`;
      if (window.lucide) window.lucide.createIcons();
    } catch (error) {
      kanban.innerHTML = `<div class="kanban-col" style="grid-column:1/-1"><div class="callout callout-danger"><i data-lucide="alert-triangle" class="icon"></i><span>${ES.escapeHtml(error.message)}</span></div></div>`;
      ES.toast(error.message, "error");
      if (window.lucide) window.lucide.createIcons();
    }
  }

  function renderKpis() {
    const c = data.counts || {};
    const followUp = data.items.filter((i) => {
      if (!i.follow_up_date || i.status === "completed") return false;
      const diff = (new Date(i.follow_up_date) - Date.now()) / 86400000;
      return diff >= -1 && diff <= 7;
    }).length;
    const cards = [
      { label: "Нийт интервенц", value: data.items.length, icon: "hand-heart", tone: "navy", meta: "Бүх төлөв" },
      { label: "Нээлттэй", value: (c.planned || 0) + (c.in_progress || 0) + (c.requires_follow_up || 0), icon: "circle-dot", tone: "warm", meta: "Дуусаагүй ажил" },
      { label: "Дууссан", value: c.completed || 0, icon: "check-circle-2", tone: "sage", meta: "Үр дүн бүртгэгдсэн" },
      { label: "Ойрын 7 хоног", value: followUp, icon: "calendar-check", tone: "rose", meta: "Follow-up товлосон" },
    ];
    document.getElementById("intervention-kpis").innerHTML = cards.map((x) => `
      <article class="card kpi">
        <span class="kpi-accent" aria-hidden="true"></span>
        <div class="kpi-top">
          <span class="kpi-label">${x.label}</span>
          <span class="kpi-icon ${x.tone}"><i data-lucide="${x.icon}" class="icon"></i></span>
        </div>
        <div class="kpi-value">${ES.formatNumber(x.value)}</div>
        <div class="kpi-meta"><i data-lucide="info" class="icon"></i>${x.meta}</div>
      </article>`).join("");
  }

  function visible(item) {
    if (view === "open") return item.status !== "completed";
    if (view === "completed") return item.status === "completed";
    return true;
  }

  function cardHtml(item) {
    const follow = item.follow_up_date
      ? `<span><i data-lucide="calendar" style="width:11px;height:11px"></i> ${ES.formatDate(item.follow_up_date)}</span>`
      : "<span>Follow-up товлоогүй</span>";
    return `<article class="kanban-card" role="button" tabindex="0" data-id="${ES.escapeHtml(item.id)}"
             aria-label="${ES.escapeHtml(item.full_name)} — ${ES.escapeHtml(item.intervention_type)}">
      <div class="kanban-card-top">
        <div style="min-width:0">
          <p class="kanban-student">${ES.escapeHtml(item.full_name)}</p>
          <p class="kanban-code">${ES.escapeHtml(item.student_code)} · ${ES.escapeHtml(item.course_code)}</p>
        </div>
        <span class="tag">${ES.escapeHtml(item.intervention_type)}</span>
      </div>
      <p class="kanban-desc">${ES.escapeHtml(item.description)}</p>
      <div class="kanban-foot">
        ${follow}
        ${item.outcome ? '<span class="badge badge-live" style="font-size:9.5px">Үр дүн бий</span>' : ""}
      </div>
    </article>`;
  }

  function renderBoard() {
    const filtered = data.items.filter(visible);
    kanban.innerHTML = COLUMNS.map((col) => {
      const items = filtered.filter((i) => i.status === col.key);
      return `<div class="kanban-col">
        <div class="kanban-head">
          <p class="kanban-title"><i data-lucide="${col.icon}" style="width:14px;height:14px"></i>${col.title}</p>
          <span class="kanban-count">${items.length}</span>
        </div>
        <div class="kanban-list">
          ${items.length ? items.map(cardHtml).join("") : `<div class="kanban-empty">Энэ баганад бичлэг байхгүй</div>`}
        </div>
      </div>`;
    }).join("");
    if (window.lucide) window.lucide.createIcons({ nodes: [kanban] });

    kanban.querySelectorAll(".kanban-card").forEach((card) => {
      const open = () => {
        const item = data.items.find((i) => i.id === card.dataset.id);
        if (item) openDetail(item);
      };
      card.addEventListener("click", open);
      card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); open(); }
      });
    });
  }

  async function loadStudents() {
    if (studentsLoaded) return;
    try {
      const [first, second] = await Promise.all([
        ES.api.get("/api/students?page=1&page_size=50&sort=risk_desc"),
        ES.api.get("/api/students?page=2&page_size=50&sort=risk_desc"),
      ]);
      const items = [...first.items, ...second.items];
      const select = document.getElementById("create-student");
      select.innerHTML = `<option value="">Сурагч сонгоно уу…</option>` + items.map((s) =>
        `<option value="${ES.escapeHtml(s.id)}">${ES.escapeHtml(s.full_name)} · ${ES.escapeHtml(s.student_code)} · ${ES.escapeHtml(s.risk_category || "—")}</option>`
      ).join("");
      studentsLoaded = true;
    } catch (error) {
      ES.toast(error.message, "error");
    }
  }

  function openDetail(item) {
    current = item;
    document.getElementById("detail-sub").textContent =
      `${item.full_name} · ${item.student_code} · ${item.intervention_type}`;
    document.getElementById("detail-status").value = item.status;
    document.getElementById("detail-date").value = item.follow_up_date || "";
    document.getElementById("detail-desc").value = item.description || "";
    document.getElementById("detail-outcome").value = item.outcome || "";
    document.getElementById("detail-error").textContent = "";
    document.getElementById("detail-profile").href = `/pages/student.html?id=${encodeURIComponent(item.student_id)}`;
    openModal(detailModal);
    setTimeout(() => document.getElementById("detail-status").focus(), 50);
  }

  document.getElementById("new-intervention").addEventListener("click", async () => {
    document.getElementById("create-form").reset();
    document.getElementById("create-error").textContent = "";
    const nextWeek = new Date(Date.now() + 7 * 86400000);
    document.getElementById("create-date").value = nextWeek.toISOString().slice(0, 10);
    openModal(createModal);
    await loadStudents();
    setTimeout(() => document.getElementById("create-student").focus(), 50);
  });

  document.querySelectorAll("[data-close]").forEach((btn) => {
    btn.addEventListener("click", () => closeModal(document.getElementById(btn.dataset.close)));
  });
  [createModal, detailModal].forEach((modal) => {
    modal.addEventListener("click", (event) => { if (event.target === modal) closeModal(modal); });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      closeModal(createModal);
      closeModal(detailModal);
    }
  });

  document.querySelectorAll("[data-view]").forEach((tab) => {
    tab.addEventListener("click", () => {
      view = tab.dataset.view;
      document.querySelectorAll("[data-view]").forEach((t) => {
        const active = t === tab;
        t.classList.toggle("active", active);
        t.setAttribute("aria-selected", String(active));
      });
      renderBoard();
    });
  });

  document.getElementById("create-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const errorBox = document.getElementById("create-error");
    const studentId = document.getElementById("create-student").value;
    const description = document.getElementById("create-desc").value.trim();
    if (!studentId) { errorBox.textContent = "Сурагч сонгоно уу."; return; }
    if (description.length < 5) { errorBox.textContent = "Тайлбар дор хаяж 5 тэмдэгт байна."; return; }
    const button = document.getElementById("create-submit");
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Хадгалж байна…';
    try {
      await ES.api.post("/api/interventions", {
        student_id: studentId,
        intervention_type: document.getElementById("create-type").value,
        description,
        status: document.getElementById("create-status").value,
        follow_up_date: document.getElementById("create-date").value || null,
      });
      ES.toast("Интервенц бүртгэгдлээ.", "success");
      closeModal(createModal);
      await load();
    } catch (error) {
      errorBox.textContent = error.message;
      ES.toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.innerHTML = '<i data-lucide="check" class="icon"></i>Хадгалах';
      if (window.lucide) window.lucide.createIcons({ nodes: [button] });
    }
  });

  document.getElementById("detail-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!current) return;
    const errorBox = document.getElementById("detail-error");
    const description = document.getElementById("detail-desc").value.trim();
    if (description.length < 5) { errorBox.textContent = "Тайлбар дор хаяж 5 тэмдэгт байна."; return; }
    const button = document.getElementById("detail-submit");
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Хадгалж байна…';
    try {
      await ES.api.patch(`/api/interventions/${encodeURIComponent(current.id)}`, {
        status: document.getElementById("detail-status").value,
        description,
        follow_up_date: document.getElementById("detail-date").value || null,
        outcome: document.getElementById("detail-outcome").value.trim() || null,
      });
      ES.toast("Интервенц шинэчлэгдлээ.", "success");
      closeModal(detailModal);
      await load();
    } catch (error) {
      errorBox.textContent = error.message;
      ES.toast(error.message, "error");
    } finally {
      button.disabled = false;
      button.innerHTML = '<i data-lucide="save" class="icon"></i>Шинэчлэх';
      if (window.lucide) window.lucide.createIcons({ nodes: [button] });
    }
  });

  load();
});
