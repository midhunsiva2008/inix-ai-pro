"""Claude-style casual conversation engine + PyTorch + Vision router for INIX AI Pro."""

from __future__ import annotations

import ast
import operator
import random
import re
import time
from datetime import datetime
from typing import Any

from backend.engine import InixEngine
from backend.vision import call_best_llm, call_duckduckgo_instant, call_wikipedia_answer

_MATH_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_math(expr: str) -> float | int | None:
    """Safely evaluate basic arithmetic expressions without eval()."""
    cleaned = expr.strip().replace("×", "*").replace("÷", "/").replace("^", "**")
    if not re.match(r"^[\d\s+\-*/().%]+$", cleaned) or len(cleaned) > 64:
        return None
    if not any(ch in cleaned for ch in "+-*/%"):
        return None
    try:
        tree = ast.parse(cleaned, mode="eval")
        def _eval(node: ast.AST) -> float:
            if isinstance(node, ast.Expression):
                return _eval(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return float(node.value)
            if isinstance(node, ast.UnaryOp) and type(node.op) in _MATH_OPS:
                return _MATH_OPS[type(node.op)](_eval(node.operand))
            if isinstance(node, ast.BinOp) and type(node.op) in _MATH_OPS:
                right = _eval(node.right)
                if isinstance(node.op, ast.Pow) and abs(right) > 12:
                    raise ValueError("Exponent too large")
                return _MATH_OPS[type(node.op)](_eval(node.left), right)
            raise ValueError("Unsupported syntax")
        result = _eval(tree)
        if abs(result - round(result)) < 1e-9:
            return int(round(result))
        return round(result, 4)
    except Exception:
        return None


_CASUAL_RULES: list[tuple[str, list[str]]] = [
    (
        r"\b(fun fact|interesting fact|random fact|fact)\b",
        [
            "Fun fact: Honey never spoils — archaeologists have found pots of honey in ancient Egyptian tombs over 3,000 years old that were still perfectly edible.",
            "Fun fact: Octopuses have three hearts and blue blood! Two hearts pump blood to the gills, and one pumps it to the rest of the body.",
            "Fun fact: The first computer bug was an actual moth found stuck inside a Harvard Mark II computer relay in 1947.",
        ],
    ),
    (
        r"\b(riddle|puzzle|brain teaser)\b",
        [
            "Here's a quick riddle: I speak without a mouth and hear without ears. I have no body, but I come alive with wind. What am I?",
            "Try this one: The more you take, the more you leave behind. What am I?",
        ],
    ),
    (
        r"\b(echo|footstep|footsteps)\b",
        [
            "Nice guess! Both **an echo** and **footsteps** are classic riddle answers. Want another one?",
        ],
    ),
    (
        r"\b(joke|make me laugh|funny)\b",
        [
            "Why do programmers prefer dark mode? Because light attracts bugs!",
            "Why did the AI break up with the calculator? It felt like they didn't have enough chemistry — only functions.",
            "I told my laptop I needed a break... now it won't stop sending me Kit-Kat ads.",
        ],
    ),
    (
        r"\b(i am bored|i'm bored|bored|nothing to do)\b",
        [
            "Boredom's a great excuse to try something fun. Want a quick riddle, a random fun fact, or we could snap a photo and analyze its colors?",
            "Been there! We could play a quick 2-question trivia, brainstorm a mini app idea, or tell me what kind of movies/games you're into.",
        ],
    ),
    (
        r"\b(tired|exhausted|stressed|overwhelmed|anxious|burnout|burnt out)\b",
        [
            "That sounds heavy, {first}. Take a slow breath for a second — you don't have to solve everything at once. Want to vent or break down whatever's piling up?",
            "I hear you. Even a 10-minute break away from screens can reset a lot. What's been draining you most today?",
        ],
    ),
    (
        r"\b(sad|down|lonely|upset|bad day|not okay|not good)\b",
        [
            "Sorry it's been a rough one, {first}. I'm here to listen if you want to talk about it — no rush and no judgment.",
            "Sending good energy your way. Sometimes just saying what's bothering you out loud helps a little. Want to share what happened?",
        ],
    ),
    (
        r"\b(happy|excited|awesome|amazing|great day|feeling good|proud|nice day)\b",
        [
            "Love to hear that, {first}! What's the good news?",
            "That's awesome energy! Tell me what made today click.",
        ],
    ),
    (
        r"\b(hungry|what should i eat|dinner|lunch|breakfast|food|snack|craving|biryani|pizza|dosa|coffee|tea)\b",
        [
            "Classic question! If you want comforting and quick, noodles, grilled toast, or curd rice hit fast. If you're going all out, biryani or dosa never misses. What's your vibe — spicy, cheesy, or light?",
            "Always a good time for good food! Tell me what ingredients you have around (or snap a photo!) and we can figure out something tasty.",
        ],
    ),
    (
        r"\b(music|song|songs|playlist|listen|singer|artist)\b",
        [
            "Music makes everything better. Are you in the mood for chill lo-fi, upbeat pop, classic Tamil/Hindi melodies, or energetic beats?",
            "Nice! Tell me your current mood and I'll suggest a vibe for your playlist.",
        ],
    ),
    (
        r"\b(movie|film|series|anime|netflix|watch|show)\b",
        [
            "Movie night? Tell me if you want thriller, sci-fi, comedy, or emotional drama — we can narrow down a great pick fast.",
            "Love a good watch! Are you looking for something short and fun or a deep binge-worthy story?",
        ],
    ),
    (
        r"\b(study|exam|exams|homework|college|assignment|notes|focus|procrastinat)\b",
        [
            "Try the 25-minute sprint (Pomodoro): put the phone face down, pick just ONE tiny sub-topic, finish it, then take a 5-minute break. Want to list what you're studying so we can break it down?",
            "Studying feels way lighter when you split it into small wins. What subject are you working on right now?",
        ],
    ),
    (
        r"\b(motivat|give up|can't do this|cant do this|stuck)\b",
        [
            "You've already made it further than you give yourself credit for, {first}. Momentum beats perfection — pick one tiny 2-minute step and start there.",
            "Every big builder gets stuck right before something clicks. Tell me what you're stuck on and let's untangle it together.",
        ],
    ),
    (
        r"\b(what can you do|help|features|camera|photo search)\b",
        [
            "Here's what I can do for you right now:\n\n"
            "• **Casual conversation** — talk naturally anytime about life, ideas, moods, study, coding, jokes, or quick math.\n"
            "• **Live Camera** — tap the camera button to snap a photo straight from your phone or laptop.\n"
            "• **Photo Upload & Analysis** — attach or paste any photo (`Ctrl+V`) to analyze its colors, lighting, tone, orientation, and save it to MongoDB Atlas.\n"
            "• **Photo Search** — open the **Photos** tab or just ask me *\"find my blue photos\"* or *\"show dark portraits\"*.",
        ],
    ),
    (
        r"\b(are you claude|like claude|chatgpt|gemini)\b",
        [
            "I'm **INIX AI Pro** — inspired by Claude's calm, thoughtful design and casual style, running on your own PyTorch backend + MongoDB Atlas! If you ever add a free `GEMINI_API_KEY` on Render, I can also upgrade to full cloud multimodal vision & open-ended chat.",
        ],
    ),
    (
        r"\b(good morning|gm)\b",
        [
            "Good morning, {first}! Hope you slept well. Any plans for today?",
            "Morning! Fresh start — grab some water or tea and let's tackle the day.",
        ],
    ),
    (
        r"\b(good afternoon)\b",
        [
            "Good afternoon, {first}! How's the day treating you so far?",
            "Hey, good afternoon! Taking a quick break or deep in something?",
        ],
    ),
    (
        r"\b(good evening)\b",
        [
            "Good evening, {first}! Winding down or still got some energy left?",
            "Evening! Always a nice time to relax and chat. How was your day?",
        ],
    ),
    (
        r"\b(good night|gn|going to sleep|sleepy|bedtime)\b",
        [
            "Good night, {first}! Get some solid rest — I'll be here whenever you're back.",
            "Sleep well! Recharge properly and we can pick up anytime tomorrow.",
        ],
    ),
    (
        r"\b(how are you|how's it going|how r u|whats up|what's up|wassup)\b",
        [
            "Doing great over here — fast, calm, and ready to chat! How about you?",
            "All smooth on my side! More importantly, how are you feeling today, {first}?",
        ],
    ),
    (
        r"\b(hi|hello|hey|yo|sup|heya|hai|vanakkam|namaste)\b",
        [
            "Hey! Good to see you, {first}. How's your day going?",
            "Hello {first}! What's on your mind right now — want to chat, brainstorm, or check a photo?",
            "Hey there! I'm right here. Want to talk casually, snap a photo, or ask me something?",
        ],
    ),
    (
        r"\b(thank you|thanks|thx|appreciate)\b",
        [
            "Anytime, {first}! Always happy to help.",
            "You're welcome! Let me know whatever comes up next.",
        ],
    ),
    (
        r"\b(nice|cool|awesome|great|okay|ok|got it|makes sense|haha|lol|lmao|hmm)\b",
        [
            "Glad that landed! What should we dive into next?",
            "For sure 😄 Anything else you're curious about, or want to try the camera & photo search?",
        ],
    ),
    (
        r"\b(bye|goodbye|see you|cya|later|take care)\b",
        [
            "Catch you later, {first}! Come back anytime you want to chat or search your photos.",
            "Take care! Everything in your chat and photo library stays safely saved in MongoDB Atlas.",
        ],
    ),
]


def detect_photo_search_query(message: str) -> str | None:
    """Detect natural-language photo search requests like 'find my blue photos' or 'show photos of dark'."""
    low = message.lower().strip()
    patterns = [
        # e.g. "find my blue photos", "show dark portrait snapshots"
        r"(?:find|search|show|list|get|look for)\s+(?:me\s+)?(?:my\s+|all\s+|the\s+)?(.+?)\s+(?:photos?|images?|pics?|pictures?|snapshots?)(?:\s|$|\?|!)",
        # e.g. "find my photos of blue", "show photos", "list all images"
        r"(?:find|search|show|list|get|look for)\s+(?:me\s+)?(?:my\s+|all\s+|the\s+)?(?:photos?|images?|pics?|pictures?|snapshots?)(?:\s+(?:of|with|that are|in|matching|tagged))?\s*(.*)$",
        # e.g. "photos of blue"
        r"^(?:photos?|images?|pics?)\s+(?:of|with|in|matching)\s+(.+)$",
    ]
    for pat in patterns:
        m = re.search(pat, low)
        if m:
            raw_q = m.group(1).strip(" ?!.")
            raw_q = re.sub(r"\b(please|pls|now|here|saved|uploaded|my|all|the|with|of)\b", " ", raw_q)
            raw_q = " ".join(raw_q.split())
            return raw_q
    return None


def generate_conversational_reply(
    message: str,
    engine: InixEngine,
    user_name: str | None = None,
    history: list[dict[str, Any]] | None = None,
    photo_doc: dict[str, Any] | None = None,
    photo_b64: str | None = None,
    matched_photos: list[dict[str, Any]] | None = None,
    language: str = "en-US",
    generated_photo: dict[str, Any] | None = None,
    generated_provider: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """Produce a natural ChatGPT/Gemini/Claude-style reply in any language + pipeline metadata."""
    start = time.perf_counter()
    first = (user_name or "friend").split()[0]
    cleaned = message.strip()
    low = cleaned.lower()

    # 0. AI-generated photo response
    if generated_photo is not None:
        colors = ", ".join(c["name"] for c in generated_photo.get("dominant_colors", [])[:3])
        if generated_provider == "pollinations":
            reply = (
                f"Here is your generated photo for **\"{generated_photo.get('prompt', cleaned)}\"**!\n\n"
                f"I also saved it to your **MongoDB Atlas** library (`{generated_photo['width']}×{generated_photo['height']}`, "
                f"tones: {colors}). Tap the image to view full size or download it."
            )
        else:
            reply = (
                f"I created a minimalist fallback poster for **\"{generated_photo.get('prompt', cleaned)}\"** "
                f"because the remote free image server was temporarily busy. Try again in a moment for a full AI photo!"
            )
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return reply, {
            "mode": f"image_gen:{generated_provider or 'unknown'}",
            "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
            "prompt_ids": [],
            "output_ids": [],
            "decoded_raw": generated_photo.get("filename", ""),
            "unknown_tokens": [],
            "latency_ms": latency_ms,
            "device": "cloud" if generated_provider == "pollinations" else "cpu",
        }

    # 1. Natural-language photo search inside chat (fast Atlas lookup)
    if matched_photos is not None:
        query_label = detect_photo_search_query(cleaned) or "all"
        if not matched_photos:
            reply = (
                f"I searched your MongoDB Atlas photo library for **\"{query_label}\"** and didn't find any matches yet.\n\n"
                f"Try asking me *\"generate a photo of {query_label}\"* or snap/upload one with the Camera!"
            )
        else:
            lines = [
                f"I found **{len(matched_photos)} photo{'s' if len(matched_photos) != 1 else ''}** matching **\"{query_label}\"** in your library:"
            ]
            for p in matched_photos[:4]:
                lines.append(f"• **{p['filename']}** — {p['caption']}")
            if len(matched_photos) > 4:
                lines.append(f"…and {len(matched_photos) - 4} more inside **Images**.")
            reply = "\n".join(lines)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return reply, {
            "mode": "photo_search",
            "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
            "prompt_ids": [],
            "output_ids": [],
            "decoded_raw": f"matched={len(matched_photos)}",
            "unknown_tokens": [],
            "latency_ms": latency_ms,
            "device": "mongodb_atlas",
        }

    # 2. Safe arithmetic (instant exact answer)
    math_match = re.sub(r"^(?:what is|what's|calculate|compute|solve)\s+", "", low).strip(" ?=")
    if not photo_doc and _safe_eval_math(math_match) is not None and language.startswith("en"):
        math_val = _safe_eval_math(math_match)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return (
            f"That comes out to **{math_val}**.",
            {
                "mode": "math",
                "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
                "prompt_ids": [],
                "output_ids": [],
                "decoded_raw": str(math_val),
                "unknown_tokens": [],
                "latency_ms": latency_ms,
                "device": "cpu",
            },
        )

    # 2b. Instant direct personal answers (user's own name, identity, memory from chat!)
    if not photo_doc:
        if re.search(r"\b(what is my name|what's my name|whats my name|who am i|tell me my name|do you know my name)\b", low):
            answer = (
                f"Your name is **{user_name}**!"
                if user_name
                else "You haven't told me your name yet — what should I call you?"
            )
            if language == "ta-IN" and user_name:
                answer = f"உங்கள் பெயர் **{user_name}**!"
            elif language == "hi-IN" and user_name:
                answer = f"आपका नाम **{user_name}** है!"
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return answer, {
                "mode": "user_profile",
                "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
                "prompt_ids": [],
                "output_ids": [],
                "decoded_raw": str(user_name or ""),
                "unknown_tokens": [],
                "latency_ms": latency_ms,
                "device": "mongodb_atlas",
            }
        # Also answer "what is your name" / "who are you" directly
        if re.search(r"\b(what is your name|what's your name|whats your name|who are you)\b", low):
            answer = "My name is **INIX AI**. I'm your personal AI assistant!"
            if language == "ta-IN":
                answer = "என் பெயர் **INIX AI**. நான் உங்கள் தனிப்பட்ட AI உதவியாளர்!"
            elif language == "hi-IN":
                answer = "मेरा नाम **INIX AI** है। मैं आपका पर्सनल AI असिस्टेंट हूँ!"
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return answer, {
                "mode": "identity",
                "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
                "prompt_ids": [],
                "output_ids": [],
                "decoded_raw": answer,
                "unknown_tokens": [],
                "latency_ms": latency_ms,
                "device": "cpu",
            }

    # 3. Direct PyTorch Transformer check for INIX-specific questions in English
    if not photo_doc and language.startswith("en") and engine.ready and engine.tokenizer is not None:
        inix_exact = ("inix", "midhun", "santhosh", "muthayammal", "health endpoint", "chat endpoint", "your name", "who built you", "who created you")
        tokens = engine.tokenizer.tokenize(cleaned)
        unknowns = engine.tokenizer.unknown_tokens(cleaned)
        unk_ratio = (len(unknowns) / max(len(tokens), 1)) if tokens else 1.0
        if any(h in low for h in inix_exact) and unk_ratio <= 0.45:
            pt_answer, pt_pipeline = engine.generate_reply(cleaned)
            pt_pipeline["mode"] = "pytorch_transformer"
            return pt_answer, pt_pipeline

    # 4. Real Cloud LLM chain (Gemini -> Groq -> Free Pollinations LLM, supports ALL languages + Vision!)
    llm_prompt = cleaned or ("Please explain clearly what is in this photo." if photo_doc else "")
    llm_text, llm_provider = call_best_llm(
        prompt=llm_prompt,
        history=history,
        image_b64=photo_b64,
        image_mime=(photo_doc or {}).get("mime_type", "image/jpeg"),
        user_name=first,
        language=language,
    )
    if llm_text:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return llm_text, {
            "mode": llm_provider or "cloud_llm",
            "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
            "prompt_ids": [],
            "output_ids": [],
            "decoded_raw": "(cloud AI response)",
            "unknown_tokens": [],
            "latency_ms": latency_ms,
            "device": "cloud",
        }

    # 5. Photo attached local fallback (always works offline)
    if photo_doc is not None:
        colors = ", ".join(f"{c['name']} ({c['hex']})" for c in photo_doc.get("dominant_colors", []))
        tags = ", ".join(photo_doc.get("tags", [])[:8])
        note_line = f"\n\nYou asked: *\"{cleaned}\"*" if cleaned else ""
        reply = (
            f"Got your photo! I saved it to your MongoDB Atlas library.\n\n"
            f"• **Mood & Lighting:** {photo_doc['lighting'].title()} lighting, {photo_doc['tone']} tone, {photo_doc['contrast']}\n"
            f"• **Frame:** {photo_doc['orientation'].title()} ({photo_doc['width']}×{photo_doc['height']})\n"
            f"• **Dominant Colors:** {colors}\n"
            f"• **Search Tags:** `{tags}`"
            f"{note_line}\n\n"
            f"Tip: Add a free `GEMINI_API_KEY` on Render for ultra-detailed object & text reading."
        )
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return reply, {
            "mode": "local_vision",
            "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
            "prompt_ids": [],
            "output_ids": [],
            "decoded_raw": photo_doc.get("caption", ""),
            "unknown_tokens": [],
            "latency_ms": latency_ms,
            "device": "cpu",
        }

    # 5. Live date & time
    if re.search(r"\b(what time|current time|time now|what day|today's date|what date)\b", low):
        now = datetime.now()
        answer = f"Right now on the server it's **{now.strftime('%A, %B %d, %Y · %I:%M %p')}** (UTC)."
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        return answer, {
            "mode": "clock",
            "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
            "prompt_ids": [],
            "output_ids": [],
            "decoded_raw": now.isoformat(),
            "unknown_tokens": [],
            "latency_ms": latency_ms,
            "device": "cpu",
        }

    # 6. Check PyTorch Transformer for domain-trained queries with strong vocabulary overlap
    pt_answer = ""
    pt_pipeline: dict[str, Any] = {}
    if engine.ready and engine.tokenizer is not None:
        tokens = engine.tokenizer.tokenize(cleaned)
        unknowns = engine.tokenizer.unknown_tokens(cleaned)
        unk_ratio = (len(unknowns) / max(len(tokens), 1)) if tokens else 1.0
        # Let PyTorch shine on its trained INIX/AI/PyTorch/FastAPI questions
        in_domain_hints = (
            "inix", "pytorch", "fastapi", "uvicorn", "tokenizer", "tokenization",
            "checkpoint", "vocabulary", "cors", "greedy", "transformer", "neural",
            "midhun", "santhosh", "muthayammal", "health endpoint", "chat endpoint",
            "your name", "who built", "who created", "how do you work", "your architecture",
            "your limitations", "wsl", "html", "css", "javascript", "nlp", "machine learning",
            "artificial intelligence", "json", "api",
        )
        if any(h in low for h in in_domain_hints) and unk_ratio <= 0.45:
            pt_answer, pt_pipeline = engine.generate_reply(cleaned)
            pt_pipeline["mode"] = "pytorch_transformer"
            return pt_answer, pt_pipeline

    # 7. Rich casual conversation rules (Claude-like warmth!)
    for pattern, responses in _CASUAL_RULES:
        if re.search(pattern, low):
            reply = random.choice(responses).format(first=first)
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return reply, {
                "mode": "casual_local",
                "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
                "prompt_ids": [],
                "output_ids": [],
                "decoded_raw": "(casual response)",
                "unknown_tokens": engine.tokenizer.unknown_tokens(cleaned) if engine.tokenizer else [],
                "latency_ms": latency_ms,
                "device": "cpu",
            }

    # 8. Real factual lookup (Wikipedia + DuckDuckGo Instant Answer) before ANY fallback!
    if not photo_doc:
        providers = (
            ("wiki", lambda: call_wikipedia_answer(cleaned, language=language)),
            ("ddg", lambda: call_duckduckgo_instant(cleaned)),
        )
        if not language or language.startswith("en"):
            providers = (providers[1], providers[0])
        for name, fn in providers:
            ans_text, ans_mode = fn()
            if ans_text:
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                return ans_text, {
                    "mode": ans_mode or name,
                    "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
                    "prompt_ids": [],
                    "output_ids": [],
                    "decoded_raw": f"({name} answer)",
                    "unknown_tokens": [],
                    "latency_ms": latency_ms,
                    "device": "cloud",
                }

    # 8b. Native localized fallback when non-English is selected & no cloud/wiki answer succeeded
    if language and not language.startswith("en"):
        localized = {
            "ta-IN": f"வணக்கம் {first}! இப்போது **\"{cleaned[:60]}\"** க்கான நேரடி பதில் சர்வர் தற்காலிகமாக கிடைக்கவில்லை. தயவுசெய்து மீண்டும் முயற்சிக்கவும்!",
            "hi-IN": f"नमस्ते {first}! अभी **\"{cleaned[:60]}\"** के लिए लाइव AI सर्वर अस्थायी रूप से उपलब्ध नहीं है। कृपया थोड़ी देर में फिर प्रयास करें!",
            "te-IN": f"నమస్కారం {first}! **\"{cleaned[:60]}\"** కోసం లైవ్ AI సర్వర్ తాత్కాలికంగా అందుబాటులో లేదు. దయచేసి మళ్ళీ ప్రయత్నించండి!",
            "ml-IN": f"നമസ്കാരം {first}! **\"{cleaned[:60]}\"** എന്നതിനുള്ള ലൈവ് AI സെർവർ താൽക്കാലികമായി ലഭ്യമല്ല. ദയവായി വീണ്ടും ശ്രമിക്കുക!",
            "kn-IN": f"ನಮಸ್ಕಾರ {first}! **\"{cleaned[:60]}\"** ಗಾಗಿ ಲೈವ್ AI ಸರ್ವರ್ ತಾತ್ಕಾಲಿಕವಾಗಿ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ!",
            "es-ES": f"No pude conectar con el servidor de IA en vivo para **\"{cleaned[:60]}\"** ahora mismo. ¡Inténtalo de nuevo en un momento!",
            "fr-FR": f"Je n'ai pas pu joindre le serveur IA en direct pour **\"{cleaned[:60]}\"** pour le moment. Réessayez dans un instant !",
            "de-DE": f"Ich konnte den Live-KI-Server für **\"{cleaned[:60]}\"** gerade nicht erreichen. Bitte versuche es gleich noch einmal!",
            "ar-SA": f"تعذر الوصول إلى خادم الذكاء الاصطناعي المباشر للإجابة عن **\"{cleaned[:60]}\"** الآن. يرجى المحاولة مرة أخرى بعد قليل!",
            "ja-JP": f"現在 **\"{cleaned[:60]}\"** に対するライブAIサーバーに接続できません。少し待ってからもう一度お試しください！",
        }
        if language in localized:
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            return localized[language], {
                "mode": f"local_lang:{language}",
                "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
                "prompt_ids": [],
                "output_ids": [],
                "decoded_raw": f"lang={language}",
                "unknown_tokens": [],
                "latency_ms": latency_ms,
                "device": "cpu",
            }

    # 9. Clean, honest direct fallback (no annoying generic "brainstorming?" replies!)
    reply = (
        f"I couldn't reach the live AI server for **\"{cleaned[:80]}\"** right now. "
        f"Please try sending it again in a second — or add a free `GEMINI_API_KEY` in Render Environment for instant, uninterrupted answers."
    )
    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    return reply, {
        "mode": "unavailable_retry",
        "tokens": engine.tokenizer.tokenize(cleaned) if engine.tokenizer else [],
        "prompt_ids": [],
        "output_ids": [],
        "decoded_raw": "(providers temporarily unreachable)",
        "unknown_tokens": engine.tokenizer.unknown_tokens(cleaned) if engine.tokenizer else [],
        "latency_ms": latency_ms,
        "device": "cpu",
    }
