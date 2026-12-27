"""Free AI image generation module for INIX AI Pro (Pollinations.ai + clean Pillow fallback)."""

from __future__ import annotations

import base64
import io
import random
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from backend.vision import PIL_AVAILABLE, analyze_and_prepare_photo

if PIL_AVAILABLE:
    from PIL import Image, ImageDraw


def detect_image_gen_prompt(message: str) -> str | None:
    """Detect requests like 'generate a photo of a cat', 'create image of sunset', 'draw a robot'."""
    text = message.strip()
    if not text:
        return None
    low = text.lower()

    # Don't accidentally trigger on photo search phrases like "find my photos"
    if re.search(r"\b(find|search|show|list)\b.*\b(my|saved|uploaded)\b.*\b(photo|image|pic)", low):
        return None

    patterns = [
        r"^(?:please\s+)?(?:can you\s+)?(?:generate|create|make|render|design|produce)\s+(?:me\s+)?(?:an?\s+)?(?:ai\s+)?(?:photo|image|picture|pic|illustration|artwork|art|drawing|wallpaper|logo|sticker|poster)\s+(?:of|about|showing|with|featuring|for)?\s*(.+)$",
        r"^(?:please\s+)?(?:can you\s+)?(?:draw|paint|sketch|imagine)\s+(?:me\s+)?(?:an?\s+)?(.+)$",
    ]
    for pat in patterns:
        m = re.match(pat, text, flags=re.IGNORECASE)
        if m:
            prompt = m.group(1).strip(" .!?\"'")
            if len(prompt) >= 2:
                return prompt
    return None


def _parse_size(size: str) -> tuple[int, int]:
    cleaned = (size or "768x768").lower().strip()
    m = re.match(r"^(\d{3,4})x(\d{3,4})$", cleaned)
    if not m:
        return 768, 768
    w = max(256, min(1024, int(m.group(1))))
    h = max(256, min(1024, int(m.group(2))))
    return w, h


def _fallback_poster(prompt: str, width: int, height: int) -> bytes:
    """Create a clean monochrome minimalist poster locally if remote image generation fails."""
    if not PIL_AVAILABLE:
        raise RuntimeError("Pillow is not installed.")
    img = Image.new("RGB", (width, height), (14, 17, 26))
    draw = ImageDraw.Draw(img)
    # Minimal concentric rings art
    cx, cy = width // 2, height // 2
    for r in range(min(width, height) // 2 - 20, 20, -28):
        shade = 24 + int((min(width, height) // 2 - r) * 0.25)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(shade, shade + 4, shade + 10), width=2)
    text = f"INIX AI · {prompt[:60]}"
    draw.text((28, height - 48), text, fill=(225, 228, 236))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def generate_ai_image(
    prompt: str,
    size: str = "768x768",
    seed: int | None = None,
) -> tuple[dict[str, Any], str]:
    """Generate an AI image from text using free Pollinations.ai, returning (photo_meta, provider)."""
    clean_prompt = " ".join(prompt.strip().split())
    if not clean_prompt:
        raise ValueError("Please describe the photo you want to create.")

    width, height = _parse_size(size)
    chosen_seed = seed if seed is not None else random.randint(1, 999999)
    encoded = urllib.parse.quote(clean_prompt, safe="")
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width={width}&height={height}&nologo=true&seed={chosen_seed}"
    )

    provider = "pollinations"
    raw_bytes: bytes | None = None
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "INIX-AI-Pro/2.0"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            data = resp.read()
            if data and ("image/" in ctype or data[:3] == b"\xff\xd8\xff" or data[:4] == b"\x89PNG"):
                raw_bytes = data
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        raw_bytes = None

    if raw_bytes is None:
        provider = "local_fallback"
        raw_bytes = _fallback_poster(clean_prompt, width, height)

    data_url = "data:image/jpeg;base64," + base64.b64encode(raw_bytes).decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", clean_prompt.lower()).strip("-")[:36] or "generated"
    filename = f"{slug}.jpg"

    meta = analyze_and_prepare_photo(
        data_url=data_url,
        filename=filename,
        source="generated",
        user_note=clean_prompt,
    )
    meta["caption"] = f"AI-generated photo: {clean_prompt}"
    meta["prompt"] = clean_prompt
    meta["provider"] = provider
    meta["seed"] = chosen_seed
    return meta, provider
