"""Browser integration. The server binds to a fresh loopback port for each run."""

import os
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
import pytest
from playwright.sync_api import sync_playwright, expect


@pytest.fixture(scope="module")
def studio():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    env = {
        **os.environ,
        "WORDAHEAD_DISABLE_TRANSFORMER": "1",
        "WORDAHEAD_MODEL": "assets/fixture.json.gz",
        "WORDAHEAD_REPORT": "assets/fixture-benchmark.json",
    }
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
        env=env,
    )
    try:
        for _ in range(100):
            try:
                with urlopen(url + "/api/health", timeout=1):
                    break
            except OSError:
                time.sleep(0.1)
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=os.environ.get("CHROMIUM_PATH"),
                args=["--no-sandbox", "--disable-gpu"],
            )
            yield browser, url
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


@pytest.fixture
def page(studio):
    b, url = studio
    context = b.new_context(
        viewport={"width": 1250, "height": 820},
        permissions=["clipboard-read", "clipboard-write"],
    )
    page = context.new_page()
    page.goto(url)
    yield page
    context.close()


def test_real_edits_and_navigation(page):
    box = page.get_by_label("Your draft")
    box.fill("the little ")
    expect(page.get_by_role("button", name="gate", exact=True)).to_be_visible()
    box.press("Tab")
    expect(box).to_have_value("the little gate")
    box.fill("the little gaXYZ, then.")
    box.evaluate(
        "(e)=>{e.setSelectionRange(13,13);e.dispatchEvent(new Event('select',{bubbles:true}));}"
    )
    expect(page.get_by_role("button", name="gate", exact=True)).to_be_visible()
    page.get_by_role("button", name="gate", exact=True).click()
    expect(box).to_have_value("the little gate, then.")
    assert box.evaluate("e=>e.selectionStart") == 15
    box.fill("the little ")
    expect(page.get_by_role("button", name="gate", exact=True)).to_be_visible()
    box.press("Escape")
    expect(page.locator(".chip")).to_have_count(0)
    box.press("Tab")
    expect(box).not_to_be_focused()


def test_paste_composition_and_unavailable(page):
    box = page.get_by_label("Your draft")
    box.focus()
    page.evaluate('navigator.clipboard.writeText("the little ga")')
    box.press("Control+v")
    expect(box).to_have_value("the little ga")
    expect(page.locator(".chip").first).to_be_visible()
    box.dispatch_event("compositionstart")
    expect(page.locator(".chip")).to_have_count(0)
    box.dispatch_event("compositionend")
    expect(page.locator(".chip").first).to_be_visible()
    box.press("Control+a")
    expect(page.locator(".chip")).to_have_count(0)
    page.get_by_label("Prediction model").select_option("transformer")
    expect(page.get_by_text("Transformer unavailable.", exact=False)).to_be_visible()
    box.click()
    box.press("Tab")
    expect(box).not_to_be_focused()
    page.get_by_role("button", name="Benchmark", exact=True).click()
    expect(page.get_by_role("heading", name="Missed predictions").first).to_be_visible()


def test_out_of_order(page):
    # Stub transport ignores AbortSignal to exercise the stale-response guard itself.
    page.evaluate("""() => {const original=window.fetch;window.fetch=(url,options)=>{
      if(url!='/api/predict')return original(url,options);
      const prefix=JSON.parse(options.body).prefix;
      return new Promise(resolve=>{window['reply_'+prefix]=()=>resolve(new Response(JSON.stringify({
        model:'ngram',suggestions:[prefix==='ga'?'garden':'little']}),{status:200}));});};}""")
    box = page.get_by_label("Your draft")
    box.fill("the ga")
    page.wait_for_function("typeof window.reply_ga==='function'")
    box.fill("the li")
    page.wait_for_function("typeof window.reply_li==='function'")
    page.evaluate("window.reply_li()")
    expect(page.locator(".chip")).to_have_text("little")
    page.evaluate("window.reply_ga()")
    expect(page.locator(".chip")).to_have_text("little")
    box.press("Backspace")
    expect(page.locator(".chip")).to_have_count(0)


def test_sample_screenshot(page):
    page.get_by_label("Load sample").select_option("At the gate")
    expect(page.locator(".chip").first).to_have_text("gate")
    if os.environ.get("WORDAHEAD_SCREENSHOTS"):
        page.screenshot(path="docs/editor.png")
        page.get_by_role("button", name="Benchmark", exact=True).click()
        expect(
            page.get_by_role("heading", name="Missed predictions").first
        ).to_be_visible()
        page.screenshot(path="docs/benchmark.png", full_page=True)


@pytest.mark.parametrize("view", ["Editor", "Benchmark"])
def test_accessibility(page, view):
    page.get_by_role("button", name=view, exact=True).click()
    if view == "Benchmark":
        expect(
            page.get_by_role("heading", name="Missed predictions").first
        ).to_be_visible()
    page.add_script_tag(path="web/node_modules/axe-core/axe.min.js")
    violations = page.evaluate(
        """async ()=>(await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])"""
    )
    assert not violations, violations


def test_failed_transformer_can_switch_back(page):
    page.route(
        "**/api/models",
        lambda r: r.fulfill(
            json={
                "corpus": "Test fixture",
                "models": {"ngram": True, "transformer": True},
            }
        ),
    )

    def inference(route):
        if route.request.post_data_json["model"] == "transformer":
            route.fulfill(status=503, json={"detail": "Unavailable"})
        else:
            route.continue_()

    page.route("**/api/predict", inference)
    page.reload()
    page.get_by_label("Prediction model").select_option("transformer")
    box = page.get_by_label("Your draft")
    box.fill("the little ga")
    expect(page.get_by_text("Prediction failed.", exact=False)).to_be_visible()
    expect(page.locator(".chip")).to_have_count(0)
    page.get_by_label("Prediction model").select_option("ngram")
    box.focus()
    expect(page.get_by_role("button", name="gate", exact=True)).to_be_visible()


def test_clear_disable_and_newline(page):
    box = page.get_by_label("Your draft")
    box.fill("A new line.\nthe little ")
    expect(page.locator(".chip").first).to_have_text("gate")
    box.press("Tab")
    expect(box).to_have_value("A new line.\nthe little gate")
    page.get_by_label("Enable suggestions").uncheck()
    box.fill("the little ")
    expect(page.locator(".chip")).to_have_count(0)
    box.press("Tab")
    expect(box).not_to_be_focused()
    page.get_by_role("button", name="Clear", exact=True).click()
    expect(box).to_have_value("")


def test_tab_checks_actual_selection_before_intercepting(page):
    box = page.get_by_label("Your draft")
    box.fill("the little ")
    expect(page.locator(".chip").first).to_have_text("gate")
    # Deliver a key in the same task as a caret move, before selectionchange.
    handled = box.evaluate(
        """el=>{el.setSelectionRange(0,3);const key=new KeyboardEvent('keydown',{key:'Tab',bubbles:true,cancelable:true});el.dispatchEvent(key);return key.defaultPrevented;}"""
    )
    assert not handled
    expect(box).to_have_value("the little ")


def test_draft_privacy_casing_and_reset(page):
    box = page.get_by_label("Your draft")
    box.fill("Yesterday I built ZoneCast. Today Zo")
    chip = page.get_by_role("button", name="ZoneCast", exact=True)
    expect(chip).to_be_visible()
    chip.click()
    expect(box).to_have_value("Yesterday I built ZoneCast. Today ZoneCast")
    page.get_by_role("button", name="Clear", exact=True).click()
    box.fill("Zo")
    expect(chip).to_have_count(0)
    box.fill("Zo follows ZoneCast")
    box.evaluate("el=>el.setSelectionRange(2,2)")
    expect(page.get_by_text("No matching words.", exact=True)).to_be_visible()
    expect(chip).to_have_count(0)


def test_adaptive_freezes_before_refinement(page):
    page.route(
        "**/api/models",
        lambda r: r.fulfill(
            json={"models": {"ngram": True, "transformer": True}, "corpus": "fixture"}
        ),
    )
    page.route(
        "**/api/predict",
        lambda r: r.fulfill(
            json={
                "model": r.request.post_data_json["model"],
                "uncertain": True,
                "suggestions": ["gate", "garden"]
                if r.request.post_data_json["model"] == "ngram"
                else ["garden", "gate"],
            }
        ),
    )
    page.reload()
    page.get_by_label("Prediction model").select_option("adaptive")
    box = page.get_by_label("Your draft")
    box.fill("the ga")
    chip = page.locator(".chip").first
    expect(chip).to_have_text("gate")
    chip.hover()
    page.wait_for_timeout(500)
    expect(chip).to_have_text("gate")
    page.mouse.move(0, 0)
    box.fill("the little ga")
    expect(chip).to_have_text("garden")
    expect(page.get_by_text("Refined by transformer", exact=False)).to_be_visible()


def test_trial_completes_and_resets(page):
    page.get_by_role("button", name="Typing trial").click()
    page.get_by_role("button", name="Start trial").click()
    for i in range(2):
        target = page.locator("#copy-target").inner_text()
        page.get_by_label("Your transcription").fill(target)
        if not i:
            page.get_by_role("button", name="Start next round").click()
    expect(page.locator("tbody tr")).to_have_count(2)
    page.get_by_role("button", name="Reset trial").click()
    expect(page.get_by_role("button", name="Start trial")).to_be_visible()


def test_experiment_domains(page):
    page.get_by_role("button", name="Benchmark", exact=True).click()
    page.get_by_label("Writing domain").select_option("study")
    expect(page.get_by_text("Adaptive (settled)", exact=True)).to_be_visible()
