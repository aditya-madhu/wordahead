"""Download only during explicit setup. Scores whole dictionary entries on CPU."""

import os
import threading

MODEL = "distilbert/distilgpt2"
REV = "2290a62682d06624634c1f46a6ad5be0f47f38aa"
CAP = 12


class Reranker:
    def __init__(self, baseline, score):
        self.baseline, self.score = baseline, score

    def rank(self, left, prefix="", limit=3):
        pool = self.baseline.rank(left, prefix, CAP)
        if not pool:
            return []
        scores = self.score(left[-512:], pool)
        return [
            w
            for _, w in sorted(zip(scores, pool), key=lambda pair: (-pair[0], pair[1]))[
                :limit
            ]
        ]


def candidate_ids(tokenizer, left, word):
    # Attach the actual final ASCII space to the word, as GPT-2 BPE does.
    lead = " " if left.endswith(" ") else ""
    return tokenizer.encode(lead + word, add_special_tokens=False)


def score_words(model, tokenizer, left, pool):
    """Evaluate the shared history once, then batch only multi-token continuations."""
    import torch

    stem = left[:-1] if left.endswith(" ") else left
    ctx = tokenizer.encode(stem, add_special_tokens=False)[-64:] or [
        tokenizer.eos_token_id
    ]
    tails = [candidate_ids(tokenizer, left, w) for w in pool]
    output = model(torch.tensor([ctx]), use_cache=True, logits_to_keep=1)
    first = output.logits[0, -1].log_softmax(-1)
    sums = [first[t[0]].item() for t in tails]
    multi = [i for i, t in enumerate(tails) if len(t) > 1]
    if multi:
        cache = output.past_key_values
        cache.batch_repeat_interleave(len(multi))
        width = max(len(tails[i]) - 1 for i in multi)
        rows = [
            tails[i][:-1] + [tokenizer.eos_token_id] * (width - len(tails[i]) + 1)
            for i in multi
        ]
        logits = model(
            torch.tensor(rows), past_key_values=cache, use_cache=True
        ).logits.log_softmax(-1)
        for row, i in enumerate(multi):
            target = tails[i][1:]
            sums[i] += logits[row, range(len(target)), target].sum().item()
    return [score / len(t) for score, t in zip(sums, tails)]


def load(baseline):
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM

    args = dict(revision=REV, local_files_only=True)
    tokenizer = AutoTokenizer.from_pretrained(MODEL, **args)
    model = (
        AutoModelForCausalLM.from_pretrained(MODEL, use_safetensors=True, **args)
        .cpu()
        .eval()
    )
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    lock = threading.Lock()

    def score(left, pool):
        with lock, torch.inference_mode():
            return score_words(model, tokenizer, left, pool)

    return Reranker(baseline, score)


def download():
    from huggingface_hub import snapshot_download

    snapshot_download(
        MODEL,
        revision=REV,
        allow_patterns=[
            "config.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "vocab.json",
            "merges.txt",
            "model.safetensors",
        ],
    )
