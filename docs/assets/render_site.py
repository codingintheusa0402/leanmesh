#!/usr/bin/env python3
"""Render the docs site and the social preview to PNG with Playwright (needs `pip install playwright` and its browsers).

Writes docs/assets/screenshots/{desktop,iphone15}-{light,dark}.png and docs/assets/social-preview.png (1280x640).
Usage: python3 docs/assets/render_site.py
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
OUT = os.path.join(HERE, "screenshots")
os.makedirs(OUT, exist_ok=True)
SITE = "file://" + os.path.join(DOCS, "index.html")

with sync_playwright() as p:
    chromium = p.chromium.launch()
    for scheme in ("light", "dark"):
        ctx = chromium.new_context(viewport={"width": 1280, "height": 900}, color_scheme=scheme)
        page = ctx.new_page()
        page.goto(SITE)
        page.wait_for_load_state("networkidle")
        page.screenshot(path=os.path.join(OUT, "desktop-%s.png" % scheme), full_page=True)
        ctx.close()
    ctx = chromium.new_context(viewport={"width": 1280, "height": 640})
    page = ctx.new_page()
    page.goto("file://" + os.path.join(HERE, "social_preview.html"))
    page.screenshot(path=os.path.join(HERE, "social-preview.png"))
    ctx.close()
    chromium.close()

    webkit = p.webkit.launch()
    device = p.devices["iPhone 15"]
    for scheme in ("light", "dark"):
        ctx = webkit.new_context(**device, color_scheme=scheme)
        page = ctx.new_page()
        page.goto(SITE)
        page.wait_for_load_state("networkidle")
        width = page.evaluate("document.documentElement.scrollWidth")
        client = page.evaluate("document.documentElement.clientWidth")
        print("iphone15 %s: scrollWidth=%s clientWidth=%s (equal = no horizontal overflow)" % (scheme, width, client))
        page.screenshot(path=os.path.join(OUT, "iphone15-%s.png" % scheme), full_page=True)
        ctx.close()
    webkit.close()
print("done")
