# -*- coding: utf-8 -*-
"""Capture clean, README-ready views of the self-contained report.

The report is for one specific show-flat, while README is written as a generic
case study.  These screenshots hide only the persistent project wordmark and
the two hero lines that name that project and its floor area.  Everything else
is the actual rendered report captured at 1440 x 1000 (desktop) / 390 x 844
(mobile).
"""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "showcase"
OUT.mkdir(parents=True, exist_ok=True)
HTML = ROOT / "index.html"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def scroll_to(page, selector, offset=72):
    page.locator(selector).first.evaluate(
        "(el, offset) => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - offset)",
        offset,
    )
    page.wait_for_timeout(180)


VISIBLE_FORBIDDEN = r"""() => {
  const bad = /白沙|珈序|BAISHA|102|103/i;
  const hits = [];
  const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = tw.nextNode())) {
    if (!n.nodeValue.trim()) continue;
    const st = getComputedStyle(n.parentElement);
    if (st.display === 'none' || st.visibility === 'hidden' || st.opacity === '0') continue;
    const range = document.createRange();
    range.selectNodeContents(n);
    const r = range.getBoundingClientRect();
    if (r.left < innerWidth && r.right > 0 && r.top < innerHeight && r.bottom > 0 && bad.test(n.nodeValue)) {
      hits.push(n.nodeValue.trim().slice(0, 80));
    }
  }
  return hits;
}"""


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME,
        headless=True,
        args=["--disable-gpu", "--hide-scrollbars"],
    )
    context = browser.new_context(
        viewport={"width": 1440, "height": 1000},
        device_scale_factor=1,
    )
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(HTML.as_uri(), wait_until="load")
    page.wait_for_timeout(450)

    # Force all lazy images before taking any screenshot.
    height = page.evaluate("document.documentElement.scrollHeight")
    for y in range(0, height, 760):
        page.evaluate("(y) => window.scrollTo(0, y)", y)
        page.wait_for_timeout(45)
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(250)

    # The wordmark is the only persistent project-specific word in the nav.
    page.add_style_tag(content=".brand{display:none!important}")

    # Hero: hide the one project-specific strapline and the floor-area stat.
    top_masks = page.add_style_tag(
        content=".hero-lead,.hero-meta .item:nth-child(3){display:none!important}"
    )
    page.wait_for_timeout(150)
    hero_hits = page.evaluate(VISIBLE_FORBIDDEN)
    page.screenshot(path=str(OUT / "01_home.png"), full_page=False)
    print("HOME visible masked text:", hero_hits)
    top_masks.evaluate("el => el.remove()")

    shots = [
        ("02_living.png", "#tour .spot", 72),
        ("03_kitchen.png", "#tour .spot--reverse", 72),
        ("04_cutaway.png", "#cutaway", 72),
        ("05_palette.png", "#palette", 72),
    ]
    for filename, selector, offset in shots:
        scroll_to(page, selector, offset)
        hits = page.evaluate(VISIBLE_FORBIDDEN)
        page.screenshot(path=str(OUT / filename), full_page=False)
        print(filename, "visible masked text:", hits)

    # Mobile: retain the responsive single-column reading of the hero.
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("window.scrollTo(0, 0)")
    page.add_style_tag(content=".hero-lead,.hero-meta .item:nth-child(3){display:none!important}")
    page.wait_for_timeout(300)
    mobile_hits = page.evaluate(VISIBLE_FORBIDDEN)
    page.screenshot(path=str(OUT / "06_mobile.png"), full_page=False)
    print("mobile visible masked text:", mobile_hits)
    print("JS errors:", errors)
    context.close()
    browser.close()
