"""Optional Playwright smoke test for DataRecon Lite.

Requires: pip install -r Code/requirements.txt -r Code/requirements-browser.txt
         python -m playwright install chromium
Run from repository root: python Code/scripts/browser_test_datarecon.py
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "Code"
DEMO = ROOT / "Dataset" / "DataRecon_Example" / "DEMO-001"
OUT = ROOT / "Experiments" / "DataRecon" / "Browser_Test_Artifacts"
HOST = "127.0.0.1"
PORT = int(os.environ.get("DATARECON_TEST_PORT", "8765"))


def wait_for_port(host: str, port: int, process: subprocess.Popen, timeout: int = 45) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            raise RuntimeError("Streamlit exited before becoming ready. Check streamlit_server.log.")
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return
        except OSError:
            time.sleep(0.5)
    raise TimeoutError("Streamlit did not become ready within the timeout.")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    log_path = OUT / "streamlit_server.log"
    with log_path.open("w", encoding="utf-8") as log_handle:
        process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "app.py", "--server.address", HOST,
             "--server.port", str(PORT), "--server.headless", "true"],
            cwd=CODE, stdout=log_handle, stderr=subprocess.STDOUT,
        )
        try:
            wait_for_port(HOST, PORT, process)
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                page = browser.new_page(accept_downloads=True)
                page.goto(f"http://{HOST}:{PORT}", wait_until="domcontentloaded")
                page.get_by_text("DataRecon Lite", exact=True).first.wait_for(timeout=20000)

                uploaders = page.locator('input[type="file"]')
                if uploaders.count() < 2:
                    raise AssertionError("Expected two CSV file upload controls.")
                uploaders.nth(0).set_input_files(str(DEMO / "source_a.csv"))
                page.wait_for_timeout(1200)
                page.locator('input[type="file"]').nth(1).set_input_files(str(DEMO / "source_b.csv"))
                page.wait_for_timeout(1200)

                key_select = page.locator('[data-testid="stMultiSelect"]').nth(0)
                key_select.click()
                page.get_by_role("option", name="order_id").click()
                page.get_by_role("button", name="Run reconciliation").click()
                page.get_by_text("Reconciliation summary", exact=True).wait_for(timeout=20000)
                page.screenshot(path=str(OUT / "datarecon_demo_summary.png"), full_page=True)

                page.get_by_role("tab", name="Export").click()
                with page.expect_download() as download_info:
                    page.get_by_role("button", name="Download full run report (JSON)").click()
                download = download_info.value
                target = OUT / "datarecon_run_report.json"
                download.save_as(target)
                report = json.loads(target.read_text(encoding="utf-8"))
                assert report["status"] in {"COMPLETED", "COMPLETED_WITH_WARNINGS"}
                assert report["summary"]["matched_count"] == 2
                print(f"PASS: UI smoke test; report={target}")
                browser.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    main()
