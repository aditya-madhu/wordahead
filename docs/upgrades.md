# Draft-aware completion, adaptive inference and typing trials

## Try it

1. In **Editor**, select **Load a sample → Project update**. The last two characters are “Zo”. Accept “ZoneCast”. The spelling comes from the earlier occurrence in the current text. Delete that occurrence or clear the editor and the word stops being a local candidate.
2. Switch **Use words from this draft** off to compare against the corpus vocabulary. **Candidate pool** changes how many words reach the ranker. At most three suggestions are displayed.
3. Select **Adaptive**. It requests the baseline immediately. When the runner-up baseline score is at least 65% of the leading score and multiple options are visible, a 350 ms pause triggers the cached transformer. Hovering or focusing a choice locks its order until the input changes. If the checkpoint is missing, Adaptive shows its baseline-only status. The session displays time to first suggestions and how often a completed refinement changed the first choice.
4. Open **Benchmark** and choose a writing domain. Compare pool recall with Top-3 accuracy, inspect the missed-word counts and expand the draft-aware baseline examples. The older Gutenberg comparison remains below this experiment for continuity.
5. Open **Typing trial** and start a round. Copy the target exactly. The browser rotates passages and conditions independently, with suggestions off, baseline, and transformer when available. Time runs from Start until an exact transcription. Deletion and replacement edits count as corrections. The page records accepted suggestions and elapsed time. Resetting or navigating away discards the results. Personal drafts and trial results are never uploaded or written to disk.

## What the candidate experiment measures

There are two original development and two original test documents in each everyday-writing genre. The fiction component uses three 17-word windows per split, starting at 25%, 50% and 75% of the development and test books. Fiction windows from a given split share a book. Each window starts with empty draft history. The earlier 240-word measurement remains a separate result. The original everyday samples may be reused under CC0 1.0.

The generator searches up to 48 distinct earlier words, most recent spelling first, ignoring words longer than 64 characters. The browser sends only these bounded terms and the nearby 512-character context to the local API. The active word and everything to the right of the caret are excluded. Disabling draft vocabulary sends an empty term list. Clearing, deleting, pasting or moving the caret recomputes from the actual document. Local comparisons ignore case. Accepting a word keeps the typed prefix and inserts the remaining letters with the candidate’s spelling.

We tested one, two and three reserved slots on development documents. The first two tied at 99 simulated keys saved, versus 98 for three, so the editor uses one. A prefix match gets the first local slot. At a word start, one corpus candidate precedes the reserved local entries. The remaining slots use corpus ranking. The transformer can reorder the whole pool. The 65% adaptive threshold and 350 ms delay are design settings.

All configurations use identical held-out text. Word-start accuracy uses case-folded targets. Sequential acceptance requires an exact resulting word and a saving of at least one character action. A Tab costs one action and inserts no trailing space. The timing column covers candidate construction and scoring across word starts and the prefixes the simulation reaches. Text parsing, recent-word extraction, networking, UI debounce and painting are outside that timer. The settled adaptive simulation assumes the writer waits for any eligible refinement. It is separate from the browser replay and from human performance.

Each missed next word is assigned exactly one cause: absent from the available vocabulary, available but excluded from the pool, or present in the pool but below the displayed top three. The JSON includes the document index, character offset, target and actual predictions. These records come from the bundled evaluation texts.

## Reproduce the measurements

Run from the project root with the virtual environment active. The original README covers CPU PyTorch setup. Restoring the source books needs network access only on first setup.

```bash
python scripts/fetch-books.py
python -m wordahead.experiment --output assets/experiment.json
python -m playwright install chromium
python scripts/replay-adaptive.py
```

Use `--baseline-only` and a separate output path for a quick run without transformer weights. The replay requires the cached checkpoint and Playwright. It starts a local server and samples three fixed positions per test passage. The first-suggestion timer runs from the browser input event to the first animation frame containing a suggestion. The replay waits for eligible refinements without hovering. Results are in [the experiment data](../assets/experiment.json) and [the browser replay](../assets/adaptive-replay.json). Opening the benchmark view only reads saved data.
