/* ============================================================
   EarlySense — Login page
   Демо нэвтрэлт. `?demo=1` параметрээр автоматаар нэвтэрч,
   шүүгч/багш нэмэлт алхамгүйгээр самбарт орно.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  // Хэрэв аль хэдийн нэвтэрсэн бол dashboard руу шилжинэ.
  if (ES.getToken() && ES.getUser()) {
    window.location.replace("/pages/dashboard.html");
    return;
  }

  const form = document.getElementById("login-form");
  const emailInput = document.getElementById("email");
  const nameInput = document.getElementById("teacher-name");
  const button = document.getElementById("login-btn");
  const errorBox = document.getElementById("login-error");

  // Өмнө нь бичсэн нэрийг санана (зөвхөн энэ хөтөч дээр).
  if (nameInput) nameInput.value = ES.getDisplayName();

  async function login(email) {
    errorBox.textContent = "";
    button.disabled = true;
    button.innerHTML = '<span class="spinner"></span> Нэвтэрч байна…';
    try {
      const data = await ES.api.post("/api/auth/demo-login", { email });
      ES.saveSession(data.access_token, data.user);
      ES.setDisplayName(nameInput ? nameInput.value : "");
      window.location.replace("/pages/dashboard.html");
    } catch (error) {
      errorBox.textContent = error.message;
      button.disabled = false;
      button.innerHTML = '<i data-lucide="log-in" class="icon"></i> Демо багшаар нэвтрэх';
      if (window.lucide) window.lucide.createIcons({ nodes: [button] });
    }
  }

  form?.addEventListener("submit", (event) => {
    event.preventDefault();
    const email = emailInput.value.trim();
    if (!email) {
      errorBox.textContent = "Имэйл хаягаа оруулна уу.";
      emailInput.focus();
      return;
    }
    login(email);
  });

  // Шүүгчид зориулсан шууд демо нэвтрэлт: /index.html?demo=1
  const demo = new URLSearchParams(window.location.search).get("demo");
  if (demo === "1" || demo === "true") {
    emailInput.value = "teacher@earlysense.mn";
    setTimeout(() => login("teacher@earlysense.mn"), 350);
  }

  if (window.lucide) window.lucide.createIcons();
});
