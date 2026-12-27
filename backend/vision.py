"""Local image analysis, resizing, thumbnailing, and multi-provider Vision/LLM clients for INIX AI Pro."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

try:
    from PIL import Image, ImageOps, ImageStat

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

MAX_UPLOAD_BYTES = 8 * 1024 * 1024  # 8 MB raw image input limit
MAX_STORED_DIM = 960
THUMB_DIM = 280

LANGUAGE_NAMES: dict[str, str] = {
    "en-US": "English",
    "en-IN": "English (India)",
    "ta-IN": "Tamil (தமிழ்)",
    "hi-IN": "Hindi (हिन्दी)",
    "te-IN": "Telugu (తెలుగు)",
    "ml-IN": "Malayalam (മലയാളം)",
    "kn-IN": "Kannada (ಕನ್ನಡ)",
    "es-ES": "Spanish (Español)",
    "fr-FR": "French (Français)",
    "de-DE": "German (Deutsch)",
    "ar-SA": "Arabic (العربية)",
    "ja-JP": "Japanese (日本語)",
}

COLOR_PALETTE: list[tuple[str, tuple[int, int, int]]] = [
    ("black", (18, 18, 22)),
    ("charcoal", (54, 57, 63)),
    ("gray", (130, 134, 142)),
    ("silver", (190, 194, 200)),
    ("white", (245, 245, 242)),
    ("cream", (242, 232, 209)),
    ("red", (210, 48, 48)),
    ("crimson", (152, 26, 46)),
    ("terracotta", (214, 114, 82)),
    ("orange", (238, 132, 42)),
    ("amber", (234, 179, 8)),
    ("yellow", (245, 218, 66)),
    ("olive", (118, 128, 62)),
    ("green", (46, 160, 88)),
    ("emerald", (16, 145, 112)),
    ("teal", (20, 148, 160)),
    ("cyan", (56, 189, 212)),
    ("sky blue", (96, 165, 250)),
    ("blue", (37, 99, 235)),
    ("navy", (26, 46, 96)),
    ("indigo", (79, 70, 229)),
    ("purple", (126, 68, 206)),
    ("lavender", (182, 162, 232)),
    ("pink", (236, 114, 164)),
    ("brown", (124, 78, 48)),
    ("beige", (214, 190, 152)),
]


def _closest_color_name(rgb: tuple[int, int, int]) -> str:
    r, g, b = rgb
    best_name = "neutral"
    best_dist = float("inf")
    for name, (cr, cg, cb) in COLOR_PALETTE:
        dist = math.sqrt(2 * (r - cr) ** 2 + 4 * (g - cg) ** 2 + 3 * (b - cb) ** 2)
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def parse_data_url(data_url: str) -> tuple[bytes, str]:
    raw = data_url.strip()
    if raw.startswith("data:"):
        match = re.match(r"^data:(image/[a-zA-Z0-9.+-]+);base64,(.+)$", raw, flags=re.DOTALL)
        if not match:
            raise ValueError("Unsupported image format. Please use JPEG, PNG, or WebP.")
        mime_type = match.group(1).lower()
        b64_payload = match.group(2)
    else:
        mime_type = "image/jpeg"
        b64_payload = raw

    if mime_type not in {"image/jpeg", "image/jpg", "image/png", "image/webp", "image/gif"}:
        raise ValueError("Unsupported image type. Allowed: JPEG, PNG, WebP, GIF.")

    try:
        image_bytes = base64.b64decode(b64_payload, validate=False)
    except Exception as exc:
        raise ValueError("Invalid base64 image data.") from exc

    if not image_bytes:
        raise ValueError("Empty image payload.")
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Image is too large (max 8 MB).")

    return image_bytes, ("image/jpeg" if mime_type == "image/jpg" else mime_type)


def PathStem(filename: str) -> str:
    base = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    return base.rsplit(".", 1)[0] if "." in base else base


def analyze_and_prepare_photo(
    data_url: str,
    filename: str = "photo.jpg",
    source: str = "upload",
    user_note: str = "",
) -> dict[str, Any]:
    if not PIL_AVAILABLE:
        raise RuntimeError("Pillow is not installed. Run: pip install Pillow")

    raw_bytes, _ = parse_data_url(data_url)
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img = ImageOps.exif_transpose(img)
    except Exception as exc:
        raise ValueError("Could not decode image file.") from exc

    orig_w, orig_h = img.size
    if img.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", img.size, (20, 20, 20))
        rgba = img.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        img = bg
    else:
        img = img.convert("RGB")

    display_img = img.copy()
    display_img.thumbnail((MAX_STORED_DIM, MAX_STORED_DIM), Image.Resampling.LANCZOS)
    disp_buf = io.BytesIO()
    display_img.save(disp_buf, format="JPEG", quality=82, optimize=True)
    disp_bytes = disp_buf.getvalue()
    image_data_url = "data:image/jpeg;base64," + base64.b64encode(disp_bytes).decode("ascii")

    thumb_img = img.copy()
    thumb_img.thumbnail((THUMB_DIM, THUMB_DIM), Image.Resampling.LANCZOS)
    thumb_buf = io.BytesIO()
    thumb_img.save(thumb_buf, format="JPEG", quality=76, optimize=True)
    thumb_bytes = thumb_buf.getvalue()
    thumb_data_url = "data:image/jpeg;base64," + base64.b64encode(thumb_bytes).decode("ascii")

    small = img.copy()
    small.thumbnail((96, 96), Image.Resampling.BILINEAR)
    gray = small.convert("L")
    mean_brightness = float(ImageStat.Stat(gray).mean[0])
    contrast_std = float(ImageStat.Stat(gray).stddev[0])

    if mean_brightness >= 175:
        lighting = "bright"
    elif mean_brightness >= 105:
        lighting = "balanced"
    else:
        lighting = "dark"

    contrast = "high contrast" if contrast_std >= 62 else "soft contrast" if contrast_std < 35 else "medium contrast"
    r_mean, _, b_mean = ImageStat.Stat(small).mean[:3]
    tone = "warm" if r_mean - b_mean > 18 else "cool" if b_mean - r_mean > 18 else "neutral"

    quantized = small.quantize(colors=6, method=Image.Quantize.MEDIANCUT)
    palette = quantized.getpalette() or []
    color_counts = quantized.getcolors(maxcolors=96 * 96) or []
    color_counts.sort(reverse=True, key=lambda x: x[0])

    dominant_colors: list[dict[str, str]] = []
    seen_names: set[str] = set()
    for _, idx in color_counts:
        if len(dominant_colors) >= 4:
            break
        base = idx * 3
        if base + 2 >= len(palette):
            continue
        rgb = (int(palette[base]), int(palette[base + 1]), int(palette[base + 2]))
        name = _closest_color_name(rgb)
        if name in seen_names:
            continue
        seen_names.add(name)
        dominant_colors.append({"name": name, "hex": _rgb_to_hex(rgb)})

    if not dominant_colors:
        dominant_colors = [{"name": "neutral", "hex": "#808080"}]

    ratio = orig_w / max(orig_h, 1)
    orientation = "landscape" if ratio >= 1.2 else "portrait" if ratio <= 0.84 else "square"

    valid_source = source if source in {"camera", "upload", "generated"} else "upload"
    clean_name = re.sub(r"[^a-z0-9]+", " ", PathStem(filename).lower()).strip()
    tags: list[str] = [orientation, lighting, tone, valid_source]
    for c in dominant_colors:
        tags.append(c["name"])
    if contrast == "high contrast":
        tags.append("high-contrast")
    if valid_source == "camera":
        tags.append("snapshot")
    if valid_source == "generated":
        tags.append("ai-art")
    for word in clean_name.split():
        if len(word) >= 3 and word not in {"img", "dsc", "pic", "image", "photo", "screenshot"}:
            tags.append(word)
    for word in re.findall(r"[a-z0-9]{3,}", user_note.lower()):
        if word not in {"the", "and", "this", "that", "what", "with", "from", "photo", "image"}:
            tags.append(word)

    unique_tags: list[str] = []
    for t in tags:
        if t not in unique_tags:
            unique_tags.append(t)

    color_names = [c["name"] for c in dominant_colors[:3]]
    color_phrase = ", ".join(color_names[:-1]) + f" and {color_names[-1]}" if len(color_names) > 1 else color_names[0]
    caption = (
        f"A {lighting}, {tone}-toned {orientation} {valid_source} featuring {color_phrase} tones "
        f"({orig_w}×{orig_h}, {contrast})."
    )

    return {
        "filename": filename[:120] or "photo.jpg",
        "source": valid_source,
        "mime_type": "image/jpeg",
        "width": orig_w,
        "height": orig_h,
        "file_size": len(disp_bytes),
        "orientation": orientation,
        "lighting": lighting,
        "tone": tone,
        "contrast": contrast,
        "brightness": round(mean_brightness, 1),
        "dominant_colors": dominant_colors,
        "tags": unique_tags[:24],
        "caption": caption,
        "sha256": sha256,
        "image_data_url": image_data_url,
        "thumb_data_url": thumb_data_url,
        "display_b64": base64.b64encode(disp_bytes).decode("ascii"),
    }


def _build_system_prompt(user_name: str | None = None, language: str = "en-US") -> str:
    lang_label = LANGUAGE_NAMES.get(language, language or "English")
    name_hint = f" The user's name is {user_name}." if user_name else ""
    lang_instruction = (
        f" Reply naturally in {lang_label} (unless the user explicitly writes in another language, in which case match their language)."
        if language and not language.startswith("en")
        else " If the user writes in another language (Tamil, Hindi, Tanglish, Spanish, etc.), reply naturally in that same language."
    )
    return (
        "You are INIX AI, a warm, intelligent, helpful conversational assistant like ChatGPT, Gemini, and Claude. "
        "Explain ideas clearly, answer everyday questions naturally, help with coding/study/writing, "
        "and when a photo is attached, explain clearly what is in the photo and answer any question about it."
        + name_hint
        + lang_instruction
    )


def call_gemini_chat(
    prompt: str,
    history: list[dict[str, Any]] | None = None,
    image_b64: str | None = None,
    image_mime: str = "image/jpeg",
    user_name: str | None = None,
    language: str = "en-US",
) -> tuple[str | None, str | None]:
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, None

    model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip() or "gemini-2.0-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"

    contents: list[dict[str, Any]] = []
    for msg in (history or [])[-10:]:
        role = "user" if msg.get("role") == "user" else "model"
        text = str(msg.get("content", "")).strip()
        if text:
            contents.append({"role": role, "parts": [{"text": text}]})

    current_parts: list[dict[str, Any]] = []
    if image_b64:
        current_parts.append({"inline_data": {"mime_type": image_mime, "data": image_b64}})
    current_parts.append({"text": prompt or "Explain this photo clearly in detail."})
    contents.append({"role": "user", "parts": current_parts})

    body = {
        "system_instruction": {"parts": [{"text": _build_system_prompt(user_name, language)}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.75, "maxOutputTokens": 700},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = data.get("candidates") or []
        if not candidates:
            return None, None
        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(str(p.get("text", "")) for p in parts).strip()
        return (text, f"gemini:{model}") if text else (None, None)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, KeyError):
        return None, None


def call_groq_chat(
    prompt: str,
    history: list[dict[str, Any]] | None = None,
    image_b64: str | None = None,
    image_mime: str = "image/jpeg",
    user_name: str | None = None,
    language: str = "en-US",
) -> tuple[str | None, str | None]:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return None, None

    model = (
        os.getenv("GROQ_VISION_MODEL", "llama-3.2-11b-vision-preview")
        if image_b64
        else os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    )
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": _build_system_prompt(user_name, language)}
    ]
    for msg in (history or [])[-10:]:
        role = "user" if msg.get("role") == "user" else "assistant"
        text = str(msg.get("content", "")).strip()
        if text:
            messages.append({"role": role, "content": text})

    if image_b64:
        messages.append(
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt or "Explain this photo clearly."},
                    {"type": "image_url", "image_url": {"url": f"data:{image_mime};base64,{image_b64}"}},
                ],
            }
        )
    else:
        messages.append({"role": "user", "content": prompt})

    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps({"model": model, "messages": messages, "temperature": 0.7, "max_tokens": 700}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = str(data["choices"][0]["message"]["content"]).strip()
        return (text, f"groq:{model}") if text else (None, None)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, KeyError, IndexError):
        return None, None


def call_free_pollinations_chat(
    prompt: str,
    history: list[dict[str, Any]] | None = None,
    image_b64: str | None = None,
    image_mime: str = "image/jpeg",
    user_name: str | None = None,
    language: str = "en-US",
) -> tuple[str | None, str | None]:
    """100% free, zero-API-key LLM (POST /openai -> GET fallback)."""
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": _build_system_prompt(user_name, language)}
    ]
    for msg in (history or [])[-8:]:
        role = "user" if msg.get("role") == "user" else "assistant"
        text = str(msg.get("content", "")).strip()
        if text:
            messages.append({"role": role, "content": text})

    if image_b64:
        messages.append(
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt or "Explain what is in this photo clearly."},
                    {"type": "image_url", "image_url": {"url": f"data:{image_mime};base64,{image_b64}"}},
                ],
            }
        )
    else:
        messages.append({"role": "user", "content": prompt})

    body = {"model": "openai", "messages": messages, "temperature": 0.6}
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (compatible; INIX-AI-Pro/2.0)",
    }
    for attempt in range(2):
        req = urllib.request.Request(
            "https://text.pollinations.ai/openai",
            data=json.dumps(body).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=22) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = str(data["choices"][0]["message"]["content"]).strip()
            if text and len(text) >= 1:
                return text, "pollinations:openai"
        except Exception:
            if attempt == 0:
                time.sleep(0.8)

    # Lightweight GET fallback for text-only questions (frequently bypasses POST limits)
    if not image_b64 and prompt.strip():
        lang_label = LANGUAGE_NAMES.get(language, "English")
        full_q = (
            f"Answer directly and concisely in {lang_label}: {prompt}"
            if language and not language.startswith("en")
            else f"Answer directly and concisely: {prompt}"
        )
        encoded = urllib.parse.quote(full_q[:500], safe="")
        try:
            req = urllib.request.Request(
                f"https://text.pollinations.ai/{encoded}",
                headers={"User-Agent": "Mozilla/5.0 (compatible; INIX-AI-Pro/2.0)"},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=18) as resp:
                text = resp.read().decode("utf-8", errors="ignore").strip()
            if text and "rate limit" not in text.lower() and "429" not in text[:20] and not text.startswith("<!"):
                return text, "pollinations:get"
        except Exception:
            pass

    return None, None


def call_wikipedia_answer(prompt: str, language: str = "en-US") -> tuple[str | None, str | None]:
    """Direct factual answer lookup via Wikipedia REST API (works reliably on Render, zero key)."""
    q = re.sub(
        r"^(?:what is|what's|whats|who is|who was|where is|when was|tell me about|explain|define|meaning of)\s+(?:a|an|the)?\s*",
        "",
        prompt.strip(),
        flags=re.IGNORECASE,
    ).strip(" ?!.")
    if len(q) < 2 or len(q) > 100:
        return None, None

    lang_code = (language.split("-")[0].lower() if language else "en") or "en"
    if lang_code not in {"en", "ta", "hi", "te", "ml", "kn", "es", "fr", "de", "ar", "ja"}:
        lang_code = "en"

    try:
        search_url = (
            f"https://{lang_code}.wikipedia.org/w/api.php"
            f"?action=opensearch&search={urllib.parse.quote(q)}&limit=1&namespace=0&format=json"
        )
        req = urllib.request.Request(search_url, headers={"User-Agent": "INIX-AI-Pro/2.0 (educational)"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        titles = data[1] if isinstance(data, list) and len(data) > 1 else []
        if not titles and lang_code != "en":
            search_url = (
                f"https://en.wikipedia.org/w/api.php"
                f"?action=opensearch&search={urllib.parse.quote(q)}&limit=1&namespace=0&format=json"
            )
            req = urllib.request.Request(search_url, headers={"User-Agent": "INIX-AI-Pro/2.0 (educational)"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            titles = data[1] if isinstance(data, list) and len(data) > 1 else []
            lang_code = "en"

        if not titles:
            return None, None

        title = titles[0]
        sum_url = f"https://{lang_code}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title.replace(' ', '_'))}"
        req = urllib.request.Request(sum_url, headers={"User-Agent": "INIX-AI-Pro/2.0 (educational)"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            summary = json.loads(resp.read().decode("utf-8"))
        extract = str(summary.get("extract", "")).strip()
        if extract:
            # Keep it crisp (first 2-3 sentences)
            sentences = re.split(r"(?<=[.!?])\s+", extract)
            short = " ".join(sentences[:3]).strip()
            return short, f"wikipedia:{lang_code}"
    except Exception:
        pass
    return None, None


def call_duckduckgo_instant(prompt: str) -> tuple[str | None, str | None]:
    """Fallback instant factual answer via DuckDuckGo Instant Answer JSON API."""
    try:
        url = f"https://api.duckduckgo.com/?q={urllib.parse.quote(prompt.strip())}&format=json&no_html=1&skip_disambig=1"
        req = urllib.request.Request(url, headers={"User-Agent": "INIX-AI-Pro/2.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for field in ("Answer", "AbstractText", "Definition"):
            val = str(data.get(field, "")).strip()
            if val:
                return val, "duckduckgo:instant"
    except Exception:
        pass
    return None, None


def probe_ai_providers() -> dict[str, Any]:
    """Safe diagnostic check of reachable AI providers (never reveals keys)."""
    result: dict[str, Any] = {
        "gemini_key_set": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "groq_key_set": bool(os.getenv("GROQ_API_KEY", "").strip()),
    }
    # Test Pollinations POST
    try:
        req = urllib.request.Request(
            "https://text.pollinations.ai/openai",
            data=json.dumps({"model": "openai", "messages": [{"role": "user", "content": "Say OK"}]}).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (compatible; INIX-AI-Pro/2.0)"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            result["pollinations_post"] = f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        result["pollinations_post"] = f"HTTP {exc.code}"
    except Exception as exc:
        result["pollinations_post"] = type(exc).__name__

    # Test Pollinations GET
    try:
        req = urllib.request.Request(
            "https://text.pollinations.ai/Say%20OK",
            headers={"User-Agent": "Mozilla/5.0 (compatible; INIX-AI-Pro/2.0)"},
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            result["pollinations_get"] = f"HTTP {resp.status}: {resp.read().decode('utf-8', 'ignore').strip()[:30]}"
    except urllib.error.HTTPError as exc:
        result["pollinations_get"] = f"HTTP {exc.code}"
    except Exception as exc:
        result["pollinations_get"] = type(exc).__name__

    # Test Wikipedia
    wiki_text, wiki_mode = call_wikipedia_answer("France", "en-US")
    result["wikipedia"] = f"OK ({wiki_mode})" if wiki_text else "FAIL"
    return result


def call_best_llm(
    prompt: str,
    history: list[dict[str, Any]] | None = None,
    image_b64: str | None = None,
    image_mime: str = "image/jpeg",
    user_name: str | None = None,
    language: str = "en-US",
) -> tuple[str | None, str | None]:
    """Try Gemini -> Groq -> Free Pollinations LLM in order."""
    for fn in (call_gemini_chat, call_groq_chat, call_free_pollinations_chat):
        text, provider = fn(
            prompt=prompt,
            history=history,
            image_b64=image_b64,
            image_mime=image_mime,
            user_name=user_name,
            language=language,
        )
        if text:
            return text, provider
    return None, None
