"""Measure first visible suggestions and settled choices in a real local browser."""

import json, math, os, socket, statistics, subprocess, sys, time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wordahead.experiment import documents
from wordahead.data import WORD


def replay(page, url):
    page.goto(url)
    page.get_by_label("Prediction model").select_option("adaptive")
    box = page.get_by_label("Your draft")
    records = []
    for domain, splits in documents().items():
        for doc_index, doc in enumerate(splits["test"]):
            words = list(WORD.finditer(doc))
            for frac in (0.25, 0.55, 0.8):
                match = words[int(frac * len(words))]
                target = match.group()
                prefix = target[:1] if frac == 0.55 else ""
                left = doc[: match.start()]
                value = left + prefix
                if not prefix and left and not left[-1].isspace():
                    continue
                page.evaluate("""()=>{document.querySelector('textarea').addEventListener('input',()=>{
                    const start=performance.now();window.firstVisible=null;
                    function check(){if(document.querySelector('.chip'))window.firstVisible=performance.now()-start;else requestAnimationFrame(check);}
                    requestAnimationFrame(check);
                },{once:true});}""")
                with page.expect_response(
                    lambda r: (
                        r.url.endswith("/api/predict")
                        and r.request.post_data_json["model"] == "ngram"
                    )
                ) as received:
                    box.fill(value)
                initial = received.value.json()
                baseline = initial["suggestions"]
                if not baseline:
                    continue
                page.wait_for_function("window.firstVisible!==null")
                latency = page.evaluate("window.firstVisible")
                if initial["uncertain"] and len(baseline) > 1:
                    expect(
                        page.get_by_text("Refined by transformer", exact=False)
                    ).to_be_visible(timeout=10000)
                    refined = True
                else:
                    refined = False
                first = page.locator(".chip").first.inner_text()
                records.append(
                    dict(
                        domain=domain,
                        document=doc_index,
                        offset=match.start(),
                        first_ms=latency,
                        refined=refined,
                        changed=first != baseline[0],
                        target=target,
                        initial=baseline[0],
                        settled=first,
                    )
                )
    return records


def main():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "wordahead.api:app",
            "--port",
            str(port),
            "--no-access-log",
        ],
        env={**os.environ, "HF_HUB_OFFLINE": "1"},
    )
    try:
        for _ in range(200):
            try:
                with urlopen(url + "/api/models", timeout=1) as response:
                    info = json.load(response)
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise RuntimeError("Server failed to start")
        if not info["models"]["transformer"]:
            raise RuntimeError("Cache the checkpoint first")
        with sync_playwright() as p:
            b = p.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH"), args=["--no-sandbox"]
            )
            page = b.new_page()
            records = replay(page, url)
            b.close()
        times = sorted(r["first_ms"] for r in records)
        out = dict(
            samples=len(times),
            median_first_ms=statistics.median(times),
            p95_first_ms=times[math.ceil(0.95 * len(times)) - 1],
            refinements=sum(r["refined"] for r in records),
            changed=sum(r["changed"] for r in records),
            records=records,
        )
        Path("assets/adaptive-replay.json").write_text(json.dumps(out, indent=2))
        print({k: v for k, v in out.items() if k != "records"})
    finally:
        server.terminate()
        server.wait(timeout=30)


if __name__ == "__main__":
    main()
