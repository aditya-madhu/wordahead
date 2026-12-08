import argparse
import json
from pathlib import Path
from .data import prepare, WORD, AmbiguousCorpus
from .model import Baseline
from .bench import run, report, passages
from .transformer import download


def write(path, obj):
    p = Path(path)
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")


def main():
    p = argparse.ArgumentParser(prog="python -m wordahead")
    p.add_argument(
        "action",
        choices=["prepare", "train", "predict", "benchmark", "download", "smoke"],
    )
    p.add_argument("--manifest", default="data/fixture.json")
    p.add_argument("--model", default="assets/fixture.json.gz")
    p.add_argument("--output", default="runs/result.json")
    p.add_argument("--context", default="the little ")
    p.add_argument("--prefix", default="")
    p.add_argument("--limit", type=int, default=240)
    p.add_argument("--require-transformer", action="store_true")
    a = p.parse_args()
    if a.limit < 1:
        p.error("--limit must be positive")
    if a.action == "download":
        download()
        return
    if a.action in {"predict", "smoke"}:
        b = Baseline.load(a.model)
        if a.action == "smoke":
            from .transformer import load

            b = load(b)
            assert b.rank("the little ", "ga")[0].startswith("ga")
        print(b.rank(a.context, a.prefix))
        return
    try:
        corpus = prepare(a.manifest)
    except AmbiguousCorpus as exc:
        issue_path = Path(a.output).with_suffix(".issues.json")
        write(issue_path, exc.issues)
        p.exit(2, f"Ambiguous document boundaries. Inspect {issue_path}\n")
    if a.action == "prepare":
        write(
            a.output,
            {
                **corpus,
                "docs": [
                    {k: v for k, v in d.items() if k != "text"} for d in corpus["docs"]
                ],
            },
        )
        print(corpus["stats"])
    elif a.action == "train":
        model = Baseline.train(corpus)
        candidates = [(0.1, 0.3, 0.6), (0.2, 0.4, 0.4), (0.05, 0.2, 0.75)]
        trials = []
        for weights in candidates:
            model.meta["weights"] = weights
            hits = 0
            for passage in passages(corpus, "dev", 240):
                for match in WORD.finditer(passage):
                    hits += match.group().lower() in model.rank(
                        passage[max(0, match.start() - 512) : match.start()]
                    )
            trials.append(hits)
        model.meta.update(
            weights=candidates[trials.index(max(trials))], dev_top3_hits=trials
        )
        model.save(a.model)
        print(model.meta)
    else:
        r = run(corpus, a.model, a.limit, a.require_transformer)
        write(a.output, r)
        Path(a.output).with_suffix(".md").write_text(report(r), encoding="utf8")
        print(report(r))


if __name__ == "__main__":
    main()
