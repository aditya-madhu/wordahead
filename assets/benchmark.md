# WordAhead benchmark

Gutenberg fiction • three authors — Centered contiguous passage, up to 240 words per test work

Demo default: N-gram baseline. Choose the greatest simulated savings among engines with warm p95 at or below 100 ms; if neither qualifies, choose the faster engine.

Test work IDs: ['236']. Linux-6.18.64-x86_64-with-glibc2.41, AMD EPYC 9V74 80-Core Processor, Python 3.12.16.


## N-gram baseline

Saved 151 of 1247 character actions with 92 acceptances. Cold load 20.08 ms.

| Task | Eligible | Top 1 | Top 3 | Coverage | Candidate recall | OOV hits / OOV | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all | 788 | 29.9% | 42.3% | 98.6% | 56.5% | 0/180 | 0.038 | 0.261 |
| next | 240 | 11.7% | 22.1% | 100.0% | 31.7% | 0/47 | 0.039 | 0.397 |
| prefix 1 | 234 | 29.5% | 44.4% | 100.0% | 65.4% | 0/47 | 0.102 | 0.258 |
| prefix 2 | 193 | 43.5% | 56.5% | 97.4% | 69.9% | 0/46 | 0.028 | 0.050 |
| prefix 3 | 121 | 45.5% | 55.4% | 95.0% | 66.9% | 0/40 | 0.016 | 0.024 |

### Missed next words

- After '', target **times**, suggestions the, i, said.
- After 'times ', target **that**, suggestions as, over, five.
- After 'times that ', target **he**, suggestions she, it, the.
- After 'times that he had ', target **with**, suggestions been, to, a.
- After 'times that he had with ', target **his**, suggestions the, a, one.

## Transformer reranker

Saved 227 of 1247 character actions with 122 acceptances. Cold load 5346.71 ms.

| Task | Eligible | Top 1 | Top 3 | Coverage | Candidate recall | OOV hits / OOV | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all | 788 | 39.3% | 51.4% | 98.6% | 56.5% | 0/180 | 91.254 | 128.773 |
| next | 240 | 18.3% | 29.2% | 100.0% | 31.7% | 0/47 | 93.236 | 131.980 |
| prefix 1 | 234 | 45.3% | 59.0% | 100.0% | 65.4% | 0/47 | 86.826 | 127.398 |
| prefix 2 | 193 | 50.8% | 63.2% | 97.4% | 69.9% | 0/46 | 94.357 | 140.743 |
| prefix 3 | 121 | 51.2% | 62.0% | 95.0% | 66.9% | 0/40 | 84.482 | 124.924 |

### Missed next words

- After '', target **times**, suggestions alice, the, i.
- After 'times ', target **that**, suggestions the, and, to.
- After 'times that ', target **he**, suggestions the, they, is.
- After 'times that he had ', target **with**, suggestions been, a, to.
- After 'times that he had with his ', target **companions**, suggestions knuckles, first, head.


Reproduce with the commands in README.md. See docs/notes.md for the evaluation protocol.
