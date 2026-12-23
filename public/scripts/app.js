/* ============================================================
   EarlySense — App shell
   Sidebar, topbar, mobile nav, auth guard, icon init.
   Бүх дотоод хуудас энэ файлыг ачаална.
   ============================================================ */

const NAV_ITEMS = [
  { page: "dashboard", href: "/pages/dashboard.html", label: "Өнөөдөр", icon: "sun" },
  { page: "students", href: "/pages/students.html", label: "Сурагчид", icon: "users" },
  { page: "predict", href: "/pages/predict.html", label: "Таамаг", icon: "gauge" },
  { page: "interventions", href: "/pages/interventions.html", label: "Дэмжлэг", icon: "hand-heart" },
  { page: "assistant", href: "/pages/assistant.html", label: "Туслах", icon: "sparkles" },
  { page: "insights", href: "/pages/insights.html", label: "Загвар", icon: "brain-circuit" },
];

const PAGE_TITLES = {
  dashboard: "Өнөөдөр",
  students: "Сурагчид",
  student: "Сурагчийн профайл",
  predict: "Эрсдэл таамаглах",
  insights: "Загвар",
  assistant: "AI туслах",
  interventions: "Дэмжлэг",
  settings: "Тохиргоо",
};

function renderAppShell() {
  const app = document.getElementById("app");
  if (!app) return;
  const user = ES.requireAuth();
  if (!user) return;

  const page = app.dataset.page || "dashboard";
  const content = document.getElementById("page-content");
  if (!content) return;

  // "student" хуудас нь "Сурагчид" табын дотор
  const activePage = page === "student" ? "students" : page;
  const linkHtml = (cls) => NAV_ITEMS.map((item) => `
    <a class="${cls}${item.page === activePage ? " active" : ""}" href="${item.href}"
       ${item.page === activePage ? 'aria-current="page"' : ""}>
      <i data-lucide="${item.icon}" class="icon"></i><span>${item.label}</span>
    </a>`).join("");

  const title = PAGE_TITLES[page] || "EarlySense";
  const firstName = ES.firstName(user);
  const displayName = ES.displayName(user);

  const shell = document.createElement("div");
  shell.className = "app-shell";
  shell.innerHTML = `
    <a class="skip-link" href="#main-content">Үндсэн агуулга руу үсрэх</a>
    <header class="topbar">
      <a class="brand" href="/pages/dashboard.html" aria-label="EarlySense — нүүр">
        <img src="/assets/logo-mark.svg" alt="" width="30" height="30">
        <span class="brand-name">EarlySense</span>
      </a>
      <nav aria-label="Үндсэн цэс"><ul class="topnav">
        ${NAV_ITEMS.map((item) => `<li><a class="nav-link${item.page === activePage ? " active" : ""}" href="${item.href}"
          ${item.page === activePage ? 'aria-current="page"' : ""}><i data-lucide="${item.icon}" class="icon"></i>${item.label}</a></li>`).join("")}
      </ul></nav>
      <div class="topbar-right">
        <span class="demo-chip" title="Энэ орчин OULAD нээлттэй өгөгдөл ашиглаж байна">Демо</span>
        <a class="me-link${page === "settings" ? " active" : ""}" href="/pages/settings.html" aria-label="Тохиргоо — ${ES.escapeHtml(displayName)}">
          <span class="avatar sm">${ES.escapeHtml(ES.initials(displayName))}</span>
          <span class="me-name">${ES.escapeHtml(firstName)}</span>
        </a>
        <button class="icon-btn" type="button" id="logout-btn" aria-label="Системээс гарах" title="Гарах">
          <i data-lucide="log-out" class="icon"></i>
        </button>
      </div>
    </header>
    <main class="app-main"><div class="page-content" id="main-content" tabindex="-1"></div></main>
    <nav class="bottombar" aria-label="Үндсэн цэс (гар утас)">${linkHtml("")}</nav>`;

  app.innerHTML = "";
  app.appendChild(shell);
  document.getElementById("main-content").appendChild(content);
  app.classList.add("app-ready");
  document.title = `${title} — EarlySense`;

  document.getElementById("logout-btn")?.addEventListener("click", () => ES.logout());

  ES.chartTheme();
  if (window.lucide) window.lucide.createIcons();
}

document.addEventListener("DOMContentLoaded", renderAppShell);

/* ============================================================
   Нэр томьёоны «?» тайлбар.
   `data-term="key"` атрибуттай элементийн ард «?» товч автоматаар
   нэмэгдэнэ (JS-ээр дараа render хийсэн агуулгад ч). Дарахад эсвэл
   хулгана аваачихад энгийн хэлээр тайлбар гарна.
   ============================================================ */
const GLOSSARY = {
  risk: ["Эрсдэлийн оноо",
    "Ийм үзүүлэлттэй сурагчдаас өмнө нь хэдэн хувь нь хичээлээ унагаж эсвэл орхисныг харуулна. Онош биш, анхаарах дохио."],
  levels: ["Өндөр, дунд, бага",
    "Бага: 34%-иас доош. Дунд: 34–62%. Өндөр: 62%-иас дээш. Шалгалтын өгөгдөлд эдгээр бүлгийн 22%, 41%, 78% нь бодитоор унасан."],
  shap: ["SHAP тайлбар",
    "Энэ сурагчийн оноог аль үзүүлэлт өсгөж, аль нь бууруулсныг задалж харуулна. Загвар юуг жинлэснийг л хэлнэ, шалтгааныг биш."],
  global_shap: ["Ерөнхий SHAP",
    "Бүх сурагчид дунджаар аль үзүүлэлт таамагт хамгийн их нөлөөлдгийг харуулна. Урт багана нь илүү нөлөөтэй."],
  roc_auc: ["ROC-AUC",
    "Эрсдэлтэй, эрсдэлгүй хоёр сурагчийг санамсаргүй сонгоход эрсдэлтэйд нь загвар илүү өндөр оноо өгөх магадлал. 0.5 бол таамаг, 1.0 бол төгс."],
  recall: ["Эрсдэл илрүүлэх (Recall)",
    "Үнэхээр эрсдэлтэй 100 сурагчаас загвар хэдийг нь олсон бэ. Манайх ойролцоогоор 84."],
  precision: ["Нарийвчлал (Precision)",
    "Загвар «эрсдэлтэй» гэсэн 100 сурагчаас хэд нь үнэхээр эрсдэлтэй байсан бэ. Манайх ойролцоогоор 56. Эрсдэлтэй сурагчийг алдахаас илүү илүүдүүлж анхааруулахыг сонгосон."],
  f1: ["F1 оноо",
    "Эрсдэл илрүүлэх ба нарийвчлалын тэнцвэрийг нэг тоогоор харуулна. 0-ээс 1, их байх тусам сайн."],
  confusion: ["Confusion matrix",
    "Шалгалтын сурагчдыг 4 бүлэгт хуваана: зөв олсон, алдсан, илүү анхааруулсан, зөв тайван үлдээсэн."],
  compare: ["Загварын харьцуулалт",
    "Ижил өгөгдөл дээр хэд хэдэн загвар туршиж, эрсдэлтэй сурагчийг хамгийн сайн илрүүлсэн XGBoost-ийг сонгосон."],
  window: ["28 хоногийн цонх",
    "Загвар хичээлийн зөвхөн эхний 4 долоо хоногийн өгөгдлийг хардаг. Ингэснээр туслах боломжтой үед эрт анзаарна."],
  activity: ["Үйлдэл",
    "Цахим сургалтын систем дэх товшилт, материал нээлтийн нийт тоо (эхний 28 хоног)."],
  active_days: ["Идэвхтэй өдөр",
    "Сурагч цахим системд орж ямар нэг үйлдэл хийсэн өдрийн тоо. Жинхэнэ ирц биш, ойролцоо үзүүлэлт."],
  queue: ["Эхлэх дараалал",
    "Эрсдэл хамгийн өндөр сурагчдыг эхэнд жагсаана. Хэнтэй эхэлж холбогдохоо эндээс шийднэ."],
  intervention: ["Дэмжлэг (интервенц)",
    "Багшийн авсан арга хэмжээ: ярилцлага, имэйл, хичээлийн туслалцаа гэх мэт. Төлөвөөр нь хянаж, үр дүнг тэмдэглэнэ."],
  follow_up: ["Follow-up",
    "Тохирсон хугацааны дараа сурагчтай дахин холбогдож ахицыг шалгах өдөр."],
  whatif: ["«Хэрвээ» тооцоо",
    "Үзүүлэлт өөрчлөгдвөл загварын оноо хэрхэн өөрчлөгдөхийг ойролцоогоор харуулна. Юу ч хадгалагдахгүй."],
};

const Glossary = (() => {
  let pop = null;
  let openBtn = null;
  let pinned = false; // дарж нээсэн бол хулгана гарахад хаагдахгүй
  let hoverTimer = null;

  function ensurePop() {
    if (pop) return pop;
    pop = document.createElement("div");
    pop.id = "term-pop";
    pop.className = "term-pop";
    pop.setAttribute("role", "tooltip");
    pop.hidden = true;
    document.body.appendChild(pop);
    return pop;
  }

  function place(btn) {
    const r = btn.getBoundingClientRect();
    const w = Math.min(300, window.innerWidth - 24);
    pop.style.width = `${w}px`;
    const left = Math.max(12, Math.min(r.left + r.width / 2 - w / 2, window.innerWidth - w - 12));
    pop.style.left = `${left}px`;
    const below = r.bottom + 8;
    const h = pop.offsetHeight;
    const top = below + h > window.innerHeight - 8 && r.top - h - 8 > 8 ? r.top - h - 8 : below;
    pop.style.top = `${top}px`;
  }

  function open(btn) {
    const entry = GLOSSARY[btn.dataset.termBtn];
    if (!entry) return;
    ensurePop();
    if (openBtn && openBtn !== btn) openBtn.setAttribute("aria-expanded", "false");
    pop.innerHTML = `<strong>${ES.escapeHtml(entry[0])}</strong><span>${ES.escapeHtml(entry[1])}</span>`;
    pop.hidden = false;
    place(btn);
    btn.setAttribute("aria-expanded", "true");
    btn.setAttribute("aria-describedby", "term-pop");
    openBtn = btn;
  }

  function close() {
    if (!pop || pop.hidden) return;
    pop.hidden = true;
    if (openBtn) {
      openBtn.setAttribute("aria-expanded", "false");
      openBtn.removeAttribute("aria-describedby");
    }
    openBtn = null;
    pinned = false;
  }

  function decorate(root = document) {
    root.querySelectorAll("[data-term]:not([data-term-ready])").forEach((el) => {
      const key = el.dataset.term;
      if (!GLOSSARY[key]) return;
      el.setAttribute("data-term-ready", "");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "term-btn";
      btn.dataset.termBtn = key;
      btn.setAttribute("aria-label", `${GLOSSARY[key][0]} гэж юу вэ?`);
      btn.setAttribute("aria-expanded", "false");
      btn.textContent = "?";
      el.appendChild(btn);
    });
  }

  function init() {
    decorate();
    let queued = false;
    new MutationObserver(() => {
      if (queued) return;
      queued = true;
      requestAnimationFrame(() => { queued = false; decorate(); });
    }).observe(document.body, { childList: true, subtree: true });

    document.addEventListener("click", (event) => {
      const btn = event.target.closest(".term-btn");
      if (btn) {
        event.preventDefault();
        event.stopPropagation();
        clearTimeout(hoverTimer);
        if (openBtn === btn && pinned) { close(); return; }
        open(btn);
        pinned = true;
        return;
      }
      if (!event.target.closest(".term-pop")) close();
    });
    document.addEventListener("keydown", (event) => { if (event.key === "Escape") close(); });
    window.addEventListener("scroll", close, { passive: true, capture: true });
    window.addEventListener("resize", close);

    // Хулганатай төхөөрөмж дээр аваачихад гарна.
    if (window.matchMedia("(hover: hover)").matches) {
      document.addEventListener("mouseover", (event) => {
        const btn = event.target.closest(".term-btn");
        if (!btn) return;
        clearTimeout(hoverTimer);
        if (openBtn === btn) return;
        hoverTimer = setTimeout(() => { if (!pinned) open(btn); }, 120);
      });
      document.addEventListener("mouseout", (event) => {
        const btn = event.target.closest(".term-btn");
        if (!btn) return;
        clearTimeout(hoverTimer);
        if (btn === openBtn && !pinned && !btn.contains(event.relatedTarget)) close();
      });
    }
  }

  return { init, decorate };
})();

document.addEventListener("DOMContentLoaded", () => Glossary.init());
