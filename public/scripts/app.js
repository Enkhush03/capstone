/* ============================================================
   EarlySense — App shell
   Sidebar, topbar, mobile nav, auth guard, icon init.
   Бүх дотоод хуудас энэ файлыг ачаална.
   ============================================================ */

const NAV_ITEMS = [
  { page: "dashboard", href: "/pages/dashboard.html", label: "Хянах самбар", icon: "layout-dashboard", section: "Хяналт" },
  { page: "students", href: "/pages/students.html", label: "Сурагчид", icon: "users", section: "Хяналт" },
  { page: "insights", href: "/pages/insights.html", label: "AI Insights", icon: "brain-circuit", section: "Хяналт" },
  { page: "assistant", href: "/pages/assistant.html", label: "AI туслах", icon: "sparkles", section: "Дэмжлэг" },
  { page: "interventions", href: "/pages/interventions.html", label: "Интервенц", icon: "hand-heart", section: "Дэмжлэг" },
  { page: "settings", href: "/pages/settings.html", label: "Тохиргоо", icon: "settings", section: "Систем" },
];

const PAGE_TITLES = {
  dashboard: ["Хянах самбар", "Өнөөдрийн анхаарал шаардсан сурагчид"],
  students: ["Сурагчид", "Идэвх, эрсдэлээр шүүж харах"],
  student: ["Сурагчийн профайл", "Идэвх, үнэлгээ, дэмжлэгийн түүх"],
  insights: ["AI Insights", "Загварын таамаг ба SHAP тайлбар"],
  assistant: ["AI туслах", "Багшийн харилцааны туслах"],
  interventions: ["Интервенц", "Дэмжлэгийн арга хэмжээний хяналт"],
  settings: ["Тохиргоо", "Профайл, хэл, нууцлал"],
};

function renderAppShell() {
  const app = document.getElementById("app");
  if (!app) return;
  const user = ES.requireAuth();
  if (!user) return;

  const page = app.dataset.page || "dashboard";
  const content = document.getElementById("page-content");
  if (!content) return;

  const navSections = ["Хяналт", "Дэмжлэг", "Систем"];
  const navHtml = navSections.map((section) => {
    const items = NAV_ITEMS.filter((item) => item.section === section);
    return `<div class="nav-section">
      <p class="nav-label">${section}</p>
      <ul class="nav-list">
        ${items.map((item) => `<li>
          <a class="nav-link ${item.page === page ? "active" : ""}" href="${item.href}"
             ${item.page === page ? 'aria-current="page"' : ""}>
            <i data-lucide="${item.icon}" class="icon"></i>
            <span>${item.label}</span>
          </a>
        </li>`).join("")}
      </ul>
    </div>`;
  }).join("");

  const [title, subtitle] = PAGE_TITLES[page] || ["EarlySense", ""];
  const today = new Date();
  const dateText = `${today.getFullYear()}.${String(today.getMonth() + 1).padStart(2, "0")}.${String(today.getDate()).padStart(2, "0")}`;

  const shell = document.createElement("div");
  shell.className = "app-shell";
  shell.innerHTML = `
    <a class="skip-link" href="#main-content">Үндсэн агуулга руу үсрэх</a>
    <div class="sidebar-overlay" id="sidebar-overlay"></div>
    <aside class="sidebar" id="sidebar" aria-label="Үндсэн цэс">
      <a class="brand" href="/pages/dashboard.html" aria-label="EarlySense нүүр">
        <img src="/assets/logo-mark.svg" alt="" width="38" height="38">
        <span>
          <span class="brand-name">EarlySense</span>
          <span class="brand-tagline">See the signs</span>
        </span>
      </a>
      <nav aria-label="Хуудсууд">${navHtml}</nav>
      <div class="sidebar-footer">
        <div class="sidebar-user">
          <span class="avatar">${ES.escapeHtml(ES.initials(user.full_name))}</span>
          <span>
            <span class="sidebar-user-name">${ES.escapeHtml(user.full_name)}</span>
            <span class="sidebar-user-role">${user.role === "admin" ? "Админ" : "Багш"}</span>
          </span>
        </div>
        <p class="sidebar-privacy">
          <i data-lucide="shield-check" class="icon"></i>
          <span>Сурагчийн мэдээлэл зөвхөн таны эрхэд харагдана. AI нь зөвхөн санал өгнө.</span>
        </p>
      </div>
    </aside>
    <div class="app-main">
      <header class="topbar">
        <button class="icon-btn menu-toggle" id="menu-toggle" type="button" aria-label="Цэс нээх" aria-controls="sidebar" aria-expanded="false">
          <i data-lucide="menu" class="icon"></i>
        </button>
        <div class="topbar-title">
          <p class="topbar-eyebrow">EarlySense</p>
          <p class="topbar-heading">${ES.escapeHtml(title)}</p>
        </div>
        <div class="topbar-right">
          <span class="badge badge-demo" title="Энэ орчин OULAD демо өгөгдөл ашиглаж байна">
            <i data-lucide="flask-conical" class="icon"></i>Демо өгөгдөл
          </span>
          <span class="topbar-date"><i data-lucide="calendar-days" class="icon"></i>${dateText}</span>
          <a class="icon-btn" href="/pages/interventions.html" aria-label="Интервенцийн мэдэгдэл">
            <i data-lucide="bell" class="icon"></i>
          </a>
          <a class="icon-btn" href="/pages/settings.html" aria-label="Профайл тохиргоо">
            <span class="avatar sm">${ES.escapeHtml(ES.initials(user.full_name))}</span>
          </a>
        </div>
      </header>
      <main class="page-content" id="main-content" tabindex="-1"></main>
    </div>`;

  app.innerHTML = "";
  app.appendChild(shell);
  document.getElementById("main-content").appendChild(content);
  app.classList.add("app-ready");
  document.title = `${title} — EarlySense`;

  // Mobile sidebar
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebar-overlay");
  const toggle = document.getElementById("menu-toggle");
  const closeMenu = () => {
    sidebar.classList.remove("open");
    overlay.classList.remove("show");
    toggle?.setAttribute("aria-expanded", "false");
  };
  toggle?.addEventListener("click", () => {
    const open = sidebar.classList.toggle("open");
    overlay.classList.toggle("show", open);
    toggle.setAttribute("aria-expanded", String(open));
  });
  overlay?.addEventListener("click", closeMenu);
  sidebar?.querySelectorAll("a").forEach((a) => a.addEventListener("click", closeMenu));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeMenu();
  });

  ES.chartTheme();
  if (window.lucide) window.lucide.createIcons();
}

document.addEventListener("DOMContentLoaded", renderAppShell);
