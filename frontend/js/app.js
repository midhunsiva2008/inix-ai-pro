(() => {
  "use strict";

  const API_BASE =
    window.location.protocol.startsWith("http") && window.location.port !== "5500"
      ? window.location.origin
      : "http://127.0.0.1:8001";

  // Elements
  const sidebar = document.getElementById("sidebar");
  const sidebarBackdrop = document.getElementById("sidebarBackdrop");
  const menuBtn = document.getElementById("menuBtn");
  const closeSidebarBtn = document.getElementById("closeSidebarBtn");
  const newChatBtn = document.getElementById("newChatBtn");
  const tabChats = document.getElementById("tabChats");
  const tabPhotos = document.getElementById("tabPhotos");
  const chatsPanel = document.getElementById("chatsPanel");
  const photosPanel = document.getElementById("photosPanel");

  const searchInput = document.getElementById("searchInput");
  const historyList = document.getElementById("historyList");
  const historyEmpty = document.getElementById("historyEmpty");

  const photoSearchInput = document.getElementById("photoSearchInput");
  const photosGrid = document.getElementById("photosGrid");
  const photosEmpty = document.getElementById("photosEmpty");
  const sideCameraBtn = document.getElementById("sideCameraBtn");
  const sideUploadBtn = document.getElementById("sideUploadBtn");

  const dbChip = document.getElementById("dbChip");
  const dbChipText = document.getElementById("dbChipText");
  const userAvatar = document.getElementById("userAvatar");
  const userName = document.getElementById("userName");
  const userEmail = document.getElementById("userEmail");
  const settingsBtn = document.getElementById("settingsBtn");
  const logoutBtn = document.getElementById("logoutBtn");

  const mainDropZone = document.getElementById("mainDropZone");
  const dropOverlay = document.getElementById("dropOverlay");
  const activeTitleBtn = document.getElementById("activeTitleBtn");
  const activeTitleText = document.getElementById("activeTitleText");
  const statusPill = document.getElementById("statusPill");
  const statusText = document.getElementById("statusText");
  const topPhotosBtn = document.getElementById("topPhotosBtn");
  const themeToggleBtn = document.getElementById("themeToggleBtn");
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
  const heroCameraBtn = document.getElementById("heroCameraBtn");
  const heroUploadBtn = document.getElementById("heroUploadBtn");
  const heroSearchPhotosBtn = document.getElementById("heroSearchPhotosBtn");

  const chatForm = document.getElementById("chatForm");
  const messageInput = document.getElementById("messageInput");
  const sendBtn = document.getElementById("sendBtn");
  const charCount = document.getElementById("charCount");
  const photoFileInput = document.getElementById("photoFileInput");
  const attachBtn = document.getElementById("attachBtn");
  const cameraBtn = document.getElementById("cameraBtn");
  const quickPhotoSearchBtn = document.getElementById("quickPhotoSearchBtn");
  const attachmentBar = document.getElementById("attachmentBar");
  const attachmentThumb = document.getElementById("attachmentThumb");
  const attachmentName = document.getElementById("attachmentName");
  const attachmentSource = document.getElementById("attachmentSource");
  const removeAttachmentBtn = document.getElementById("removeAttachmentBtn");
  const engineNote = document.getElementById("engineNote");

  // Camera modal
  const cameraModal = document.getElementById("cameraModal");
  const closeCameraBtn = document.getElementById("closeCameraBtn");
  const cameraVideo = document.getElementById("cameraVideo");
  const cameraPreview = document.getElementById("cameraPreview");
  const cameraCanvas = document.getElementById("cameraCanvas");
  const cameraError = document.getElementById("cameraError");
  const switchCameraBtn = document.getElementById("switchCameraBtn");
  const snapPhotoBtn = document.getElementById("snapPhotoBtn");
  const retakeBtn = document.getElementById("retakeBtn");
  const usePhotoBtn = document.getElementById("usePhotoBtn");
  const fallbackUploadBtn = document.getElementById("fallbackUploadBtn");

  // Lightbox modal
  const lightboxModal = document.getElementById("lightboxModal");
  const closeLightboxBtn = document.getElementById("closeLightboxBtn");
  const lightboxTitle = document.getElementById("lightboxTitle");
  const lightboxImg = document.getElementById("lightboxImg");
  const lightboxCaption = document.getElementById("lightboxCaption");
  const lightboxSwatches = document.getElementById("lightboxSwatches");
  const lightboxTags = document.getElementById("lightboxTags");
  const askAboutPhotoBtn = document.getElementById("askAboutPhotoBtn");
  const findSimilarBtn = document.getElementById("findSimilarBtn");
  const deletePhotoBtn = document.getElementById("deletePhotoBtn");

  // Settings & rename modals
  const settingsModal = document.getElementById("settingsModal");
  const closeSettingsBtn = document.getElementById("closeSettingsBtn");
  const modalUserName = document.getElementById("modalUserName");
  const modalUserEmail = document.getElementById("modalUserEmail");
  const modalConvCount = document.getElementById("modalConvCount");
  const modalPhotoCount = document.getElementById("modalPhotoCount");
  const modalDbBackend = document.getElementById("modalDbBackend");
  const modalDbName = document.getElementById("modalDbName");
  const modalVisionMode = document.getElementById("modalVisionMode");
  const modalParams = document.getElementById("modalParams");
  const modalDbNote = document.getElementById("modalDbNote");
  const clearAllBtn = document.getElementById("clearAllBtn");

  const renameModal = document.getElementById("renameModal");
  const closeRenameBtn = document.getElementById("closeRenameBtn");
  const cancelRenameBtn = document.getElementById("cancelRenameBtn");
  const renameForm = document.getElementById("renameForm");
  const renameInput = document.getElementById("renameInput");
  const toastStack = document.getElementById("toastStack");

  // State
  let currentUser = null;
  let modelInfo = null;
  let conversations = [];
  let photos = [];
  let photoFilterSource = "";
  let activeConversation = null;
  let activeMessages = [];
  let pendingAttachment = null; // { dataUrl, filename, source, photoId? }
  let lightboxPhoto = null;
  let renamingConvId = null;
  let isSending = false;
  let searchTimer = null;
  let photoSearchTimer = null;

  let cameraStream = null;
  let facingMode = "environment";
  let capturedDataUrl = null;

  function applyTheme(theme) {
    const mode = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", mode);
    localStorage.setItem("inix_theme", mode);
    if (themeToggleBtn) {
      themeToggleBtn.textContent = mode === "dark" ? "White" : "Black";
    }
    const metaTheme = document.querySelector('meta[name="theme-color"]');
    if (metaTheme) metaTheme.setAttribute("content", mode === "dark" ? "#000000" : "#ffffff");
  }

  function createLogoMarkElement() {
    const mark = document.createElement("div");
    mark.className = "assistant-mark";
    const imgDark = document.createElement("img");
    imgDark.src = "logo-white.png";
    imgDark.alt = "INIX AI";
    imgDark.className = "logo-for-dark";
    const imgLight = document.createElement("img");
    imgLight.src = "logo-black.png";
    imgLight.alt = "INIX AI";
    imgLight.className = "logo-for-light";
    mark.append(imgDark, imgLight);
    return mark;
  }

  // Hide pipeline details by default (clean look)
  applyTheme(localStorage.getItem("inix_theme") || "dark");
  messagesEl.classList.add("hide-pipeline");

  function authHeaders(extra = {}) {
    const headers = { ...extra };
    const token = localStorage.getItem("inix_token");
    if (token) headers.Authorization = `Bearer ${token}`;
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

  function showToast(msg, isError = false) {
    const t = document.createElement("div");
    t.className = `toast${isError ? " error" : ""}`;
    t.textContent = msg;
    toastStack.appendChild(t);
    setTimeout(() => t.remove(), 3000);
  }

  function setSidebarOpen(open) {
    sidebar.classList.toggle("open", open);
    sidebarBackdrop.classList.toggle("visible", open);
    menuBtn.setAttribute("aria-expanded", String(open));
  }

  function switchSideTab(tab) {
    const isChats = tab === "chats";
    tabChats.classList.toggle("active", isChats);
    tabPhotos.classList.toggle("active", !isChats);
    tabChats.setAttribute("aria-selected", String(isChats));
    tabPhotos.setAttribute("aria-selected", String(!isChats));
    chatsPanel.hidden = !isChats;
    photosPanel.hidden = isChats;
    if (!isChats) {
      fetchPhotos(photoSearchInput.value.trim(), photoFilterSource);
    }
  }

  function openPhotosDrawer() {
    switchSideTab("photos");
    setSidebarOpen(true);
    setTimeout(() => photoSearchInput.focus(), 60);
  }

  function setStatus(state, label) {
    statusPill.dataset.state = state;
    statusText.textContent = label;
  }

  function updateDatabaseUI(db) {
    if (!db) {
      dbChip.dataset.state = "offline";
      dbChipText.textContent = "Atlas offline";
      return;
    }
    if ((db.backend === "mongodb" || db.backend === "mongodb_atlas") && db.connected) {
      dbChip.dataset.state = "mongo";
      dbChipText.textContent =
        db.backend === "mongodb_atlas" ? `Atlas · ${db.db_name}` : `MongoDB · ${db.db_name}`;
    } else {
      dbChip.dataset.state = "offline";
      dbChipText.textContent = db.mongodb_configured ? "Atlas disconnected" : "Set MONGODB_URI";
    }
  }

  function userInitials(name) {
    const parts = (name || "U").trim().split(/\s+/);
    return parts.length >= 2
      ? (parts[0][0] + parts[1][0]).toUpperCase()
      : parts[0].slice(0, 2).toUpperCase();
  }

  function autoResize() {
    messageInput.style.height = "auto";
    messageInput.style.height = `${Math.min(messageInput.scrollHeight, 160)}px`;
  }

  function updateComposerState() {
    const len = messageInput.value.length;
    charCount.textContent = len > 0 ? `${len}` : "";
    const hasPayload = messageInput.value.trim().length > 0 || Boolean(pendingAttachment);
    sendBtn.disabled = isSending || !hasPayload;
  }

  function scrollToBottom() {
    chatScroll.scrollTop = chatScroll.scrollHeight;
  }

  function updateHeaderTitle() {
    activeTitleText.textContent = activeConversation ? activeConversation.title : "New chat";
    exportBtn.hidden = !activeConversation || activeMessages.length === 0;
  }

  // --- Safe Markdown-lite DOM renderer (zero innerHTML!) ---
  function appendInlineFormatted(parent, text) {
    const tokenRx = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
    let last = 0;
    let match;
    while ((match = tokenRx.exec(text)) !== null) {
      if (match.index > last) {
        parent.appendChild(document.createTextNode(text.slice(last, match.index)));
      }
      const raw = match[0];
      if (raw.startsWith("**") && raw.endsWith("**")) {
        const strong = document.createElement("strong");
        strong.textContent = raw.slice(2, -2);
        parent.appendChild(strong);
      } else if (raw.startsWith("*") && raw.endsWith("*")) {
        const em = document.createElement("em");
        em.textContent = raw.slice(1, -1);
        parent.appendChild(em);
      } else if (raw.startsWith("`") && raw.endsWith("`")) {
        const code = document.createElement("code");
        code.textContent = raw.slice(1, -1);
        parent.appendChild(code);
      }
      last = match.index + raw.length;
    }
    if (last < text.length) {
      parent.appendChild(document.createTextNode(text.slice(last)));
    }
  }

  function renderProse(container, text) {
    const lines = String(text || "").split("\n");
    let ul = null;
    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed.startsWith("• ") || trimmed.startsWith("- ")) {
        if (!ul) {
          ul = document.createElement("ul");
          container.appendChild(ul);
        }
        const li = document.createElement("li");
        appendInlineFormatted(li, trimmed.slice(2));
        ul.appendChild(li);
      } else if (trimmed === "") {
        ul = null;
      } else {
        ul = null;
        const p = document.createElement("p");
        appendInlineFormatted(p, line);
        container.appendChild(p);
      }
    }
  }

  // --- Attachment helpers ---
  function setAttachment(att) {
    pendingAttachment = att;
    if (!att) {
      attachmentBar.hidden = true;
      attachmentThumb.removeAttribute("src");
    } else {
      attachmentThumb.src = att.dataUrl;
      attachmentName.textContent = att.filename || "photo.jpg";
      attachmentSource.textContent =
        att.source === "camera"
          ? "Camera snapshot"
          : att.source === "library"
            ? "From photo library"
            : "Uploaded photo";
      attachmentBar.hidden = false;
    }
    updateComposerState();
    messageInput.focus();
  }

  function handleFileSelected(file, source = "upload") {
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      showToast("Please select an image file (JPEG, PNG, WebP).", true);
      return;
    }
    if (file.size > 8 * 1024 * 1024) {
      showToast("Image must be 8 MB or smaller.", true);
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      setAttachment({
        dataUrl: String(reader.result),
        filename: file.name || "photo.jpg",
        source,
      });
    };
    reader.readAsDataURL(file);
  }

  // --- Live Camera ---
  function stopCameraStream() {
    if (cameraStream) {
      cameraStream.getTracks().forEach((t) => t.stop());
      cameraStream = null;
    }
    cameraVideo.srcObject = null;
  }

  async function startCamera() {
    stopCameraStream();
    capturedDataUrl = null;
    cameraVideo.hidden = false;
    cameraPreview.hidden = true;
    cameraError.hidden = true;
    snapPhotoBtn.hidden = false;
    switchCameraBtn.hidden = false;
    retakeBtn.hidden = true;
    usePhotoBtn.hidden = true;

    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      cameraVideo.hidden = true;
      snapPhotoBtn.hidden = true;
      switchCameraBtn.hidden = true;
      cameraError.textContent =
        "Live camera isn't available in this browser context (requires HTTPS or localhost). Click 'Upload instead' to choose a photo.";
      cameraError.hidden = false;
      return;
    }

    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode, width: { ideal: 1280 }, height: { ideal: 960 } },
        audio: false,
      });
      cameraVideo.srcObject = cameraStream;
    } catch (_err) {
      cameraVideo.hidden = true;
      snapPhotoBtn.hidden = true;
      switchCameraBtn.hidden = true;
      cameraError.textContent =
        "Camera permission was blocked or no camera was detected. Allow camera access or click 'Upload instead'.";
      cameraError.hidden = false;
    }
  }

  function openCameraModal() {
    cameraModal.hidden = false;
    startCamera();
  }

  function closeCameraModal() {
    stopCameraStream();
    cameraModal.hidden = true;
  }

  function snapPhoto() {
    if (!cameraStream || !cameraVideo.videoWidth) return;
    cameraCanvas.width = cameraVideo.videoWidth;
    cameraCanvas.height = cameraVideo.videoHeight;
    const ctx = cameraCanvas.getContext("2d");
    ctx.drawImage(cameraVideo, 0, 0);
    capturedDataUrl = cameraCanvas.toDataURL("image/jpeg", 0.88);
    cameraPreview.src = capturedDataUrl;
    cameraVideo.hidden = true;
    cameraPreview.hidden = false;
    snapPhotoBtn.hidden = true;
    switchCameraBtn.hidden = true;
    retakeBtn.hidden = false;
    usePhotoBtn.hidden = false;
  }

  // --- Photo Search Library & Lightbox ---
  async function fetchPhotos(query = "", source = "") {
    try {
      const params = new URLSearchParams();
      if (query) params.set("q", query);
      if (source) params.set("source", source);
      const qs = params.toString() ? `?${params.toString()}` : "";
      const res = await apiFetch(`/api/photos${qs}`);
      if (!res.ok) return;
      const data = await res.json();
      photos = data.photos || [];
      renderPhotosGrid();
    } catch (_err) {
      // handled
    }
  }

  function renderPhotosGrid() {
    photosGrid.replaceChildren();
    if (!photos.length) {
      photosEmpty.hidden = false;
      photosGrid.appendChild(photosEmpty);
      return;
    }
    for (const p of photos) {
      const tile = document.createElement("div");
      tile.className = "photo-tile";
      const img = document.createElement("img");
      img.src = p.thumb_data_url || "";
      img.alt = p.caption || p.filename;
      img.loading = "lazy";
      const overlay = document.createElement("div");
      overlay.className = "photo-tile-overlay";
      const color = p.dominant_colors?.[0]?.name || "";
      overlay.textContent = color ? `${color} · ${p.filename}` : p.filename;
      tile.append(img, overlay);
      tile.addEventListener("click", () => openLightbox(p.id, p));
      photosGrid.appendChild(tile);
    }
  }

  async function openLightbox(photoId, fallbackMeta = null) {
    lightboxPhoto = fallbackMeta;
    lightboxModal.hidden = false;
    lightboxTitle.textContent = fallbackMeta?.filename || "Photo";
    lightboxImg.src = fallbackMeta?.thumb_data_url || "";
    lightboxCaption.textContent = fallbackMeta?.caption || "Loading details...";
    renderLightboxMeta(fallbackMeta);

    try {
      const res = await apiFetch(`/api/photos/${encodeURIComponent(photoId)}`);
      if (res.ok) {
        const data = await res.json();
        lightboxPhoto = data.photo;
        lightboxTitle.textContent = data.photo.filename;
        lightboxImg.src = data.photo.image_data_url || data.photo.thumb_data_url || "";
        lightboxCaption.textContent = data.photo.caption;
        renderLightboxMeta(data.photo);
      }
    } catch (_err) {
      // Keep thumbnail fallback
    }
  }

  function renderLightboxMeta(photo) {
    lightboxSwatches.replaceChildren();
    lightboxTags.replaceChildren();
    if (!photo) return;
    for (const c of photo.dominant_colors || []) {
      const chip = document.createElement("span");
      chip.className = "color-swatch";
      const dot = document.createElement("span");
      dot.className = "color-dot";
      dot.style.background = c.hex;
      chip.append(dot, document.createTextNode(`${c.name} ${c.hex}`));
      lightboxSwatches.appendChild(chip);
    }
    for (const tag of photo.tags || []) {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "photo-tag";
      el.textContent = `#${tag}`;
      el.addEventListener("click", () => {
        lightboxModal.hidden = true;
        photoSearchInput.value = tag;
        openPhotosDrawer();
        fetchPhotos(tag, photoFilterSource);
      });
      lightboxTags.appendChild(el);
    }
  }

  // --- Conversation History ---
  function groupLabelForDate(iso) {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return "Older";
    const now = new Date();
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const target = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    const diff = Math.floor((today - target) / 86400000);
    if (diff <= 0) return "Today";
    if (diff === 1) return "Yesterday";
    if (diff <= 7) return "Previous 7 Days";
    return "Older";
  }

  function renderHistory() {
    historyList.replaceChildren();
    if (!conversations.length) {
      historyEmpty.hidden = false;
      historyList.appendChild(historyEmpty);
      return;
    }

    const order = ["Today", "Yesterday", "Previous 7 Days", "Older"];
    const groups = new Map(order.map((k) => [k, []]));
    for (const c of conversations) {
      groups.get(groupLabelForDate(c.updated_at || c.created_at)).push(c);
    }

    for (const label of order) {
      const items = groups.get(label);
      if (!items.length) continue;

      const sec = document.createElement("div");
      const h = document.createElement("div");
      h.className = "history-group-label";
      h.textContent = label;
      sec.appendChild(h);

      const list = document.createElement("div");
      list.className = "history-items";
      for (const conv of items) {
        const row = document.createElement("div");
        row.className = `history-item${activeConversation?.id === conv.id ? " active" : ""}`;
        const t = document.createElement("span");
        t.className = "history-item-title";
        t.textContent = conv.title;
        t.title = conv.title;

        const acts = document.createElement("div");
        acts.className = "history-actions";
        const edit = document.createElement("button");
        edit.type = "button";
        edit.className = "mini-action-btn";
        edit.textContent = "✎";
        edit.title = "Rename";
        edit.addEventListener("click", (e) => {
          e.stopPropagation();
          openRenameModal(conv);
        });
        const del = document.createElement("button");
        del.type = "button";
        del.className = "mini-action-btn delete";
        del.textContent = "🗑";
        del.title = "Delete";
        del.addEventListener("click", (e) => {
          e.stopPropagation();
          handleDeleteConversation(conv.id);
        });
        acts.append(edit, del);
        row.append(t, acts);
        row.addEventListener("click", () => {
          loadConversation(conv.id);
          setSidebarOpen(false);
        });
        list.appendChild(row);
      }
      sec.appendChild(list);
      historyList.appendChild(sec);
    }
  }

  function buildPipelineCard(pipeline) {
    const details = document.createElement("details");
    details.className = "pipeline-card";
    const summary = document.createElement("summary");
    summary.textContent =
      `${pipeline.mode || "local"} · ${pipeline.latency_ms ?? 0} ms (${String(pipeline.device || "cpu").toUpperCase()})`;
    details.appendChild(summary);
    const body = document.createElement("div");
    body.className = "pipeline-body";
    const rows = [
      ["Mode", pipeline.mode || "local"],
      ["Tokens", JSON.stringify(pipeline.tokens || [])],
      ["Raw", pipeline.decoded_raw || "—"],
    ];
    for (const [k, v] of rows) {
      const r = document.createElement("div");
      r.className = "pipeline-row";
      const ke = document.createElement("span");
      ke.className = "pipeline-key";
      ke.textContent = k;
      const ve = document.createElement("span");
      ve.className = "pipeline-val";
      ve.textContent = v;
      r.append(ke, ve);
      body.appendChild(r);
    }
    details.appendChild(body);
    return details;
  }

  function appendMessageElement(msg, options = {}) {
    welcomeView.hidden = true;
    messagesEl.hidden = false;

    const isUser = msg.role === "user";
    const row = document.createElement("div");
    row.className = `message-row ${isUser ? "user" : "assistant"}${options.isError ? " error" : ""}`;

    if (!isUser) {
      row.appendChild(createLogoMarkElement());
    }

    const content = document.createElement("div");
    content.className = "msg-content";

    // Attached photo on user message
    if (isUser && msg.photo && msg.photo.thumb_data_url) {
      const pCard = document.createElement("div");
      pCard.className = "msg-photo-card";
      const img = document.createElement("img");
      img.src = msg.photo.thumb_data_url;
      img.alt = msg.photo.caption || msg.photo.filename;
      const cap = document.createElement("div");
      cap.className = "msg-photo-caption";
      const left = document.createElement("span");
      left.textContent = msg.photo.filename;
      const right = document.createElement("span");
      right.textContent = msg.photo.source === "camera" ? "Camera" : "Upload";
      cap.append(left, right);
      pCard.append(img, cap);
      pCard.addEventListener("click", () => {
        if (msg.photo.id) openLightbox(msg.photo.id, msg.photo);
      });
      content.appendChild(pCard);
    }

    if (isUser) {
      const bubble = document.createElement("div");
      bubble.className = "user-bubble";
      bubble.textContent = msg.content;
      content.appendChild(bubble);
    } else {
      const prose = document.createElement("div");
      prose.className = "assistant-prose";
      renderProse(prose, msg.content);
      content.appendChild(prose);

      // Matched photos grid for in-chat photo search
      if (Array.isArray(msg.matched_photos) && msg.matched_photos.length) {
        const grid = document.createElement("div");
        grid.className = "matched-photos-grid";
        for (const p of msg.matched_photos) {
          const card = document.createElement("div");
          card.className = "matched-photo-card";
          const img = document.createElement("img");
          img.src = p.thumb_data_url || "";
          img.alt = p.caption || p.filename;
          const info = document.createElement("div");
          info.className = "matched-photo-info";
          info.textContent = p.dominant_colors?.[0]?.name
            ? `${p.dominant_colors[0].name} · ${p.filename}`
            : p.filename;
          card.append(img, info);
          card.addEventListener("click", () => openLightbox(p.id, p));
          grid.appendChild(card);
        }
        content.appendChild(grid);
      }

      if (!options.isError) {
        const actions = document.createElement("div");
        actions.className = "msg-actions";
        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "msg-action-btn";
        copyBtn.textContent = "Copy";
        copyBtn.addEventListener("click", async () => {
          try {
            await navigator.clipboard.writeText(msg.content);
            showToast("Copied");
          } catch (_err) {
            showToast("Copy failed", true);
          }
        });
        actions.appendChild(copyBtn);
        if (options.onRegenerate) {
          const regen = document.createElement("button");
          regen.type = "button";
          regen.className = "msg-action-btn";
          regen.textContent = "Retry";
          regen.addEventListener("click", options.onRegenerate);
          actions.appendChild(regen);
        }
        content.appendChild(actions);
      }

      if (msg.pipeline) {
        content.appendChild(buildPipelineCard(msg.pipeline));
      }
    }

    row.appendChild(content);
    messagesEl.appendChild(row);
    scrollToBottom();
    return row;
  }

  function appendTypingIndicator() {
    welcomeView.hidden = true;
    messagesEl.hidden = false;
    const row = document.createElement("div");
    row.className = "message-row assistant";
    row.appendChild(createLogoMarkElement());
    const content = document.createElement("div");
    content.className = "msg-content";
    const dots = document.createElement("div");
    dots.className = "typing-dots";
    for (let i = 0; i < 3; i += 1) dots.appendChild(document.createElement("span"));
    content.appendChild(dots);
    row.append(content);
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
      const isLast = msg.role === "assistant" && idx === activeMessages.length - 1;
      let onRegenerate = null;
      if (isLast && activeMessages[idx - 1]?.role === "user") {
        const prev = activeMessages[idx - 1];
        onRegenerate = () => sendMessage(prev.content);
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
    try {
      const res = await fetch(`${API_BASE}/health`);
      if (!res.ok) throw new Error();
      const data = await res.json();
      updateDatabaseUI(data.database);
      modelInfo = { name: data.model, vision_cloud_enabled: data.vision_cloud_enabled, ...(data.metadata || {}) };
      setStatus("online", data.vision_cloud_enabled ? "Vision AI" : "Online");
      engineNote.textContent = data.vision_cloud_enabled
        ? "Cloud Multimodal Vision + Casual Chat + MongoDB Atlas Photo Search"
        : "Casual chat · Live camera · MongoDB Atlas photo search";
      errorBanner.hidden = true;
    } catch (_err) {
      setStatus("offline", "Offline");
      errorText.textContent = `Cannot reach ${API_BASE}.`;
      errorBanner.hidden = false;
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
      // handled
    }
  }

  async function loadConversation(convId) {
    try {
      const res = await apiFetch(`/api/conversations/${encodeURIComponent(convId)}`);
      if (!res.ok) return showToast("Could not load chat", true);
      const data = await res.json();
      activeConversation = data.conversation;
      activeMessages = data.messages || [];
      updateHeaderTitle();
      renderHistory();
      renderMessages();
    } catch (_err) {
      showToast("Error loading chat", true);
    }
  }

  async function sendMessage(rawText) {
    const message = rawText.trim();
    const att = pendingAttachment;
    if ((!message && !att) || isSending) return;

    isSending = true;
    messageInput.value = "";
    setAttachment(null);
    autoResize();
    updateComposerState();

    appendMessageElement({
      role: "user",
      content: message || (att ? "📸 Look at this photo" : ""),
      photo: att ? { thumb_data_url: att.dataUrl, filename: att.filename, source: att.source } : null,
    });
    const typingRow = appendTypingIndicator();

    try {
      const body = { message };
      if (activeConversation) body.conversation_id = activeConversation.id;
      if (att) {
        if (att.photoId) {
          body.photo_id = att.photoId;
        } else {
          body.image_data_url = att.dataUrl;
          body.image_filename = att.filename;
          body.image_source = att.source;
        }
      }

      const res = await apiFetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json().catch(() => ({}));
      typingRow.remove();

      if (!res.ok) {
        appendMessageElement(
          { role: "assistant", content: data.detail || `Request failed (${res.status})` },
          { isError: true }
        );
        return;
      }

      activeConversation = data.conversation;
      activeMessages.push(data.user_message, data.assistant_message);
      updateHeaderTitle();
      renderMessages();
      fetchConversations(searchInput.value.trim());
      if (att && !att.photoId) {
        fetchPhotos(photoSearchInput.value.trim(), photoFilterSource);
      }
    } catch (err) {
      typingRow.remove();
      if (err.message !== "Unauthorized") {
        appendMessageElement(
          { role: "assistant", content: "Connection error. Please try again." },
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
    if (!confirm("Delete this conversation?")) return;
    const res = await apiFetch(`/api/conversations/${encodeURIComponent(convId)}`, { method: "DELETE" });
    if (res.ok) {
      if (activeConversation?.id === convId) startNewChat();
      fetchConversations(searchInput.value.trim());
      showToast("Conversation deleted");
    }
  }

  function openRenameModal(conv) {
    renamingConvId = conv.id;
    renameInput.value = conv.title;
    renameModal.hidden = false;
    setTimeout(() => renameInput.focus(), 40);
  }

  async function openSettingsModal() {
    try {
      const res = await apiFetch("/api/auth/me");
      if (res.ok) {
        const data = await res.json();
        updateDatabaseUI(data.database);
        modalUserName.textContent = data.user.name;
        modalUserEmail.textContent = data.user.email;
        modalConvCount.textContent = String(data.stats?.total_conversations ?? 0);
        modalPhotoCount.textContent = String(data.stats?.total_photos ?? 0);
        modalDbBackend.textContent = data.database?.backend === "mongodb_atlas" ? "MongoDB Atlas" : "MongoDB";
        modalDbName.textContent = data.database?.db_name || "—";
        modalVisionMode.textContent = data.model?.vision_cloud_enabled ? "Gemini Multimodal" : "Local Color/Scene";
        modalParams.textContent = data.model?.params ? data.model.params.toLocaleString() : "—";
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
    const lines = [`# ${activeConversation.title}`, ""];
    for (const m of activeMessages) {
      lines.push(`### ${m.role === "user" ? (currentUser?.name || "You") : "INIX AI"}`);
      lines.push(m.content, "");
    }
    const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `inix-${activeConversation.title.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 32) || "chat"}.md`;
    a.click();
    showToast("Exported Markdown");
  }

  async function bootstrap() {
    try {
      const res = await apiFetch("/api/auth/me");
      if (!res.ok) return;
      const data = await res.json();
      currentUser = data.user;
      modelInfo = data.model;
      updateDatabaseUI(data.database);

      userName.textContent = currentUser.name;
      userEmail.textContent = currentUser.email;
      userAvatar.textContent = userInitials(currentUser.name);
      userAvatar.style.background = "var(--accent)";
      userAvatar.style.color = "var(--accent-ink)";
      const first = currentUser.name.split(/\s+/)[0];
      welcomeTitle.textContent = `Good to see you, ${first}.`;
      setStatus("online", data.model?.vision_cloud_enabled ? "Vision AI" : "Online");
      engineNote.textContent = data.model?.vision_cloud_enabled
        ? "Cloud Multimodal Vision + Casual Chat + MongoDB Atlas Photo Search"
        : "Casual chat · Live camera · MongoDB Atlas photo search";

      await fetchConversations();
      fetchPhotos();
      messageInput.focus();
    } catch (_err) {
      fetchHealth();
    }
  }

  // Events
  menuBtn.addEventListener("click", () => setSidebarOpen(true));
  closeSidebarBtn.addEventListener("click", () => setSidebarOpen(false));
  sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));
  newChatBtn.addEventListener("click", startNewChat);
  tabChats.addEventListener("click", () => switchSideTab("chats"));
  tabPhotos.addEventListener("click", () => switchSideTab("photos"));
  if (themeToggleBtn) {
    themeToggleBtn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
      applyTheme(current === "dark" ? "light" : "dark");
    });
  }
  topPhotosBtn.addEventListener("click", openPhotosDrawer);
  heroSearchPhotosBtn.addEventListener("click", openPhotosDrawer);
  quickPhotoSearchBtn.addEventListener("click", openPhotosDrawer);

  cameraBtn.addEventListener("click", openCameraModal);
  heroCameraBtn.addEventListener("click", openCameraModal);
  sideCameraBtn.addEventListener("click", openCameraModal);
  closeCameraBtn.addEventListener("click", closeCameraModal);
  switchCameraBtn.addEventListener("click", () => {
    facingMode = facingMode === "environment" ? "user" : "environment";
    startCamera();
  });
  snapPhotoBtn.addEventListener("click", snapPhoto);
  retakeBtn.addEventListener("click", startCamera);
  usePhotoBtn.addEventListener("click", () => {
    if (capturedDataUrl) {
      setAttachment({
        dataUrl: capturedDataUrl,
        filename: `camera-${Date.now().toString().slice(-6)}.jpg`,
        source: "camera",
      });
    }
    closeCameraModal();
  });
  fallbackUploadBtn.addEventListener("click", () => {
    closeCameraModal();
    photoFileInput.click();
  });

  attachBtn.addEventListener("click", () => photoFileInput.click());
  heroUploadBtn.addEventListener("click", () => photoFileInput.click());
  sideUploadBtn.addEventListener("click", () => photoFileInput.click());
  photoFileInput.addEventListener("change", (e) => {
    const file = e.target.files?.[0];
    if (file) handleFileSelected(file, "upload");
    e.target.value = "";
  });
  removeAttachmentBtn.addEventListener("click", () => setAttachment(null));

  // Clipboard image paste (Ctrl+V)
  messageInput.addEventListener("paste", (e) => {
    const items = e.clipboardData?.items || [];
    for (const item of items) {
      if (item.type.startsWith("image/")) {
        e.preventDefault();
        handleFileSelected(item.getAsFile(), "upload");
        return;
      }
    }
  });

  // Drag & drop image onto chat canvas
  let dragDepth = 0;
  mainDropZone.addEventListener("dragenter", (e) => {
    e.preventDefault();
    dragDepth += 1;
    dropOverlay.hidden = false;
  });
  mainDropZone.addEventListener("dragleave", () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0) dropOverlay.hidden = true;
  });
  mainDropZone.addEventListener("dragover", (e) => e.preventDefault());
  mainDropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dragDepth = 0;
    dropOverlay.hidden = true;
    const file = e.dataTransfer?.files?.[0];
    if (file) handleFileSelected(file, "upload");
  });

  // Photo filters & search
  document.querySelectorAll(".filter-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".filter-chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      photoFilterSource = chip.getAttribute("data-source") || "";
      fetchPhotos(photoSearchInput.value.trim(), photoFilterSource);
    });
  });

  photoSearchInput.addEventListener("input", () => {
    clearTimeout(photoSearchTimer);
    photoSearchTimer = setTimeout(() => {
      fetchPhotos(photoSearchInput.value.trim(), photoFilterSource);
    }, 200);
  });

  // Lightbox actions
  closeLightboxBtn.addEventListener("click", () => (lightboxModal.hidden = true));
  lightboxModal.addEventListener("click", (e) => {
    if (e.target === lightboxModal) lightboxModal.hidden = true;
  });
  askAboutPhotoBtn.addEventListener("click", () => {
    if (!lightboxPhoto) return;
    lightboxModal.hidden = true;
    setSidebarOpen(false);
    setAttachment({
      dataUrl: lightboxPhoto.thumb_data_url || lightboxPhoto.image_data_url,
      filename: lightboxPhoto.filename,
      source: "library",
      photoId: lightboxPhoto.id,
    });
  });
  findSimilarBtn.addEventListener("click", () => {
    if (!lightboxPhoto) return;
    const color = lightboxPhoto.dominant_colors?.[0]?.name || "";
    lightboxModal.hidden = true;
    photoSearchInput.value = color;
    openPhotosDrawer();
    fetchPhotos(color, "");
  });
  deletePhotoBtn.addEventListener("click", async () => {
    if (!lightboxPhoto || !confirm("Delete this photo from MongoDB Atlas?")) return;
    const res = await apiFetch(`/api/photos/${encodeURIComponent(lightboxPhoto.id)}`, { method: "DELETE" });
    if (res.ok) {
      lightboxModal.hidden = true;
      fetchPhotos(photoSearchInput.value.trim(), photoFilterSource);
      showToast("Photo deleted");
    }
  });

  retryHealthBtn.addEventListener("click", fetchHealth);
  settingsBtn.addEventListener("click", openSettingsModal);
  closeSettingsBtn.addEventListener("click", () => (settingsModal.hidden = true));
  settingsModal.addEventListener("click", (e) => {
    if (e.target === settingsModal) settingsModal.hidden = true;
  });
  logoutBtn.addEventListener("click", async () => {
    await fetch(`${API_BASE}/api/auth/logout`, { method: "POST", credentials: "include", headers: authHeaders() }).catch(() => {});
    localStorage.removeItem("inix_token");
    window.location.replace("login.html");
  });
  exportBtn.addEventListener("click", exportCurrentChat);
  activeTitleBtn.addEventListener("click", () => {
    if (activeConversation) openRenameModal(activeConversation);
  });
  closeRenameBtn.addEventListener("click", () => (renameModal.hidden = true));
  cancelRenameBtn.addEventListener("click", () => (renameModal.hidden = true));
  renameForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const title = renameInput.value.trim();
    if (!renamingConvId || !title) return;
    const res = await apiFetch(`/api/conversations/${encodeURIComponent(renamingConvId)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title }),
    });
    if (res.ok) {
      const data = await res.json();
      if (activeConversation?.id === renamingConvId) {
        activeConversation = data.conversation;
        updateHeaderTitle();
      }
      renameModal.hidden = true;
      fetchConversations(searchInput.value.trim());
      showToast("Chat renamed");
    }
  });
  clearAllBtn.addEventListener("click", async () => {
    if (!confirm("Delete ALL conversations permanently?")) return;
    const res = await apiFetch("/api/conversations", { method: "DELETE" });
    if (res.ok) {
      settingsModal.hidden = true;
      startNewChat();
      fetchConversations();
      showToast("All chats cleared");
    }
  });

  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => fetchConversations(searchInput.value.trim()), 200);
  });

  inspectorToggle.addEventListener("change", () => {
    messagesEl.classList.toggle("hide-pipeline", !inspectorToggle.checked);
  });

  messageInput.addEventListener("input", () => {
    autoResize();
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
    if (card) sendMessage(card.getAttribute("data-prompt") || "");
  });

  cameraModal.addEventListener("click", (e) => {
    if (e.target === cameraModal) closeCameraModal();
  });

  updateComposerState();
  bootstrap();
})();
