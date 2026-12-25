#!/usr/bin/env python3
"""Generic headless QA for a Cesium geo demo using the skill's conventions.

Install/run from the project root:
    uv run --python 3.13 --with playwright python <path>/qa_cesium_site.py

Expected page conventions:
  * window.__GEO__.state.readyFlag becomes true after both GLBs are ready;
  * window.__GEO__.state.currentView / currentModel and setView / setModel exist;
  * window.__GEO__.getCameraInfo() returns current camera state;
  * view buttons: [data-view="overview|site|top"]; model buttons: [data-model=...].
  * optional provenance dialog: #open-method + #close-method around <dialog id=method-dialog>.

Exit code is non-zero if an assertion fails.
"""
import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from urllib.parse import urljoin

from playwright.async_api import async_playwright


CHROME_CANDIDATES = [
    os.environ.get("CHROME_PATH", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def chrome_path(explicit=None):
    candidates = [explicit] if explicit else CHROME_CANDIDATES
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default="http://127.0.0.1:8787/")
    parser.add_argument("--report", default="docs/qa_report.json")
    parser.add_argument("--screenshots", default="docs/screenshots")
    parser.add_argument("--chrome", help="Chrome/Chromium executable; auto-detected when omitted")
    parser.add_argument("--desktop", default="1440x900")
    parser.add_argument("--mobile", default="390x844")
    parser.add_argument("--check-auto-dive", action="store_true", help="also test the no-query route auto-diving to 'site'")
    parser.add_argument("--timeout", type=int, default=120000)
    return parser.parse_args()


def parse_viewport(text):
    parts = text.lower().split("x")
    if len(parts) != 2:
        raise ValueError("viewport must be WxH: " + text)
    width, height = int(parts[0]), int(parts[1])
    if width <= 0 or height <= 0:
        raise ValueError("viewport dimensions must be positive")
    return {"width": width, "height": height}


class Report:
    def __init__(self, args):
        self.args = args
        self.data = {
            "baseUrl": args.base_url,
            "desktop": args.desktop,
            "mobile": args.mobile,
            "checks": {},
            "console": [],
            "shots": [],
        }

    def add(self, name, passed, details=None):
        self.data["checks"][name] = {"pass": bool(passed), "details": details}
        print("[%s] %s" % ("PASS" if passed else "FAIL", name))
        return bool(passed)

    def add_console(self, prefix, message):
        self.data["console"].append(
            {"type": prefix + message.type, "text": message.text[:1200]}
        )

    def add_page_error(self, prefix, error):
        self.data["console"].append(
            {"type": prefix + "pageerror", "text": str(error)[:1200]}
        )

    def add_shot(self, name):
        self.data["shots"].append(name)


async def wait_ready(page, timeout):
    await page.wait_for_function(
        "window.__GEO__ && window.__GEO__.state && window.__GEO__.state.readyFlag === true",
        timeout=timeout,
    )


async def overflow(page):
    return await page.evaluate(
        """() => ({
            doc: document.documentElement.scrollWidth,
            view: window.innerWidth,
            body: document.body.scrollWidth
        })"""
    )


async def main():
    args = parse_args()
    desktop = parse_viewport(args.desktop)
    mobile = parse_viewport(args.mobile)
    shots_dir = Path(args.screenshots).resolve()
    report_path = Path(args.report).resolve()
    shots_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report = Report(args)
    base = args.base_url.rstrip("/") + "/"
    executable = chrome_path(args.chrome)

    async with async_playwright() as pw:
        launch_options = {
            "headless": True,
            "args": [
                "--ignore-gpu-blocklist",
                "--enable-webgl",
                "--enable-unsafe-swiftshader",
                "--disable-dev-shm-usage",
            ],
        }
        if executable:
            launch_options["executable_path"] = executable
        browser = await pw.chromium.launch(**launch_options)

        context = await browser.new_context(
            viewport=desktop, device_scale_factor=1, locale="zh-CN"
        )
        page = await context.new_page()
        page.on("console", lambda msg: report.add_console("desktop:", msg))
        page.on("pageerror", lambda err: report.add_page_error("desktop:", err))
        response = await page.goto(
            base + "?view=overview&model=cutaway",
            wait_until="domcontentloaded",
            timeout=60000,
        )
        report.add("http_status_200", bool(response) and response.status == 200,
                   response.status if response else None)
        await wait_ready(page, args.timeout)
        await page.wait_for_timeout(3600)
        await page.screenshot(path=str(shots_dir / "01_overview_desktop.png"))
        report.add_shot("01_overview_desktop.png")
        desktop_overflow = await overflow(page)
        report.add("desktop_no_horizontal_overflow",
                   desktop_overflow["doc"] <= desktop_overflow["view"], desktop_overflow)
        report.add("overview_view_active",
                   await page.evaluate("window.__GEO__.state.currentView === 'overview'"))

        await page.locator('.view-tabs [data-view="site"]').click()
        await page.wait_for_timeout(2800)
        await page.screenshot(path=str(shots_dir / "02_site_desktop.png"))
        report.add_shot("02_site_desktop.png")
        report.add("site_view_after_click",
                   await page.evaluate("window.__GEO__.state.currentView === 'site'"))

        await page.locator('.view-tabs [data-view="top"]').click()
        await page.wait_for_timeout(2800)
        await page.screenshot(path=str(shots_dir / "03_top_desktop.png"))
        report.add_shot("03_top_desktop.png")
        report.add("top_view_after_click",
                   await page.evaluate("window.__GEO__.state.currentView === 'top'"))

        await page.locator('.view-tabs [data-view="site"]').click()
        await page.locator('.model-tabs [data-model="full"]').click()
        await page.wait_for_timeout(2600)
        await page.screenshot(path=str(shots_dir / "04_full_model_desktop.png"))
        report.add_shot("04_full_model_desktop.png")
        model_state = await page.evaluate(
            """() => ({
                current: window.__GEO__.state.currentModel,
                shown: Object.keys(window.__GEO__.state.models)
                    .filter(k => window.__GEO__.state.models[k].show)
            })"""
        )
        report.add("full_model_click_switches_only_one_model",
                   model_state["current"] == "full" and model_state["shown"] == ["full"],
                   model_state)

        await page.locator('.model-tabs [data-model="cutaway"]').click()
        if await page.locator("#open-method").count():
            await page.locator("#open-method").click()
            await page.wait_for_timeout(400)
            await page.screenshot(path=str(shots_dir / "05_method_dialog_desktop.png"))
            report.add_shot("05_method_dialog_desktop.png")
            report.add("method_dialog_opens",
                       await page.locator("#method-dialog").evaluate("(el) => el.open"))
            if await page.locator("#close-method").count():
                await page.locator("#close-method").click()
                report.add("method_dialog_closes",
                           not await page.locator("#method-dialog").evaluate("(el) => el.open"))

        if args.check_auto_dive:
            dive = await context.new_page()
            dive.on("console", lambda msg: report.add_console("dive:", msg))
            dive.on("pageerror", lambda err: report.add_page_error("dive:", err))
            await dive.goto(base, wait_until="domcontentloaded", timeout=60000)
            await wait_ready(dive, args.timeout)
            try:
                await dive.wait_for_function(
                    "window.__GEO__.state.currentView === 'site'", timeout=15000
                )
                await dive.wait_for_timeout(2300)
                view = await dive.evaluate("window.__GEO__.state.currentView")
                report.add("default_route_auto_dives_to_site", view == "site", view)
            except Exception as error:
                report.add("default_route_auto_dives_to_site", False, str(error)[:400])
            await dive.close()

        mobile_context = await browser.new_context(
            viewport=mobile,
            device_scale_factor=1,
            is_mobile=True,
            has_touch=True,
            locale="zh-CN",
        )
        mobile_page = await mobile_context.new_page()
        mobile_page.on("console", lambda msg: report.add_console("mobile:", msg))
        mobile_page.on("pageerror", lambda err: report.add_page_error("mobile:", err))
        response = await mobile_page.goto(
            base + "?view=overview&model=cutaway",
            wait_until="domcontentloaded",
            timeout=60000,
        )
        report.add("mobile_http_status_200", bool(response) and response.status == 200,
                   response.status if response else None)
        await wait_ready(mobile_page, args.timeout)
        await mobile_page.wait_for_timeout(3600)
        await mobile_page.screenshot(path=str(shots_dir / "06_mobile_hero.png"))
        report.add_shot("06_mobile_hero.png")
        mobile_overflow = await overflow(mobile_page)
        report.add("mobile_no_horizontal_overflow",
                   mobile_overflow["doc"] <= mobile_overflow["view"], mobile_overflow)

        await mobile_page.evaluate("window.__GEO__.setView('site', {animate:false})")
        await mobile_page.wait_for_timeout(3000)
        stage = mobile_page.locator(".map-stage")
        if await stage.count():
            await stage.scroll_into_view_if_needed()
            await mobile_page.wait_for_timeout(500)
        await mobile_page.screenshot(path=str(shots_dir / "07_mobile_map.png"))
        report.add_shot("07_mobile_map.png")
        mobile_overflow_after = await overflow(mobile_page)
        report.add("mobile_no_overflow_after_scroll_to_map",
                   mobile_overflow_after["doc"] <= mobile_overflow_after["view"], mobile_overflow_after)

        errors = [
            line for line in report.data["console"]
            if line["type"].endswith("error") and line["type"] not in ("warning",)
        ]
        report.add("console_error_count_zero", len(errors) == 0, errors[:10])
        report_path.write_text(
            json.dumps(report.data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        failed = [name for name, value in report.data["checks"].items() if not value["pass"]]
        print("report:", report_path)
        print("screenshots:", shots_dir)
        print("failed checks:", failed if failed else "none")
        await browser.close()
        return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
