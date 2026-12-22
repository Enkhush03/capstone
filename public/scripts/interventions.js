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
  const stage = document.getElementById("deal-stage");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- «Card deal» хөдөлгөөн (React компонентийн vanilla хувилбар) ----------
     Карт бүр самбарын өөрийн талын доод булангаас бараг ирмэгээрээ, эргэсэн байдлаар
     нисч гараад байрандаа тэгширч буух ба нисэх зуураа гэрлээр дүүрч, буусны дараа
     баруун дээд булан руугаа шавхагдана. Scroll-оор биш, хугацаагаар тоглоно
     (ажлын хуудсанд scroll «pin» хийх нь тохиромжгүй). */
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const smooth = (t) => t * t * (3 - 2 * t);
  const STEP = 110;    // мс: дараагийн карт гарах завсар
  const FLIGHT = 950;  // мс: нэг картын нислэг
  const DRAIN = 0.4;   // буусны дараа гэрэл шавхагдах (FLIGHT-ийн хувь)
  let dealRaf = 0;

  function settle() {
    cancelAnimationFrame(dealRaf);
    kanban.querySelectorAll(".deal-card").forEach((el) => {
      el.style.transform = "";
      el.style.visibility = "";
      el.style.willChange = "";
      el.style.zIndex = "";
      el.style.setProperty("--fill", "0");
      el.style.setProperty("--sh", "0");
      el.style.setProperty("--edge", "0");
    });
    stage.style.setProperty("--form", "1");
  }

  function deal() {
    const cards = [...kanban.querySelectorAll(".deal-card")];
    if (reduced || !cards.length) { settle(); return; }
    cancelAnimationFrame(dealRaf);
    cards.forEach((el) => { el.style.transform = ""; });

    // Мөр мөрөөр, зүүнээс баруун тийш тараана.
    const lists = [...kanban.querySelectorAll(".kanban-list")].map((l) => [...l.querySelectorAll(".deal-card")]);
    const order = [];
    const rows = Math.max(...lists.map((l) => l.length));
    for (let r = 0; r < rows; r++) lists.forEach((l) => { if (l[r]) order.push(l[r]); });

    const box = stage.getBoundingClientRect();
    const W = box.width;
    const H = box.height;
    const oneColumn = new Set([...kanban.children].map((c) => Math.round(c.getBoundingClientRect().left))).size === 1;
    const plan = order.map((el, i) => {
      const r = el.getBoundingClientRect();
      const cx = r.left + r.width / 2 - box.left;
      const cy = r.top + r.height / 2 - box.top;
      // Самбарын зүүн хагасынх зүүн доод булангаас, бусад нь баруунаас; нэг баганад ээлжилнэ.
      const side = oneColumn ? (i % 2 ? 1 : -1) : (cx < W / 2 ? -1 : 1);
      return {
        el, side,
        from: { x: side * W * 0.2, y: H - cy + r.height * 0.75 + H * 0.08 },
        via: { x: side * W * 0.03, y: H * 0.3 },
      };
    });
    plan.forEach(({ el }) => {
      el.style.visibility = "hidden";
      el.style.willChange = "transform";
    });

    const start = performance.now();
    const frame = (now) => {
      const elapsed = now - start;
      let landed = 0;
      let busy = false;
      plan.forEach(({ el, side, from, via }, i) => {
        const run = (elapsed - i * STEP) / FLIGHT;
        const t = clamp(run);
        if (run < 1 + DRAIN) busy = true;
        // Доороос бараг шулуун өгсөж, хурдан эхлээд тайвширна (квадрат Безье муруй).
        const e = 1 - (1 - t) ** 1.45;
        const u = 1 - e;
        const x = u * u * from.x + 2 * u * e * via.x;
        const y = u * u * from.y + 2 * u * e * via.y;
        const z = Math.sin(Math.PI * t) * 140;
        // Бараг ирмэгээрээ, хүчтэй эргэсэн байдлаар ирээд, өгсөхөөсөө бага зэрэг удаан тэгширнэ.
        const v = (1 - t) ** 1.5;
        const rx = 28 * v;
        const ry = -side * 62 * v ** 1.3;
        const rz = -side * 58 * v ** 1.2;
        el.style.visibility = t <= 0 ? "hidden" : "visible";
        el.style.zIndex = t > 0 && t < 1 ? "5" : "";
        el.style.transform = t >= 1 ? "" :
          `perspective(1200px) translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, ${z.toFixed(1)}px) ` +
          `rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) rotateZ(${rz.toFixed(2)}deg)`;
        // Эргэлтээс хамаарсан сүүдэр ба дотор ирмэгийн бараан (цаас нугарсан мэт).
        const face = Math.cos((ry * Math.PI) / 180) * Math.cos((rx * Math.PI) / 180);
        el.style.setProperty("--sh", (0.35 * (1 - face * face)).toFixed(3));
        el.style.setProperty("--edge", Math.min(0.32, (100 * (1 - t) ** 1.2) / 320).toFixed(3));
        el.style.setProperty("--edge-dir", side < 0 ? "270deg" : "90deg");
        // Өгсөх зуураа гэрлээр дүүрч, буусны дараа шавхагдана.
        el.style.setProperty("--fill",
          (smooth(clamp(t / 0.55)) * (1 - smooth(clamp((run - 0.95) / DRAIN)))).toFixed(3));
        landed += smooth(clamp((t - 0.6) / 0.4)) / plan.length;
      });
      stage.style.setProperty("--form", landed.toFixed(3));
      if (busy) dealRaf = requestAnimationFrame(frame);
      else settle();
    };
    dealRaf = requestAnimationFrame(frame);
  }

  /* Тайзны ард гэрэл: хулганыг зөөлөн дагаж, хол үед голдоо амарна. */
  const glow = { x: 0, y: 0, tx: 0, ty: 0 };
  let glowRaf = 0;
  let glowThen = 0;
  function glowFrame(now) {
    const dt = Math.min(0.05, (now - glowThen) / 1000);
    glowThen = now;
    const k = 1 - Math.exp(-dt * 6);
    glow.x += (glow.tx - glow.x) * k;
    glow.y += (glow.ty - glow.y) * k;
    stage.style.setProperty("--gx", `${(stage.clientWidth / 2 + glow.x).toFixed(1)}px`);
    stage.style.setProperty("--gy", `${(stage.clientHeight / 2 + glow.y).toFixed(1)}px`);
    glowRaf = Math.abs(glow.tx - glow.x) + Math.abs(glow.ty - glow.y) > 0.5 ? requestAnimationFrame(glowFrame) : 0;
  }
  function wakeGlow() {
    if (glowRaf) return;
    glowThen = performance.now();
    glowRaf = requestAnimationFrame(glowFrame);
  }
  if (!reduced) {
    stage.addEventListener("pointermove", (event) => {
      const b = stage.getBoundingClientRect();
      glow.tx = event.clientX - b.left - b.width / 2;
      glow.ty = event.clientY - b.top - b.height / 2;
      wakeGlow();
    });
    stage.addEventListener("pointerleave", () => { glow.tx = 0; glow.ty = 0; wakeGlow(); });
  }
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

  async function load({ animate = false } = {}) {
    if (animate) kanban.innerHTML = `<div class="kanban-col" style="grid-column:1/-1"><div class="loading-block"><div class="skeleton" style="height:80px"></div><div class="skeleton" style="height:80px"></div></div></div>`;
    try {
      data = await ES.api.get("/api/interventions");
      renderKpis();
      renderBoard({ animate });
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

  const TYPE_ICONS = {
    "Ярилцлага": "messages-square",
    "Имэйл холбоо": "mail",
    "Хичээлийн дэмжлэг": "book-open",
    "Цагийн төлөвлөлт": "calendar-range",
    "Follow-up уулзалт": "repeat",
    "Эцэг эхтэй холбоо": "users",
  };

  /** Follow-up огноог багшид ойлгомжтой болгоно: хэтэрсэн / удахгүй / огноо. */
  function dueLabel(item) {
    if (!item.follow_up_date) return { text: "Товлоогүй", cls: "" };
    if (item.status === "completed") return { text: ES.formatDate(item.follow_up_date), cls: "" };
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const due = new Date(`${item.follow_up_date}T00:00:00`);
    const days = Math.round((due - today) / 86400000);
    if (!Number.isFinite(days)) return { text: ES.formatDate(item.follow_up_date), cls: "" };
    if (days < 0) return { text: `${-days} хоног хэтэрсэн`, cls: "late" };
    if (days === 0) return { text: "Өнөөдөр", cls: "soon" };
    if (days <= 7) return { text: `${days} хоногийн дараа`, cls: "soon" };
    return { text: ES.formatDate(item.follow_up_date), cls: "" };
  }

  function cardHtml(item) {
    const due = dueLabel(item);
    const icon = TYPE_ICONS[item.intervention_type] || "hand-heart";
    return `<article class="kanban-card deal-card" role="button" tabindex="0" data-id="${ES.escapeHtml(item.id)}"
             aria-label="${ES.escapeHtml(item.full_name)} — ${ES.escapeHtml(item.intervention_type)}">
      <div class="deal-face">
        <div class="kanban-card-top">
          <span class="deal-type"><i data-lucide="${icon}" class="icon"></i>${ES.escapeHtml(item.intervention_type)}</span>
          ${due.cls ? `<span class="deal-due ${due.cls}">${ES.escapeHtml(due.text)}</span>` : ""}
        </div>
        <div style="min-width:0">
          <p class="kanban-student">${ES.escapeHtml(item.full_name)}</p>
          <p class="kanban-code">${ES.escapeHtml(item.student_code)} · ${ES.escapeHtml(item.course_code)}</p>
        </div>
        <p class="kanban-desc">${ES.escapeHtml(item.description)}</p>
        <div class="kanban-foot">
          <span><i data-lucide="calendar" class="icon"></i> ${item.follow_up_date ? ES.formatDate(item.follow_up_date) : "Товлоогүй"}</span>
          ${item.outcome ? '<span class="deal-done"><i data-lucide="check" class="icon"></i>Үр дүн бий</span>' : ""}
        </div>
      </div>
    </article>`;
  }

  /** Картын нүүрийг гэрлээр дүүрсэн хуулбар, сүүдрийн давхаргатай болгоно. */
  function dressCard(card) {
    const face = card.querySelector(".deal-face");
    const tint = face.cloneNode(true);
    tint.classList.add("deal-tint");
    tint.setAttribute("aria-hidden", "true");
    card.append(tint);
    card.insertAdjacentHTML("beforeend", '<span class="deal-shade" aria-hidden="true"></span><span class="deal-edge" aria-hidden="true"></span>');
  }

  function renderBoard({ animate = false } = {}) {
    const filtered = data.items.filter(visible);
    kanban.innerHTML = COLUMNS.map((col) => {
      const items = filtered.filter((i) => i.status === col.key);
      return `<div class="kanban-col" data-status="${col.key}">
        <div class="kanban-head">
          <p class="kanban-title"><span class="dot" aria-hidden="true"></span>${col.title}</p>
          <span class="kanban-count">${items.length}</span>
        </div>
        <div class="kanban-list">
          ${items.length ? items.map(cardHtml).join("") : `<div class="kanban-empty">Энэ баганад бичлэг байхгүй</div>`}
        </div>
      </div>`;
    }).join("");
    if (window.lucide) window.lucide.createIcons({ nodes: [kanban] });
    kanban.querySelectorAll(".deal-card").forEach(dressCard);
    if (animate) deal(); else settle();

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
      renderBoard({ animate: true });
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

  load({ animate: true });
});
