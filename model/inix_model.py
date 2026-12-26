"""Compact decoder-only Transformer language model for INIX AI (CPU-friendly)."""

from __future__ import annotations

import torch
import torch.nn as nn


class InixLanguageModel(nn.Module):
    """A small causal Transformer language model trained end to end with PyTorch."""

    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 96,
        num_heads: int = 4,
        num_layers: int = 2,
        ff_dim: int = 192,
        max_seq_len: int = 96,
        dropout: float = 0.1,
        pad_id: int = 0,
    ) -> None:
        super().__init__()
        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.num_heads = num_heads
        self.num_layers = num_layers
        self.ff_dim = ff_dim
        self.max_seq_len = max_seq_len
        self.dropout_rate = dropout
        self.pad_id = pad_id

        self.token_embedding = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_id)
        self.pos_embedding = nn.Embedding(max_seq_len, embed_dim)
        self.embed_dropout = nn.Dropout(dropout)

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=num_heads,
            dim_feedforward=ff_dim,
            dropout=dropout,
            activation="gelu",
            batch_first=True,
            norm_first=True,
        )
        self.transformer = nn.TransformerEncoder(
            encoder_layer, num_layers=num_layers, enable_nested_tensor=False
        )
        self.final_norm = nn.LayerNorm(embed_dim)
        self.lm_head = nn.Linear(embed_dim, vocab_size, bias=False)

        # Tie input and output embedding weights to keep parameter count small.
        self.lm_head.weight = self.token_embedding.weight

        self._init_weights()

    def _init_weights(self) -> None:
        nn.init.normal_(self.token_embedding.weight, mean=0.0, std=0.02)
        if self.pad_id is not None:
            with torch.no_grad():
                self.token_embedding.weight[self.pad_id].zero_()
        nn.init.normal_(self.pos_embedding.weight, mean=0.0, std=0.02)

    def get_config(self) -> dict:
        return {
            "vocab_size": self.vocab_size,
            "embed_dim": self.embed_dim,
            "num_heads": self.num_heads,
            "num_layers": self.num_layers,
            "ff_dim": self.ff_dim,
            "max_seq_len": self.max_seq_len,
            "dropout": self.dropout_rate,
            "pad_id": self.pad_id,
        }

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        """Compute next-token logits for a batch of token ID sequences."""
        _, seq_len = input_ids.shape
        if seq_len > self.max_seq_len:
            input_ids = input_ids[:, -self.max_seq_len :]
            seq_len = self.max_seq_len

        positions = torch.arange(seq_len, device=input_ids.device).unsqueeze(0)
        x = self.token_embedding(input_ids) + self.pos_embedding(positions)
        x = self.embed_dropout(x)

        causal_mask = nn.Transformer.generate_square_subsequent_mask(
            seq_len, device=input_ids.device
        )
        key_padding_mask = input_ids == self.pad_id

        hidden = self.transformer(
            x,
            mask=causal_mask,
            src_key_padding_mask=key_padding_mask,
            is_causal=True,
        )
        hidden = self.final_norm(hidden)
        return self.lm_head(hidden)

    @torch.no_grad()
    def generate(
        self,
        prompt_ids: list[int],
        eos_id: int,
        max_new_tokens: int = 40,
        repetition_penalty: float = 1.05,
    ) -> list[int]:
        """Generate response token IDs using greedy decoding (argmax per step)."""
        self.eval()
        device = next(self.parameters()).device
        generated = list(prompt_ids)
        response_ids: list[int] = []

        for _ in range(max_new_tokens):
            context = generated[-self.max_seq_len :]
            input_tensor = torch.tensor([context], dtype=torch.long, device=device)
            logits = self.forward(input_tensor)[0, -1, :]

            # Suppress pad/bos/sep tokens during generation.
            logits[self.pad_id] = float("-inf")
            if repetition_penalty != 1.0 and response_ids:
                for tok_id in set(response_ids):
                    if logits[tok_id] > 0:
                        logits[tok_id] /= repetition_penalty
                    else:
                        logits[tok_id] *= repetition_penalty

            next_id = int(torch.argmax(logits).item())
            if next_id == eos_id:
                break
            response_ids.append(next_id)
            generated.append(next_id)

        return response_ids
