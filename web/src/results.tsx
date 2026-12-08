import React from "react";
import { Experiment } from "./experiment";

type Row = {
  n: number;
  top1: number;
  top3: number;
  coverage: number;
  recall: number;
  oov: number;
  oov_top3: number;
  p50_ms: number;
  p95_ms: number;
};
type Run = {
  load_ms: number;
  metrics: Record<string, Row>;
  accepted: number;
  saved: number;
  keys: number;
  failures: { context: string; target: string; predicted: string[] }[];
};
type Report = {
  source: string;
  subset: string;
  models: Record<string, Run>;
  unavailable: string[];
  conclusion: string;
};
const pct = (n: number) => (100 * n).toFixed(1) + "%";
export function Results() {
  const [report, set] = React.useState<Report | null>(null),
    [message, msg] = React.useState("Loading saved results…");
  React.useEffect(() => {
    fetch("/api/benchmark")
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(set)
      .catch(() =>
        msg(
          "No saved benchmark found. Run the benchmark command in the README.",
        ),
      );
  }, []);
  return (
    <>
      <h1>Benchmark</h1>
      <Experiment />
      {!report ? (
        <p>{message}</p>
      ) : (
        <>
          <p className="sub">
            {report.source} · {report.subset}
          </p>
          {Object.entries(report.models).map(([id, r]) => (
            <article key={id}>
              <h2>
                {id === "ngram" ? "N-gram baseline" : "Transformer reranker"}
              </h2>
              <p>
                {r.saved} / {r.keys} keystrokes saved ({pct(r.saved / r.keys)})
                · {r.accepted} acceptances · {r.load_ms.toFixed(1)} ms cold load
              </p>
              <div className="scroll">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Task",
                        "Eligible",
                        "Top 1",
                        "Top 3",
                        "Coverage",
                        "Pool recall",
                        "p50 ms",
                        "p95 ms",
                      ].map((x) => (
                        <th key={x} scope="col">
                          {x}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(r.metrics).map(([k, v]) => (
                      <tr key={k}>
                        <th scope="row">{k}</th>
                        {[
                          v.n,
                          pct(v.top1),
                          pct(v.top3),
                          pct(v.coverage),
                          pct(v.recall),
                          v.p50_ms.toFixed(2),
                          v.p95_ms.toFixed(2),
                        ].map((c, i) => (
                          <td key={i}>{c}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p>
                Out-of-vocabulary opportunities: {r.metrics.all.oov} · Top 3
                hits: {r.metrics.all.oov_top3}
              </p>
              <h2>Missed predictions</h2>
              <ul>
                {r.failures.map((f, i) => (
                  <li key={i}>
                    “{f.context ? "…" + f.context : "(start)"}” →{" "}
                    <strong>{f.target}</strong> · suggested{" "}
                    {f.predicted.join(", ") || "nothing"}
                  </li>
                ))}
              </ul>
            </article>
          ))}
          <p>{report.conclusion}</p>
          {report.unavailable.length > 0 && (
            <p className="note">Unmeasured: {report.unavailable.join(", ")}</p>
          )}
        </>
      )}
    </>
  );
}
