"""PyTorch CPU inference engine for INIX AI Pro."""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import torch

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from model.inix_model import InixLanguageModel
from tokenizer.inix_tokenizer import InixTokenizer

VOCAB_PATH = ROOT_DIR / "tokenizer" / "vocabulary.json"
CHECKPOINT_PATH = ROOT_DIR / "checkpoints" / "inix_conversation_model.pth"
MAX_NEW_TOKENS = 48


class InixEngine:
    def __init__(self) -> None:
        self.device = torch.device("cpu")
        self.tokenizer: InixTokenizer | None = None
        self.model: InixLanguageModel | None = None
        self.model_name = "INIX AI Pro"
        self.metadata: dict[str, Any] = {}
        self.load_error: str | None = None
        self.load()

    def load(self) -> None:
        if not VOCAB_PATH.exists():
            self.load_error = f"Vocabulary file missing: {VOCAB_PATH}"
            return
        if not CHECKPOINT_PATH.exists():
            self.load_error = f"Checkpoint missing: {CHECKPOINT_PATH}"
            return

        tokenizer = InixTokenizer.load(VOCAB_PATH)
        checkpoint = torch.load(
            CHECKPOINT_PATH, map_location=self.device, weights_only=True
        )
        vocab_size = int(checkpoint["vocab_size"])
        if vocab_size != tokenizer.vocab_size:
            self.load_error = (
                f"Vocabulary mismatch: tokenizer={tokenizer.vocab_size}, checkpoint={vocab_size}."
            )
            return

        config = checkpoint.get(
            "config",
            {
                "vocab_size": vocab_size,
                "embed_dim": 96,
                "num_heads": 4,
                "num_layers": 2,
                "ff_dim": 192,
                "max_seq_len": 96,
                "dropout": 0.0,
                "pad_id": tokenizer.pad_id,
            },
        )
        model = InixLanguageModel(**config).to(self.device)
        model.load_state_dict(checkpoint["model_state_dict"])
        model.eval()

        self.tokenizer = tokenizer
        self.model = model
        self.metadata = {
            "vocab_size": vocab_size,
            "num_pairs": checkpoint.get("num_pairs"),
            "epochs": checkpoint.get("epochs"),
            "final_loss": round(float(checkpoint["final_loss"]), 4)
            if "final_loss" in checkpoint
            else None,
            "params": sum(p.numel() for p in model.parameters()),
            "device": str(self.device),
        }
        self.load_error = None

    @property
    def ready(self) -> bool:
        return self.tokenizer is not None and self.model is not None

    def generate_reply(self, message: str) -> tuple[str, dict[str, Any]]:
        if not self.ready or self.tokenizer is None or self.model is None:
            raise RuntimeError(self.load_error or "Model is not loaded.")

        start = time.perf_counter()
        tokens = self.tokenizer.tokenize(message)
        unknown_tokens = self.tokenizer.unknown_tokens(message)
        prompt_ids = self.tokenizer.encode_prompt(message)

        max_prompt_len = max(4, self.model.max_seq_len - 16)
        if len(prompt_ids) > max_prompt_len:
            prompt_ids = [self.tokenizer.bos_id] + prompt_ids[-(max_prompt_len - 2) :]

        output_ids = self.model.generate(
            prompt_ids=prompt_ids,
            eos_id=self.tokenizer.eos_id,
            max_new_tokens=MAX_NEW_TOKENS,
        )
        decoded_raw = self.tokenizer.decode(output_ids, pretty=False)
        answer = self.tokenizer.decode(output_ids, pretty=True)
        if not answer:
            answer = (
                "I'm not sure how to answer that yet. "
                "Try asking what my name is or how I work!"
            )

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        pipeline = {
            "tokens": tokens,
            "prompt_ids": prompt_ids,
            "output_ids": output_ids,
            "decoded_raw": decoded_raw,
            "unknown_tokens": unknown_tokens,
            "latency_ms": latency_ms,
            "device": str(self.device),
        }
        return answer, pipeline
