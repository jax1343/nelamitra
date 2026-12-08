"""Replay the synthetic judging demo in a real browser. Requires optional Playwright."""
import argparse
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


def run(url, channel, screenshots):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(channel=channel)
        try:
            for scenario in ("Matching names", "Misheard family name", "Conflicting documents"):
                phone = scenario == "Misheard family name"
                context = browser.new_context(viewport={"width": 390 if phone else 1280, "height": 844 if phone else 900})
                page = context.new_page()
                page.set_default_timeout(15000)

                def button(label):
                    return page.get_by_role("button", name=label, exact=True)

                def choose(key, value):
                    page.locator(".st-key-" + key).get_by_role("combobox").click()
                    page.get_by_role("option", name=value, exact=True).click()

                def snapshot(name):
                    expect(page.locator('[data-testid="stException"]')).to_have_count(0)
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    if screenshots:
                        screenshots.mkdir(exist_ok=True, parents=True)
                        page.screenshot(path=screenshots / f"{name}.png", animations="disabled")

                page.goto(url)
                expect(page.locator(".desk-hero h1")).to_contain_text("ವಾರಸತ್ವ")
                if phone:
                    snapshot("home-kannada-mobile")
                choose("language", "English")
                expect(page.locator(".desk-hero h1")).to_contain_text("Prepare your land")
                if scenario == "Matching names":
                    snapshot("home-english")
                choose("scenario_en", scenario)
                button("Try the sample family").click()
                page.locator(".st-key-input_enrol input").fill("fictional-browser-phrase")
                page.locator(".st-key-input_consent label").click()
                button("Save and continue").click()
                expect(page.get_by_role("heading", name="Your case")).to_be_visible()
                confirmation = button("I checked the originals. Save this difference for review.")
                if phone:
                    expect(page.get_by_text("• Check the family's draft answer", exact=True)).to_be_visible()
                    expect(confirmation).to_have_count(0)
                    expect(page.locator(".sources").first.locator("dd", has_text="Demo Ravi")).to_have_count(2)
                    button("Correct intake").click()
                    page.locator(".st-key-input_owner input").fill("Demo Ravi")
                    page.locator(".st-key-input_consent label").click()
                    button("Save and continue").click()
                    expect(button("I approve this sandbox rehearsal")).to_be_visible()
                elif scenario == "Conflicting documents":
                    expect(page.locator(".sources").first).to_contain_text("Demo R.")
                    confirmation.click()
                    expect(page.get_by_role("heading", name="Document discrepancy saved for the café reviewer.")).to_be_visible()
                    page.get_by_label("Next question for the reviewer").fill("Compare both originals with the family.")
                    button("Save handoff").click()
                    expect(page.get_by_text("Handoff note saved.", exact=True)).to_be_visible()
                    expect(page.get_by_label("Next question for the reviewer")).to_have_value("Compare both originals with the family.")
                    with page.expect_download() as download:
                        button("Printable private summary").click()
                    export = Path(download.value.path()).read_text(encoding="utf-8")
                    for value in ("Demo Ravi", "Demo R.", "Compare both originals with the family.", "operator_review"):
                        assert value in export
                    expect(button("I approve this sandbox rehearsal")).to_have_count(0)
                    page.get_by_role("heading", name="Your case").scroll_into_view_if_needed()
                    snapshot("document-review")
                else:
                    page.get_by_text("Private resume code", exact=True).click()
                    resume = page.get_by_text(re.compile(r"^[\w-]{43}=$")).first.inner_text()
                    page.get_by_label("Citizen approval phrase", exact=True).fill("fictional-browser-phrase")
                    button("I approve this sandbox rehearsal").click()
                    expect(page.get_by_role("heading", name="The local sandbox acknowledged the rehearsal.")).to_be_visible()
                    receipt = page.get_by_text(re.compile(r"^SIM-[0-9a-f]{24}$")).first.inner_text()
                    button("Lock and clear this screen").click()
                    expect(page.locator(".desk-hero h1")).to_be_visible()
                    context.close()
                    context = browser.new_context()
                    page = context.new_page()
                    page.goto(url)
                    expect(page.locator(".desk-hero h1")).to_contain_text("ವಾರಸತ್ವ")
                    choose("language", "English")
                    page.get_by_text("Resume a case", exact=True).click()
                    page.get_by_label("Private code", exact=True).fill(resume.strip())
                    button("Unlock case").click()
                    expect(page.get_by_text(receipt.strip(), exact=True).first).to_be_visible()
                    expect(button("I approve this sandbox rehearsal")).to_have_count(0)
                print(f"Passed: {scenario}", flush=True)
                context.close()
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Installed Chromium channel, for example msedge")
    parser.add_argument("--screenshots", type=Path, help="Save screenshots of fictional cases")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as data:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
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
            run(url, args.channel, args.screenshots)
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    main()
