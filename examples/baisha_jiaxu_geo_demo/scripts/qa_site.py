"""Headless QA for the static Cesium demo.

Run from the project root:
    uv run --python 3.13 --with playwright python scripts/qa_site.py
"""
import asyncio
import json
import sys
from pathlib import Path

from playwright.async_api import async_playwright


ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE = "http://127.0.0.1:8787/"


async def wait_ready(page, label):
    await page.wait_for_function(
        "window.__GEO__ && window.__GEO__.state && window.__GEO__.state.readyFlag === true",
        timeout=120000,
    )
    await page.wait_for_timeout(3600)
    print(f"[ready] {label}")


async def main():
    report = {"console": [], "shots": [], "checks": {}}
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            executable_path=CHROME,
            headless=True,
            args=[
                "--ignore-gpu-blocklist",
                "--enable-webgl",
                "--enable-unsafe-swiftshader",
                "--disable-dev-shm-usage",
            ],
        )
        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            device_scale_factor=1,
            locale="zh-CN",
        )
        page = await context.new_page()
        page.on("console", lambda msg: report["console"].append({
            "type": msg.type, "text": msg.text[:1200]
        }))
        page.on("pageerror", lambda err: report["console"].append({
            "type": "pageerror", "text": str(err)[:1200]
        }))
        response = await page.goto(BASE + "?view=overview&model=cutaway", wait_until="domcontentloaded", timeout=60000)
        report["checks"]["http_status"] = response.status if response else None

        try:
            await wait_ready(page, "desktop")
        except Exception:
            print("READY TIMEOUT")
            report["checks"]["ready_timeout"] = True
            await page.screenshot(path=str(SHOTS / "debug_timeout.png"))
            print(await page.locator("#loader-error").inner_text())
            print(json.dumps(report, ensure_ascii=False, indent=2))
            await browser.close()
            raise

        await page.screenshot(path=str(SHOTS / "01_overview_desktop.png"))
        report["shots"].append("01_overview_desktop.png")
        report["checks"]["overview_camera"] = await page.evaluate("window.__GEO__.getCameraInfo()")
        report["checks"]["desktop_overflow"] = await page.evaluate("""() => ({
            doc: document.documentElement.scrollWidth,
            view: window.innerWidth,
            panelScrollH: document.querySelector('.panel-scroll').scrollHeight,
            panelClientH: document.querySelector('.panel-scroll').clientHeight,
            loaderHidden: getComputedStyle(document.querySelector('#map-loading')).visibility
        })""")

        await page.locator('.view-tabs [data-view="site"]').click()
        await page.wait_for_timeout(2800)
        await page.screenshot(path=str(SHOTS / "02_site_desktop.png"))
        report["shots"].append("02_site_desktop.png")
        report["checks"]["site_camera"] = await page.evaluate("window.__GEO__.getCameraInfo()")

        await page.locator('.view-tabs [data-view="top"]').click()
        await page.wait_for_timeout(2800)
        await page.screenshot(path=str(SHOTS / "03_top_desktop.png"))
        report["shots"].append("03_top_desktop.png")
        report["checks"]["top_camera"] = await page.evaluate("window.__GEO__.getCameraInfo()")

        await page.locator('.view-tabs [data-view="site"]').click()
        await page.locator('.model-tabs [data-model="full"]').click()
        await page.wait_for_timeout(2600)
        await page.screenshot(path=str(SHOTS / "04_full_model_desktop.png"))
        report["shots"].append("04_full_model_desktop.png")
        report["checks"]["full_model_after_click"] = await page.evaluate("window.__GEO__.getCameraInfo()")

        await page.locator('.model-tabs [data-model="cutaway"]').click()
        await page.locator("#open-method").click()
        await page.wait_for_timeout(400)
        await page.screenshot(path=str(SHOTS / "05_method_dialog_desktop.png"))
        report["shots"].append("05_method_dialog_desktop.png")
        report["checks"]["dialog_open"] = await page.locator("#method-dialog").evaluate("(el) => el.open")
        await page.locator("#close-method").click()
        report["checks"]["dialog_closed"] = not await page.locator("#method-dialog").evaluate("(el) => el.open")

        # Default URL (no query): the cinematic dive should land on the site view.
        dive = await context.new_page()
        await dive.goto(BASE, wait_until="domcontentloaded", timeout=60000)
        await wait_ready(dive, "default-route")
        await dive.wait_for_function("window.__GEO__.state.currentView === 'site'", timeout=8000)
        await dive.wait_for_timeout(2200)
        report["checks"]["auto_dive"] = await dive.evaluate("""() => ({
            currentView: window.__GEO__.state.currentView,
            search: window.location.search,
            model: window.__GEO__.state.currentModel,
            camera: window.__GEO__.getCameraInfo()
        })""")
        await dive.close()

        # Mobile: same content, stacked. New context guarantees scrollAtTop behavior isn't inherited.
        mobile = await browser.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=1,
            is_mobile=True,
            has_touch=True,
            locale="zh-CN",
        )
        mpage = await mobile.new_page()
        mpage.on("console", lambda msg: report["console"].append({
            "type": "mobile:" + msg.type, "text": msg.text[:1200]
        }))
        mpage.on("pageerror", lambda err: report["console"].append({
            "type": "mobile:pageerror", "text": str(err)[:1200]
        }))
        await mpage.goto(BASE + "?view=overview&model=cutaway", wait_until="domcontentloaded", timeout=60000)
        await wait_ready(mpage, "mobile")
        await mpage.screenshot(path=str(SHOTS / "06_mobile_hero.png"), full_page=False)
        report["shots"].append("06_mobile_hero.png")
        report["checks"]["mobile_overflow"] = await mpage.evaluate("""() => ({
            doc: document.documentElement.scrollWidth,
            view: window.innerWidth,
            bodyH: document.body.scrollHeight,
            mapH: document.querySelector('.map-stage').getBoundingClientRect().height,
            mapTopFromPageTop: document.querySelector('.map-stage').getBoundingClientRect().top + window.scrollY
        })""")
        await mpage.evaluate("window.__GEO__.setView('site', {animate:false})")
        await mpage.wait_for_timeout(3200)
        await mpage.locator(".map-stage").scroll_into_view_if_needed()
        await mpage.wait_for_timeout(500)
        await mpage.screenshot(path=str(SHOTS / "07_mobile_map.png"), full_page=False)
        report["shots"].append("07_mobile_map.png")

        report["checks"]["mobile_overflow_after_scroll"] = await mpage.evaluate("""() => ({
            doc: document.documentElement.scrollWidth,
            view: window.innerWidth,
            scrollY: window.scrollY
        })""")

        errors = [line for line in report["console"] if line["type"] in ("error", "pageerror", "mobile:pageerror")]
        report["checks"]["console_error_count"] = len(errors)
        (ROOT / "docs" / "qa_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(json.dumps(report["checks"], ensure_ascii=False, indent=2))
        print("console messages:", len(report["console"]), "errors:", len(errors))
        for line in report["console"][:20]:
            print("  ", line["type"], line["text"][:280])
        await browser.close()
        return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
