import React, { useRef, useState } from "react";
import { applyWord } from "./edit";
import { useSuggestions } from "./useSuggestions";
const passages = [
  "The river flows under the bridge. The bridge leads to the garden.",
  "The lantern hangs beside the gate. The gate opens to the river.",
  "The garden lies beyond the bridge. The bridge crosses the river.",
];
const labels: Record<string, string> = {
  off: "Suggestions off",
  ngram: "N-gram baseline",
  transformer: "Transformer reranker",
};
type Round = { model: string; target: string };
type RecordRow = {
  model: string;
  ms: number;
  corrections: number;
  accepted: number;
};
export function makeRounds(
  transformer: boolean,
  modeOffset: number,
  textOffset: number,
): Round[] {
  const modes = transformer
    ? ["off", "ngram", "transformer"]
    : ["off", "ngram"];
  return modes.map((_, i) => ({
    model: modes[(i + modeOffset) % modes.length],
    target: passages[(i + textOffset) % passages.length],
  }));
}
export function Trial({ transformer }: { transformer: boolean }) {
  const [rounds, schedule] = useState<Round[]>([]),
    [results, log] = useState<RecordRow[]>([]);
  const [running, run] = useState(false),
    [text, setText] = useState(""),
    [sel, select] = useState([0, 0]);
  const [ime, compose] = useState(false),
    [focused, focus] = useState(false),
    [dismiss, hide] = useState("");
  const start = useRef(0),
    accepted = useRef(0),
    corrections = useRef(0),
    box = useRef<HTMLTextAreaElement>(null);
  const round = rounds[results.length];
  const key = JSON.stringify([text, sel]);
  const preds = useSuggestions(
    text,
    sel,
    round?.model || "ngram",
    running && focused && !ime && dismiss !== key && round?.model !== "off",
    transformer,
    true,
    12,
  );
  function begin() {
    if (!rounds.length) {
      const random = crypto.getRandomValues(new Uint32Array(2));
      schedule(makeRounds(transformer, random[0], random[1]));
    }
    accepted.current = 0;
    corrections.current = 0;
    setText("");
    select([0, 0]);
    hide("");
    run(true);
    start.current = performance.now();
    requestAnimationFrame(() => box.current?.focus());
  }
  function update(next: string, caret: number, end = caret) {
    setText(next);
    select([caret, end]);
    hide("");
    if (next === round.target) {
      log([
        ...results,
        {
          model: round.model,
          ms: performance.now() - start.current,
          corrections: corrections.current,
          accepted: accepted.current,
        },
      ]);
      run(false);
    }
  }
  function accept(word: string) {
    const el = box.current;
    if (
      !el ||
      ime ||
      !preds.words.includes(word) ||
      el.value !== text ||
      el.selectionStart !== sel[0] ||
      el.selectionEnd !== sel[1]
    )
      return false;
    const edit = applyWord(text, sel[0], word);
    if (!edit) return false;
    accepted.current++;
    el.value = edit.text;
    el.focus();
    el.setSelectionRange(edit.caret, edit.caret);
    update(edit.text, edit.caret);
    return true;
  }
  return (
    <>
      <h1>Typing trial</h1>
      <p className="sub">
        Copy each passage exactly. Timing starts when you start a round and
        stops at an exact match. Leaving the trial clears its results.
      </p>
      {!rounds.length && (
        <p>
          {transformer
            ? "Three conditions: suggestions off, baseline and transformer."
            : "Two conditions: suggestions off and baseline. Cache the transformer for a three-condition trial."}{" "}
          Each session rotates the condition and passage order. Pasting is
          disabled.
        </p>
      )}
      {running && round ? (
        <section className="paper">
          <h2>
            Round {results.length + 1} · {labels[round.model]}
          </h2>
          <p id="copy-target">{round.target}</p>
          <label htmlFor="copy-text">Your transcription</label>
          <textarea
            id="copy-text"
            ref={box}
            aria-describedby="copy-target"
            spellCheck={false}
            value={text}
            onPaste={(e) => e.preventDefault()}
            onDrop={(e) => e.preventDefault()}
            onFocus={() => focus(true)}
            onBlur={() => focus(false)}
            onCompositionStart={() => compose(true)}
            onCompositionEnd={() => compose(false)}
            onSelect={(e) =>
              select([
                e.currentTarget.selectionStart,
                e.currentTarget.selectionEnd,
              ])
            }
            onChange={(e) => {
              const kind = (e.nativeEvent as InputEvent).inputType || "";
              if (
                kind.startsWith("delete") ||
                kind === "insertReplacementText" ||
                sel[0] !== sel[1]
              )
                corrections.current++;
              update(
                e.target.value,
                e.target.selectionStart,
                e.target.selectionEnd,
              );
            }}
            onKeyDown={(e) => {
              if (ime || e.nativeEvent.isComposing) return;
              if (e.key === "Escape") hide(key);
              if (
                e.key === "Tab" &&
                !e.shiftKey &&
                preds.words[0] &&
                accept(preds.words[0])
              )
                e.preventDefault();
            }}
          />
          <div className="chips" aria-live="polite">
            {preds.words.map((w) => (
              <button
                key={w}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => accept(w)}
              >
                {w}
              </button>
            ))}
            {preds.status.startsWith("Prediction failed") && preds.status}
          </div>
        </section>
      ) : (
        (!rounds.length || round) && (
          <button onClick={begin}>
            {rounds.length ? "Start next round" : "Start trial"}
          </button>
        )
      )}
      {!!results.length && (
        <article>
          <h2>Your results</h2>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {["Condition", "Time", "Corrections", "Accepted"].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {results.map((r) => (
                  <tr key={r.model}>
                    <th>{labels[r.model]}</th>
                    <td>{(r.ms / 1000).toFixed(2)} s</td>
                    <td>{r.corrections}</td>
                    <td>{r.accepted}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            Corrections count deletion and replacement edits. These are
            individual observations.
          </p>
        </article>
      )}
      {!!rounds.length && (
        <button
          onClick={() => {
            schedule([]);
            log([]);
            run(false);
            setText("");
          }}
        >
          Reset trial
        </button>
      )}
    </>
  );
}
