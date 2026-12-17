"""Playwright end-to-end browser verification for ReturnRadar."""

from __future__ import annotations

import sys
from playwright.sync_api import sync_playwright


def run_e2e(base_url: str = "http://127.0.0.1:5173") -> None:
    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as p:
        # Use installed Edge or Chrome cleanly without separate browser download
        try:
            browser = p.chromium.launch(channel="msedge", headless=True)
        except Exception:
            browser = p.chromium.launch(channel="chrome", headless=True)

        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        # 1. Dashboard + Param 2 Ready indicator
        page.goto(base_url, wait_until="networkidle")
        page.wait_for_selector("text=Param 2 Live Ready", timeout=15000)
        assert page.locator("text=Total Purchases").is_visible()
        assert page.locator("text=EchoBuds S").first.is_visible()

        # 2. Language selector (English -> Telugu -> Hindi -> English)
        lang_sel = page.locator('select[aria-label="Language Selector"]')
        lang_sel.select_option("te")
        page.wait_for_selector("text=డ్యాష్‌బోర్డ్", timeout=5000)
        lang_sel.select_option("hi")
        page.wait_for_selector("text=डैशबोर्ड", timeout=5000)
        lang_sel.select_option("en")
        page.wait_for_selector("text=Dashboard", timeout=5000)

        # 3. Add Purchase -> My Purchases persistence -> Delete cleanup
        page.goto(f"{base_url}/add", wait_until="networkidle")
        page.fill('input[value=""]', "")  # no-op check
        inputs = page.locator("form input")
        # Product Name, Brand, Model, Seller, Amount, Invoice...
        page.locator("form div:has(> label:has-text('Product Name')) input").fill("Playwright Test Buds")
        page.locator("form div:has(> label:has-text('Brand')) input").fill("KaveriTech")
        page.locator("form div:has(> label:has-text('Purchase Amount')) input").fill("2999")
        page.locator("button:has-text('Confirm & Save Purchase')").click()
        page.wait_for_url("**/purchases", timeout=10000)
        page.wait_for_selector("text=Playwright Test Buds", timeout=10000)
        page.reload(wait_until="networkidle")
        assert page.locator("text=Playwright Test Buds").is_visible()

        # Clean up test purchase
        card = page.locator("div.card-elevated:has-text('Playwright Test Buds')").first
        page.once("dialog", lambda dialog: dialog.accept())
        card.locator("button:has-text('Delete')").click()
        page.wait_for_timeout(800)

        # 4. Ask ReturnRadar (Telugu functional defect via live Param 2)
        page.goto(f"{base_url}/ask", wait_until="networkidle")
        page.locator("input[placeholder*='e.g.']").fill("నా హెడ్‌ఫోన్స్‌లో ఒక వైపు సౌండ్ రావడం లేదు")
        page.locator("button:has-text('Check Protection & Policies')").click()
        page.wait_for_selector("text=Matched Issue:", timeout=30000)
        # If multiple audio candidates appear, select EchoBuds S
        eb_btn = page.locator("button:has-text('EchoBuds S')").first
        if eb_btn.is_visible():
            eb_btn.click()
            page.wait_for_timeout(1500)
        assert page.locator("text=EchoBuds S").first.is_visible()

        # 5. Customer A: Opened earbuds preference exclusion
        page.locator("input[placeholder*='e.g.']").fill("I opened my earbuds but I do not like the sound quality.")
        page.locator("button:has-text('Check Protection & Policies')").click()
        page.wait_for_selector("text=Is the product packaging opened?", timeout=30000)
        q_box = page.locator("div:has(> div:has-text('Is the product packaging opened?'))").first
        q_box.locator("button:has-text('Yes')").click()
        page.wait_for_selector("text=BC-EL-EXC-01", timeout=10000)
        assert page.locator("text=Excluded by Confirmed Condition").first.is_visible()

        # 6. Compare Before Buying
        page.goto(f"{base_url}/compare", wait_until="networkidle")
        page.wait_for_selector("text=KaveriTech Direct", timeout=10000)
        assert page.locator("text=MetroLocal Retail").is_visible()

        # 7. Reminders + ICS link
        page.goto(f"{base_url}/reminders", wait_until="networkidle")
        page.wait_for_selector("text=Export .ICS", timeout=10000)

        # 8. Evaluation Dashboard
        page.goto(f"{base_url}/evaluation", wait_until="networkidle")
        page.wait_for_selector("text=param2_exception_aware", timeout=10000)

        # 9. Mobile Viewport check (390x844)
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(base_url, wait_until="networkidle")
        assert page.locator("nav.md\\:hidden").is_visible()

        browser.close()

    if console_errors or page_errors:
        raise AssertionError(f"Browser errors detected: console={console_errors}, page={page_errors}")
    print("Playwright E2E PASSED across desktop (1280x800) and mobile (390x844) viewports!")


if __name__ == "__main__":
    run_e2e()
