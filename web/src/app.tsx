import React from "react";
import { createRoot } from "react-dom/client";
import { applyWord, position } from "./edit.ts";
import { Trial } from "./trial";
import { useSuggestions } from "./useSuggestions";
import { Results } from "./results.tsx";
const { useState, useEffect, useRef } = React;
const samples: Record<string, string> = {
  "Alice in Wonderland": "Alice was beginning to get very ",
  "Down the rabbit hole": "Down the rabbit ",
  "At the gate": "The keeper waited at the little ",
  "By the river": "Beyond the bridge the lantern ",
  "A short email": "I'll send you the li",
  "Project update": "I deployed ZoneCast yesterday. Today I opened Zo",
  "Meeting notes": "Tomorrow we should discuss the ",
};
const names: Record<string, string> = {
  ngram: "N-gram baseline",
  adaptive: "Adaptive",
  transformer: "Transformer reranker",
};
function App() {
  const [page, setPage] = useState("Editor"),
    [text, setText] = useState(""),
    [model, setModel] = useState("ngram");
  const [enabled, toggle] = useState(true),
    [ime, setIme] = useState(false),
    [status, setStatus] = useState("");
  const [sel, setSel] = useState([0, 0]),
    [focused, focus] = useState(false),
    [dismiss, hide] = useState("");
  const [info, setInfo] = useState<{
    models: Record<string, boolean>;
    corpus: string;
  } | null>(null);
  const [draft, setDraft] = useState(true),
    [size, setSize] = useState(12);
  const [stats, setStats] = useState({ accepted: 0, saved: 0 });
  const field = useRef<HTMLTextAreaElement>(null);
  const key = JSON.stringify([text, sel, model, ime, enabled, page]);
  const active =
    enabled && !ime && page === "Editor" && key !== dismiss && focused;
  const available = info?.models[model === "adaptive" ? "ngram" : model];
  const p = position(text, sel[0], sel[1]);
  const prediction = useSuggestions(
    text,
    sel,
    model,
    Boolean(active && available),
    !!info?.models.transformer,
    draft,
    size,
  );
  const options = prediction.words;
  useEffect(() => {
    fetch("/api/models")
      .then((r) => r.json())
      .then(setInfo)
      .catch(() => setStatus("Prediction service unavailable. Try again shortly."));
  }, []);
  function sync(el: HTMLTextAreaElement) {
    setSel([el.selectionStart, el.selectionEnd]);
  }
  useEffect(() => {
    const el = field.current;
    if (!el) return;
    const moved = () => {
      if (document.activeElement === el) sync(el);
    };
    el.addEventListener("selectionchange", moved);
    document.addEventListener("selectionchange", moved);
    return () => {
      el.removeEventListener("selectionchange", moved);
      document.removeEventListener("selectionchange", moved);
    };
  }, [page]);
  function replace(next: string, caret: number) {
    const el = field.current!;
    el.value = next;
    el.focus();
    el.setSelectionRange(caret, caret);
    setText(next);
    setSel([caret, caret]);
    hide("");
  }
  function accept(w: string) {
    const el = field.current!;
    if (
      !options.includes(w) ||
      el.value !== text ||
      el.selectionStart !== sel[0] ||
      el.selectionEnd !== sel[1]
    )
      return false;
    const edit = applyWord(text, sel[0], w);
    if (edit) {
      replace(edit.text, edit.caret);
      setStats((s) => ({
        accepted: s.accepted + 1,
        saved: s.saved + edit.saved,
      }));
      return true;
    }
    return false;
  }
  const message = !enabled
    ? "Suggestions paused."
    : available === false
      ? "Transformer unavailable. Cache the checkpoint or select the baseline."
      : !info
        ? status || "Connecting to the prediction service…"
        : ime
          ? "Composing…"
          : !p
            ? "Move the caret to a word or space."
            : !active
              ? "Type or move the caret for suggestions."
              : prediction.status;
  return (
    <>
      <header>
        <div className="brand">
          <span className="mark" aria-hidden="true">
            W
          </span>
          WordAhead
        </div>
        <nav aria-label="Workspace">
          {["Editor", "Benchmark", "Typing trial"].map((v) => (
            <button
              key={v}
              aria-current={page === v ? "page" : undefined}
              onClick={() => setPage(v)}
            >
              {v}
            </button>
          ))}
        </nav>
      </header>
      <main>
        {page === "Typing trial" ? (
          <Trial transformer={!!info?.models.transformer} />
        ) : page === "Benchmark" ? (
          <Results />
        ) : (
          <>
            <h1>Writing studio</h1>
            <p className="sub">
              Suggestions use nearby text sent to the WordAhead server. Draft vocabulary also sends recently used words when enabled.
            </p>
            <div className="grid">
              <section className="paper" aria-label="Writing area">
                <div className="tools">
                  <label htmlFor="draft" className="label">
                    Your draft
                  </label>
                  <div className="tools">
                    <select
                      aria-label="Load sample"
                      value=""
                      onChange={(e) => {
                        const s = samples[e.target.value];
                        if (s) replace(s, s.length);
                      }}
                    >
                      <option value="">Load a sample</option>
                      {Object.keys(samples).map((s) => (
                        <option key={s}>{s}</option>
                      ))}
                    </select>
                    <button onClick={() => replace("", 0)}>Clear</button>
                  </div>
                </div>
                <textarea
                  id="draft"
                  ref={field}
                  value={text}
                  spellCheck={false}
                  placeholder="Alice was beginning to get very …"
                  onChange={(e) => {
                    setText(e.target.value);
                    sync(e.target);
                    hide("");
                  }}
                  onSelect={(e) => sync(e.currentTarget)}
                  onFocus={() => focus(true)}
                  onBlur={(e) => {
                    if (!(e.relatedTarget as HTMLElement)?.closest(".chips"))
                      focus(false);
                  }}
                  onCompositionStart={() => setIme(true)}
                  onCompositionEnd={() => setIme(false)}
                  onKeyDown={(e) => {
                    if (ime || e.nativeEvent.isComposing) return;
                    if (e.key === "Escape") {
                      hide(key);
                      return;
                    }
                    if (
                      e.key === "Tab" &&
                      !e.shiftKey &&
                      options[0] &&
                      accept(options[0])
                    ) {
                      e.preventDefault();
                    }
                  }}
                />
                <div className="rule label">
                  {p?.prefix ? "Complete this word" : "Next word"}
                </div>
                <div className="chips" aria-live="polite">
                  {options.length ? (
                    options.map((w) => (
                      <button
                        className="chip"
                        key={w}
                        onPointerEnter={prediction.freeze}
                        onFocus={prediction.freeze}
                        onMouseDown={(e) => e.preventDefault()}
                        onClick={() => accept(w)}
                      >
                        {w}
                      </button>
                    ))
                  ) : (
                    <small>{message}</small>
                  )}
                </div>
                <div className="foot">
                  <kbd>Tab</kbd> accept first <kbd>Esc</kbd> dismiss
                </div>
              </section>
              <aside>
                <h2>Studio settings</h2>
                <label>
                  Prediction model
                  <select
                    value={model}
                    onChange={(e) => setModel(e.target.value)}
                  >
                    {Object.entries(names).map(([id, n]) => (
                      <option value={id} key={id}>
                        {n}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Candidate pool
                  <select
                    value={size}
                    onChange={(e) => setSize(Number(e.target.value))}
                  >
                    {[12, 24, 48].map((n) => (
                      <option key={n}>{n}</option>
                    ))}
                  </select>
                </label>
                <label>
                  <input
                    type="checkbox"
                    checked={draft}
                    onChange={(e) => setDraft(e.target.checked)}
                  />{" "}
                  Use words from this draft
                </label>
                {model === "adaptive" && (
                  <p aria-live="polite">
                    {prediction.source === "transformer"
                      ? "Refined by transformer"
                      : "Baseline first"}{" "}
                    ·{" "}
                    {info?.models.transformer
                      ? "refinement enabled"
                      : "transformer unavailable"}
                    <br />
                    {prediction.latency !== null &&
                      `First suggestions: ${prediction.latency.toFixed(0)} ms. `}
                    {prediction.counts.changed} top choices changed in{" "}
                    {prediction.counts.refinements} refinements.{" "}
                    {prediction.status.startsWith("Refinement unavailable") &&
                      prediction.status}
                  </p>
                )}
                <small>{info?.corpus || "Prediction service"}</small>
                <label>
                  <input
                    type="checkbox"
                    checked={enabled}
                    onChange={() => toggle((v) => !v)}
                  />{" "}
                  Enable suggestions
                </label>
                <h2 className="rule">This session</h2>
                <p>
                  <span className="stat">{stats.accepted}</span> accepted
                </p>
                <p>
                  <span className="stat">{stats.saved}</span> estimated keys
                  saved
                </p>
                <small>
                  Each acceptance costs one action. Spaces are typed separately.
                </small>
              </aside>
            </div>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
