(() => {
  "use strict";

  const API_BASE =
    window.location.protocol.startsWith("http") && window.location.port !== "5500"
      ? window.location.origin
      : "http://127.0.0.1:8001";

  // Drawer & Navigation
  const sidebar = document.getElementById("sidebar");
  const sidebarBackdrop = document.getElementById("sidebarBackdrop");
  const menuBtn = document.getElementById("menuBtn");
  const toggleSearchBtn = document.getElementById("toggleSearchBtn");
  const drawerSearchWrap = document.getElementById("drawerSearchWrap");
  const searchInput = document.getElementById("searchInput");
  const historyList = document.getElementById("historyList");
  const historyEmpty = document.getElementById("historyEmpty");
  const newChatBtn = document.getElementById("newChatBtn");
  const topNewChatBtn = document.getElementById("topNewChatBtn");
  const userAvatarBtn = document.getElementById("userAvatarBtn");
  const userAvatar = document.getElementById("userAvatar");
  const brandPillBtn = document.getElementById("brandPillBtn");

  const menuImagesBtn = document.getElementById("menuImagesBtn");
  const menuCameraBtn = document.getElementById("menuCameraBtn");
  const menuLibraryBtn = document.getElementById("menuLibraryBtn");
  const menuCustomizeBtn = document.getElementById("menuCustomizeBtn");
  const menuExploreBtn = document.getElementById("menuExploreBtn");

  // Main Canvas
  const mainDropZone = document.getElementById("mainDropZone");
  const dropOverlay = document.getElementById("dropOverlay");
  const errorBanner = document.getElementById("errorBanner");
  const errorText = document.getElementById("errorText");
  const retryHealthBtn = document.getElementById("retryHealthBtn");
  const chatScroll = document.getElementById("chatScroll");
  const welcomeView = document.getElementById("welcomeView");
  const messagesEl = document.getElementById("messages");

  const quickGenBtn = document.getElementById("quickGenBtn");
  const quickPhotoBtn = document.getElementById("quickPhotoBtn");
  const languageSelect = document.getElementById("languageSelect");
  const genModal = document.getElementById("genModal");
  const closeGenBtn = document.getElementById("closeGenBtn");
  const cancelGenBtn = document.getElementById("cancelGenBtn");
  const genForm = document.getElementById("genForm");
  const genPromptInput = document.getElementById("genPromptInput");
  const genSizeSelect = document.getElementById("genSizeSelect");
  const submitGenBtn = document.getElementById("submitGenBtn");
  const downloadPhotoBtn = document.getElementById("downloadPhotoBtn");
  const quickCameraBtn = document.getElementById("quickCameraBtn");
  const quickWriteBtn = document.getElementById("quickWriteBtn");

  // Composer
  const chatForm = document.getElementById("chatForm");
  const messageInput = document.getElementById("messageInput");
  const sendBtn = document.getElementById("sendBtn");
  const sendIconWave = document.getElementById("sendIconWave");
  const sendIconArrow = document.getElementById("sendIconArrow");
  const micBtn = document.getElementById("micBtn");
  const plusBtn = document.getElementById("plusBtn");
  const plusPopover = document.getElementById("plusPopover");
  const popCameraBtn = document.getElementById("popCameraBtn");
  const popUploadBtn = document.getElementById("popUploadBtn");
  const popSearchPhotosBtn = document.getElementById("popSearchPhotosBtn");
  const popThemeBtn = document.getElementById("popThemeBtn");
  const popThemeLabel = document.getElementById("popThemeLabel");

  const photoFileInput = document.getElementById("photoFileInput");
  const nativeCameraInput = document.getElementById("nativeCameraInput");
  const nativeCamBtn = document.getElementById("nativeCamBtn");
  const installBanner = document.getElementById("installBanner");
  const installAppBtn = document.getElementById("installAppBtn");
  const dismissInstallBtn = document.getElementById("dismissInstallBtn");
  const installSettingRow = document.getElementById("installSettingRow");
  const settingsInstallBtn = document.getElementById("settingsInstallBtn");
  const attachmentBar = document.getElementById("attachmentBar");
  const attachmentThumb = document.getElementById("attachmentThumb");
  const attachmentName = document.getElementById("attachmentName");
  const attachmentSource = document.getElementById("attachmentSource");
  const removeAttachmentBtn = document.getElementById("removeAttachmentBtn");

  // Modals
  const photosModal = document.getElementById("photosModal");
  const closePhotosModalBtn = document.getElementById("closePhotosModalBtn");
  const photoSearchInput = document.getElementById("photoSearchInput");
  const modalCameraBtn = document.getElementById("modalCameraBtn");
  const modalUploadBtn = document.getElementById("modalUploadBtn");
  const photosGrid = document.getElementById("photosGrid");
  const photosEmpty = document.getElementById("photosEmpty");

  const exploreModal = document.getElementById("exploreModal");
  const closeExploreBtn = document.getElementById("closeExploreBtn");
  const exploreGrid = document.getElementById("exploreGrid");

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

  const settingsModal = document.getElementById("settingsModal");
  const closeSettingsBtn = document.getElementById("closeSettingsBtn");
  const settingsThemeBtn = document.getElementById("settingsThemeBtn");
  const inspectorToggle = document.getElementById("inspectorToggle");
  const modalUserName = document.getElementById("modalUserName");
  const modalUserEmail = document.getElementById("modalUserEmail");
  const modalConvCount = document.getElementById("modalConvCount");
  const modalPhotoCount = document.getElementById("modalPhotoCount");
  const modalDbBackend = document.getElementById("modalDbBackend");
  const modalVisionMode = document.getElementById("modalVisionMode");
  const modalDbNote = document.getElementById("modalDbNote");
  const exportBtn = document.getElementById("exportBtn");
  const clearAllBtn = document.getElementById("clearAllBtn");
  const logoutBtn = document.getElementById("logoutBtn");

  const renameModal = document.getElementById("renameModal");
  const closeRenameBtn = document.getElementById("closeRenameBtn");
  const cancelRenameBtn = document.getElementById("cancelRenameBtn");
  const renameForm = document.getElementById("renameForm");
  const renameInput = document.getElementById("renameInput");
  const toastStack = document.getElementById("toastStack");

  // State
  let currentUser = null;
  let conversations = [];
  let photos = [];
  let photoFilterSource = "";
  let activeConversation = null;
  let activeMessages = [];
  let pendingAttachment = null;
  let lightboxPhoto = null;
  let renamingConvId = null;
  let isSending = false;
  let searchTimer = null;
  let photoSearchTimer = null;

  let cameraStream = null;
  let facingMode = "environment";
  let capturedDataUrl = null;
  let recognition = null;
  let isListening = false;

  // Theme (Default: pure crisp White background matching uploaded screenshots!)
  function applyTheme(theme) {
    const mode = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", mode);
    localStorage.setItem("inix_theme", mode);
    const nextLabel = mode === "light" ? "Black Mode" : "White Mode";
    if (popThemeLabel) popThemeLabel.textContent = nextLabel;
    if (settingsThemeBtn) settingsThemeBtn.textContent = `Switch to ${mode === "light" ? "Black" : "White"}`;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", mode === "light" ? "#ffffff" : "#000000");
  }

  function toggleTheme() {
    const cur = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    applyTheme(cur === "light" ? "dark" : "light");
  }

  applyTheme(localStorage.getItem("inix_theme") || "light");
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

  function showToast(msg) {
    const t = document.createElement("div");
    t.className = "toast";
    t.textContent = msg;
    toastStack.appendChild(t);
    setTimeout(() => t.remove(), 2600);
  }

  function setDrawerOpen(open) {
    sidebar.classList.toggle("open", open);
    sidebarBackdrop.classList.toggle("visible", open);
    menuBtn.setAttribute("aria-expanded", String(open));
  }

  function userInitials(name) {
    const parts = (name || "U").trim().split(/\s+/);
    return parts.length >= 2
      ? (parts[0][0] + parts[1][0]).toUpperCase()
      : parts[0].slice(0, 2).toUpperCase();
  }

  function createLogoMarkElement() {
    const mark = document.createElement("div");
    mark.className = "assistant-mark";
    const light = document.createElement("img");
    light.src = "logo-black.png";
    light.alt = "INIX AI";
    light.className = "logo-for-light";
    const dark = document.createElement("img");
    dark.src = "logo-white.png";
    dark.alt = "INIX AI";
    dark.className = "logo-for-dark";
    mark.append(light, dark);
    return mark;
  }

  function autoResize() {
    messageInput.style.height = "auto";
    messageInput.style.height = `${Math.min(messageInput.scrollHeight, 120)}px`;
  }

  function updateSendIcon() {
    sendBtn.disabled = isSending;
  }

  function scrollToBottom() {
    chatScroll.scrollTop = chatScroll.scrollHeight;
  }

  // --- Safe Markdown Renderer ---
  function appendInline(parent, text) {
    const rx = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
    let last = 0;
    let m;
    while ((m = rx.exec(text)) !== null) {
      if (m.index > last) parent.appendChild(document.createTextNode(text.slice(last, m.index)));
      const raw = m[0];
      if (raw.startsWith("**") && raw.endsWith("**")) {
        const s = document.createElement("strong");
        s.textContent = raw.slice(2, -2);
        parent.appendChild(s);
      } else if (raw.startsWith("*") && raw.endsWith("*")) {
        const e = document.createElement("em");
        e.textContent = raw.slice(1, -1);
        parent.appendChild(e);
      } else {
        const c = document.createElement("code");
        c.textContent = raw.slice(1, -1);
        parent.appendChild(c);
      }
      last = m.index + raw.length;
    }
    if (last < text.length) parent.appendChild(document.createTextNode(text.slice(last)));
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
        appendInline(li, trimmed.slice(2));
        ul.appendChild(li);
      } else if (!trimmed) {
        ul = null;
      } else {
        ul = null;
        const p = document.createElement("p");
        appendInline(p, line);
        container.appendChild(p);
      }
    }
  }

  // --- Attachments ---
  function setAttachment(att) {
    pendingAttachment = att;
    if (!att) {
      attachmentBar.hidden = true;
      attachmentThumb.removeAttribute("src");
    } else {
      attachmentThumb.src = att.dataUrl;
      attachmentName.textContent = att.filename || "photo.jpg";
      attachmentSource.textContent =
        att.source === "camera" ? "Camera snapshot" : att.source === "library" ? "Photo library" : "Uploaded photo";
      attachmentBar.hidden = false;
    }
    updateSendIcon();
    messageInput.focus();
  }

  function handleFileSelected(file, source = "upload") {
    if (!file) return;
    if (!file.type.startsWith("image/")) return showToast("Choose an image file (JPEG, PNG, WebP)");
    if (file.size > 8 * 1024 * 1024) return showToast("Image must be 8 MB or smaller");
    const reader = new FileReader();
    reader.onload = () => setAttachment({ dataUrl: String(reader.result), filename: file.name || "photo.jpg", source });
    reader.readAsDataURL(file);
  }

  // Selected language (controls Mic, TTS voice, and AI reply language)
  let currentLang = localStorage.getItem("inix_lang") || "en-US";
  if (languageSelect) {
    languageSelect.value = currentLang;
    languageSelect.addEventListener("change", () => {
      currentLang = languageSelect.value;
      localStorage.setItem("inix_lang", currentLang);
      showToast(`Language: ${languageSelect.options[languageSelect.selectedIndex]?.text || currentLang}`);
    });
  }

  // --- Voice Input (Live Web Speech API) ---
  let voiceBaseText = "";
  function toggleVoiceInput() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      return showToast("Voice input isn't supported in this browser");
    }
    if (isListening && recognition) {
      recognition.stop();
      return;
    }
    recognition = new SR();
    recognition.lang = currentLang || navigator.language || "en-US";
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.maxAlternatives = 1;
    voiceBaseText = messageInput.value.trim();

    recognition.onstart = () => {
      isListening = true;
      micBtn.classList.add("listening");
      messageInput.placeholder = "Listening... speak now";
      showToast("Listening — tap mic to stop");
    };
    recognition.onresult = (ev) => {
      let finalText = "";
      let interimText = "";
      for (let i = 0; i < ev.results.length; i += 1) {
        const chunk = ev.results[i][0]?.transcript || "";
        if (ev.results[i].isFinal) finalText += chunk;
        else interimText += chunk;
      }
      const spoken = (finalText + interimText).trim();
      messageInput.value = voiceBaseText ? `${voiceBaseText} ${spoken}` : spoken;
      autoResize();
      updateSendIcon();
    };
    recognition.onerror = (ev) => {
      if (ev.error === "not-allowed" || ev.error === "service-not-allowed") {
        showToast("Allow microphone permission in browser");
      } else if (ev.error !== "aborted") {
        showToast("Could not hear audio — try again");
      }
    };
    recognition.onend = () => {
      isListening = false;
      micBtn.classList.remove("listening");
      messageInput.placeholder = "Message Inix...";
      messageInput.focus();
    };
    recognition.start();
  }

  // --- Read Aloud (Text-to-Speech) ---
  function speakReply(text, btn) {
    if (!("speechSynthesis" in window)) {
      return showToast("Read aloud not supported here");
    }
    if (window.speechSynthesis.speaking) {
      window.speechSynthesis.cancel();
      if (btn.dataset.speaking === "1") {
        btn.dataset.speaking = "0";
        btn.textContent = "Speak";
        return;
      }
    }
    const clean = String(text || "").replace(/[*_`#]/g, "").trim();
    if (!clean) return;
    const utter = new SpeechSynthesisUtterance(clean);
    utter.lang = currentLang || "en-US";
    utter.rate = 1.0;
    const voices = window.speechSynthesis.getVoices() || [];
    const prefix = utter.lang.split("-")[0].toLowerCase();
    const match =
      voices.find((v) => v.lang.toLowerCase() === utter.lang.toLowerCase()) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(prefix));
    if (match) utter.voice = match;
    utter.onend = () => {
      btn.dataset.speaking = "0";
      btn.textContent = "Speak";
    };
    utter.onerror = () => {
      btn.dataset.speaking = "0";
      btn.textContent = "Speak";
    };
    btn.dataset.speaking = "1";
    btn.textContent = "Stop";
    window.speechSynthesis.speak(utter);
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
      cameraError.textContent = "Camera requires HTTPS or localhost. Tap 'Upload' to pick a photo.";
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
      cameraError.textContent = "Camera access denied or unavailable. Tap 'Upload' instead.";
      cameraError.hidden = false;
    }
  }

  function openCameraModal() {
    plusPopover.hidden = true;
    setDrawerOpen(false);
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
    cameraCanvas.getContext("2d").drawImage(cameraVideo, 0, 0);
    capturedDataUrl = cameraCanvas.toDataURL("image/jpeg", 0.88);
    cameraPreview.src = capturedDataUrl;
    cameraVideo.hidden = true;
    cameraPreview.hidden = false;
    snapPhotoBtn.hidden = true;
    switchCameraBtn.hidden = true;
    retakeBtn.hidden = false;
    usePhotoBtn.hidden = false;
  }

  // --- Photos Modal & Lightbox ---
  function openPhotosModal() {
    plusPopover.hidden = true;
    setDrawerOpen(false);
    photosModal.hidden = false;
    fetchPhotos(photoSearchInput.value.trim(), photoFilterSource);
    setTimeout(() => photoSearchInput.focus(), 60);
  }

  async function fetchPhotos(query = "", source = "") {
    try {
      const p = new URLSearchParams();
      if (query) p.set("q", query);
      if (source) p.set("source", source);
      const res = await apiFetch(`/api/photos${p.toString() ? `?${p}` : ""}`);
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
      const ov = document.createElement("div");
      ov.className = "photo-tile-overlay";
      ov.textContent = p.dominant_colors?.[0]?.name
        ? `${p.dominant_colors[0].name} · ${p.filename}`
        : p.filename;
      tile.append(img, ov);
      tile.addEventListener("click", () => openLightbox(p.id, p));
      photosGrid.appendChild(tile);
    }
  }

  async function openLightbox(photoId, fallbackMeta = null) {
    lightboxPhoto = fallbackMeta;
    lightboxModal.hidden = false;
    lightboxTitle.textContent = fallbackMeta?.filename || "Photo";
    lightboxImg.src = fallbackMeta?.thumb_data_url || "";
    lightboxCaption.textContent = fallbackMeta?.caption || "";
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
      // keep thumb
    }
  }

  function renderLightboxMeta(photo) {
    lightboxSwatches.replaceChildren();
    lightboxTags.replaceChildren();
    if (!photo) return;
    for (const c of photo.dominant_colors || []) {
      const s = document.createElement("span");
      s.className = "color-swatch";
      const d = document.createElement("span");
      d.className = "color-dot";
      d.style.background = c.hex;
      s.append(d, document.createTextNode(`${c.name} ${c.hex}`));
      lightboxSwatches.appendChild(s);
    }
    for (const tag of photo.tags || []) {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "photo-tag";
      b.textContent = `#${tag}`;
      b.addEventListener("click", () => {
        lightboxModal.hidden = true;
        photoSearchInput.value = tag;
        openPhotosModal();
      });
      lightboxTags.appendChild(b);
    }
  }

  // --- Drawer History List ---
  function renderHistory() {
    historyList.replaceChildren();
    if (!conversations.length) {
      historyEmpty.hidden = false;
      historyList.appendChild(historyEmpty);
      return;
    }
    for (const conv of conversations) {
      const row = document.createElement("div");
      row.className = `history-item${activeConversation?.id === conv.id ? " active" : ""}`;
      const title = document.createElement("span");
      title.className = "history-item-title";
      title.textContent = conv.title;

      const acts = document.createElement("div");
      acts.className = "history-actions";
      const edit = document.createElement("button");
      edit.type = "button";
      edit.className = "mini-action-btn";
      edit.textContent = "✎";
      edit.title = "Rename";
      edit.addEventListener("click", (e) => {
        e.stopPropagation();
        renamingConvId = conv.id;
        renameInput.value = conv.title;
        renameModal.hidden = false;
        setTimeout(() => renameInput.focus(), 40);
      });
      const del = document.createElement("button");
      del.type = "button";
      del.className = "mini-action-btn";
      del.textContent = "✕";
      del.title = "Delete";
      del.addEventListener("click", async (e) => {
        e.stopPropagation();
        if (!confirm("Delete this chat?")) return;
        const r = await apiFetch(`/api/conversations/${encodeURIComponent(conv.id)}`, { method: "DELETE" });
        if (r.ok) {
          if (activeConversation?.id === conv.id) startNewChat();
          fetchConversations(searchInput.value.trim());
          showToast("Chat deleted");
        }
      });
      acts.append(edit, del);
      row.append(title, acts);
      row.addEventListener("click", () => {
        loadConversation(conv.id);
        setDrawerOpen(false);
      });
      historyList.appendChild(row);
    }
  }

  function buildPipelineCard(pipeline) {
    const details = document.createElement("details");
    details.className = "pipeline-card";
    const summary = document.createElement("summary");
    summary.textContent = `${pipeline.mode || "local"} · ${pipeline.latency_ms ?? 0} ms`;
    const body = document.createElement("div");
    body.className = "pipeline-body";
    for (const [k, v] of [["Mode", pipeline.mode || "local"], ["Tokens", JSON.stringify(pipeline.tokens || [])]]) {
      const r = document.createElement("div");
      r.className = "pipeline-row";
      const ke = document.createElement("span");
      ke.className = "pipeline-key";
      ke.textContent = k;
      const ve = document.createElement("span");
      ve.textContent = v;
      r.append(ke, ve);
      body.appendChild(r);
    }
    details.append(summary, body);
    return details;
  }

  function appendMessageElement(msg, options = {}) {
    welcomeView.hidden = true;
    messagesEl.hidden = false;
    const isUser = msg.role === "user";
    const row = document.createElement("div");
    row.className = `message-row ${isUser ? "user" : "assistant"}${options.isError ? " error" : ""}`;
    const content = document.createElement("div");
    content.className = "msg-content";

    if (isUser && msg.photo?.thumb_data_url) {
      const pc = document.createElement("div");
      pc.className = "msg-photo-card";
      const img = document.createElement("img");
      img.src = msg.photo.thumb_data_url;
      img.alt = msg.photo.filename;
      const cap = document.createElement("div");
      cap.className = "msg-photo-caption";
      cap.append(document.createTextNode(msg.photo.filename), document.createTextNode(msg.photo.source === "camera" ? "Camera" : "Upload"));
      pc.append(img, cap);
      pc.addEventListener("click", () => msg.photo.id && openLightbox(msg.photo.id, msg.photo));
      content.appendChild(pc);
    }

    if (isUser) {
      const b = document.createElement("div");
      b.className = "user-bubble";
      b.textContent = msg.content;
      content.appendChild(b);
    } else {
      const prose = document.createElement("div");
      prose.className = "assistant-prose";
      renderProse(prose, msg.content);
      content.appendChild(prose);

      if (Array.isArray(msg.matched_photos) && msg.matched_photos.length) {
        const g = document.createElement("div");
        g.className = "matched-photos-grid";
        for (const p of msg.matched_photos) {
          const c = document.createElement("div");
          c.className = "matched-photo-card";
          const i = document.createElement("img");
          i.src = p.thumb_data_url || "";
          i.alt = p.filename;
          const inf = document.createElement("div");
          inf.className = "matched-photo-info";
          inf.textContent = p.dominant_colors?.[0]?.name ? `${p.dominant_colors[0].name} · ${p.filename}` : p.filename;
          c.append(i, inf);
          c.addEventListener("click", () => openLightbox(p.id, p));
          g.appendChild(c);
        }
        content.appendChild(g);
      }

      if (!options.isError) {
        const acts = document.createElement("div");
        acts.className = "msg-actions";
        const copy = document.createElement("button");
        copy.type = "button";
        copy.className = "msg-action-btn";
        copy.textContent = "Copy";
        copy.addEventListener("click", async () => {
          await navigator.clipboard.writeText(msg.content).catch(() => {});
          showToast("Copied");
        });
        acts.appendChild(copy);
        const speak = document.createElement("button");
        speak.type = "button";
        speak.className = "msg-action-btn";
        speak.textContent = "Speak";
        speak.addEventListener("click", () => speakReply(msg.content, speak));
        acts.appendChild(speak);
        if (options.onRegenerate) {
          const retry = document.createElement("button");
          retry.type = "button";
          retry.className = "msg-action-btn";
          retry.textContent = "Retry";
          retry.addEventListener("click", options.onRegenerate);
          acts.appendChild(retry);
        }
        content.appendChild(acts);
      }
      if (msg.pipeline) content.appendChild(buildPipelineCard(msg.pipeline));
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
    const content = document.createElement("div");
    content.className = "msg-content";
    const dots = document.createElement("div");
    dots.className = "typing-dots";
    for (let i = 0; i < 3; i += 1) dots.appendChild(document.createElement("span"));
    content.appendChild(dots);
    row.appendChild(content);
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
    activeMessages.forEach((m, idx) => {
      const isLast = m.role === "assistant" && idx === activeMessages.length - 1;
      const prev = activeMessages[idx - 1];
      appendMessageElement(m, {
        onRegenerate: isLast && prev?.role === "user" ? () => sendMessage(prev.content) : null,
      });
    });
  }

  function startNewChat() {
    activeConversation = null;
    activeMessages = [];
    messagesEl.replaceChildren();
    messagesEl.hidden = true;
    welcomeView.hidden = false;
    setDrawerOpen(false);
    renderHistory();
    messageInput.focus();
  }

  async function fetchConversations(query = "") {
    try {
      const res = await apiFetch(`/api/conversations${query ? `?q=${encodeURIComponent(query)}` : ""}`);
      if (!res.ok) return;
      conversations = (await res.json()).conversations || [];
      renderHistory();
    } catch (_err) {
      // handled
    }
  }

  async function loadConversation(convId) {
    try {
      const res = await apiFetch(`/api/conversations/${encodeURIComponent(convId)}`);
      if (!res.ok) return showToast("Could not load chat");
      const data = await res.json();
      activeConversation = data.conversation;
      activeMessages = data.messages || [];
      renderHistory();
      renderMessages();
    } catch (_err) {
      showToast("Error loading chat");
    }
  }

  async function sendMessage(rawText) {
    const message = rawText.trim();
    const att = pendingAttachment;
    if ((!message && !att) || isSending) return;

    isSending = true;
    plusPopover.hidden = true;
    messageInput.value = "";
    setAttachment(null);
    autoResize();
    updateSendIcon();

    appendMessageElement({
      role: "user",
      content: message || (att ? "Look at this photo" : ""),
      photo: att ? { thumb_data_url: att.dataUrl, filename: att.filename, source: att.source } : null,
    });
    const typing = appendTypingIndicator();

    try {
      const body = { message, language: currentLang };
      if (activeConversation) body.conversation_id = activeConversation.id;
      if (att) {
        if (att.photoId) body.photo_id = att.photoId;
        else {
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
      typing.remove();
      if (!res.ok) {
        appendMessageElement({ role: "assistant", content: data.detail || `Error (${res.status})` }, { isError: true });
        return;
      }
      activeConversation = data.conversation;
      activeMessages.push(data.user_message, data.assistant_message);
      renderMessages();
      fetchConversations(searchInput.value.trim());
    } catch (err) {
      typing.remove();
      if (err.message !== "Unauthorized") {
        appendMessageElement({ role: "assistant", content: "Connection error. Please try again." }, { isError: true });
      }
    } finally {
      isSending = false;
      updateSendIcon();
      messageInput.focus();
    }
  }

  async function openSettingsModal() {
    setDrawerOpen(false);
    try {
      const res = await apiFetch("/api/auth/me");
      if (res.ok) {
        const d = await res.json();
        modalUserName.textContent = d.user.name;
        modalUserEmail.textContent = d.user.email;
        modalConvCount.textContent = String(d.stats?.total_conversations ?? 0);
        modalPhotoCount.textContent = String(d.stats?.total_photos ?? 0);
        modalDbBackend.textContent = d.database?.backend === "mongodb_atlas" ? "MongoDB Atlas" : "MongoDB";
        modalVisionMode.textContent = d.model?.vision_cloud_enabled ? "Gemini Vision" : "Local Color/Scene";
        if (d.database?.error) {
          modalDbNote.textContent = d.database.error;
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

  async function bootstrap() {
    try {
      const res = await apiFetch("/api/auth/me");
      if (!res.ok) return;
      const d = await res.json();
      currentUser = d.user;
      userAvatar.textContent = userInitials(currentUser.name);
      errorBanner.hidden = true;
      await fetchConversations();
    } catch (_err) {
      errorText.textContent = `Cannot reach server at ${API_BASE}.`;
      errorBanner.hidden = false;
    }
  }

  // ===== Event Bindings =====
  menuBtn.addEventListener("click", () => setDrawerOpen(true));
  sidebarBackdrop.addEventListener("click", () => setDrawerOpen(false));
  toggleSearchBtn.addEventListener("click", () => {
    drawerSearchWrap.hidden = !drawerSearchWrap.hidden;
    if (!drawerSearchWrap.hidden) searchInput.focus();
  });
  brandPillBtn.addEventListener("click", () => {
    toggleTheme();
    showToast(document.documentElement.getAttribute("data-theme") === "dark" ? "Black mode" : "White mode");
  });
  topNewChatBtn.addEventListener("click", startNewChat);
  newChatBtn.addEventListener("click", startNewChat);
  userAvatarBtn.addEventListener("click", openSettingsModal);

  menuImagesBtn.addEventListener("click", openPhotosModal);
  menuLibraryBtn.addEventListener("click", openPhotosModal);
  menuCameraBtn.addEventListener("click", openCameraModal);
  menuCustomizeBtn.addEventListener("click", openSettingsModal);
  menuExploreBtn.addEventListener("click", () => {
    setDrawerOpen(false);
    exploreModal.hidden = false;
  });

  if (quickGenBtn) {
    quickGenBtn.addEventListener("click", () => {
      genModal.hidden = false;
      setTimeout(() => genPromptInput.focus(), 50);
    });
  }
  if (closeGenBtn) closeGenBtn.addEventListener("click", () => (genModal.hidden = true));
  if (cancelGenBtn) cancelGenBtn.addEventListener("click", () => (genModal.hidden = true));
  if (genModal) genModal.addEventListener("click", (e) => { if (e.target === genModal) genModal.hidden = true; });
  if (genForm) {
    genForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const prompt = genPromptInput.value.trim();
      if (!prompt) return;
      genModal.hidden = true;
      genPromptInput.value = "";
      sendMessage(`Generate a photo of ${prompt}`);
    });
  }
  if (downloadPhotoBtn) {
    downloadPhotoBtn.addEventListener("click", () => {
      if (!lightboxPhoto) return;
      const src = lightboxPhoto.image_data_url || lightboxPhoto.thumb_data_url;
      if (!src) return;
      const a = document.createElement("a");
      a.href = src;
      a.download = lightboxPhoto.filename || "inix-photo.jpg";
      a.click();
      showToast("Downloading photo");
    });
  }

  quickPhotoBtn.addEventListener("click", openPhotosModal);
  quickCameraBtn.addEventListener("click", openCameraModal);
  quickWriteBtn.addEventListener("click", () => messageInput.focus());

  // '+' Popover (optional, hidden cleanly if not in DOM)
  if (plusBtn) {
    plusBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      plusPopover.hidden = !plusPopover.hidden;
    });
    document.addEventListener("click", (e) => {
      if (!plusPopover.hidden && !plusPopover.contains(e.target) && e.target !== plusBtn) {
        plusPopover.hidden = true;
      }
    });
  }
  popCameraBtn.addEventListener("click", openCameraModal);
  popUploadBtn.addEventListener("click", () => {
    plusPopover.hidden = true;
    photoFileInput.click();
  });
  popSearchPhotosBtn.addEventListener("click", openPhotosModal);
  popThemeBtn.addEventListener("click", () => {
    plusPopover.hidden = true;
    toggleTheme();
  });

  photoFileInput.addEventListener("change", (e) => {
    const f = e.target.files?.[0];
    if (f) handleFileSelected(f, "upload");
    e.target.value = "";
  });
  removeAttachmentBtn.addEventListener("click", () => setAttachment(null));

  // Clipboard paste + Drag & Drop
  messageInput.addEventListener("paste", (e) => {
    for (const item of e.clipboardData?.items || []) {
      if (item.type.startsWith("image/")) {
        e.preventDefault();
        handleFileSelected(item.getAsFile(), "upload");
        return;
      }
    }
  });
  let dragDepth = 0;
  mainDropZone.addEventListener("dragenter", (e) => {
    e.preventDefault();
    dragDepth += 1;
    dropOverlay.hidden = false;
  });
  mainDropZone.addEventListener("dragleave", () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (!dragDepth) dropOverlay.hidden = true;
  });
  mainDropZone.addEventListener("dragover", (e) => e.preventDefault());
  mainDropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dragDepth = 0;
    dropOverlay.hidden = true;
    const f = e.dataTransfer?.files?.[0];
    if (f) handleFileSelected(f, "upload");
  });

  // Voice mic
  micBtn.addEventListener("click", toggleVoiceInput);

  // Composer submit
  messageInput.addEventListener("input", () => {
    autoResize();
    updateSendIcon();
  });
  messageInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      if (messageInput.value.trim() || pendingAttachment) sendMessage(messageInput.value);
    }
  });
  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    if (isListening && recognition) recognition.stop();
    if (messageInput.value.trim() || pendingAttachment) {
      sendMessage(messageInput.value);
    } else {
      toggleVoiceInput();
    }
  });

  // Photos modal
  closePhotosModalBtn.addEventListener("click", () => (photosModal.hidden = true));
  photosModal.addEventListener("click", (e) => { if (e.target === photosModal) photosModal.hidden = true; });
  modalCameraBtn.addEventListener("click", () => { photosModal.hidden = true; openCameraModal(); });
  modalUploadBtn.addEventListener("click", () => { photosModal.hidden = true; photoFileInput.click(); });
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
    photoSearchTimer = setTimeout(() => fetchPhotos(photoSearchInput.value.trim(), photoFilterSource), 180);
  });

  // Explore modal
  closeExploreBtn.addEventListener("click", () => (exploreModal.hidden = true));
  exploreModal.addEventListener("click", (e) => { if (e.target === exploreModal) exploreModal.hidden = true; });
  exploreGrid.addEventListener("click", (e) => {
    const item = e.target.closest(".explore-item");
    if (!item) return;
    exploreModal.hidden = true;
    sendMessage(item.getAttribute("data-prompt") || "");
  });

  // Camera modal
  closeCameraBtn.addEventListener("click", closeCameraModal);
  cameraModal.addEventListener("click", (e) => { if (e.target === cameraModal) closeCameraModal(); });
  switchCameraBtn.addEventListener("click", () => {
    facingMode = facingMode === "environment" ? "user" : "environment";
    startCamera();
  });
  snapPhotoBtn.addEventListener("click", snapPhoto);
  retakeBtn.addEventListener("click", startCamera);
  usePhotoBtn.addEventListener("click", () => {
    if (capturedDataUrl) {
      setAttachment({ dataUrl: capturedDataUrl, filename: `camera-${Date.now().toString().slice(-6)}.jpg`, source: "camera" });
    }
    closeCameraModal();
  });
  fallbackUploadBtn.addEventListener("click", () => { closeCameraModal(); photoFileInput.click(); });
  if (nativeCamBtn && nativeCameraInput) {
    nativeCamBtn.addEventListener("click", () => { closeCameraModal(); nativeCameraInput.click(); });
    nativeCameraInput.addEventListener("change", (e) => {
      const f = e.target.files?.[0];
      if (f) handleFileSelected(f, "camera");
      e.target.value = "";
    });
  }

  // Lightbox
  closeLightboxBtn.addEventListener("click", () => (lightboxModal.hidden = true));
  lightboxModal.addEventListener("click", (e) => { if (e.target === lightboxModal) lightboxModal.hidden = true; });
  askAboutPhotoBtn.addEventListener("click", () => {
    if (!lightboxPhoto) return;
    lightboxModal.hidden = true;
    photosModal.hidden = true;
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
    openPhotosModal();
  });
  deletePhotoBtn.addEventListener("click", async () => {
    if (!lightboxPhoto || !confirm("Delete this photo?")) return;
    const r = await apiFetch(`/api/photos/${encodeURIComponent(lightboxPhoto.id)}`, { method: "DELETE" });
    if (r.ok) {
      lightboxModal.hidden = true;
      fetchPhotos(photoSearchInput.value.trim(), photoFilterSource);
      showToast("Photo deleted");
    }
  });

  // Settings & Rename
  closeSettingsBtn.addEventListener("click", () => (settingsModal.hidden = true));
  settingsModal.addEventListener("click", (e) => { if (e.target === settingsModal) settingsModal.hidden = true; });
  settingsThemeBtn.addEventListener("click", toggleTheme);
  inspectorToggle.addEventListener("change", () => messagesEl.classList.toggle("hide-pipeline", !inspectorToggle.checked));
  exportBtn.addEventListener("click", () => {
    if (!activeConversation || !activeMessages.length) return showToast("Nothing to export");
    const lines = [`# ${activeConversation.title}`, ""];
    for (const m of activeMessages) lines.push(`### ${m.role === "user" ? (currentUser?.name || "You") : "INIX AI"}`, m.content, "");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" }));
    a.download = `inix-${Date.now()}.md`;
    a.click();
    showToast("Exported Markdown");
  });
  clearAllBtn.addEventListener("click", async () => {
    if (!confirm("Delete ALL chats permanently?")) return;
    const r = await apiFetch("/api/conversations", { method: "DELETE" });
    if (r.ok) {
      settingsModal.hidden = true;
      startNewChat();
      fetchConversations();
      showToast("All chats deleted");
    }
  });
  logoutBtn.addEventListener("click", async () => {
    await fetch(`${API_BASE}/api/auth/logout`, { method: "POST", credentials: "include", headers: authHeaders() }).catch(() => {});
    localStorage.removeItem("inix_token");
    window.location.replace("login.html");
  });

  closeRenameBtn.addEventListener("click", () => (renameModal.hidden = true));
  cancelRenameBtn.addEventListener("click", () => (renameModal.hidden = true));
  renameForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const title = renameInput.value.trim();
    if (!renamingConvId || !title) return;
    const r = await apiFetch(`/api/conversations/${encodeURIComponent(renamingConvId)}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title }),
    });
    if (r.ok) {
      const data = await r.json();
      if (activeConversation?.id === renamingConvId) activeConversation = data.conversation;
      renameModal.hidden = true;
      fetchConversations(searchInput.value.trim());
      showToast("Renamed");
    }
  });

  searchInput.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => fetchConversations(searchInput.value.trim()), 180);
  });

  retryHealthBtn.addEventListener("click", bootstrap);

  // ===== Mobile Keyboard-Safe Viewport =====
  function syncViewportHeight() {
    const h = window.visualViewport ? window.visualViewport.height : window.innerHeight;
    document.documentElement.style.setProperty("--vvh", `${Math.round(h)}px`);
  }
  syncViewportHeight();
  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", () => {
      syncViewportHeight();
      if (!messagesEl.hidden) scrollToBottom();
    });
  } else {
    window.addEventListener("resize", syncViewportHeight);
  }

  // ===== Mobile Edge-Swipe Gesture for Drawer =====
  let touchStartX = 0;
  let touchStartY = 0;
  let touchMode = null;
  document.addEventListener("touchstart", (e) => {
    const t = e.touches[0];
    if (!t) return;
    touchStartX = t.clientX;
    touchStartY = t.clientY;
    if (sidebar.classList.contains("open")) {
      touchMode = "close";
    } else if (t.clientX <= 28) {
      touchMode = "open";
    } else {
      touchMode = null;
    }
  }, { passive: true });

  document.addEventListener("touchend", (e) => {
    if (!touchMode) return;
    const t = e.changedTouches[0];
    if (!t) return;
    const dx = t.clientX - touchStartX;
    const dy = Math.abs(t.clientY - touchStartY);
    if (dy < 60) {
      if (touchMode === "open" && dx > 55) setDrawerOpen(true);
      if (touchMode === "close" && dx < -55) setDrawerOpen(false);
    }
    touchMode = null;
  }, { passive: true });

  // ===== PWA Service Worker & Install Prompt =====
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }

  let deferredInstallPrompt = null;
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    if (installSettingRow) installSettingRow.hidden = false;
    if (installBanner && localStorage.getItem("inix_install_dismissed") !== "1") {
      installBanner.hidden = false;
    }
  });

  async function triggerInstall() {
    if (!deferredInstallPrompt) return;
    deferredInstallPrompt.prompt();
    const res = await deferredInstallPrompt.userChoice.catch(() => ({}));
    deferredInstallPrompt = null;
    if (installBanner) installBanner.hidden = true;
    if (installSettingRow) installSettingRow.hidden = true;
    if (res.outcome === "accepted") showToast("Installed INIX AI!");
  }

  if (installAppBtn) installAppBtn.addEventListener("click", triggerInstall);
  if (settingsInstallBtn) settingsInstallBtn.addEventListener("click", triggerInstall);
  if (dismissInstallBtn) {
    dismissInstallBtn.addEventListener("click", () => {
      if (installBanner) installBanner.hidden = true;
      localStorage.setItem("inix_install_dismissed", "1");
    });
  }

  window.addEventListener("appinstalled", () => {
    if (installBanner) installBanner.hidden = true;
    if (installSettingRow) installSettingRow.hidden = true;
    showToast("INIX AI added to Home Screen");
  });

  updateSendIcon();
  bootstrap();
})();
