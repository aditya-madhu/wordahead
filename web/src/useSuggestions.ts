import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { position, recentWords } from "./edit";
type Result = { key: string; words: string[]; source: string };
export function useSuggestions(
  text: string,
  sel: number[],
  model: string,
  active: boolean,
  transformer: boolean,
  draft: boolean,
  size: number,
) {
  const key = JSON.stringify([
    text,
    sel,
    model,
    active,
    draft,
    size,
    transformer,
  ]);
  const [result, setResult] = useState<Result>({
    key: "",
    words: [],
    source: "",
  });
  const [status, setStatus] = useState("");
  const [latency, setLatency] = useState<number | null>(null);
  const [counts, setCounts] = useState({ refinements: 0, changed: 0 });
  const locked = useRef(false),
    started = useRef(0),
    first = useRef(false);
  useLayoutEffect(() => {
    if (!active || result.key !== key || !result.words.length || first.current)
      return;
    const frame = requestAnimationFrame(() => {
      first.current = true;
      setLatency(performance.now() - started.current);
    });
    return () => cancelAnimationFrame(frame);
  }, [key, result, active]);
  useEffect(() => {
    const p = position(text, sel[0], sel[1]);
    locked.current = false;
    first.current = false;
    started.current = performance.now();
    if (!active || !p) return;
    const controller = new AbortController();
    let current = true;
    let refinement: ReturnType<typeof setTimeout> | undefined;
    const adaptive = model === "adaptive";
    const recent = draft ? recentWords(text.slice(0, p.anchor)) : [];
    async function fetchWords(id: string) {
      const r = await fetch("/api/predict", {
        method: "POST",
        signal: controller.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          model: id,
          context: p!.context,
          prefix: p!.prefix,
          recent,
          pool_size: size,
        }),
      });
      if (!r.ok) throw Error();
      const data = await r.json();
      if (data.model !== id) throw Error();
      return data as { suggestions: string[]; uncertain: boolean };
    }
    setStatus("Finding suggestions…");
    const timer = setTimeout(
      async () => {
        try {
          const id = adaptive ? "ngram" : model;
          const initial = await fetchWords(id);
          if (!current) return;
          setResult({ key, words: initial.suggestions, source: id });
          setStatus(initial.suggestions.length ? "" : "No matching words.");
          if (
            adaptive &&
            transformer &&
            initial.uncertain &&
            initial.suggestions.length > 1
          ) {
            refinement = setTimeout(async () => {
              if (locked.current) return;
              try {
                const next = await fetchWords("transformer");
                if (!current || locked.current) return;
                setResult({
                  key,
                  words: next.suggestions,
                  source: "transformer",
                });
                setCounts((c) => ({
                  refinements: c.refinements + 1,
                  changed:
                    c.changed +
                    Number(next.suggestions[0] !== initial.suggestions[0]),
                }));
              } catch {
                if (current)
                  setStatus(
                    "Refinement unavailable. Showing the baseline suggestions.",
                  );
              }
            }, 350);
          }
        } catch {
          if (current) {
            setResult({ key, words: [], source: "" });
            setStatus(
              "Prediction failed. Check the local API or switch models.",
            );
          }
        }
      },
      adaptive ? 0 : 120,
    );
    return () => {
      current = false;
      clearTimeout(timer);
      clearTimeout(refinement);
      controller.abort();
    };
  }, [key]);
  return {
    words: active && key === result.key ? result.words : [],
    source: result.key === key ? result.source : "",
    status,
    latency,
    counts,
    freeze: () => {
      locked.current = true;
    },
  };
}
