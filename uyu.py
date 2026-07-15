#!/usr/bin/env python
# coding: utf-8

"""
Mansfield Ohio - File a Complaint (Upload using expect_response)
- Uses page.expect_response to capture the exact upload AJAX call
- Waits for the response body to finish before parsing
- Removes manual event dispatch (Playwright handles it)
- Extracts file_url from various possible JSON structures
- Does NOT submit the form
"""

from playwright.sync_api import sync_playwright
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TARGET_URL = "https://mansfieldohio.gov/file-a-complaint/"
PDF_PATH = Path(r"C:\Users\JENTAL SINGH\Downloads\wednesday2\L3BAoLlQmGdX-FAQ-hai-jeeee-33.pdf")
PDF_NAME = PDF_PATH.name

def main():
    print("\n" + "="*70)
    print("📄 MANSFIELD OHIO - UPLOAD (expect_response only)")
    print("="*70)
    print(f"📁 Target: {TARGET_URL}")
    print(f"📄 PDF: {PDF_NAME}")

    if not PDF_PATH.exists():
        print(f"❌ PDF not found: {PDF_PATH}")
        return

    with sync_playwright() as p:
        launch_options = {
            "headless": False,
            "args": [
                "--start-maximized",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--ignore-certificate-errors",
                "--disable-blink-features=AutomationControlled",
            ]
        }

        browser = p.chromium.launch(**launch_options)
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = context.new_page()

        # ── Navigate ──
        print(f"\n🌐 Opening: {TARGET_URL}")
        page.goto(TARGET_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(3000)

        # ── Click "Choose Files" anchor ──
        print("\n🔘 Clicking 'Choose Files'...")
        page.evaluate("""
            () => {
                const anchor = document.querySelector('a[class*="forminator-upload-file"]');
                if (anchor) anchor.click();
            }
        """)
        page.wait_for_timeout(1000)

        # ── Find file input ──
        file_input = page.locator("input[type='file']").first
        if file_input.count() == 0:
            print("❌ File input not found.")
            browser.close()
            return

        # ── Make input visible ──
        page.evaluate("""
            (input) => {
                input.style.display = 'block';
                input.style.visibility = 'visible';
                input.style.opacity = '1';
                input.style.height = 'auto';
                input.style.width = 'auto';
                input.style.position = 'relative';
                input.style.zIndex = '9999';
            }
        """, file_input.element_handle())
        page.wait_for_timeout(500)

        # ── Optional: click on input to focus (helps some sites) ──
        file_input.click(force=True)
        page.wait_for_timeout(300)

        # ── Upload and wait for specific AJAX response ──
        print(f"\n📤 Uploading: {PDF_PATH.name}")
        print("⏳ Waiting for upload AJAX response (timeout: 60s)...")

        try:
            with page.expect_response(
                lambda r: (
                    "admin-ajax.php" in r.url
                    and "forminator_multiple_file_upload" in (r.request.post_data or "")
                ),
                timeout=60000
            ) as resp_info:
                # Trigger the upload
                file_input.set_input_files(str(PDF_PATH))
                # Playwright's set_input_files already fires change/input events
                # No need to manually dispatch again

            response = resp_info.value
            print(f"✅ Upload response received (status: {response.status})")

            # Wait for the full response body to be loaded
            response.finished()

            # Parse JSON
            data = response.json()
            print("\n📡 UPLOAD RESPONSE:")
            print(json.dumps(data, indent=2))

            # Extract file_url from various possible formats
            pdf_url = (
                data.get("data", {}).get("file_url")
                or data.get("data", {}).get("url")
                or data.get("file", {}).get("file_url")
                or data.get("file", {}).get("url")
            )

            if pdf_url:
                print(f"\n✅ Captured PDF URL: {pdf_url}")
                with open(BASE_DIR / "mansfield_url.txt", "w") as f:
                    f.write(pdf_url)
                print(f"📁 URL saved to: mansfield_url.txt")
            else:
                print("❌ No file_url found in response.")

        except Exception as e:
            print(f"❌ expect_response failed: {e}")
            print("   The upload may have succeeded but the AJAX call was not caught.")
            print("   Check the Network tab for 'admin-ajax.php' with 'forminator_multiple_file_upload'.")

        # ── Wait for uploaded-files list to appear (confirmation) ──
        print("\n⏳ Waiting for uploaded-files list to appear...")
        try:
            page.wait_for_selector(".forminator-uploaded-files li", timeout=10000)
            print("✅ Uploaded-files list detected.")
        except Exception as e:
            print(f"⚠️ Uploaded-files list not found: {e}")

        print("\n⏳ Browser open for 20 seconds for manual inspection...")
        page.wait_for_timeout(20000)
        browser.close()
        print("✅ Browser closed")

if __name__ == "__main__":
    main()