(() => {
  "use strict";

  const API_ORIGIN =
    window.location.protocol.startsWith("http") && window.location.port !== "5500"
      ? window.location.origin
      : "http://127.0.0.1:8001";

  const themeBtn = document.getElementById("themeBtn");
  const statKeys = document.getElementById("statKeys");
  const statReqs = document.getElementById("statReqs");
  const statTokens = document.getElementById("statTokens");
  const baseUrlLabel = document.getElementById("baseUrlLabel");

  const createKeyForm = document.getElementById("createKeyForm");
  const keyNameInput = document.getElementById("keyNameInput");
  const newKeyBox = document.getElementById("newKeyBox");
  const newKeyValue = document.getElementById("newKeyValue");
  const copyNewKeyBtn = document.getElementById("copyNewKeyBtn");
  const keysList = document.getElementById("keysList");

  const pgFormat = document.getElementById("pgFormat");
  const pgModel = document.getElementById("pgModel");
  const pgApiKey = document.getElementById("pgApiKey");
  const pgPrompt = document.getElementById("pgPrompt");
  const runPlaygroundBtn = document.getElementById("runPlaygroundBtn");
  const pgLatency = document.getElementById("pgLatency");
  const pgOutput = document.getElementById("pgOutput");

  const snippetCode = document.getElementById("snippetCode");
  const copySnippetBtn = document.getElementById("copySnippetBtn");
  const usageBody = document.getElementById("usageBody");
  const toastEl = document.getElementById("toast");

  baseUrlLabel.textContent = `${API_ORIGIN}/v1`;
  let activeLang = "curl";

  function applyTheme(t) {
    const mode = t === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", mode);
    localStorage.setItem("inix_theme", mode);
    themeBtn.textContent = mode === "light" ? "Black" : "White";
  }
  applyTheme(localStorage.getItem("inix_theme") || "light");
  themeBtn.addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    applyTheme(cur === "light" ? "dark" : "light");
  });

  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.hidden = false;
    setTimeout(() => (toastEl.hidden = true), 2400);
  }

  function authHeaders(extra = {}) {
    const h = { ...extra };
    const tok = localStorage.getItem("inix_token");
    if (tok) h.Authorization = `Bearer ${tok}`;
    return h;
  }

  async function apiFetch(path, opts = {}) {
    const res = await fetch(`${API_ORIGIN}${path}`, {
      ...opts,
      credentials: "include",
      headers: authHeaders(opts.headers || {}),
    });
    if (res.status === 401) {
      window.location.replace("login.html");
      throw new Error("Unauthorized");
    }
    return res;
  }

  function renderSnippets() {
    const key = pgApiKey.value.trim() || "inix-sk-YOUR_API_KEY";
    const snippets = {
      curl: `curl ${API_ORIGIN}/v1/chat/completions \\
  -H "Authorization: Bearer ${key}" \\
  -H "Content-Type: application/json" \\
  -d '{
    "model": "inix-pro-1",
    "messages": [{"role": "user", "content": "Hey! Tell me a fun fact."}]
  }'`,
      python: `from openai import OpenAI

client = OpenAI(
    api_key="${key}",
    base_url="${API_ORIGIN}/v1"
)

resp = client.chat.completions.create(
    model="inix-pro-1",
    messages=[{"role": "user", "content": "Hey! Tell me a fun fact."}]
)
print(resp.choices[0].message.content)`,
      js: `const res = await fetch("${API_ORIGIN}/v1/chat/completions", {
  method: "POST",
  headers: {
    "Authorization": "Bearer ${key}",
    "Content-Type": "application/json"
  },
  body: JSON.stringify({
    model: "inix-pro-1",
    messages: [{ role: "user", content: "Hey! Tell me a fun fact." }]
  })
});
const data = await res.json();
console.log(data.choices[0].message.content);`,
      gemini: `curl "${API_ORIGIN}/v1beta/models/inix-pro-1:generateContent?key=${key}" \\
  -H "Content-Type: application/json" \\
  -d '{
    "contents": [{
      "role": "user",
      "parts": [{"text": "Hey! Tell me a fun fact."}]
    }]
  }'`,
    };
    snippetCode.textContent = snippets[activeLang] || snippets.curl;
  }

  async function loadKeysAndUsage() {
    try {
      const [kRes, uRes] = await Promise.all([
        apiFetch("/api/developer/keys"),
        apiFetch("/api/developer/usage"),
      ]);
      if (kRes.ok) {
        const kd = await kRes.json();
        renderKeys(kd.keys || []);
      }
      if (uRes.ok) {
        const ud = await uRes.json();
        statKeys.textContent = String(ud.active_keys ?? 0);
        statReqs.textContent = String(ud.total_requests ?? 0);
        statTokens.textContent = String(ud.total_tokens ?? 0);
        renderUsage(ud.recent || []);
      }
    } catch (_err) {
      // redirect handled
    }
  }

  function renderKeys(keys) {
    keysList.replaceChildren();
    if (!keys.length) {
      const e = document.createElement("div");
      e.className = "empty";
      e.textContent = "No API keys yet. Create one above to get started.";
      keysList.appendChild(e);
      return;
    }
    for (const k of keys) {
      const row = document.createElement("div");
      row.className = "key-item";
      const left = document.createElement("div");
      const title = document.createElement("strong");
      title.textContent = k.name;
      const meta = document.createElement("span");
      meta.className = "key-meta";
      meta.textContent = `${k.prefix} · ${k.requests_count} reqs · ${k.tokens_count} tokens`;
      left.append(title, meta);

      const del = document.createElement("button");
      del.type = "button";
      del.className = "danger-btn";
      del.textContent = "Revoke";
      del.addEventListener("click", async () => {
        if (!confirm(`Revoke key "${k.name}"?`)) return;
        const r = await apiFetch(`/api/developer/keys/${encodeURIComponent(k.id)}`, { method: "DELETE" });
        if (r.ok) {
          showToast("API key revoked");
          loadKeysAndUsage();
        }
      });

      row.append(left, del);
      keysList.appendChild(row);
    }
  }

  function renderUsage(recent) {
    usageBody.replaceChildren();
    if (!recent.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 5;
      td.className = "empty";
      td.textContent = "No API calls yet.";
      tr.appendChild(td);
      usageBody.appendChild(tr);
      return;
    }
    for (const r of recent) {
      const tr = document.createElement("tr");
      const vals = [
        r.endpoint,
        r.model,
        String(r.total_tokens ?? 0),
        `${r.latency_ms ?? 0} ms`,
        r.created_at ? new Date(r.created_at).toLocaleString() : "—",
      ];
      for (const v of vals) {
        const td = document.createElement("td");
        td.textContent = v;
        tr.appendChild(td);
      }
      usageBody.appendChild(tr);
    }
  }

  createKeyForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = keyNameInput.value.trim();
    if (!name) return;
    const res = await apiFetch("/api/developer/keys", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) return showToast(data.detail || "Could not create key");
    newKeyValue.textContent = data.api_key;
    newKeyBox.hidden = false;
    pgApiKey.value = data.api_key;
    keyNameInput.value = "";
    renderSnippets();
    loadKeysAndUsage();
    showToast("API key created");
  });

  copyNewKeyBtn.addEventListener("click", async () => {
    await navigator.clipboard.writeText(newKeyValue.textContent).catch(() => {});
    showToast("Copied API key");
  });

  pgApiKey.addEventListener("input", renderSnippets);

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      activeLang = btn.getAttribute("data-lang") || "curl";
      renderSnippets();
    });
  });

  copySnippetBtn.addEventListener("click", async () => {
    await navigator.clipboard.writeText(snippetCode.textContent).catch(() => {});
    showToast("Copied snippet");
  });

  runPlaygroundBtn.addEventListener("click", async () => {
    const key = pgApiKey.value.trim();
    const prompt = pgPrompt.value.trim();
    const fmt = pgFormat.value;
    const model = pgModel.value;
    if (!key) return showToast("Paste or create an API key first");
    if (!prompt) return showToast("Enter a prompt");

    let url = `${API_ORIGIN}/v1/chat/completions`;
    let headers = { "Content-Type": "application/json", Authorization: `Bearer ${key}` };
    let body = { model, messages: [{ role: "user", content: prompt }] };

    if (fmt === "gemini") {
      url = `${API_ORIGIN}/v1beta/models/${model}:generateContent`;
      headers = { "Content-Type": "application/json", "x-goog-api-key": key };
      body = { contents: [{ role: "user", parts: [{ text: prompt }] }] };
    } else if (fmt === "embeddings") {
      url = `${API_ORIGIN}/v1/embeddings`;
      body = { model: "inix-pytorch-cpu", input: prompt };
    }

    runPlaygroundBtn.disabled = true;
    pgOutput.textContent = "Calling API...";
    pgLatency.textContent = "";
    const t0 = performance.now();
    try {
      const res = await fetch(url, { method: "POST", headers, body: JSON.stringify(body) });
      const data = await res.json().catch(() => ({}));
      const ms = Math.round(performance.now() - t0);
      pgLatency.textContent = `HTTP ${res.status} · ${ms} ms`;
      pgOutput.textContent = JSON.stringify(data, null, 2);
      loadKeysAndUsage();
    } catch (err) {
      pgOutput.textContent = `Network error: ${err.message}`;
    } finally {
      runPlaygroundBtn.disabled = false;
    }
  });

  renderSnippets();
  loadKeysAndUsage();
})();
