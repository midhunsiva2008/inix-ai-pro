"""Custom word- and punctuation-level tokenizer for INIX AI."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable, List

SPECIAL_TOKENS = ["<pad>", "<unk>", "<bos>", "<eos>", "<sep>"]

PAD_TOKEN = "<pad>"
UNK_TOKEN = "<unk>"
BOS_TOKEN = "<bos>"
EOS_TOKEN = "<eos>"
SEP_TOKEN = "<sep>"

TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:'[a-z]+)?|[^\w\s]", re.IGNORECASE)
PUNCT_NO_SPACE_BEFORE = {".", ",", "!", "?", ":", ";", ")", "]", "}", "%"}
PUNCT_NO_SPACE_AFTER = {"(", "[", "{"}


class InixTokenizer:
    """Simple, transparent regex tokenizer with JSON vocabulary persistence."""

    def __init__(self, token_to_id: dict[str, int] | None = None) -> None:
        if token_to_id is None:
            token_to_id = {tok: idx for idx, tok in enumerate(SPECIAL_TOKENS)}
        self.token_to_id: dict[str, int] = dict(token_to_id)
        self.id_to_token: dict[int, str] = {
            idx: tok for tok, idx in self.token_to_id.items()
        }

        self.pad_id = self.token_to_id[PAD_TOKEN]
        self.unk_id = self.token_to_id[UNK_TOKEN]
        self.bos_id = self.token_to_id[BOS_TOKEN]
        self.eos_id = self.token_to_id[EOS_TOKEN]
        self.sep_id = self.token_to_id[SEP_TOKEN]

    @property
    def vocab_size(self) -> int:
        return len(self.token_to_id)

    def tokenize(self, text: str) -> List[str]:
        """Lowercase input text and split into word and punctuation tokens."""
        return TOKEN_PATTERN.findall(text.lower())

    def build_vocab(self, texts: Iterable[str], min_freq: int = 1) -> None:
        """Build vocabulary from an iterable of text strings."""
        counts: dict[str, int] = {}
        for text in texts:
            for tok in self.tokenize(text):
                counts[tok] = counts.get(tok, 0) + 1

        token_to_id = {tok: idx for idx, tok in enumerate(SPECIAL_TOKENS)}
        for tok in sorted(counts.keys()):
            if counts[tok] >= min_freq and tok not in token_to_id:
                token_to_id[tok] = len(token_to_id)

        self.token_to_id = token_to_id
        self.id_to_token = {idx: tok for tok, idx in self.token_to_id.items()}

    def encode(
        self,
        text: str,
        add_bos: bool = False,
        add_eos: bool = False,
    ) -> List[int]:
        """Convert text into a list of integer token IDs."""
        ids = [self.token_to_id.get(tok, self.unk_id) for tok in self.tokenize(text)]
        if add_bos:
            ids = [self.bos_id] + ids
        if add_eos:
            ids = ids + [self.eos_id]
        return ids

    def encode_pair(self, prompt: str, response: str) -> List[int]:
        """Encode a (prompt, response) pair as: <bos> prompt <sep> response <eos>."""
        return (
            [self.bos_id]
            + self.encode(prompt)
            + [self.sep_id]
            + self.encode(response)
            + [self.eos_id]
        )

    def encode_prompt(self, prompt: str) -> List[int]:
        """Encode a prompt for generation: <bos> prompt <sep>."""
        return [self.bos_id] + self.encode(prompt) + [self.sep_id]

    def decode(
        self,
        token_ids: Iterable[int],
        skip_special_tokens: bool = True,
        pretty: bool = True,
    ) -> str:
        """Convert integer token IDs back into readable text."""
        special_set = set(SPECIAL_TOKENS)
        tokens: List[str] = []
        for idx in token_ids:
            tok = self.id_to_token.get(int(idx), UNK_TOKEN)
            if skip_special_tokens and tok in special_set:
                continue
            tokens.append(tok)

        if not tokens:
            return ""

        parts: List[str] = []
        for tok in tokens:
            if not parts:
                parts.append(tok)
            elif tok in PUNCT_NO_SPACE_BEFORE:
                parts[-1] = parts[-1] + tok
            elif parts[-1] in PUNCT_NO_SPACE_AFTER:
                parts[-1] = parts[-1] + tok
            else:
                parts.append(tok)

        text = " ".join(parts)
        if not pretty:
            return text

        return self._format_text(text)

    @staticmethod
    def _format_text(text: str) -> str:
        """Apply light casing polish for readability in the chat UI."""
        # Capitalize standalone 'i' and sentence starts.
        text = re.sub(r"\bi\b", "I", text)
        text = re.sub(r"\bi'm\b", "I'm", text)
        text = re.sub(r"\bi've\b", "I've", text)
        text = re.sub(r"\bi'll\b", "I'll", text)

        # Keep project/brand acronyms cleanly cased.
        replacements = {
            r"\binix ai\b": "INIX AI",
            r"\binix\b": "INIX",
            r"\bai\b": "AI",
            r"\bapi\b": "API",
            r"\bapis\b": "APIs",
            r"\bcpu\b": "CPU",
            r"\bgpu\b": "GPU",
            r"\bnlp\b": "NLP",
            r"\bml\b": "ML",
            r"\bjson\b": "JSON",
            r"\bhttp\b": "HTTP",
            r"\bhttps\b": "HTTPS",
            r"\bhtml\b": "HTML",
            r"\bcss\b": "CSS",
            r"\bjavascript\b": "JavaScript",
            r"\bpytorch\b": "PyTorch",
            r"\bfastapi\b": "FastAPI",
            r"\buvicorn\b": "Uvicorn",
            r"\bpython\b": "Python",
            r"\bwsl\b": "WSL",
            r"\bubuntu\b": "Ubuntu",
            r"\bmuthayammal engineering college\b": "Muthayammal Engineering College",
            r"\bmidhun m s\b": "Midhun M S",
            r"\bmidhun\b": "Midhun",
            r"\bmr\.": "Mr.",
            r"\bsanthosh\b": "Santhosh",
            r"\bengineering ideation i\b": "Engineering Ideation I",
            r"\b26cs093\b": "26CS093",
            r"\bids\b": "IDs",
            r"\bid\b": "ID",
            r"\bcors\b": "CORS",
            r"\bget\s*/\s*health\b": "GET /health",
            r"\bpost\s*/\s*chat\b": "POST /chat",
        }
        for pattern, repl in replacements.items():
            text = re.sub(pattern, repl, text, flags=re.IGNORECASE)

        if text:
            text = text[0].upper() + text[1:]
        text = re.sub(
            r"([.!?]\s+)([a-z])",
            lambda m: m.group(1) + m.group(2).upper(),
            text,
        )
        return text

    def unknown_tokens(self, text: str) -> List[str]:
        """Return tokens from text that are not present in the vocabulary."""
        return [tok for tok in self.tokenize(text) if tok not in self.token_to_id]

    def save(self, path: str | Path) -> None:
        """Save vocabulary dictionary to a JSON file."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "special_tokens": SPECIAL_TOKENS,
            "vocab_size": self.vocab_size,
            "token_to_id": self.token_to_id,
            "id_to_token": {str(k): v for k, v in self.id_to_token.items()},
        }
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "InixTokenizer":
        """Load vocabulary dictionary from a JSON file."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(token_to_id=data["token_to_id"])
