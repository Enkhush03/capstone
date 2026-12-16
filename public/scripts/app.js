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
