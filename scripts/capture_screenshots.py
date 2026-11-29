"""Script to capture pixel-perfect screenshots of CatalogIQ pages at 1440x900 and 1280x720."""

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

CHROME_PATH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "docs" / "screenshots"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PAGES = [
    ("home", "http://localhost:8501/"),
    ("data", "http://localhost:8501/Data"),
    ("standardize", "http://localhost:8501/Standardize"),
    ("groups", "http://localhost:8501/Groups"),
    ("review", "http://localhost:8501/Review"),
    ("impact", "http://localhost:8501/Impact"),
    ("search", "http://localhost:8501/Search"),
    ("rules_lab", "http://localhost:8501/Rules_Lab"),
    ("how_it_works", "http://localhost:8501/How_It_Works"),
]

VIEWPORTS = [
    ("1440x900", {"width": 1440, "height": 900}),
    ("1280x720", {"width": 1280, "height": 720}),
]


async def capture_all():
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

        for vp_name, vp_size in VIEWPORTS:
            context = await browser.new_context(
                viewport=vp_size,
                device_scale_factor=1,
            )
            page = await context.new_page()

            for page_name, url in PAGES:
                print(f"Navigating to {url} at {vp_name}...")
                await page.goto(url, wait_until="networkidle", timeout=30000)
                # Allow Streamlit React DOM, charts, and websocket to stabilize
                await page.wait_for_timeout(4000)

                dest_file = OUTPUT_DIR / f"{page_name}_{vp_name}.png"
                await page.screenshot(path=str(dest_file), full_page=False)
                print(f"Saved: {dest_file} ({dest_file.stat().st_size:,} bytes)")

            await context.close()

        await browser.close()
        print("All screenshots successfully captured!")


if __name__ == "__main__":
    asyncio.run(capture_all())
