# WordAhead benchmark

Original fiction fixture — Centered contiguous passage, up to 240 words per test work

Demo default: N-gram baseline. Choose the greatest simulated savings among engines with warm p95 at or below 100 ms; if neither qualifies, choose the faster engine.

Test work IDs: ['bridge']. Linux-6.18.64-x86_64-with-glibc2.41, AMD EPYC 9V74 80-Core Processor, Python 3.12.16.


## N-gram baseline

Saved 54 of 132 character actions with 19 acceptances. Cold load 0.32 ms.

| Task | Eligible | Top 1 | Top 3 | Coverage | Candidate recall | OOV hits / OOV | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all | 82 | 67.1% | 75.6% | 93.9% | 81.7% | 0/12 | 0.006 | 0.013 |
| next | 23 | 43.5% | 56.5% | 100.0% | 73.9% | 0/3 | 0.009 | 0.014 |
| prefix 1 | 22 | 72.7% | 81.8% | 100.0% | 86.4% | 0/3 | 0.006 | 0.010 |
| prefix 2 | 22 | 77.3% | 86.4% | 90.9% | 86.4% | 0/3 | 0.005 | 0.007 |
| prefix 3 | 15 | 80.0% | 80.0% | 80.0% | 80.0% | 0/3 | 0.005 | 0.007 |

### Missed next words

- After 'The little gate ', target **stood**, suggestions opened, and, lay.
- After 'The little gate stood ', target **beside**, suggestions the, gate, little.
- After 'The little gate stood beside the river. The ', target **keeper**, suggestions little, lantern, ferryman.
- After ' little gate stood beside the river. The keeper ', target **lifted**, suggestions closed, lit, the.
- After 'beside the river. The keeper lifted the lantern ', target **and**, suggestions hung, shone, the.

## Transformer reranker

Saved 48 of 132 character actions with 18 acceptances. Cold load 5224.28 ms.

| Task | Eligible | Top 1 | Top 3 | Coverage | Candidate recall | OOV hits / OOV | p50 ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all | 82 | 57.3% | 73.2% | 93.9% | 81.7% | 0/12 | 43.147 | 83.833 |
| next | 23 | 21.7% | 43.5% | 100.0% | 73.9% | 0/3 | 75.911 | 99.385 |
| prefix 1 | 22 | 63.6% | 86.4% | 100.0% | 86.4% | 0/3 | 41.930 | 52.712 |
| prefix 2 | 22 | 72.7% | 86.4% | 90.9% | 86.4% | 0/3 | 40.562 | 49.421 |
| prefix 3 | 15 | 80.0% | 80.0% | 80.0% | 80.0% | 0/3 | 38.991 | 102.753 |

### Missed next words

- After '', target **the**, suggestions beyond, i'll, in.
- After 'The little ', target **gate**, suggestions little, boat, and.
- After 'The little gate ', target **stood**, suggestions and, opened, the.
- After 'The little gate stood ', target **beside**, suggestions and, the, beyond.
- After 'The little gate stood beside the ', target **river**, suggestions gate, little, bridge.


Reproduce with the commands in README.md. See docs/notes.md for the evaluation protocol.
