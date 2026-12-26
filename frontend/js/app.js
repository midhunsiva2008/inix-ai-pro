(() => {
  "use strict";

  const API_BASE =
    window.location.protocol.startsWith("http") && window.location.port !== "5500"
      ? window.location.origin
      : "http://127.0.0.1:8000";

  // DOM references
  const sidebar = document.getElementById("sidebar");
  const sidebarBackdrop = document.getElementById("sidebarBackdrop");
  const menuBtn = document.getElementById("menuBtn");
  const closeSidebarBtn = document.getElementById("closeSidebarBtn");
  const newChatBtn = document.getElementById("newChatBtn");
  const searchInput = document.getElementById("searchInput");
  const historyList = document.getElementById("historyList");
  const historyEmpty = document.getElementById("historyEmpty");

  const dbChip = document.getElementById("dbChip");
  const dbChipText = document.getElementById("dbChipText");
  const userAvatar = document.getElementById("userAvatar");
  const userName = document.getElementById("userName");
  const userEmail = document.getElementById("userEmail");
  const settingsBtn = document.getElementById("settingsBtn");
  const logoutBtn = document.getElementById("logoutBtn");

  const activeTitleBtn = document.getElementById("activeTitleBtn");
  const activeTitleText = document.getElementById("activeTitleText");
  const statusPill = document.getElementById("statusPill");
  const statusText = document.getElementById("statusText");
  const inspectorToggle = document.getElementById("inspectorToggle");
  const exportBtn = document.getElementById("exportBtn");
  const errorBanner = document.getElementById("errorBanner");
  const errorText = document.getElementById("errorText");
  const retryHealthBtn = document.getElementById("retryHealthBtn");

  const chatScroll = document.getElementById("chatScroll");
  const welcomeView = document.getElementById("welcomeView");
  const welcomeTitle = document.getElementById("welcomeTitle");
  const messagesEl = document.getElementById("messages");
  const suggestions = document.getElementById("suggestions");
  const chatForm = document.getElementById("chatForm");
  const messageInput = document.getElementById("messageInput");
  const sendBtn = document.getElementById("sendBtn");
  const charCount = document.getElementById("charCount");

  const settingsModal = document.getElementById("settingsModal");
  const closeSettingsBtn = document.getElementById("closeSettingsBtn");
  const modalUserName = document.getElementById("modalUserName");
  const modalUserEmail = document.getElementById("modalUserEmail");
  const modalConvCount = document.getElementById("modalConvCount");
  const modalMsgCount = document.getElementById("modalMsgCount");
  const modalDbBackend = document.getElementById("modalDbBackend");
  const modalDbName = document.getElementById("modalDbName");
  const modalVocab = document.getElementById("modalVocab");
  const modalParams = document.getElementById("modalParams");
  const modalDbNote = document.getElementById("modalDbNote");
  const clearAllBtn = document.getElementById("clearAllBtn");

  const renameModal = document.getElementById("renameModal");
  const closeRenameBtn = document.getElementById("closeRenameBtn");
  const cancelRenameBtn = document.getElementById("cancelRenameBtn");
  const renameForm = document.getElementById("renameForm");
  const renameInput = document.getElementById("renameInput");
  const toastStack = document.getElementById("toastStack");

  // App state
  let currentUser = null;
  let dbInfo = null;
  let modelInfo = null;
  let conversations = [];
  let activeConversation = null;
  let activeMessages = [];
  let renamingConvId = null;
  let isSending = false;
  let searchTimer = null;

  function authHeaders(extra = {}) {
    const headers = { ...extra };
    const token = localStorage.getItem("inix_token");
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    return headers;
  }

  async function apiFetch(path, options = {}) {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      credentials: "include",
      headers: authHeaders(options.headers || {}),
    });
    if (res.status === 401 && !path.startsWith("/api/auth/login")) {
      localStorage.removeItem("inix_token");
      window.location.replace("login.html");
      throw new Error("Unauthorized");
    }
    return res;
  }

  function showToast(message, isError = false) {
    const toast = document.createElement("div");
    toast.className = `toast${isError ? " error" : ""}`;
    toast.textContent = message;
    toastStack.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
  }

  function setSidebarOpen(open) {
    sidebar.classList.toggle("open", open);
    sidebarBackdrop.classList.toggle("visible", open);
    menuBtn.setAttribute("aria-expanded", String(open));
  }

  function showErrorBanner(msg) {
    errorText.textContent = msg;
    errorBanner.hidden = false;
  }

  function hideErrorBanner() {
    errorBanner.hidden = true;
    errorText.textContent = "";
  }

  function setStatus(state, label) {
    statusPill.dataset.state = state;
    statusText.textContent = label;
  }

  function updateDatabaseUI(db) {
    dbInfo = db || null;
    if (!db) {
      dbChip.dataset.state = "offline";
      dbChipText.textContent = "DB offline";
      return;
    }
    if ((db.backend === "mongodb" || db.backend === "mongodb_atlas") && db.connected) {
      dbChip.dataset.state = "mongo";
      dbChipText.textContent =
        db.backend === "mongodb_atlas" ? `Atlas · ${db.db_name}` : `MongoDB · ${db.db_name}`;
    } else {
      dbChip.dataset.state = "offline";
      dbChipText.textContent = db.mongodb_configured ? "Atlas Disconnected" : "Set MONGODB_URI";
    }
  }

  function userInitials(name) {
    const parts = (name || "U").trim().split(/\s+/);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return parts[0].slice(0, 2).toUpperCase();
  }

  function formatTime(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "";
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  function groupLabelForDate(iso) {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "Older";
    const now = new Date();
    const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const startOfTarget = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    const diffDays = Math.floor((startOfToday - startOfTarget) / 86400000);
    if (diffDays <= 0) return "Today";
    if (diffDays === 1) return "Yesterday";
    if (diffDays <= 7) return "Previous 7 Days";
    return "Older";
  }

  function autoResizeComposer() {
    messageInput.style.height = "auto";
    messageInput.style.height = `${Math.min(messageInput.scrollHeight, 150)}px`;
  }

  function updateComposerState() {
    const len = messageInput.value.length;
    charCount.textContent = `${len} / 500`;
    sendBtn.disabled = isSending || messageInput.value.trim().length === 0;
  }

  function scrollToBottom() {
    chatScroll.scrollTop = chatScroll.scrollHeight;
  }

  function updateHeaderTitle() {
    activeTitleText.textContent = activeConversation ? activeConversation.title : "New Chat";
    exportBtn.hidden = !activeConversation || activeMessages.length === 0;
  }

  function renderHistory() {
    historyList.replaceChildren();
    if (!conversations.length) {
      historyEmpty.hidden = false;
      historyList.appendChild(historyEmpty);
      return;
    }

    const groups = new Map();
    const order = ["Today", "Yesterday", "Previous 7 Days", "Older"];
    for (const label of order) groups.set(label, []);

    for (const conv of conversations) {
      const group = groupLabelForDate(conv.updated_at || conv.created_at);
      groups.get(group).push(conv);
    }

    for (const label of order) {
      const items = groups.get(label);
      if (!items.length) continue;

      const section = document.createElement("div");
      const heading = document.createElement("div");
      heading.className = "history-group-label";
      heading.textContent = label;
      section.appendChild(heading);

      const list = document.createElement("div");
      list.className = "history-items";

      for (const conv of items) {
        const row = document.createElement("div");
        row.className = "history-item";
        if (activeConversation && activeConversation.id === conv.id) {
          row.classList.add("active");
        }
        row.setAttribute("role", "button");
        row.tabIndex = 0;

        const title = document.createElement("span");
        title.className = "history-item-title";
        title.textContent = conv.title;
        title.title = conv.title;

        const actions = document.createElement("div");
        actions.className = "history-actions";

        const editBtn = document.createElement("button");
        editBtn.type = "button";
        editBtn.className = "mini-action-btn";
        editBtn.textContent = "✎";
        editBtn.title = "Rename";
        editBtn.setAttribute("aria-label", `Rename ${conv.title}`);
        editBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          openRenameModal(conv);
        });

        const delBtn = document.createElement("button");
        delBtn.type = "button";
        delBtn.className = "mini-action-btn delete";
        delBtn.textContent = "🗑";
        delBtn.title = "Delete";
        delBtn.setAttribute("aria-label", `Delete ${conv.title}`);
        delBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          handleDeleteConversation(conv.id);
        });

        actions.append(editBtn, delBtn);
        row.append(title, actions);
        row.addEventListener("click", () => {
          loadConversation(conv.id);
          setSidebarOpen(false);
        });
        row.addEventListener("keydown", (e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            loadConversation(conv.id);
            setSidebarOpen(false);
          }
        });

        list.appendChild(row);
      }

      section.appendChild(list);
      historyList.appendChild(section);
    }
  }

  function buildPipelineCard(pipeline) {
    const details = document.createElement("details");
    details.className = "pipeline-card";

    const summary = document.createElement("summary");
    summary.textContent =
      `Pipeline · ${pipeline.tokens.length} in · ` +
      `${pipeline.output_ids.length} out · ` +
      `${pipeline.latency_ms} ms (${String(pipeline.device || "cpu").toUpperCase()})`;
    details.appendChild(summary);

    const body = document.createElement("div");
    body.className = "pipeline-body";
    const rows = [
      ["Tokens", JSON.stringify(pipeline.tokens)],
      ["Prompt IDs", `[${pipeline.prompt_ids.join(", ")}]`],
      ["Output IDs", `[${pipeline.output_ids.join(", ")}]`],
      ["Decoded Raw", pipeline.decoded_raw || "(empty)"],
      [
        "Unknown (<unk>)",
        pipeline.unknown_tokens && pipeline.unknown_tokens.length
          ? pipeline.unknown_tokens.join(", ")
          : "none",
      ],
    ];
    for (const [key, value] of rows) {
      const row = document.createElement("div");
      row.className = "pipeline-row";
      const k = document.createElement("span");
      k.className = "pipeline-key";
      k.textContent = key;
      const v = document.createElement("span");
      v.className = "pipeline-val";
      v.textContent = value;
      row.append(k, v);
      body.appendChild(row);
    }
    details.appendChild(body);
    return details;
  }

  function appendMessageElement(msg, options = {}) {
    welcomeView.hidden = true;
    messagesEl.hidden = false;

    const isUser = msg.role === "user";
    const row = document.createElement("div");
    row.className = `message-row ${isUser ? "user" : "assistant"}`;
    if (options.isError) row.classList.add("error");

    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    if (isUser) {
      avatar.textContent = userInitials(currentUser?.name);
      avatar.style.background = currentUser?.avatar_color || "#3b82f6";
    } else {
      avatar.textContent = "✦";
    }

    const content = document.createElement("div");
    content.className = "msg-content";

    const meta = document.createElement("div");
    meta.className = "msg-meta";
    const author = document.createElement("strong");
    author.textContent = isUser ? currentUser?.name || "You" : msg.model || "INIX AI";
    meta.appendChild(author);
    if (msg.created_at) {
      const time = document.createElement("span");
      time.textContent = formatTime(msg.created_at);
      meta.appendChild(time);
    }

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = msg.content;

    content.append(meta, bubble);

    if (!isUser && !options.isError) {
      const actions = document.createElement("div");
      actions.className = "msg-actions";

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "msg-action-btn";
      copyBtn.textContent = "Copy";
      copyBtn.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(msg.content);
          showToast("Copied to clipboard");
        } catch (_err) {
          showToast("Could not copy text", true);
        }
      });
      actions.appendChild(copyBtn);

      if (options.onRegenerate) {
        const regenBtn = document.createElement("button");
        regenBtn.type = "button";
        regenBtn.className = "msg-action-btn";
        regenBtn.textContent = "Regenerate";
        regenBtn.addEventListener("click", options.onRegenerate);
        actions.appendChild(regenBtn);
      }

      content.appendChild(actions);
    }

    if (msg.pipeline) {
      content.appendChild(buildPipelineCard(msg.pipeline));
    }

    row.append(avatar, content);
    messagesEl.appendChild(row);
    scrollToBottom();
    return row;
  }

  function appendTypingIndicator() {
    welcomeView.hidden = true;
    messagesEl.hidden = false;

    const row = document.createElement("div");
    row.className = "message-row assistant";
    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    avatar.textContent = "✦";

    const content = document.createElement("div");
    content.className = "msg-content";
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.setAttribute("aria-label", "INIX AI is generating a response");
    const dots = document.createElement("div");
    dots.className = "typing-dots";
    for (let i = 0; i < 3; i += 1) {
      dots.appendChild(document.createElement("span"));
    }
    bubble.appendChild(dots);
    content.appendChild(bubble);
    row.append(avatar, content);
    messagesEl.appendChild(row);
    scrollToBottom();
    return row;
  }

  function renderMessages() {
    messagesEl.replaceChildren();
    if (!activeMessages.length) {
      messagesEl.hidden = true;
      welcomeView.hidden = false;
      return;
    }

    activeMessages.forEach((msg, idx) => {
      const isLastAssistant =
        msg.role === "assistant" && idx === activeMessages.length - 1;
      let onRegenerate = null;
      if (isLastAssistant) {
        const prevUser = activeMessages[idx - 1];
        if (prevUser && prevUser.role === "user") {
          onRegenerate = () => sendMessage(prevUser.content);
        }
      }
      appendMessageElement(msg, { onRegenerate });
    });
  }

  function startNewChat() {
    activeConversation = null;
    activeMessages = [];
    messagesEl.replaceChildren();
    messagesEl.hidden = true;
    welcomeView.hidden = false;
    updateHeaderTitle();
    renderHistory();
    setSidebarOpen(false);
    messageInput.focus();
  }

  async function fetchHealth() {
    setStatus("checking", "Checking...");
    try {
      const res = await fetch(`${API_BASE}/health`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      updateDatabaseUI(data.database);
      if (data.status === "healthy") {
        setStatus("online", "Online");
        hideErrorBanner();
        modelInfo = { name: data.model, ...(data.metadata || {}) };
      } else {
        setStatus("offline", "Degraded");
        showErrorBanner(data.error || "INIX AI model is unavailable.");
      }
    } catch (_err) {
      setStatus("offline", "Offline");
      updateDatabaseUI(null);
      showErrorBanner(`Cannot reach backend at ${API_BASE}. Click Retry once the server is running.`);
    }
  }

  async function fetchConversations(query = "") {
    try {
      const qs = query ? `?q=${encodeURIComponent(query)}` : "";
      const res = await apiFetch(`/api/conversations${qs}`);
      if (!res.ok) return;
      const data = await res.json();
      conversations = data.conversations || [];
      renderHistory();
    } catch (_err) {
      // Handled by apiFetch if 401
    }
  }

  async function loadConversation(convId) {
    try {
      const res = await apiFetch(`/api/conversations/${encodeURIComponent(convId)}`);
      if (!res.ok) {
        showToast("Could not load conversation", true);
        return;
      }
      const data = await res.json();
      activeConversation = data.conversation;
      activeMessages = data.messages || [];
      updateHeaderTitle();
      renderHistory();
      renderMessages();
    } catch (_err) {
      showToast("Error loading conversation", true);
    }
  }

  async function sendMessage(rawText) {
    const message = rawText.trim();
    if (!message || isSending) return;

    isSending = true;
    messageInput.value = "";
    autoResizeComposer();
    updateComposerState();
    hideErrorBanner();

    const tempUserMsg = {
      role: "user",
      content: message,
      created_at: new Date().toISOString(),
    };
    appendMessageElement(tempUserMsg);
    const typingRow = appendTypingIndicator();

    try {
      const body = { message };
      if (activeConversation) body.conversation_id = activeConversation.id;

      const res = await apiFetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json().catch(() => ({}));
      typingRow.remove();

      if (!res.ok) {
        appendMessageElement(
          {
            role: "assistant",
            content: typeof data.detail === "string" ? data.detail : `Request failed (${res.status})`,
            model: "INIX AI",
          },
          { isError: true }
        );
        return;
      }

      setStatus("online", "Online");
      activeConversation = data.conversation;
      activeMessages.push(data.user_message, data.assistant_message);
      updateHeaderTitle();
      renderMessages();
      fetchConversations(searchInput.value.trim());
    } catch (err) {
      typingRow.remove();
      if (err.message !== "Unauthorized") {
        setStatus("offline", "Offline");
        appendMessageElement(
          {
            role: "assistant",
            content: `Connection error: could not reach ${API_BASE}.`,
            model: "INIX AI",
          },
          { isError: true }
        );
      }
    } finally {
      isSending = false;
      updateComposerState();
      messageInput.focus();
    }
  }

  async function handleDeleteConversation(convId) {
    if (!confirm("Delete this conversation permanently?")) return;
    try {
      const res = await apiFetch(`/api/conversations/${encodeURIComponent(convId)}`, {
        method: "DELETE",
      });
      if (!res.ok) {
        showToast("Failed to delete conversation", true);
        return;
      }
      if (activeConversation && activeConversation.id === convId) {
        startNewChat();
      }
      await fetchConversations(searchInput.value.trim());
      showToast("Conversation deleted");
    } catch (_err) {
      showToast("Could not delete conversation", true);
    }
  }

  function openRenameModal(conv) {
    if (!conv) return;
    renamingConvId = conv.id;
    renameInput.value = conv.title;
    renameModal.hidden = false;
    setTimeout(() => renameInput.focus(), 40);
  }

  function closeRenameModal() {
    renamingConvId = null;
    renameModal.hidden = true;
  }

  async function openSettingsModal() {
    try {
      const res = await apiFetch("/api/auth/me");
      if (res.ok) {
        const data = await res.json();
        currentUser = data.user;
        updateDatabaseUI(data.database);
        modelInfo = data.model || modelInfo;
        modalUserName.textContent = data.user.name;
        modalUserEmail.textContent = data.user.email;
        modalConvCount.textContent = String(data.stats?.total_conversations ?? 0);
        modalMsgCount.textContent = String(data.stats?.total_messages ?? 0);
        modalDbBackend.textContent =
          data.database?.backend === "mongodb_atlas"
            ? "MongoDB Atlas"
            : data.database?.backend === "mongodb"
              ? "MongoDB"
              : "Disconnected";
        modalDbName.textContent = data.database?.db_name || "—";
        modalVocab.textContent = modelInfo?.vocab_size ?? "—";
        modalParams.textContent = modelInfo?.params ? modelInfo.params.toLocaleString() : "—";
        if (data.database?.error) {
          modalDbNote.textContent = data.database.error;
          modalDbNote.hidden = false;
        } else {
          modalDbNote.hidden = true;
        }
      }
    } catch (_err) {
      // ignore
    }
    settingsModal.hidden = false;
  }

  function exportCurrentChat() {
    if (!activeConversation || !activeMessages.length) return;
    const lines = [`# ${activeConversation.title}`, "", `*Exported from INIX AI*`, ""];
    for (const msg of activeMessages) {
      const speaker = msg.role === "user" ? (currentUser?.name || "User") : "INIX AI";
      lines.push(`### ${speaker}`);
      lines.push(msg.content);
      lines.push("");
    }
    const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const slug = activeConversation.title.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 40) || "chat";
    a.href = url;
    a.download = `inix-${slug}.md`;
    a.click();
    URL.revokeObjectURL(url);
    showToast("Exported chat as Markdown");
  }

  async function handleLogout() {
    try {
      await fetch(`${API_BASE}/api/auth/logout`, {
        method: "POST",
        credentials: "include",
        headers: authHeaders(),
      });
    } catch (_err) {
      // ignore
    }
    localStorage.removeItem("inix_token");
    window.location.replace("login.html");
  }

  async function bootstrap() {
    try {
      const res = await apiFetch("/api/auth/me");
      if (!res.ok) return;
      const data = await res.json();
      currentUser = data.user;
      modelInfo = data.model || null;
      updateDatabaseUI(data.database);

      userName.textContent = currentUser.name;
      userEmail.textContent = currentUser.email;
      userAvatar.textContent = userInitials(currentUser.name);
      userAvatar.style.background = currentUser.avatar_color || "#3b82f6";
      const firstName = currentUser.name.split(/\s+/)[0];
      welcomeTitle.textContent = `Welcome back, ${firstName}!`;

      setStatus("online", "Online");
      hideErrorBanner();
      await fetchConversations();
      messageInput.focus();
    } catch (_err) {
      fetchHealth();
    }
  }

  // Event listeners
  menuBtn.addEventListener("click", () => setSidebarOpen(true));
  closeSidebarBtn.addEventListener("click", () => setSidebarOpen(false));
  sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));
  newChatBtn.addEventListener("click", startNewChat);
  retryHealthBtn.addEventListener("click", fetchHealth);
  settingsBtn.addEventListener("click", openSettingsModal);
  closeSettingsBtn.addEventListener("click", () => (settingsModal.hidden = true));
  logoutBtn.addEventListener("click", handleLogout);
  exportBtn.addEventListener("click", exportCurrentChat);

  activeTitleBtn.addEventListener("click", () => {
    if (activeConversation) openRenameModal(activeConversation);
  });

  closeRenameBtn.addEventListener("click", closeRenameModal);
  cancelRenameBtn.addEventListener("click", closeRenameModal);
  renameForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const newTitle = renameInput.value.trim();
    if (!renamingConvId || !newTitle) return;
    try {
      const res = await apiFetch(`/api/conversations/${encodeURIComponent(renamingConvId)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: newTitle }),
      });
      if (!res.ok) {
        showToast("Rename failed", true);
        return;
      }
      const data = await res.json();
      if (activeConversation && activeConversation.id === renamingConvId) {
        activeConversation = data.conversation;
        updateHeaderTitle();
      }
      closeRenameModal();
      await fetchConversations(searchInput.value.trim());
      showToast("Conversation renamed");
    } catch (_err) {
      showToast("Rename failed", true);
    }
  });

  clearAllBtn.addEventListener("click", async () => {
    if (!confirm("Delete ALL saved conversations permanently? This cannot be undone.")) return;
    try {
      const res = await apiFetch("/api/conversations", { method: "DELETE" });
      if (!res.ok) {
        showToast("Failed to clear chats", true);
        return;
      }
      settingsModal.hidden = true;
      startNewChat();
      await fetchConversations();
      showToast("All conversations deleted");
    } catch (_err) {
      showToast("Failed to clear chats", true);
    }
  });

  settingsModal.addEventListener("click", (e) => {
    if (e.target === settingsModal) settingsModal.hidden = true;
  });
  renameModal.addEventListener("click", (e) => {
    if (e.target === renameModal) closeRenameModal();
  });

  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      fetchConversations(searchInput.value.trim());
    }, 200);
  });

  inspectorToggle.addEventListener("change", () => {
    messagesEl.classList.toggle("hide-pipeline", !inspectorToggle.checked);
  });

  messageInput.addEventListener("input", () => {
    autoResizeComposer();
    updateComposerState();
  });

  messageInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (!sendBtn.disabled) sendMessage(messageInput.value);
    }
  });

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(messageInput.value);
  });

  suggestions.addEventListener("click", (e) => {
    const card = e.target.closest(".suggestion-card");
    if (!card) return;
    const prompt = card.getAttribute("data-prompt");
    if (prompt) sendMessage(prompt);
  });

  updateComposerState();
  bootstrap();
})();
