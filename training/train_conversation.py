"""Training script for the INIX AI PyTorch conversation model."""

from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from model.inix_model import InixLanguageModel
from tokenizer.inix_tokenizer import InixTokenizer

DATASET_PATH = ROOT_DIR / "dataset" / "conversations.json"
VOCAB_PATH = ROOT_DIR / "tokenizer" / "vocabulary.json"
CHECKPOINT_PATH = ROOT_DIR / "checkpoints" / "inix_conversation_model.pth"


class ConversationDataset(Dataset):
    """Padded next-token prediction dataset over prompt/response pairs."""

    def __init__(
        self,
        sequences: list[tuple[list[int], int]],
        max_len: int,
        pad_id: int,
    ) -> None:
        self.inputs: list[list[int]] = []
        self.targets: list[list[int]] = []

        for seq, sep_index in sequences:
            seq = seq[:max_len]
            inp = seq[:-1]
            tgt = seq[1:]

            # Mask loss on prompt tokens so the model focuses capacity on replies.
            masked_tgt = [
                -100 if idx < sep_index else tok for idx, tok in enumerate(tgt)
            ]

            pad_len = (max_len - 1) - len(inp)
            if pad_len > 0:
                inp = inp + [pad_id] * pad_len
                masked_tgt = masked_tgt + [-100] * pad_len

            self.inputs.append(inp)
            self.targets.append(masked_tgt)

    def __len__(self) -> int:
        return len(self.inputs)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, torch.Tensor]:
        return (
            torch.tensor(self.inputs[idx], dtype=torch.long),
            torch.tensor(self.targets[idx], dtype=torch.long),
        )


def expand_prompt_variations(pairs: list[dict[str, str]]) -> list[dict[str, str]]:
    """Add light punctuation/greeting variants to improve matching resilience."""
    expanded: list[dict[str, str]] = []
    for pair in pairs:
        prompt = pair["prompt"].strip()
        response = pair["response"].strip()
        expanded.append({"prompt": prompt, "response": response})
        no_q = prompt.rstrip("?!.")
        if no_q != prompt:
            expanded.append({"prompt": no_q, "response": response})
    return expanded


def train(epochs: int = 240, lr: float = 2e-3, batch_size: int = 16, seed: int = 42) -> None:
    random.seed(seed)
    torch.manual_seed(seed)

    raw_pairs = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    pairs = expand_prompt_variations(raw_pairs)

    all_texts: list[str] = []
    for item in pairs:
        all_texts.append(item["prompt"])
        all_texts.append(item["response"])

    tokenizer = InixTokenizer()
    tokenizer.build_vocab(all_texts)
    tokenizer.save(VOCAB_PATH)

    encoded_sequences: list[tuple[list[int], int]] = []
    for item in pairs:
        seq = tokenizer.encode_pair(item["prompt"], item["response"])
        sep_idx = seq.index(tokenizer.sep_id)
        encoded_sequences.append((seq, sep_idx))

    max_data_len = max(len(seq) for seq, _ in encoded_sequences)
    max_seq_len = max(64, min(96, max_data_len))

    dataset = ConversationDataset(encoded_sequences, max_len=max_seq_len, pad_id=tokenizer.pad_id)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    device = torch.device("cpu")
    model = InixLanguageModel(
        vocab_size=tokenizer.vocab_size,
        embed_dim=96,
        num_heads=4,
        num_layers=2,
        ff_dim=192,
        max_seq_len=max_seq_len,
        dropout=0.05,
        pad_id=tokenizer.pad_id,
    ).to(device)

    param_count = sum(p.numel() for p in model.parameters())
    print(f"Vocab size: {tokenizer.vocab_size} | Pairs: {len(pairs)} | Params: {param_count:,}")

    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-2)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    criterion = nn.CrossEntropyLoss(ignore_index=-100)

    start = time.time()
    model.train()
    for epoch in range(1, epochs + 1):
        total_loss = 0.0
        for batch_in, batch_tgt in loader:
            batch_in = batch_in.to(device)
            batch_tgt = batch_tgt.to(device)

            optimizer.zero_grad()
            logits = model(batch_in)
            loss = criterion(logits.view(-1, tokenizer.vocab_size), batch_tgt.view(-1))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            total_loss += float(loss.item())

        scheduler.step()
        avg_loss = total_loss / len(loader)
        if epoch == 1 or epoch % 40 == 0 or epoch == epochs:
            print(f"Epoch {epoch:3d}/{epochs} | loss={avg_loss:.4f} | lr={scheduler.get_last_lr()[0]:.5f}")

    elapsed = time.time() - start
    CHECKPOINT_PATH.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_name": "INIX AI",
            "vocab_size": tokenizer.vocab_size,
            "config": model.get_config(),
            "model_state_dict": model.state_dict(),
            "final_loss": avg_loss,
            "epochs": epochs,
            "num_pairs": len(raw_pairs),
        },
        CHECKPOINT_PATH,
    )
    print(f"Saved checkpoint to {CHECKPOINT_PATH} in {elapsed:.1f}s")

    # Quick sanity check on key prompts.
    test_prompts = ["What is your name?", "Hello", "How do you work?", "Who built you?"]
    print("\n--- Sample Generations ---")
    for prompt in test_prompts:
        prompt_ids = tokenizer.encode_prompt(prompt)
        out_ids = model.generate(prompt_ids, eos_id=tokenizer.eos_id, max_new_tokens=40)
        reply = tokenizer.decode(out_ids)
        print(f"User: {prompt}\nINIX: {reply}\n")


if __name__ == "__main__":
    train()
