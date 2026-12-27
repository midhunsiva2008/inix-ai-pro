(() => {
  "use strict";

  const API_BASE =
    window.location.protocol.startsWith("http") && window.location.port !== "5500"
      ? window.location.origin
      : "http://127.0.0.1:8000";

  const tabLogin = document.getElementById("tabLogin");
  const tabRegister = document.getElementById("tabRegister");
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");
  const authHeading = document.getElementById("authHeading");
  const authSubheading = document.getElementById("authSubheading");
  const authError = document.getElementById("authError");
  const authSuccess = document.getElementById("authSuccess");

  const loginEmail = document.getElementById("loginEmail");
  const loginPassword = document.getElementById("loginPassword");
  const loginSubmit = document.getElementById("loginSubmit");

  const regName = document.getElementById("regName");
  const regEmail = document.getElementById("regEmail");
  const regPassword = document.getElementById("regPassword");
  const regConfirm = document.getElementById("regConfirm");
  const registerSubmit = document.getElementById("registerSubmit");
  const strengthFill = document.getElementById("strengthFill");
  const strengthLabel = document.getElementById("strengthLabel");

  const statusDot = document.getElementById("systemStatusDot");
  const statusTitle = document.getElementById("systemStatusTitle");
  const statusDetail = document.getElementById("systemStatusDetail");

  function clearAlerts() {
    authError.hidden = true;
    authError.textContent = "";
    authSuccess.hidden = true;
    authSuccess.textContent = "";
  }

  function showError(msg) {
    authSuccess.hidden = true;
    authError.textContent = msg;
    authError.hidden = false;
  }

  function showSuccess(msg) {
    authError.hidden = true;
    authSuccess.textContent = msg;
    authSuccess.hidden = false;
  }

  function setLoading(button, loading, idleLabel) {
    button.disabled = loading;
    const textEl = button.querySelector(".btn-text");
    const spinnerEl = button.querySelector(".spinner");
    if (textEl) textEl.textContent = loading ? "Please wait..." : idleLabel;
    if (spinnerEl) spinnerEl.hidden = !loading;
  }

  function switchTab(mode) {
    clearAlerts();
    const isLogin = mode === "login";
    tabLogin.classList.toggle("active", isLogin);
    tabRegister.classList.toggle("active", !isLogin);
    tabLogin.setAttribute("aria-selected", String(isLogin));
    tabRegister.setAttribute("aria-selected", String(!isLogin));
    loginForm.hidden = !isLogin;
    registerForm.hidden = isLogin;

    if (isLogin) {
      authHeading.textContent = "Welcome back";
      authSubheading.textContent = "Sign in to access your saved conversations.";
      loginEmail.focus();
    } else {
      authHeading.textContent = "Create your account";
      authSubheading.textContent = "Save chats privately with MongoDB persistence.";
      regName.focus();
    }
  }

  function updatePasswordStrength(pw) {
    let score = 0;
    if (pw.length >= 8) score += 1;
    if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) score += 1;
    if (/\d/.test(pw)) score += 1;
    if (/[^A-Za-z0-9]/.test(pw)) score += 1;

    if (!pw) {
      strengthFill.style.width = "0%";
      strengthLabel.textContent = "Use 8+ characters with letters and numbers.";
      return;
    }

    const levels = [
      { width: "25%", color: "#ef4444", label: "Weak password" },
      { width: "50%", color: "#f59e0b", label: "Fair password" },
      { width: "75%", color: "#3b82f6", label: "Good password" },
      { width: "100%", color: "#22c55e", label: "Strong password" },
    ];
    const lvl = levels[Math.max(0, score - 1)];
    strengthFill.style.width = lvl.width;
    strengthFill.style.background = lvl.color;
    strengthLabel.textContent = lvl.label;
  }

  async function checkExistingSession() {
    try {
      const res = await fetch(`${API_BASE}/api/auth/me`, {
        method: "GET",
        credentials: "include",
      });
      if (res.ok) {
        window.location.replace("./");
      }
    } catch (_err) {
      // Backend may be waking up; stay on login page.
    }
  }

  async function checkHealth() {
    try {
      const res = await fetch(`${API_BASE}/health`);
      if (!res.ok) throw new Error("Health check failed");
      const data = await res.json();
      const db = data.database || {};
      const dbLabel =
        db.backend === "mongodb_atlas"
          ? db.connected
            ? `MongoDB Atlas (${db.db_name})`
            : db.mongodb_configured
              ? "MongoDB Atlas disconnected"
              : "MongoDB Atlas not configured"
          : db.backend === "mongodb"
            ? db.connected
              ? `MongoDB (${db.db_name})`
              : "MongoDB not configured"
            : "Database unavailable";

      statusDot.dataset.state = data.status === "healthy" && db.connected ? "online" : "offline";
      statusTitle.textContent =
        data.status === "healthy"
          ? db.connected
            ? "INIX AI Pro & Atlas Online"
            : "MongoDB Atlas Setup Needed"
          : "Service Degraded";
      statusDetail.textContent = db.connected
        ? `${dbLabel} · ${data.metadata?.params?.toLocaleString() || "—"} params`
        : db.error || dbLabel;
    } catch (_err) {
      statusDot.dataset.state = "offline";
      statusTitle.textContent = "Backend unreachable";
      statusDetail.textContent = `Cannot reach ${API_BASE}`;
    }
  }

  tabLogin.addEventListener("click", () => switchTab("login"));
  tabRegister.addEventListener("click", () => switchTab("register"));

  document.querySelectorAll(".toggle-pw").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-target");
      const input = document.getElementById(targetId);
      if (!input) return;
      const show = input.type === "password";
      input.type = show ? "text" : "password";
      btn.textContent = show ? "Hide" : "Show";
      btn.setAttribute("aria-label", show ? "Hide password" : "Show password");
    });
  });

  regPassword.addEventListener("input", () => {
    updatePasswordStrength(regPassword.value);
  });

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearAlerts();

    const email = loginEmail.value.trim();
    const password = loginPassword.value;
    if (!email || !password) {
      showError("Please enter your email and password.");
      return;
    }

    setLoading(loginSubmit, true, "Sign In");
    try {
      const res = await fetch(`${API_BASE}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email, password }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showError(typeof data.detail === "string" ? data.detail : "Sign in failed.");
        return;
      }
      if (data.token) {
        localStorage.setItem("inix_token", data.token);
      }
      showSuccess("Signed in! Opening workspace...");
      window.location.replace("./");
    } catch (_err) {
      showError("Connection error. Make sure the INIX AI server is running.");
    } finally {
      setLoading(loginSubmit, false, "Sign In");
    }
  });

  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearAlerts();

    const name = regName.value.trim();
    const email = regEmail.value.trim();
    const password = regPassword.value;
    const confirm = regConfirm.value;

    if (name.length < 2) {
      showError("Please enter your full name (at least 2 characters).");
      return;
    }
    if (!email) {
      showError("Please enter a valid email address.");
      return;
    }
    if (password.length < 8) {
      showError("Password must be at least 8 characters long.");
      return;
    }
    if (password !== confirm) {
      showError("Passwords do not match.");
      return;
    }

    setLoading(registerSubmit, true, "Create Account");
    try {
      const res = await fetch(`${API_BASE}/api/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ name, email, password }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        showError(typeof data.detail === "string" ? data.detail : "Account creation failed.");
        return;
      }
      if (data.token) {
        localStorage.setItem("inix_token", data.token);
      }
      showSuccess("Account created! Launching INIX AI...");
      window.location.replace("./");
    } catch (_err) {
      showError("Connection error. Make sure the INIX AI server is running.");
    } finally {
      setLoading(registerSubmit, false, "Create Account");
    }
  });

  // Init
  const authThemeToggle = document.getElementById("authThemeToggle");
  function applyAuthTheme(theme) {
    const mode = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", mode);
    localStorage.setItem("inix_theme", mode);
    if (authThemeToggle) {
      authThemeToggle.textContent = mode === "dark" ? "White mode" : "Black mode";
    }
  }
  applyAuthTheme(localStorage.getItem("inix_theme") || "light");
  if (authThemeToggle) {
    authThemeToggle.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
      applyAuthTheme(current === "dark" ? "light" : "dark");
    });
  }

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("./sw.js").catch(() => {});
  }

  const params = new URLSearchParams(window.location.search);
  if (params.get("mode") === "register") {
    switchTab("register");
  }
  checkHealth();
  checkExistingSession();
})();
