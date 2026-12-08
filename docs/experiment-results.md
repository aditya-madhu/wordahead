# Candidate-pool experiment

Nine held-out passages contained 117 words and 725 character actions. Three passages came from one fiction work and six were original everyday documents. These small samples test specific editing behaviors. See [the protocol](upgrades.md) for development data, sampling and case handling.

| Engine | Pool | Keys saved / 725 | Keys saved per 1,000 | Next-word pool recall | Next-word Top 3 |
|---|---|---:|---:|---:|---:|
| N-gram | 12 | 65 | 89.7 | 24.8% | 17.9% |
| N-gram | 24 | 65 | 89.7 | 26.5% | 17.9% |
| N-gram | 48 | 65 | 89.7 | 30.8% | 17.9% |
| N-gram | 12 + draft | 110 | 151.7 | 24.8% | 17.1% |
| Transformer | 12 | 71 | 97.9 | 24.8% | 22.2% |
| Transformer | 24 | 67 | 92.4 | 26.5% | 21.4% |
| Transformer | 48 | 70 | 96.6 | 30.8% | 23.1% |
| Transformer | 12 + draft | 115 | 158.6 | 24.8% | 22.2% |
| Adaptive (settled) | 12 + draft | 112 | 154.5 | 24.8% | 17.9% |

The draft-aware baseline gained 45 simulated actions, with most of the gain coming from email, study notes and project updates. Widening the corpus-only pool improved word-start recall, but did not move new words into the baseline’s first three choices. Settled adaptive suggestions saved two more actions than the draft-aware baseline. The always-on transformer saved five more.

## Browser replay

Chromium presented the first suggestions in 17.1 ms median and 22.2 ms p95 across 27 sampled positions. The UI applied 6 refinements, changing the leading choice 4 times. This is an automated timing replay on the build machine. No human typing-speed result is claimed.

## Results by writing domain

### Email

| Engine | Pool | Saved / ordinary keys | p95 engine ms | Vocabulary / pool / rank misses |
|---|---|---:|---:|---|
| N-gram | 12 | 17 / 150 | 0.37 | 13 / 4 / 0 |
| N-gram | 24 | 17 / 150 | 0.28 | 13 / 4 / 0 |
| N-gram | 48 | 17 / 150 | 0.38 | 13 / 4 / 0 |
| N-gram | 12 + draft | 30 / 150 | 0.38 | 10 / 7 / 1 |
| Transformer | 12 | 11 / 150 | 89.92 | 13 / 4 / 0 |
| Transformer | 24 | 11 / 150 | 106.56 | 13 / 4 / 1 |
| Transformer | 48 | 11 / 150 | 118.05 | 13 / 4 / 1 |
| Transformer | 12 + draft | 25 / 150 | 97.02 | 10 / 7 / 0 |
| Adaptive (settled) | 12 + draft | 31 / 150 | 77.02 | 10 / 7 / 1 |

### Study

| Engine | Pool | Saved / ordinary keys | p95 engine ms | Vocabulary / pool / rank misses |
|---|---|---:|---:|---|
| N-gram | 12 | 9 / 164 | 0.24 | 15 / 4 / 0 |
| N-gram | 24 | 9 / 164 | 0.24 | 15 / 4 / 0 |
| N-gram | 48 | 9 / 164 | 0.25 | 15 / 4 / 0 |
| N-gram | 12 + draft | 21 / 164 | 0.24 | 13 / 6 / 0 |
| Transformer | 12 | 10 / 164 | 73.01 | 15 / 4 / 0 |
| Transformer | 24 | 10 / 164 | 85.58 | 15 / 4 / 0 |
| Transformer | 48 | 9 / 164 | 109.29 | 15 / 4 / 0 |
| Transformer | 12 + draft | 22 / 164 | 82.55 | 13 / 6 / 0 |
| Adaptive (settled) | 12 + draft | 22 / 164 | 76.99 | 13 / 6 / 0 |

### Project

| Engine | Pool | Saved / ordinary keys | p95 engine ms | Vocabulary / pool / rank misses |
|---|---|---:|---:|---|
| N-gram | 12 | 7 / 157 | 0.23 | 14 / 5 / 0 |
| N-gram | 24 | 7 / 157 | 0.23 | 14 / 5 / 0 |
| N-gram | 48 | 7 / 157 | 0.25 | 14 / 5 / 0 |
| N-gram | 12 + draft | 26 / 157 | 0.25 | 11 / 8 / 0 |
| Transformer | 12 | 8 / 157 | 78.61 | 14 / 5 / 0 |
| Transformer | 24 | 8 / 157 | 74.73 | 14 / 5 / 1 |
| Transformer | 48 | 9 / 157 | 87.17 | 14 / 5 / 2 |
| Transformer | 12 + draft | 24 / 157 | 90.16 | 11 / 8 / 0 |
| Adaptive (settled) | 12 + draft | 24 / 157 | 72.58 | 11 / 8 / 0 |

### Fiction

| Engine | Pool | Saved / ordinary keys | p95 engine ms | Vocabulary / pool / rank misses |
|---|---|---:|---:|---|
| N-gram | 12 | 32 / 254 | 0.29 | 13 / 20 / 8 |
| N-gram | 24 | 32 / 254 | 0.30 | 13 / 18 / 10 |
| N-gram | 48 | 32 / 254 | 0.31 | 13 / 13 / 15 |
| N-gram | 12 + draft | 33 / 254 | 0.32 | 11 / 22 / 8 |
| Transformer | 12 | 42 / 254 | 82.94 | 13 / 20 / 3 |
| Transformer | 24 | 38 / 254 | 92.91 | 13 / 18 / 4 |
| Transformer | 48 | 41 / 254 | 101.44 | 13 / 13 / 6 |
| Transformer | 12 + draft | 44 / 254 | 84.34 | 11 / 22 / 3 |
| Adaptive (settled) | 12 + draft | 35 / 254 | 74.15 | 11 / 22 / 7 |
