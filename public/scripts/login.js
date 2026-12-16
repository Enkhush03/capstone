/* ============================================================
   EarlySense — Login / Register page
   - Нэвтрэх: имэйл + нууц үг (POST /api/auth/login)
   - Бүртгүүлэх: нэр + имэйл + нууц үг (POST /api/auth/register)
   - Демо нэвтрэлт: AUTH_MODE=demo үед л сервер зөвшөөрнө.
   - `?demo=1` параметрээр автоматаар демо багшаар нэвтэрнэ.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  // Хэрэв аль хэдийн нэвтэрсэн бол dashboard руу шилжинэ.
  if (ES.getToken() && ES.getUser()) {
    window.location.replace("/pages/dashboard.html");
    return;
  }

  const DEMO_EMAIL = "teacher@earlysense.mn";

  const tabLogin = document.getElementById("tab-login");
  const tabRegister = document.getElementById("tab-register");
  const subtitle = document.getElementById("auth-subtitle");

  const loginForm = document.getElementById("login-form");
  const loginEmail = document.getElementById("login-email");
  const loginPassword = document.getElementById("login-password");
  const loginBtn = document.getElementById("login-btn");
  const loginError = document.getElementById("login-error");
  const demoBtn = document.getElementById("demo-btn");

  const registerForm = document.getElementById("register-form");
  const registerName = document.getElementById("register-name");
  const registerEmail = document.getElementById("register-email");
  const registerPassword = document.getElementById("register-password");
  const registerConfirm = document.getElementById("register-confirm");
  const registerBtn = document.getElementById("register-btn");
  const registerError = document.getElementById("register-error");

  let mode = "login";
  let busy = false;

  function setBusy(state) {
    busy = state;
    [loginBtn, demoBtn, registerBtn].forEach((btn) => {
      if (btn) btn.disabled = state;
    });
  }

  function setMode(next) {
    mode = next === "register" ? "register" : "login";
    const isRegister = mode === "register";
    tabLogin?.classList.toggle("is-active", !isRegister);
    tabRegister?.classList.toggle("is-active", isRegister);
    tabLogin?.setAttribute("aria-selected", String(!isRegister));
    tabRegister?.setAttribute("aria-selected", String(isRegister));
    if (loginForm) loginForm.hidden = isRegister;
    if (registerForm) registerForm.hidden = !isRegister;
    if (subtitle) {
      subtitle.textContent = isRegister
        ? "Шинэ багшийн бүртгэл үүсгээд шууд нэвтэрнэ үү."
        : "Имэйл, нууц үгээрээ нэвтэрнэ үү.";
    }
    (isRegister ? loginError : registerError).textContent = "";
    (isRegister ? registerName : loginEmail)?.focus();
  }

  function setLoading(button, loading, label) {
    if (!button) return;
    button.disabled = loading;
    if (loading) {
      button.innerHTML = '<span class="spinner"></span> Түр хүлээнэ үү…';
    } else {
      button.innerHTML = label;
      if (window.lucide) window.lucide.createIcons({ nodes: [button] });
    }
  }

  async function login(email, password) {
    loginError.textContent = "";
    if (!email) {
      loginError.textContent = "Имэйл хаягаа оруулна уу.";
      loginEmail.focus();
      return;
    }
    if (!password) {
      loginError.textContent = "Нууц үгээ оруулна уу.";
      loginPassword.focus();
      return;
    }
    setBusy(true);
    setLoading(loginBtn, true);
    try {
      const data = await ES.api.post("/api/auth/login", { email, password });
      ES.saveSession(data.access_token, data.user);
      window.location.replace("/pages/dashboard.html");
    } catch (error) {
      loginError.textContent = error.message;
      setLoading(loginBtn, false, '<i data-lucide="log-in" class="icon"></i> Нэвтрэх');
      loginPassword.focus();
    } finally {
      setBusy(false);
    }
  }

  async function register(name, email, password, confirm) {
    registerError.textContent = "";
    if (name.length < 2) {
      registerError.textContent = "Нэрээ дор хаяж 2 тэмдэгтээр бичнэ үү.";
      registerName.focus();
      return;
    }
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      registerError.textContent = "Зөв имэйл хаяг оруулна уу.";
      registerEmail.focus();
      return;
    }
    if (password.length < 8) {
      registerError.textContent = "Нууц үг дор хаяж 8 тэмдэгт байх ёстой.";
      registerPassword.focus();
      return;
    }
    if (!/[A-Za-zА-Яа-яӨөҮүЁё]/.test(password) || !/\d/.test(password)) {
      registerError.textContent = "Нууц үг дор хаяж нэг үсэг, нэг тоо агуулна.";
      registerPassword.focus();
      return;
    }
    if (password !== confirm) {
      registerError.textContent = "Нууц үг таарахгүй байна.";
      registerConfirm.focus();
      return;
    }
    setBusy(true);
    setLoading(registerBtn, true);
    try {
      const data = await ES.api.post("/api/auth/register", { full_name: name, email, password });
      ES.saveSession(data.access_token, data.user);
      ES.setDisplayName(data.user?.full_name || name);
      window.location.replace("/pages/dashboard.html");
    } catch (error) {
      registerError.textContent = error.message;
      setLoading(registerBtn, false, '<i data-lucide="user-plus" class="icon"></i> Бүртгэл үүсгэх');
    } finally {
      setBusy(false);
    }
  }

  async function demoLogin() {
    if (busy) return;
    loginError.textContent = "";
    setBusy(true);
    setLoading(demoBtn, true);
    try {
      const data = await ES.api.post("/api/auth/demo-login", { email: DEMO_EMAIL });
      ES.saveSession(data.access_token, data.user);
      window.location.replace("/pages/dashboard.html");
    } catch (error) {
      loginError.textContent = error.message;
      setLoading(demoBtn, false, '<i data-lucide="sparkles" class="icon"></i> Демо багшаар нэвтрэх');
    } finally {
      setBusy(false);
    }
  }

  tabLogin?.addEventListener("click", () => setMode("login"));
  tabRegister?.addEventListener("click", () => setMode("register"));

  loginForm?.addEventListener("submit", (event) => {
    event.preventDefault();
    login(loginEmail.value.trim().toLowerCase(), loginPassword.value);
  });

  registerForm?.addEventListener("submit", (event) => {
    event.preventDefault();
    register(
      registerName.value.trim(),
      registerEmail.value.trim().toLowerCase(),
      registerPassword.value,
      registerConfirm.value
    );
  });

  demoBtn?.addEventListener("click", demoLogin);

  // Шүүгчид зориулсан шууд демо нэвтрэлт: /index.html?demo=1
  const demo = new URLSearchParams(window.location.search).get("demo");
  if (demo === "1" || demo === "true") {
    setMode("login");
    setTimeout(demoLogin, 350);
  }

  const initialMode = new URLSearchParams(window.location.search).get("mode");
  if (initialMode === "register") setMode("register");

  if (window.lucide) window.lucide.createIcons();
});
