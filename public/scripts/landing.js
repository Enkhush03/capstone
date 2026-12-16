/* ============================================================
   EarlySense — Нүүр хуудасны эргэлдэх картууд ба нэвтрэх цонх
   «Orbit cards hero» дизайныг цэвэр JS руу буулгасан хувилбар.
   Картууд цилиндр дээр нимгэн зурвасуудаар байрлаж, муруйж харагдана.
   Нэвтрэх/бүртгүүлэх логик хэвээр login.js дээр байна.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  const hero = document.getElementById("hero");
  const orbit = document.getElementById("orbit");
  const spin = document.getElementById("orbit-spin");
  const dialog = document.getElementById("auth-dialog");

  /* ---------- Нэвтрэх цонх ---------- */
  const openDialog = () => { if (!dialog.open) dialog.showModal(); };

  document.querySelectorAll("[data-open-auth]").forEach((el) => {
    el.addEventListener("click", openDialog);
  });
  document.getElementById("auth-close").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close(); // арын бүдэг хэсэг дээр дарвал хаана
  });
  document.getElementById("hero-demo").addEventListener("click", () => {
    openDialog();
    document.getElementById("demo-btn").click();
  });

  const params = new URLSearchParams(window.location.search);
  if (params.has("demo") || params.has("mode") || window.location.hash === "#login") openDialog();

  /* ---------- Эргэлдэх цагираг ---------- */
  const ICONS = {
    bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.9 1.9 0 0 0 3.4 0"/>',
    why: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>',
    hand: '<path d="M19 14c1.5-1.5 3-3.2 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.8 0-3 .5-4.5 2-1.5-1.5-2.7-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4 3 5.5l7 7Z"/>',
    chat: '<path d="M21 11.5a8.4 8.4 0 0 1-12.6 7.3L3 21l2.2-5.4A8.4 8.4 0 1 1 21 11.5Z"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
  };
  const icon = (name, tone) =>
    `<i class="ic-${tone}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</svg></i>`;

  // [өнцөг, нумын өргөн, өндрийн байрлал, өндөр, төрөл, агуулга]
  const PANELS = [
    [-18, 35, -34, 84, "card", ["bell", "g", "Дохио", "хэнээс эхлэх вэ"]],
    [-5, 34, 102, 76, "card", ["why", "p", "Яагаад?", "SHAP тайлбар"]],
    [46, 38, 44, 76, "card", ["hand", "o", "Дэмжлэг", "уулзалт товлох"]],
    [-44, 30, 86, 90, "risk", ["hi", "Өндөр", "эрсдэл"]],
    [44, 29, 158, 76, "risk", ["mid", "Дунд", "эрсдэл"]],
    [-102, 32, -30, 92, "card", ["chat", "b", "Мессеж", "Gemini санал"]],
    [112, 21, -22, 90, "drk"],
    [-106, 21, 91, 74, "risk", ["lo", "Бага", "эрсдэл"]],
    [-134, 16, 72, 78, "glass"],
    [106, 32, 120, 74, "card", ["clock", "k", "28 хоног", "эрт илрүүлэлт"]],
    [146, 33, -30, 92, "card", ["shield", "t", "Нууцлал", "демографгүй"]],
    [178, 26, 70, 84, "risk", ["hi", "Өндөр", "эрсдэл"]],
    [-150, 22, -25, 100, "glass"],
    [-175, 18, 150, 50, "glass"],
  ];

  const inner = (kind, data, width, height) => {
    const size = `width:${width}px;height:${height}px`;
    if (kind === "card") {
      const [name, tone, title, note] = data;
      return `<div class="pn glass" style="${size}"><div class="ct">${icon(name, tone)}<b style="top:${height / 2 - 20}px">${title}</b><small style="top:${height / 2 + 4}px">${note}</small></div></div>`;
    }
    if (kind === "risk") {
      const [level, value, label] = data;
      return `<div class="pn risk risk-${level}" style="${size}"><div class="ct"><strong>${value}</strong><span>${label}</span></div></div>`;
    }
    return `<div class="pn ${kind}" style="${size}"></div>`;
  };

  const RADIUS = 339;
  const MAX_STEP = 3.4;
  const panels = PANELS.map(([phi, arc, y, height, kind, data]) => {
    const count = Math.ceil(arc / MAX_STEP);
    const step = arc / count;
    const rad = Math.PI / 180;
    const width = RADIUS * arc * rad;
    const slice = width / count;
    const chord = 2 * RADIUS * Math.sin((step * rad) / 2) + 1.2;
    let html = "";
    for (let i = 0; i < count; i += 1) {
      const angle = phi - arc / 2 + step * (i + 0.5);
      html += `<div class="st" style="width:${chord.toFixed(2)}px;height:${height}px;left:${(-chord / 2).toFixed(2)}px;top:${y - height / 2}px;transform:rotateY(${angle.toFixed(3)}deg) translateZ(${RADIUS}px)"><div style="position:absolute;top:0;left:${(-i * slice - (slice - chord) / 2).toFixed(2)}px">${inner(kind, data, width.toFixed(1), height)}</div></div>`;
    }
    const el = document.createElement("div");
    el.className = "pnl";
    el.innerHTML = html;
    spin.appendChild(el);
    return { el, phi, back: null };
  });

  const place = (turn) => {
    spin.style.transform = `rotateY(${turn.toFixed(2)}deg)`;
    panels.forEach((panel) => {
      // Ар талд орсон картын бичгийг нуун, зөвхөн хоосон хавтан үлдээнэ.
      const back = Math.cos(((panel.phi + turn) * Math.PI) / 180) < 0.02;
      if (back !== panel.back) {
        panel.back = back;
        panel.el.classList.toggle("is-back", back);
      }
    });
  };

  /* ---------- Дэлгэцэнд тааруулах ---------- */
  const fit = () => {
    const top = orbit.getBoundingClientRect().top + window.scrollY;
    const scale = Math.max(0.58, Math.min(window.innerWidth / 1300, (window.innerHeight - top) / 640, 1.15));
    hero.style.setProperty("--orbit-scale", scale.toFixed(3));
  };
  fit();
  window.addEventListener("resize", fit);
  document.fonts?.ready.then(fit);

  place(0);
  const still = params.has("still") || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (still) {
    hero.classList.add("still");
    return;
  }
  const degreesPerMs = 360 / 46000;
  let turn = 0;
  let last = performance.now();
  const frame = (now) => {
    // Нэвтрэх цонх нээлттэй үед эргэлтийг зогсооно.
    if (!dialog.open) {
      turn += (now - last) * degreesPerMs;
      place(turn);
    }
    last = now;
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
});
