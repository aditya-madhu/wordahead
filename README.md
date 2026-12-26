# WordAhead

**[Try the live WordAhead editor](https://wordahead.onrender.com/)**

WordAhead predicts the next English word or finishes the word at the caret. The free hosted editor uses an n-gram model trained on *Alice’s Adventures in Wonderland*. Its benchmark view compares typing actions saved and response time with an optional CPU DistilGPT2 reranker.

## Try it in the hosted app

Choose **Load a sample → Project update**. The draft mentions `ZoneCast` once, then ends with `Zo`. Press **Tab** to accept the suggested spelling. The editor counts five keys saved because one Tab inserts the six remaining letters.

![Hosted editor offering ZoneCast for the prefix Zo after the name appeared earlier in the draft](docs/hosted-editor.png)

Open **Benchmark → Writing domain → project** to compare the models on project updates. The table shows how often the intended word entered the candidate pool, how many keys each method saved per 1,000, and how long predictions took. Transformer rows are saved evaluation results. Live transformer inference is available in the optional local setup.

![Hosted benchmark showing candidate recall, top-three accuracy, keystroke savings and latency for project updates](docs/hosted-benchmark.png)

## How a suggestion reaches the editor

```mermaid
flowchart TD
    A["Text before the caret"] --> B{"Typing a word?"}
    B -->|Yes| C["Find words matching the prefix"]
    B -->|No| D["Find likely next words"]
    C --> E["Rank using unigram, bigram and trigram counts"]
    D --> E
    A -->|Draft vocabulary enabled| F["Find a recent matching draft word"]
    E --> G["Merge and deduplicate candidates"]
    F --> G
    G -->|Hosted baseline| H["Show up to three suggestions"]
    G -->|Optional local reranker| I["Score whole candidates with DistilGPT2"]
    I --> H
```

Click a suggestion or press **Tab** for the first one. WordAhead replaces the active word, keeps surrounding punctuation and leaves the caret after the completion.

## Start the editor

Extract the archive and open a terminal **inside WordAhead**, beside this README. Install Python 3.12. The repository includes the compiled React interface, a trained Gutenberg baseline, a tiny fixture and saved benchmark summaries. Initial dependency installation requires internet access. Subsequent launches and baseline inference work offline. No Node installation, model download, API key or GPU is needed to use this build.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn wordahead.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

**macOS or Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn wordahead.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open **http://127.0.0.1:8000**. Choose **Load a sample → Alice in Wonderland** and press Tab to accept “tired”. Type the next space yourself. To test prefix completion, enter “Down the rabbit ho” and click “hole”. Use **Benchmark** to inspect saved measurements. Stop the server with Ctrl+C. Next time run only the last launch command.

For the remaining commands, use your virtual environment’s Python in place of `python`, or activate it once per new terminal with `source .venv/bin/activate` (macOS/Linux) or `.\.venv\Scripts\Activate.ps1` (PowerShell). The explicit executable paths above work without PowerShell activation.

## Draft-aware editing and typing trials

Choose **Project update** in the sample menu and accept **ZoneCast** after “Zo”. The editor takes its spelling from an earlier word in the draft. Use **Adaptive** for immediate baseline suggestions and optional delayed CPU reranking. **Typing trial** measures elapsed time, correction edits and accepted suggestions in memory. **Benchmark → Writing domain** compares 12, 24, 48, and 12 draft-aware candidates on held-out email, study, project and fiction passages.

Across 725 held-out character actions, the 12-candidate baseline saved 65 actions with the corpus alone and 110 with draft vocabulary. Increasing the corpus pool to 48 improved next-word candidate recall from 24.8% to 30.8%, while its baseline savings stayed at 65. The new task includes deliberately repeated terms. See the [upgrade guide](docs/upgrades.md) and [experiment results](docs/experiment-results.md) for the complete comparison and reproduction commands.

## How the pieces fit together

```mermaid
flowchart TD
    A["Local texts and split manifest"] --> B["Normalize and audit by work"]
    B --> C["Training counts and development tuning"]
    C --> D["Saved n-gram model and prefix index"]
    D --> E["FastAPI prediction service"]
    F["Cached DistilGPT2 weights"] --> E
    E --> G["React writing editor"]
    B --> H["Held-out typing benchmark"]
    D --> H
    F --> H
    H --> I["Saved JSON and Markdown"]
    I --> J["Benchmark view"]
```

| Path | Purpose |
|---|---|
| data/ | Manifests, original fixture documents and optional local raw books |
| wordahead/data.py, model.py | Document cleanup, split checks, counts and prefix search |
| wordahead/transformer.py | Explicit checkpoint download and local complete-word scoring |
| wordahead/api.py | FastAPI routes, input bounds, status and static frontend |
| web/src/ | React editor, range replacement logic, benchmark view and styles |
| wordahead/bench.py | Common test passages, ranking metrics, latency and typing simulation |
| assets/ | Small demo counts, split audits and measured release summaries |
| tests/, .github/workflows/ | Backend, Playwright, accessibility and offline fixture checks |

## Editing behavior

The textarea requests suggestions after a 120 ms pause. The local API receives nearby left context, the current prefix and, when enabled, up to 48 recently used draft words. The editor replaces the whole word around the caret, including its untyped suffix. Typed prefix casing and apostrophe style are preserved. Punctuation and whitespace outside that span stay exactly where they were. Acceptance places the caret just after the completed word and never appends a space.

Click any suggestion or press Tab for the top one. Escape dismisses the current list. Shift+Tab navigates normally. Tab navigates normally when no suggestion is active. Moving the caret, selecting text, changing models, starting an IME composition or disabling suggestions invalidates old responses. A failed transformer request displays an error and the model selector remains available. Drafts and session totals live in memory. The baseline starts immediately after loading its small saved counts. Leave transformer dependencies uninstalled or set WORDAHEAD_DISABLE_TRANSFORMER=1 to skip the optional checkpoint at startup.

## Rebuild the fixture, one step at a time

```bash
python -m wordahead prepare --output runs/fixture-splits.json
python -m wordahead train --model runs/fixture.json.gz
python -m wordahead predict --model runs/fixture.json.gz --context "the little "
python -m wordahead predict --model runs/fixture.json.gz --context "the little " --prefix ga
python -m wordahead benchmark --model runs/fixture.json.gz --output runs/fixture.json
```

The first command checks attribution, document boundaries and split ownership. Inspect its word counts and vocabulary coverage. Training counts only the two training works, then selects interpolation weights on the separate development work. The next two commands load the resulting artifact. On this fixture they return `gate, boat, the` and `gate, garden`. The final command evaluates the original story **Bridge**, and writes both JSON and Markdown. A missing transformer is recorded explicitly.

## Reproduce the Gutenberg experiment

The bundled demo opens without the raw books. To rebuild it, restore the recorded editions from the GITenberg mirrors, using the checksums in the manifest.

```bash
python scripts/fetch-books.py
python -m wordahead prepare --manifest data/gutenberg.json --output runs/gutenberg-splits.json
python -m wordahead train --manifest data/gutenberg.json --model runs/gutenberg.json.gz
python -m wordahead benchmark --manifest data/gutenberg.json --model runs/gutenberg.json.gz --limit 240 --output runs/gutenberg.json --require-transformer
```

The last command requires the optional setup below. Omit --require-transformer to evaluate the baseline when the checkpoint is unavailable. To use your own local UTF-8 editions, copy the manifest beside the originals, set file paths relative to the manifest, record work and author identities, source URLs, acquisition dates, split assignments and SHA-256 values, then pass its path via --manifest. For matching editions you can instead place files directly at data/raw/11.txt, 55.txt and 236.txt. See [data and model notes](docs/notes.md) for edition handling and limitations.

To display a new report, set WORDAHEAD_REPORT to its JSON path before launch. Set WORDAHEAD_MODEL to a different saved count artifact to switch the editor corpus. Shell example: `export WORDAHEAD_REPORT=runs/gutenberg.json`. PowerShell example: `$env:WORDAHEAD_REPORT="runs/gutenberg.json"`. See [.env.example](.env.example) for supported variables. Set them in the shell; the server reads the process environment.

## Enable the transformer

Use the same Python 3.12 virtual environment. Install the CPU wheel on Windows or Linux:

```bash
python -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
```

On a supported macOS Apple Silicon system use `python -m pip install torch==2.8.0`. WordAhead explicitly selects CPU. Then, on either platform:

```bash
python -m pip install -r requirements-transformer.txt
python -m wordahead download
python -m wordahead smoke
python scripts/check-transformer.py
```

The download step populates the Hugging Face cache at the exact revision listed in docs/notes.md. Smoke checks exercise actual local inference. The reference check compares batched scores with independent forward passes, including words split into multiple subword tokens. Restart the server and select **Transformer reranker**. Its candidate list comes from the active baseline and optional draft words; with draft vocabulary off, a word absent from the training vocabulary cannot appear. Setup fetches weights once. Inference requires no internet connection.

## API example

With the server running, open http://127.0.0.1:8000/docs for the interactive API, or run these lines in Python from a second terminal:

```python
import json
from urllib.request import Request, urlopen
url = "http://127.0.0.1:8000"
print(json.load(urlopen(url + "/api/models")))
payload = {"context": "Down the rabbit ", "prefix": "ho", "model": "ngram"}
req = Request(url + "/api/predict", data=json.dumps(payload).encode(),
              headers={"Content-Type": "application/json"})
print(json.load(urlopen(req)))
```

| Route | Contract |
|---|---|
| GET /api/health | Service readiness |
| GET /api/models | Loaded baseline corpus and availability of each model |
| POST /api/predict | Returns model, mode, up to three suggestions and inference_ms |
| GET /api/benchmark | Reads saved JSON or returns 404 if missing |

An empty prefix requests next-word prediction. An unmatched prefix yields a successful empty list. Context is capped at 512 characters, prefix at 64, and request body at 8 KiB. A malformed request returns 422, an oversized body returns 413, and an unavailable requested engine returns 503.

## Frontend development and verification

Use Node 22 LTS and Python 3.12. Run commands from the repository root:

**Windows PowerShell**

If you followed the Windows setup above, run these commands from the repository root. This keeps Playwright and pytest in the same environment as the app.

```powershell
npm --prefix web ci
npm --prefix web test
npm --prefix web run build
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest -q
```

**macOS or Linux with the virtual environment activated**

```bash
npm --prefix web ci
npm --prefix web test
npm --prefix web run build
python -m pip install -r requirements-test.txt
python -m playwright install chromium
python -m pytest -q
```

On a minimal Linux CI host use `python -m playwright install --with-deps chromium`. If using a system Chromium executable, set CHROMIUM_PATH to its absolute path. The browser tests start their own temporary loopback server with the tiny fixture. They exercise real editing, paste, selection, Tab/Escape, delayed responses and WCAG A/AA automated checks. The separate real-model smoke command requires the cached checkpoint.

For hot reload, run the API at 127.0.0.1:8000 and `npm --prefix web run dev` in another terminal. Open http://127.0.0.1:5173. The Vite dev server proxies /api to the local FastAPI service. Production launch uses the checked-in web/dist from the same React source.

## Results and interview guide

On the 240-word held-out passage from *The Jungle Book*, ordinary typing required 1,247 character actions. The transformer saved 76 more actions, while its warm p95 exceeded the demo’s 100 ms engine budget. The editor therefore starts with the n-gram baseline.

| Engine | Simulated savings | Next-word Top 3 | Warm p50 | Warm p95 |
|---|---:|---:|---:|---:|
| N-gram baseline | 151 keys (12.1%) | 22.1% | 0.038 ms | 0.261 ms |
| Transformer reranker | 227 keys (18.2%) | 29.2% | 91.254 ms | 128.773 ms |

Latency pools 788 next-word and prefix opportunities on the same CPU. On next-word trials the intended word appeared in the twelve-candidate pool only 31.7% of the time. Expanding candidate recall is a concrete route to improving both quality and savings.

Read the [measured Gutenberg comparison](assets/benchmark.md), [original fixture comparison](assets/fixture-benchmark.md), [evaluation policy and caveats](docs/notes.md) and [three-minute interview walkthrough](docs/demo.md). The benchmark screen reads saved results on demand. Its latency figures are engine-only; its keystroke totals come from a deterministic simulation.
