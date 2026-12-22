/* ============================================================
   EarlySense — AI туслах
   Сурагчийн контекст, чат, GenAI/offline горимын ил тод байдал,
   аюулгүй markdown render.
   ============================================================ */

document.addEventListener("DOMContentLoaded", async () => {
  // id байхгүй бол бүх ангийн түвшинд эхэлнэ ("Хэнээс эхлэх вэ?" гэх мэт асуулт).
  let studentId = ES.queryParam("id") || "";
  let student = null;
  let meta = null;
  let sending = false;
  let messages = [];
  let roster = []; // ангийн хураангуйд (сонгох жагсаалтаас)
  const isClass = () => !studentId;

  const CLASS_STARTERS = [
    "Хэнтэй эхэлж уулзах вэ?",
    "Аль сурагчдын идэвх буурсан бэ?",
    "Эрсдэлийн хуваарилалт ямар байна?",
  ];
  const STUDENT_STARTERS = [
    "Энэ сурагчид юунаас эхлэх вэ?",
    "Эрсдэл нь юунаас болсон бэ?",
    "Сүүлийн 2 долоо хоногт юу өөрчлөгдсөн бэ?",
  ];

  const select = document.getElementById("context-student");
  const contextBody = document.getElementById("context-body");
  const chatBox = document.getElementById("chat-messages");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const sendBtn = document.getElementById("chat-send");
  const sub = document.getElementById("chat-sub");
  const banner = document.getElementById("mode-banner");
  const profileLink = document.getElementById("profile-link");
  const modeButtons = [...document.querySelectorAll("[data-mode]")];
  const defaultPlaceholder = input.placeholder;
  let activeMode = null; // сонгосон даалгаврын товч

  /** AI-ийн мессежийг аюулгүй markdown болгоно. */
  function renderMarkdown(text) {
    const escaped = ES.escapeHtml(text || "");
    const lines = escaped.split("\n");
    let html = "";
    let listType = null;

    const closeList = () => {
      if (listType) { html += `</${listType}>`; listType = null; }
    };
    const inline = (s) => s
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[\s("])\*(?!\s)([^*]+?)\*(?=$|[\s)".,:!?])/g, "$1<em>$2</em>");

    for (const raw of lines) {
      const line = raw.trimEnd();
      const bullet = line.match(/^\s*[-•*]\s+(.*)$/);
      const numbered = line.match(/^\s*\d+[.)]\s+(.*)$/);
      const heading = line.match(/^\*\*(.+)\*\*$/);

      if (!line.trim()) { closeList(); continue; }
      if (heading) {
        closeList();
        html += `<h3>${inline(heading[1])}</h3>`;
        continue;
      }
      if (bullet) {
        if (listType !== "ul") { closeList(); html += "<ul>"; listType = "ul"; }
        html += `<li>${inline(bullet[1])}</li>`;
        continue;
      }
      if (numbered) {
        if (listType !== "ol") { closeList(); html += "<ol>"; listType = "ol"; }
        html += `<li>${inline(numbered[1])}</li>`;
        continue;
      }
      closeList();
      html += `<p>${inline(line)}</p>`;
    }
    closeList();
    return html;
  }

  function addMessage(role, content, extra = {}) {
    chatBox.querySelector(".ai-empty")?.remove();
    const item = { role, content, ...extra };
    messages.push(item);
    const index = messages.length - 1;
    const node = document.createElement("div");
    node.className = `chat-msg ${role}`;
    node.dataset.idx = String(index);
    const who = role === "user" ? ES.displayName(ES.getUser()) : "EarlySense AI";
    const hasSuggestions = role === "assistant" && Array.isArray(extra.suggestions) && extra.suggestions.length > 0;
    // Өмнөх хариултын саналуудыг хасч, зөвхөн хамгийн сүүлийнхийг үлдээнэ.
    if (hasSuggestions) chatBox.querySelectorAll(".chat-suggest").forEach((n) => n.remove());
    node.innerHTML = `
      <span class="avatar ${role === "assistant" ? "sage" : ""}">${role === "assistant" ? '<i data-lucide="sparkles" style="width:15px;height:15px"></i>' : ES.escapeHtml(ES.initials(who))}</span>
      <div style="min-width:0">
        <div class="chat-bubble">
          <div class="chat-markdown">${role === "assistant" ? renderMarkdown(content) : `<p>${ES.escapeHtml(content)}</p>`}</div>
        </div>
        <div class="chat-meta">
          <span>${ES.escapeHtml(who)}</span>
          <span class="dot-sep"></span>
          <span>${new Date().toLocaleTimeString("mn-MN", { hour: "2-digit", minute: "2-digit" })}</span>
          ${extra.mode ? `<span class="badge ${extra.mode === "live" ? "badge-live" : "badge-demo"}" style="padding:2px 7px;font-size:9.5px">
            <i data-lucide="${extra.mode === "live" ? "zap" : "file-text"}" class="icon"></i>
            ${extra.mode === "live" ? "GenAI" : "Дүрэмд суурилсан"}
          </span>` : ""}
          ${extra.flag ? `<span class="badge badge-neutral" style="padding:2px 7px;font-size:9.5px">${ES.escapeHtml(extra.flag)}</span>` : ""}
          ${extra.sources && extra.sources.length ? `<span class="badge badge-neutral" style="padding:2px 7px;font-size:9.5px" title="${ES.escapeHtml(extra.sources.join(", "))}">
            <i data-lucide="book-open" class="icon"></i>${extra.sources.length} эх сурвалж
          </span>` : ""}
        </div>
        ${extra.disclosure ? `<p class="hint" style="margin-top:5px;max-width:60ch">${ES.escapeHtml(extra.disclosure)}</p>` : ""}
        ${role === "assistant" && !extra.intro ? `<div class="chat-actions">
          <button class="chat-action" type="button" data-act="copy" aria-label="Хариултыг хуулах"><i data-lucide="copy" class="icon"></i>Хуулах</button>
          ${extra.studentId ? `<button class="chat-action" type="button" data-act="note" aria-label="Тэмдэглэлд хадгалах"><i data-lucide="notebook-pen" class="icon"></i>Тэмдэглэлд</button>` : ""}
          <button class="chat-action" type="button" data-act="regen" aria-label="Хариултыг дахин үүсгэх"><i data-lucide="refresh-cw" class="icon"></i>Дахин</button>
        </div>` : ""}
        ${hasSuggestions ? `<div class="chat-suggest">
          <span class="chat-suggest-label">Дараагийн алхам</span>
          <div class="chips">${extra.suggestions.map((s) => `<button class="starter" type="button" data-suggest="${ES.escapeHtml(s)}">${ES.escapeHtml(s)}</button>`).join("")}</div>
        </div>` : ""}
      </div>`;
    chatBox.appendChild(node);
    if (window.lucide) window.lucide.createIcons({ nodes: [node] });
    chatBox.scrollTop = chatBox.scrollHeight;
    return node;
  }

  /** Clipboard API боломжгүй үед ажиллах нөөц арга. */
  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return;
    } catch {
      const area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
    }
  }

  function markActionDone(button, label) {
    button.disabled = true;
    button.classList.add("done");
    button.innerHTML = `<i data-lucide="check" class="icon"></i>${ES.escapeHtml(label)}`;
    if (window.lucide) window.lucide.createIcons({ nodes: [button] });
  }

  async function saveNote(message, button) {
    if (!message.studentId) return;
    const note = `[AI туслах] ${message.content}`.slice(0, 3900);
    button.disabled = true;
    try {
      await ES.api.post(`/api/students/${encodeURIComponent(message.studentId)}/notes`, { note });
      markActionDone(button, "Хадгалсан");
      ES.toast("AI хариулт сурагчийн тэмдэглэлд хадгалагдлаа.", "success");
    } catch (error) {
      button.disabled = false;
      ES.toast(error.message, "error");
    }
  }

  function regenerate(node, message) {
    if (sending) return;
    const index = Number(node.dataset.idx);
    if (index !== messages.length - 1) {
      ES.toast("Зөвхөн сүүлийн хариултыг дахин үүсгэнэ.", "info");
      return;
    }
    if (!message.source) return;
    const { source, sourceCapability } = message;
    messages = messages.slice(0, index);
    node.remove();
    send(source, { echo: false, capability: sourceCapability });
  }

  chatBox.addEventListener("click", (event) => {
    const suggestion = event.target.closest("[data-suggest]");
    if (suggestion) {
      send(suggestion.dataset.suggest);
      return;
    }
    const button = event.target.closest("[data-act]");
    if (!button) return;
    const node = button.closest(".chat-msg");
    const message = node ? messages[Number(node.dataset.idx)] : null;
    if (!message) return;
    if (button.dataset.act === "copy") {
      copyText(message.content)
        .then(() => ES.toast("Хариулт хуулагдлаа.", "success"))
        .catch(() => ES.toast("Хуулж чадсангүй.", "error"));
    } else if (button.dataset.act === "note") {
      saveNote(message, button);
    } else if (button.dataset.act === "regen") {
      regenerate(node, message);
    }
  });

  function typingNode() {
    const node = document.createElement("div");
    node.className = "chat-msg assistant";
    node.dataset.typing = "1";
    node.innerHTML = `
      <span class="avatar sage"><i data-lucide="sparkles" style="width:15px;height:15px"></i></span>
      <div class="chat-bubble"><span class="typing"><span></span><span></span><span></span></span></div>`;
    chatBox.appendChild(node);
    if (window.lucide) window.lucide.createIcons({ nodes: [node] });
    chatBox.scrollTop = chatBox.scrollHeight;
    return node;
  }

  function removeTyping() {
    chatBox.querySelectorAll("[data-typing]").forEach((n) => n.remove());
  }

  function resetChat() {
    chatBox.innerHTML = "";
    messages = [];
    let subtitle;
    let starters;
    if (isClass()) {
      subtitle = `Бүх анги · ${roster.length} сурагч`;
      starters = CLASS_STARTERS;
    } else {
      if (!student) return;
      const risk = student.prediction || {};
      const category = risk.risk_category || "low";
      const score = Number(risk.risk_score);
      const riskMn = { low: "бага", moderate: "дунд", high: "өндөр" }[category] || "тодорхойгүй";
      const percent = Number.isFinite(score) ? (score * 100).toFixed(0) : "—";
      subtitle = `${student.full_name} · ${riskMn} эрсдэл ${percent}%`;
      starters = STUDENT_STARTERS;
    }
    chatBox.innerHTML = `
      <div class="ai-empty">
        <span class="ai-orb"><i data-lucide="sparkles" class="icon"></i></span>
        <h2>${isClass() ? "Ангиасаа юу асуух вэ?" : "Юу бэлтгэх вэ?"}</h2>
        <p>${ES.escapeHtml(subtitle)}</p>
        <div class="chips ai-starters">${starters.map((s) =>
          `<button class="starter" type="button" data-suggest="${ES.escapeHtml(s)}">${ES.escapeHtml(s)}</button>`).join("")}</div>
      </div>`;
    if (window.lucide) window.lucide.createIcons({ nodes: [chatBox] });
  }

  function updateSend() {
    sendBtn.disabled = sending || (!input.value.trim() && !activeMode);
  }

  /** Даалгаврын товчууд нэг сурагчид зориулагдсан тул ангийн горимд идэвхгүй. */
  function updateModes() {
    if (isClass() && activeMode) setMode(null);
    modeButtons.forEach((b) => {
      b.disabled = isClass();
      b.title = isClass() ? "Эхлээд сурагч сонгоно уу" : b.querySelector("span")?.textContent || "";
    });
  }

  function setMode(button) {
    activeMode = button && button !== activeMode ? button : null;
    modeButtons.forEach((b) => {
      const on = b === activeMode;
      b.classList.toggle("is-active", on);
      b.setAttribute("aria-pressed", String(on));
    });
    input.placeholder = activeMode ? activeMode.dataset.placeholder : defaultPlaceholder;
    updateSend();
  }

  /** Бичсэн текст, эсвэл хоосон бол сонгосон даалгаврын бэлэн асуултыг илгээнэ. */
  function submit() {
    if (sending) return;
    const text = input.value.trim() || activeMode?.dataset.starter;
    if (!text) return;
    if (!isClass() && !student) { ES.toast("Эхлээд сурагч сонгоно уу.", "error"); return; }
    const capability = activeMode?.dataset.mode;
    setMode(null);
    send(text, { capability });
  }

  function renderClassContext() {
    const count = (cat) => roster.filter((s) => s.risk_category === cat).length;
    const down = roster.filter((s) => s.trend === "down").length;
    sub.textContent = `Бүх анги · ${roster.length} сурагч`;
    profileLink.classList.add("hidden");
    contextBody.innerHTML = `
      <p class="hint">AI-д сурагчдын код, эрсдэл, гол үзүүлэлтийн хураангуй л очно. Нэр илгээхгүй.</p>
      <div class="context-stats mt-4">
        <div class="context-stat"><small>Өндөр эрсдэл</small><strong>${count("high")}</strong></div>
        <div class="context-stat"><small>Дунд эрсдэл</small><strong>${count("moderate")}</strong></div>
        <div class="context-stat"><small>Бага эрсдэл</small><strong>${count("low")}</strong></div>
        <div class="context-stat"><small>Идэвх буурсан</small><strong>${down}</strong></div>
      </div>`;
  }

  function renderContext() {
    if (isClass()) { renderClassContext(); return; }
    profileLink.classList.remove("hidden");
    if (!student) {
      contextBody.innerHTML = `<p class="hint">Сурагч сонгоно уу.</p>`;
      return;
    }
    const risk = student.prediction || {};
    const features = student.features || {};
    const assessment = student.assessment_summary || {};
    const score = Number(risk.risk_score);
    const top = (student.contributing_features || []).slice(0, 3);
    sub.textContent = `${student.full_name} · ${student.course_code}`;
    document.getElementById("profile-link").href = `/pages/student.html?id=${encodeURIComponent(student.id)}`;
    document.getElementById("insights-link").href = `/pages/insights.html?id=${encodeURIComponent(student.id)}`;

    contextBody.innerHTML = `
      <div class="context-student">
        <span class="avatar">${ES.escapeHtml(ES.initials(student.full_name))}</span>
        <div style="min-width:0">
          <p class="context-student-name">${ES.escapeHtml(student.full_name)}</p>
          <p class="context-student-sub">${ES.escapeHtml(student.student_code)} · ${ES.escapeHtml(student.course_code)}</p>
        </div>
      </div>
      <div class="row" style="margin-top:12px">${ES.riskPill(risk.risk_category || "low", { withScore: true, score })}</div>
      <div class="context-stats mt-4">
        <div class="context-stat"><small>Нийт үйлдэл</small><strong>${ES.formatNumber(student.total_activity)}</strong></div>
        <div class="context-stat"><small>Идэвхтэй өдөр</small><strong>${ES.formatNumber(features.active_days || 0)} / 28</strong></div>
        <div class="context-stat"><small>Үнэлгээ</small><strong>${assessment.completed || 0} / ${assessment.total || 0}</strong></div>
        <div class="context-stat"><small>Чиглэл</small><strong>${student.trend === "down" ? "Буурсан" : student.trend === "up" ? "Өссөн" : "Тогтвортой"}</strong></div>
      </div>
      ${top.length ? `<div class="mt-4">
        <p class="hint" style="margin-bottom:6px">Хамгийн нөлөөтэй шинж:</p>
        <div class="chips">
          ${top.map((f) => `<span class="chip" title="${ES.escapeHtml(f.impact_mn || "")}">${ES.escapeHtml(f.label_mn || f.feature)}</span>`).join("")}
        </div>
      </div>` : ""}`;
    if (window.lucide) window.lucide.createIcons({ nodes: [contextBody] });
  }

  async function loadStudent() {
    updateModes();
    if (isClass()) {
      student = null;
      renderContext();
      resetChat();
      return;
    }
    contextBody.innerHTML = `<div class="skeleton" style="height:120px"></div>`;
    try {
      student = await ES.api.get(`/api/students/${encodeURIComponent(studentId)}`);
      renderContext();
      resetChat();
    } catch (error) {
      student = null;
      contextBody.innerHTML = `<div class="callout callout-danger"><i data-lucide="alert-circle" class="icon"></i><span>${ES.escapeHtml(error.message)}</span></div>`;
      if (window.lucide) window.lucide.createIcons();
      ES.toast(error.message, "error");
    }
  }

  async function loadMeta() {
    try {
      meta = await ES.api.get("/api/meta");
      const mode = meta.genai?.mode || "offline";
      const provider = meta.genai?.provider || "offline";
      const model = meta.model || {};
      document.getElementById("tech-list").innerHTML = `
        <div><dt>Провайдер</dt><dd>${ES.escapeHtml(mode === "live" ? provider : "offline-template")}</dd></div>
        <div><dt>Горим</dt><dd>${mode === "live" ? "GenAI live" : "Дүрэмд суурилсан демо"}</dd></div>
        <div><dt>ML загвар</dt><dd>${ES.escapeHtml(model.name || "—")}</dd></div>
        <div><dt>Босго</dt><dd>${model.threshold ?? "—"}</dd></div>`;
      if (mode === "live") {
        banner.className = "callout callout-success mb-4";
        banner.innerHTML = `<i data-lucide="check-circle-2" class="icon"></i><span><strong>GenAI live:</strong> ${ES.escapeHtml(provider)} провайдер ажиллаж байна. Хариулт бүрийг багш шалгана.</span>`;
      } else {
        banner.className = "callout callout-warn mb-4";
        banner.innerHTML = `<i data-lucide="info" class="icon"></i><span>
          <strong>GenAI API түлхүүр тохируулаагүй:</strong> одоо <strong>дүрэмд суурилсан демо хариулт</strong> үзүүлж байна — энэ нь GenAI биш.
          Бодит GenAI авахын тулд <code>.env</code> файлд <code>GEMINI_API_KEY</code> эсвэл <code>OPENAI_API_KEY</code> оруулна уу.
        </span>`;
      }
      if (window.lucide) window.lucide.createIcons();
    } catch (error) {
      banner.innerHTML = `<i data-lucide="alert-circle" class="icon"></i><span>${ES.escapeHtml(error.message)}</span>`;
      if (window.lucide) window.lucide.createIcons();
    }
  }

  async function loadStudents() {
    try {
      const [first, second] = await Promise.all([
        ES.api.get("/api/students?page=1&page_size=50&sort=risk_desc"),
        ES.api.get("/api/students?page=2&page_size=50&sort=risk_desc"),
      ]);
      const items = [...first.items, ...second.items];
      roster = items;
      if (!items.length) { select.innerHTML = `<option value="">Сурагч байхгүй</option>`; return; }
      select.innerHTML = `<option value="">Бүх анги (${items.length} сурагч)</option>` + items.map((s) =>
        `<option value="${ES.escapeHtml(s.id)}">${ES.escapeHtml(s.full_name)} · ${ES.escapeHtml(s.student_code)}</option>`
      ).join("");
      if (studentId && !items.some((s) => s.id === studentId)) studentId = "";
      select.value = studentId;
      await loadStudent();
    } catch (error) {
      ES.toast(error.message, "error");
    }
  }

  async function send(message, { echo = true, capability } = {}) {
    if (sending || (!isClass() && !student)) return;
    const askedFor = studentId; // хариу ирэх хооронд сурагч солигдож болно
    const text = String(message || "").trim();
    if (!text) return;
    sending = true;
    form.classList.add("is-loading");
    updateSend();
    if (echo) {
      input.value = "";
      input.style.height = "auto";
      addMessage("user", text);
    }
    const history = messages
      .filter((m) => (m.role === "user" || m.role === "assistant") && !m.intro)
      .slice(0, -1)
      .slice(-8)
      .map((m) => ({ role: m.role, content: m.content }));
    typingNode();
    try {
      const data = await ES.api.post("/api/assistant/chat", {
        ...(askedFor ? { student_id: askedFor } : {}),
        message: text,
        history,
        ...(capability ? { capability } : {}),
      });
      removeTyping();
      if (askedFor !== studentId) return; // хариу ирэхээс өмнө өөр сурагч сонгосон
      const typeLabel = {
        explain_prediction: "Тайлбар",
        draft_message: "Мессеж",
        draft_email: "Имэйл",
        conversation_questions: "Асуулт",
        intervention_plan: "Төлөвлөгөө",
        follow_up: "Follow-up",
        summarize_activity: "Хураангуй",
        revise: "Засвар",
        class_overview: "Анги",
      }[data.capability];
      addMessage("assistant", data.reply, {
        mode: data.mode,
        flag: typeLabel,
        disclosure: data.disclosure,
        suggestions: data.suggestions || [],
        sources: data.sources || [],
        source: text,
        sourceCapability: capability,
        studentId: askedFor,
      });
      if (data.safety && data.safety.flags && data.safety.flags.length) {
        ES.toast("AI хариултад багш шалгах шаардлагатай хэллэг илэрлээ.", "error");
      }
    } catch (error) {
      removeTyping();
      if (askedFor !== studentId) return;
      addMessage("assistant", `Алдаа гарлаа: ${error.message}\n\n«Дахин» товчоор дахин оролдоно уу.`, {
        flag: "Алдаа",
        source: text,
        sourceCapability: capability,
      });
      ES.toast(error.message, "error");
    } finally {
      sending = false;
      form.classList.remove("is-loading");
      updateSend();
      input.focus();
    }
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    submit();
  });

  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      submit();
    }
  });

  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
    updateSend();
  });

  modeButtons.forEach((button) => {
    button.addEventListener("click", () => {
      setMode(button);
      input.focus();
    });
  });

  document.getElementById("clear-chat").addEventListener("click", resetChat);

  select.addEventListener("change", () => {
    studentId = select.value;
    const url = new URL(window.location.href);
    if (studentId) url.searchParams.set("id", studentId);
    else url.searchParams.delete("id");
    window.history.replaceState({}, "", url);
    loadStudent();
  });

  await loadMeta();
  await loadStudents();
});
