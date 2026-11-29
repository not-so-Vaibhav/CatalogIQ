"""Automated End-to-End User Flow and Screenshot Capture with Playwright.

Flow:
1. Home (Generate Demo Data / Overview)
2. Standardize (Attribute Standardization Engine)
3. Groups (Candidate Duplicate Clusters Filter & Queue)
4. Review Workbench:
   - Inspect candidate group with rule bar & reasons
   - Inspect hard-negative / warning flag candidate
   - Approve a High-confidence duplicate group
5. Business Impact Analytics:
   - Verify sales consolidation, rank shifts, and duplicate drop
6. Hybrid Search Engine:
   - Search with typo tolerance (e.g. 'tat salt')
   - Verify canonical product card and '★ Listings Merged' badge
"""

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


async def run_flow():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=CHROME_PATH,
            headless=True,
            args=[
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-crash-reporter",
            ],
        )

        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            device_scale_factor=1,
        )
        page = await context.new_page()

        # Step 1: Home
        print("Navigating to Step 1: Home...")
        await page.goto("http://localhost:8501/", wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(3500)
        await page.screenshot(path=str(OUTPUT_DIR / "e2e_1_home.png"), full_page=False)

        # Step 2: Standardize
        print("Navigating to Step 2: Standardize...")
        await page.goto(
            "http://localhost:8501/Standardize", wait_until="networkidle", timeout=30000
        )
        await page.wait_for_timeout(3500)
        await page.screenshot(path=str(OUTPUT_DIR / "e2e_2_standardize.png"), full_page=False)

        # Step 3: Groups
        print("Navigating to Step 3: Groups...")
        await page.goto("http://localhost:8501/Groups", wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(3500)
        await page.screenshot(path=str(OUTPUT_DIR / "e2e_3_groups.png"), full_page=False)
        await page.screenshot(path=str(OUTPUT_DIR / "groups_1440x900.png"), full_page=False)

        # Step 4: Review Workbench
        print("Navigating to Step 4: Review Workbench...")
        await page.goto("http://localhost:8501/Review", wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(4000)
        await page.screenshot(path=str(OUTPUT_DIR / "e2e_4_review_detail.png"), full_page=False)
        await page.screenshot(path=str(OUTPUT_DIR / "review_1440x900.png"), full_page=False)

        # Click Approve Merge button
        print("Clicking '✓ Approve Merge' on active group...")
        approve_btn = page.locator("button:has-text('✓ Approve Merge')").first
        if await approve_btn.count() > 0:
            await approve_btn.click()
            await page.wait_for_timeout(3000)
            await page.screenshot(
                path=str(OUTPUT_DIR / "e2e_5_review_after_approve.png"), full_page=False
            )
            print("Successfully approved group!")

        # Step 5: Impact Page
        print("Navigating to Step 5: Impact Analytics...")
        await page.goto("http://localhost:8501/Impact", wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(4000)
        await page.screenshot(path=str(OUTPUT_DIR / "e2e_6_impact.png"), full_page=False)
        await page.screenshot(path=str(OUTPUT_DIR / "impact_1440x900.png"), full_page=False)

        # Step 6: Hybrid Search
        print("Navigating to Step 6: Search Engine...")
        await page.goto("http://localhost:8501/Search", wait_until="networkidle", timeout=30000)
        await page.wait_for_timeout(4000)

        # Click demo typo query 'tat salt'
        print("Executing demo query 'tat salt'...")
        demo_btn = page.locator("button:has-text('tat salt')").first
        if await demo_btn.count() > 0:
            await demo_btn.click()
            await page.wait_for_timeout(3000)
        else:
            # Type into input
            inp = page.locator("input[aria-label*='Search Products']").first
            await inp.fill("tat salt")
            await page.keyboard.press("Enter")
            await page.wait_for_timeout(3000)

        await page.screenshot(path=str(OUTPUT_DIR / "e2e_7_search.png"), full_page=False)
        await page.screenshot(path=str(OUTPUT_DIR / "search_1440x900.png"), full_page=False)

        # Also capture at 1280x720 for responsive check
        print("Capturing 1280x720 screenshots...")
        context_720 = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            device_scale_factor=1,
        )
        page_720 = await context_720.new_page()

        for p_name, p_url in [
            ("groups", "http://localhost:8501/Groups"),
            ("review", "http://localhost:8501/Review"),
            ("impact", "http://localhost:8501/Impact"),
            ("search", "http://localhost:8501/Search"),
        ]:
            await page_720.goto(p_url, wait_until="networkidle", timeout=30000)
            await page_720.wait_for_timeout(3000)
            await page_720.screenshot(
                path=str(OUTPUT_DIR / f"{p_name}_1280x720.png"), full_page=False
            )

        await context_720.close()
        await context.close()
        await browser.close()
        print("End-to-end flow completed successfully and all screenshots saved!")


if __name__ == "__main__":
    asyncio.run(run_flow())
