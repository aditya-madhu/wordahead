import React from "react";
type Row = {
  engine: string;
  config: string;
  domain: string;
  words: number;
  keys: number;
  saved: number;
  per1000: number;
  next_recall: number;
  next_top3: number;
  p95_ms: number;
  misses: { vocabulary: number; pool: number; ranking: number };
  failures?: { target: string; reason: string; suggestions: string[] }[];
};
type Report = { reserve: number; rows: Row[] };
export function Experiment() {
  const [data, set] = React.useState<Report | null>(null),
    [failed, fail] = React.useState(false),
    [domain, select] = React.useState("project");
  React.useEffect(() => {
    fetch("/api/experiment")
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(set)
      .catch(() => fail(true));
  }, []);
  return (
    <article>
      <h2>Candidate pool experiment</h2>
      {!data ? (
        <p>
          {failed
            ? "No saved candidate experiment. Run python -m wordahead.experiment --output assets/experiment.json."
            : "Loading experiment…"}
        </p>
      ) : (
        <>
          <label>
            Writing domain{" "}
            <select value={domain} onChange={(e) => select(e.target.value)}>
              {["fiction", "email", "study", "project"].map((d) => (
                <option key={d}>{d}</option>
              ))}
            </select>
          </label>
          <p>
            Compare equal-size pools with and without draft words, or increase
            the pool to 24 or 48. The draft configuration reserves{" "}
            {data.reserve} slot. The warm engine budget is 100 ms.
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {[
                    "Engine",
                    "Pool",
                    "Next-word recall",
                    "Next-word Top 3",
                    "Keys saved / 1,000",
                    "p95 ms",
                    "Misses¹",
                  ].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.rows
                  .filter((r) => r.domain === domain)
                  .map((r) => (
                    <tr key={r.config + r.engine}>
                      <th>{r.engine}</th>
                      <td>{r.config}</td>
                      <td>{(r.next_recall * 100).toFixed(1)}%</td>
                      <td>{(r.next_top3 * 100).toFixed(1)}%</td>
                      <td>{r.per1000.toFixed(1)}</td>
                      <td>{r.p95_ms.toFixed(2)}</td>
                      <td>
                        {r.misses.vocabulary} / {r.misses.pool} /{" "}
                        {r.misses.ranking}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
          <small>
            ¹ Misses by cause: absent from vocabulary, excluded from candidate
            pool, then ranked below the top three. Recall and misses use word
            starts. Savings and latency use sequential typing.
          </small>
          <details>
            <summary>Inspect missed words for the draft-aware baseline</summary>
            <ul>
              {data.rows
                .find(
                  (r) =>
                    r.domain === domain &&
                    r.config === "12 + draft" &&
                    r.engine === "N-gram",
                )
                ?.failures?.map((f, i) => (
                  <li key={i}>
                    <strong>{f.target}</strong> · {f.reason} · suggested{" "}
                    {f.suggestions.join(", ") || "nothing"}
                  </li>
                ))}
            </ul>
          </details>
        </>
      )}
    </article>
  );
}
