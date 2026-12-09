"""Replay the synthetic judging demo in a real browser. Requires optional Playwright."""
import argparse
from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]


def audit_layout(page, name, directory, anchor=None):
    if not directory:
        return
    original = page.viewport_size
    surface = page.locator('[data-testid="stMain"]')
    if not surface.count():
        surface = page.locator("html")
    for width, height in ((390, 844), (820, 1180), (1280, 900)):
        page.set_viewport_size({"width": width, "height": height})
        if anchor:
            anchor.evaluate("el => el.scrollIntoView({block: 'start'})")
        else:
            surface.evaluate("el => el.scrollTo(0, 0)")
        page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        expect(page.locator('[data-testid="stException"]')).to_have_count(0)
        # Streamlit's component frames update after the viewport's resize event.
        page.wait_for_function("el => el.scrollWidth <= el.clientWidth + 1",
                               arg=surface.element_handle(), timeout=4000)
        directory.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=directory / f"{name}-{width}.png", animations="disabled")
    page.set_viewport_size(original)


def run(url, channel, screenshots, layouts, restart):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel=channel)
        try:
            for scenario in ("Matching names", "Misheard family name", "Conflicting documents", "Unheld documents"):
                phone = scenario == "Misheard family name"
                context = browser.new_context(viewport={"width": 390 if phone else 1280, "height": 844 if phone else 900})
                page = context.new_page()
                page.set_default_timeout(15000)

                def button(label):
                    return page.get_by_role("button", name=label, exact=True)

                def choose(key, value):
                    control = page.locator(".st-key-" + key).get_by_role("combobox")
                    control.scroll_into_view_if_needed()
                    control.focus()
                    control.press("ArrowDown")
                    option = page.get_by_role("option", name=value, exact=True)
                    expect(option).to_be_visible()
                    option.click()

                def snapshot(name):
                    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    if name.startswith("home-"):
                        expect(page.locator(".st-key-language").get_by_role("combobox")).to_be_visible()
                        artwork = page.locator(".st-key-atlas img")
                        expect(artwork).to_be_attached()
                        artwork.evaluate("img => img.decode()")
                        page.evaluate("() => document.fonts.ready")
                        expect(button("ಪ್ರಕರಣ ಪ್ರಾರಂಭಿಸಿ" if name == "home-kannada-mobile" else "Start a case")).to_be_visible()
                    if screenshots:
                        screenshots.mkdir(exist_ok=True, parents=True)
                        page.screenshot(path=screenshots / f"{name}.png", animations="disabled")

                page.goto(url)
                expect(page.locator(".desk-hero h1")).to_contain_text("ವಾರಸತ್ವ")
                expect(page.locator("html")).to_have_attribute("lang", "kn")
                if phone:
                    snapshot("home-kannada-mobile")
                    audit_layout(page, "home-kn", layouts)
                choose("language", "English")
                expect(page.locator(".desk-hero h1")).to_contain_text("Prepare your land")
                expect(page.locator("html")).to_have_attribute("lang", "en")
                if scenario == "Matching names":
                    snapshot("home-english")
                    audit_layout(page, "home-en", layouts)
                    if layouts:
                        button("Start a case").focus()
                        page.keyboard.press("Enter")
                        expect(page.get_by_role("heading", name="Tell us about the land")).to_be_visible()
                        audit_layout(page, "new-intake", layouts)
                        page.locator(".st-key-input_enrol input").fill("fictional-browser-phrase")
                        page.locator(".st-key-input_consent label").click()
                        button("Save and continue").click()
                        expect(page.get_by_role("heading", name="Fill in the missing answers.")).to_be_visible()
                        audit_layout(page, "missing-evidence", layouts)
                        button("Lock and clear this screen").click()
                        expect(page.locator(".desk-hero h1")).to_contain_text("Prepare your land")
                        page.get_by_text("JanAI Café · Assist a citizen", exact=True).click()
                        audit_layout(page, "cafe", layouts, page.get_by_role("heading", name="JanAI Café assistance"))
                        expect(button("Open assisted interview")).to_be_disabled()
                        page.get_by_text("Citizen requested assistance", exact=True).click()
                        button("Open assisted interview").click()
                        expect(page.get_by_role("heading", name="Tell us about the land")).to_be_visible()
                        button("Lock and clear this screen").click()
                        expect(page.locator(".desk-hero h1")).to_contain_text("Prepare your land")
                choose("scenario_en", "Matching names" if scenario == "Unheld documents" else scenario)
                button("Try the sample family").click()
                expect(page.get_by_role("heading", name="Tell us about the land")).to_be_visible()
                if scenario == "Matching names":
                    audit_layout(page, "sample-intake", layouts)
                page.locator(".st-key-input_enrol input").fill("fictional-browser-phrase")
                if scenario == "Unheld documents":
                    for doc in ("rtc", "death_certificate"):
                        page.locator(f".st-key-input_doc_{doc} label").click()
                        choose("input_source_" + doc, "Recalled by the family")
                page.locator(".st-key-input_consent label").click()
                button("Save and continue").click()
                expect(page.get_by_role("heading", name="Your case")).to_be_visible()
                confirmation = button("I checked the originals. Save this difference for review.")
                if scenario == "Unheld documents":
                    expect(page.get_by_role("heading", name="Fill in the missing answers.")).to_be_visible()
                    expect(button("I approve this sandbox rehearsal")).to_have_count(0)
                    expect(page.get_by_text("Name on RTC — Recalled by the family; Not marked as held", exact=True)).to_be_visible()
                    with page.expect_download() as download:
                        button("Printable private summary").click()
                    report = Path(download.value.path()).read_text(encoding="utf-8")
                    assert "Recalled by the family" in report and "Not marked as held" in report
                elif phone:
                    expect(page.get_by_text("• Check the family's draft answer", exact=True)).to_be_visible()
                    expect(confirmation).to_have_count(0)
                    audit_layout(page, "family-correction", layouts)
                    expect(page.locator(".sources").first.locator("dd", has_text="Demo Ravi")).to_have_count(2)
                    name_input = page.get_by_label("Correct the family’s name for the owner")
                    name_input.fill("Demo Ravi")
                    name_input.press("Tab")
                    button("Save corrected name").click()
                    expect(button("I approve this sandbox rehearsal")).to_be_visible()
                    if layouts:
                        button("Decline rehearsal").click()
                        expect(page.get_by_role("heading", name="The citizen declined. The request is paused.")).to_be_visible()
                        expect(button("I approve this sandbox rehearsal")).to_have_count(0)
                        audit_layout(page, "declined", layouts)
                elif scenario == "Conflicting documents":
                    expect(page.locator(".sources").first).to_contain_text("Demo R.")
                    confirmation.click()
                    expect(page.get_by_role("heading", name="Document discrepancy saved for the café reviewer.")).to_be_visible()
                    page.get_by_label("Next question for the reviewer").fill("Compare both originals with the family.")
                    page.get_by_label("Who will review this? (if agreed)").fill("Demo reviewer")
                    page.get_by_label("Agreed next step or item to bring").fill("Bring the two fictional records.")
                    button("Save handoff").click()
                    expect(page.get_by_text("Handoff note saved.", exact=True)).to_be_visible()
                    expect(page.get_by_label("Next question for the reviewer")).to_have_value("Compare both originals with the family.")
                    audit_layout(page, "handoff", layouts, page.get_by_text("JanAI Café handoff", exact=True))
                    with page.expect_download() as download:
                        button("Printable private summary").click()
                    export = Path(download.value.path()).read_text(encoding="utf-8")
                    for value in ("Demo Ravi", "Demo R.", "Compare both originals with the family.", "operator_review",
                                  "Demo reviewer", "Bring the two fictional records."):
                        assert value in export
                    if layouts:
                        copy = context.new_page()
                        copy.set_content(export)
                        expect(copy.get_by_role("heading", name=re.compile("Next step"))).to_be_visible()
                        audit_layout(copy, "export", layouts)
                        copy.close()
                    expect(button("I approve this sandbox rehearsal")).to_have_count(0)
                    page.get_by_role("heading", name="Your case").scroll_into_view_if_needed()
                    snapshot("document-review")
                    audit_layout(page, "document-review", layouts)
                else:
                    audit_layout(page, "approval", layouts, page.get_by_label("Citizen approval phrase", exact=True))
                    page.get_by_text("Private resume code", exact=True).click()
                    resume = page.get_by_text(re.compile(r"^[\w-]{43}=$")).first.inner_text()
                    page.get_by_text("Private resume code", exact=True).click()
                    page.get_by_label("Citizen approval phrase", exact=True).fill("fictional-browser-phrase")
                    button("I approve this sandbox rehearsal").click()
                    expect(page.get_by_role("heading", name="The local sandbox acknowledged the rehearsal.")).to_be_visible()
                    audit_layout(page, "receipt", layouts)
                    receipt = page.get_by_text(re.compile(r"^SIM-[0-9a-f]{24}$")).first.inner_text()
                    button("Lock and clear this screen").click()
                    expect(page.locator(".desk-hero h1")).to_be_visible()
                    context.close()
                    restart()
                    context = browser.new_context()
                    page = context.new_page()
                    page.goto(url)
                    expect(page.locator(".desk-hero h1")).to_contain_text("ವಾರಸತ್ವ")
                    choose("language", "English")
                    page.get_by_text("Resume a case", exact=True).click()
                    context.set_offline(True)
                    assert not page.evaluate("""async () => {
                        try { await fetch('/_stcore/health', {cache: 'no-store'}); return true; }
                        catch { return false; }
                    }""")
                    context.set_offline(False)
                    page.reload()
                    expect(page.locator(".desk-hero h1")).to_be_visible()
                    if page.locator("html").get_attribute("lang") == "kn":
                        choose("language", "English")
                    page.get_by_text("Resume a case", exact=True).click()
                    if layouts:
                        page.get_by_label("Private code", exact=True).fill("invalid-example")
                        button("Unlock case").click()
                        expect(page.get_by_text("Check the private resume code and try again.")).to_be_visible()
                        audit_layout(page, "resume-error", layouts, page.get_by_label("Private code", exact=True))
                    page.get_by_label("Private code", exact=True).fill(resume.strip())
                    button("Unlock case").click()
                    expect(page.get_by_text(receipt.strip(), exact=True).first).to_be_visible()
                    expect(button("I approve this sandbox rehearsal")).to_have_count(0)
                    print("Passed: same receipt after server replacement and browser reconnect", flush=True)
                print(f"Passed: {scenario}", flush=True)
                context.close()
        finally:
            browser.close()


@contextmanager
def local_server(port, data):
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless=true",
        "--server.address=127.0.0.1", f"--server.port={port}"], cwd=ROOT,
        env=dict(os.environ, NELAMITRA_DATA_DIR=data), stdout=subprocess.DEVNULL)
    try:
        for _ in range(80):
            if server.poll() is not None:
                raise RuntimeError("Streamlit stopped")
            try:
                with urlopen(url + "/_stcore/health", timeout=2) as response:
                    if response.read().strip() == b"ok":
                        break
            except URLError:
                time.sleep(.25)
        else:
            raise RuntimeError("Health check timed out")
        yield url
    finally:
        server.terminate()
        server.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Installed Chromium channel, for example msedge")
    parser.add_argument("--screenshots", type=Path, help="Save screenshots of fictional cases")
    parser.add_argument("--layouts", type=Path, help="Inspect key screens at phone, tablet and desktop widths")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as data:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        with ExitStack() as running:
            def restart():
                running.close()
                return running.enter_context(local_server(port, data))

            run(restart(), args.channel, args.screenshots, args.layouts, restart)


if __name__ == "__main__":
    main()
