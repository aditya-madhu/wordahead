"""Optional checkpoint smoke and numerical equivalence check; requires cached weights."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from wordahead.transformer import MODEL, REV, score_words, candidate_ids

torch.set_num_threads(4)
args = dict(revision=REV, local_files_only=True)
tok = AutoTokenizer.from_pretrained(MODEL, **args)
model = (
    AutoModelForCausalLM.from_pretrained(MODEL, use_safetensors=True, **args)
    .cpu()
    .eval()
)
pool = ["river", "ferryman", "lantern", "uncharacteristically"]
with torch.inference_mode():
    for left in ["", "the little ", "Next\n"]:
        ctx = tok.encode(left[:-1] if left.endswith(" ") else left)[-64:] or [
            tok.eos_token_id
        ]
        expected = []
        for word in pool:
            tail = candidate_ids(tok, left, word)
            ids = torch.tensor([ctx + tail])
            logits = (
                model(ids, use_cache=False).logits[0, len(ctx) - 1 : -1].log_softmax(-1)
            )
            expected.append(logits[range(len(tail)), tail].mean().item())
        actual = score_words(model, tok, left, pool)
        torch.testing.assert_close(
            torch.tensor(actual), torch.tensor(expected), rtol=2e-5, atol=2e-5
        )
        assert any(len(candidate_ids(tok, left, w)) > 1 for w in pool)
print(
    "Batched complete-word scores match single-candidate CPU reference for three contexts."
)
