# -*- coding: utf-8 -*-
"""Headless visual and interaction QA for the self-contained report."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "analysis"
OUT.mkdir(exist_ok=True)
HTML = ROOT / "index.html"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROME, headless=True, args=["--disable-gpu", "--hide-scrollbars"])
    context = browser.new_context(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(HTML.as_uri(), wait_until="load")
    page.wait_for_timeout(450)

    # Scroll through to force lazy-loaded images, then return to top for a stable first screen.
    height = page.evaluate("document.documentElement.scrollHeight")
    for y in range(0, height, 760):
        page.evaluate("(y)=>window.scrollTo(0,y)", y)
        page.wait_for_timeout(45)
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(250)

    summary = page.evaluate("""() => {
      const imgs = Array.from(document.images);
      const blocks = Array.from(document.querySelectorAll('h1,h2,h3,h4,p,.stat,.file,.swatch,.tags,.plan-list,.mini-stats'));
      const textOverflow = blocks.filter(el => el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0).slice(0,20).map(el => el.tagName + '.' + el.className + ' ' + el.scrollWidth + '>' + el.clientWidth + ' ' + (el.textContent||'').trim().slice(0,35));
      const wide = Array.from(document.querySelectorAll('body *')).filter(el => {
        const st = getComputedStyle(el); const r = el.getBoundingClientRect();
        return st.position !== 'fixed' && st.display !== 'none' && r.width > 0 && (r.right > innerWidth + 2 || r.left < -2);
      }).slice(0,20).map(el => el.tagName + '.' + el.className + ' ' + Math.round(el.getBoundingClientRect().left) + '..' + Math.round(el.getBoundingClientRect().right));
      return {
        title: document.title, viewport: innerWidth, scrollWidth: document.documentElement.scrollWidth, scrollHeight: document.documentElement.scrollHeight,
        images: imgs.map(i => ({alt:i.alt.slice(0,28), complete:i.complete, naturalWidth:i.naturalWidth})),
        textOverflow, wide, dialogOpen: document.getElementById('lightbox').open
      };
    }""")
    print("DESKTOP", summary["title"], "scrollWidth", summary["scrollWidth"], "scrollHeight", summary["scrollHeight"])
    print("IMAGES", len(summary["images"]), "broken", [i for i in summary["images"] if not i["complete"] or i["naturalWidth"] == 0])
    print("TEXT OVERFLOW", summary["textOverflow"])
    print("WIDE ELEMENTS", summary["wide"])
    print("JS ERRORS", errors)

    page.locator("#top").scroll_into_view_if_needed()
    page.wait_for_timeout(120)
    page.screenshot(path=str(OUT / "report_top.png"), full_page=False)
    page.screenshot(path=str(OUT / "report_full.png"), full_page=True)

    # Section-level screenshots for review.
    targets = [
        ("intro", "#intro"),
        ("tour_living", "#tour .spot"),
        ("tour_kitchen", "#tour .spot--reverse"),
        ("tour_details", ".details-head"),
        ("plan", "#plan"),
        ("cutaway", "#cutaway"),
        ("palette", "#palette"),
        ("data", "#data"),
        ("closing", "#closing"),
    ]
    for name, sel in targets:
        el = page.locator(sel).first
        page.evaluate("(el)=>window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 60)", el.element_handle())
        page.wait_for_timeout(160)
        page.screenshot(path=str(OUT / ("report_" + name + ".png")), full_page=False)

    # Interaction smoke test: open, next, send Esc.
    page.evaluate("window.scrollTo(0,0)")
    first_trigger = page.locator(".js-lightbox").first
    first_trigger.click()
    page.wait_for_timeout(250)
    opened = page.evaluate("({open:document.getElementById('lightbox').open,count:document.getElementById('lightbox-count').textContent,caption:document.getElementById('lightbox-caption').textContent,img:document.getElementById('lightbox-img').naturalWidth})")
    print("LIGHTBOX OPEN", opened)
    page.locator("#lightbox-next").click()
    page.wait_for_timeout(160)
    print("LIGHTBOX NEXT", page.locator("#lightbox-count").inner_text(), "|", page.locator("#lightbox-caption").inner_text())
    page.screenshot(path=str(OUT / "report_lightbox.png"), full_page=False)
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)
    print("LIGHTBOX CLOSED", not page.evaluate("document.getElementById('lightbox').open"))

    # Mobile layout sanity check.
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(300)
    msum = page.evaluate("""() => {
      const blocks = Array.from(document.querySelectorAll('h1,h2,h3,h4,p,.stat,.file,.swatch,.tags,.plan-list,.mini-stats,.hero-meta'));
      const over = blocks.filter(el => el.scrollWidth > el.clientWidth + 2 && el.clientWidth > 0).slice(0,20).map(el => el.tagName + '.' + el.className + ' ' + el.scrollWidth + '>' + el.clientWidth + ' ' + (el.textContent||'').trim().slice(0,28));
      return {viewport:innerWidth, scrollWidth:document.documentElement.scrollWidth, scrollHeight:document.documentElement.scrollHeight, over};
    }""")
    print("MOBILE", msum)
    page.screenshot(path=str(OUT / "report_mobile_top.png"), full_page=False)
    page.screenshot(path=str(OUT / "report_mobile_full.png"), full_page=True)
    context.close()
    browser.close()
