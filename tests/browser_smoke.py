#!/usr/bin/env python3
"""Browser smoke tests for the built HAI-HKUST static site."""
from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import sys
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.build import PAGES

SITE_ROOT = Path(os.environ.get("HAI_SITE_ROOT", ROOT / "_site")).resolve()
VIEWPORTS = (390, 768, 1280)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_server(directory: Path) -> tuple[ThreadingHTTPServer, str]:
    handler = partial(QuietHandler, directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_port}"


def block_external(page) -> None:
    page.route(re.compile(r"^https?://(?!127\.0\.0\.1)"), lambda route: route.abort())


def talk_ids(site_root: Path) -> list[str]:
    source = (site_root / "assets/js/talks-data.js").read_text(encoding="utf-8")
    return re.findall(r"^\s+id:\s*'([^']+)'", source, re.M)


def run_browser_smoke(browser_name: str, origin: str) -> None:
    with sync_playwright() as pw:
        browser = getattr(pw, browser_name).launch(headless=True)
        try:
            # 1. Static HTML without JavaScript
            static_ctx = browser.new_context(java_script_enabled=False)
            static_page = static_ctx.new_page()
            for filename in (p for p in PAGES if p != "talk.html"):
                static_page.goto(f"{origin}/{filename}")
                h1 = (static_page.locator("main h1").text_content() or "").strip()
                body = (static_page.locator("main").text_content() or "").strip()
                assert h1, f"Missing static heading on {filename}"
                assert len(body) > 100, f"Insufficient static content on {filename}"
            static_ctx.close()

            # 2. Talk detail pages across all three locales
            ids = talk_ids(SITE_ROOT)
            assert ids, "Expected at least one talk ID"
            default_talk = ids[0]
            for tid in ids:
                page = browser.new_page()
                block_external(page)
                for lang in ("en", "zh-Hant", "zh"):
                    page.goto(f"{origin}/talk.html?id={tid}&lang={lang}")
                    page.wait_for_function("() => Boolean(document.querySelector('link[rel=\"canonical\"]'))")
                    canonical = page.locator('link[rel="canonical"]').get_attribute("href") or ""
                    assert canonical.endswith(f"/talk.html?id={tid}"), canonical
                    assert page.locator('meta[property="og:title"]').get_attribute("content") == page.title()
                    assert (
                        page.locator('meta[name="description"]').get_attribute("content")
                        == page.locator("[data-talk-abstract]").text_content()
                    )
                    assert (page.locator("[data-talk-title]").text_content() or "").strip()
                page.close()

            # 3. All pages across mobile, tablet, and desktop viewports
            for width in VIEWPORTS:
                for filename in PAGES:
                    page = browser.new_page(viewport={"width": width, "height": 844})
                    page.add_init_script(
                        "window.cspViolations = [];"
                        "document.addEventListener('securitypolicyviolation', e => window.cspViolations.push(e.violatedDirective));"
                    )
                    block_external(page)
                    errors: list[str] = []
                    page.on("pageerror", lambda err, e=errors: e.append(str(err)))
                    page.on(
                        "response",
                        lambda resp, e=errors: e.append(f"{resp.status} {resp.url}")
                        if resp.url.startswith(origin) and resp.status >= 400
                        else None,
                    )

                    route = f"talk.html?id={default_talk}" if filename == "talk.html" else filename
                    response = page.goto(f"{origin}/{route}", wait_until="load")
                    assert response is not None and response.status == 200, route
                    page.locator(".site-header .nav-links").wait_for(state="attached")
                    assert page.locator(".site-header").count() == 1, filename
                    assert page.locator(".site-footer").count() == 1, filename
                    assert page.locator("html").get_attribute("lang") == "en", filename
                    assert len(page.title()) > 4, filename
                    assert page.locator('meta[property="og:title"]').get_attribute("content") == page.title()
                    assert (
                        page.locator('meta[name="description"]').get_attribute("content")
                        == page.locator('meta[name="twitter:description"]').get_attribute("content")
                    )
                    if filename != "talk.html":
                        assert page.locator('link[rel="canonical"]').count() == 1

                    # Trilingual toggle cycle: en -> zh-Hant -> zh-CN
                    assert (page.locator(".nav-links a").first.text_content() or "").strip() == "Home", filename
                    assert (page.locator('#navLinks a[href="team.html"]').text_content() or "").strip() == "Community", filename
                    if width == 1280:
                        assert page.locator(".site-header .nav-wrap").evaluate("el => el.scrollWidth <= el.clientWidth")

                    page.locator("#langToggle").click()
                    assert page.locator("html").get_attribute("lang") == "zh-Hant", filename
                    assert (page.locator(".nav-links a").first.text_content() or "").strip() == "首頁", filename
                    assert (page.locator('#navLinks a[href="team.html"]').text_content() or "").strip() == "共建與聯繫", filename
                    if width == 1280:
                        assert page.locator(".site-header .nav-wrap").evaluate("el => el.scrollWidth <= el.clientWidth")

                    page.locator("#langToggle").click()
                    assert page.locator("html").get_attribute("lang") == "zh-CN", filename
                    assert (page.locator(".nav-links a").first.text_content() or "").strip() == "首页", filename
                    assert (page.locator('#navLinks a[href="team.html"]').text_content() or "").strip() == "共建与联系", filename
                    if width == 1280:
                        assert page.locator(".site-header .nav-wrap").evaluate("el => el.scrollWidth <= el.clientWidth")

                    # Mobile navigation toggle
                    if width <= 1050:
                        page.locator("#menuToggle").click()
                        assert page.locator("#menuToggle").get_attribute("aria-expanded") == "true", filename
                        page.locator("#menuToggle").click()
                        assert page.locator("#menuToggle").get_attribute("aria-expanded") == "false", filename

                    # External member link opens in a new tab without SPA interception
                    if filename == "team.html" and width == 1280:
                        member_link = page.locator(".member-grid a[href]").first
                        url = member_link.evaluate("el => el.href")
                        page.context.route(
                            url,
                            lambda route: route.fulfill(content_type="text/html", body="<title>Member homepage</title>"),
                        )
                        try:
                            with page.expect_popup() as popup_info:
                                member_link.click()
                            popup = popup_info.value
                            popup.wait_for_load_state()
                            assert popup.url == url, f"Expected member link popup {url}, got {popup.url}"
                            popup.close()
                        finally:
                            page.context.unroute(url)

                    # On-demand Talk replay dialog
                    if filename == "talks.html":
                        assert page.locator('[data-talks-list="past"] article').count() >= 2
                        assert page.locator(".talk-window iframe").count() == 0
                        page.locator("[data-open-talk]").first.click()
                        assert page.locator('[role="dialog"]').is_visible()
                        assert page.locator(".talk-window iframe").count() == 1
                        page.keyboard.press("Escape")
                        assert not page.locator('[role="dialog"]').is_visible()
                        assert page.locator(".talk-window iframe").count() == 0

                    assert errors == [], f"{filename} @ {width}px: {errors}"
                    assert page.evaluate("() => window.cspViolations") == [], f"CSP violations on {filename}"
                    page.close()

            # 4. In-app navigation, mobile drawer dismissal, history, reduced motion, accordion
            for width in VIEWPORTS:
                page = browser.new_page(viewport={"width": width, "height": 844})
                errors = []
                page.on("pageerror", lambda err, e=errors: e.append(str(err)))
                block_external(page)
                page.goto(f"{origin}/index.html?lang=zh")
                page.locator("#navLinks").wait_for(state="attached")
                page.evaluate("() => { window.originalHeader = document.querySelector('.site-header'); }")

                if width <= 1050:
                    assert page.locator("#navLinks").evaluate("el => el.inert") is True
                    page.locator("#menuToggle").click()
                    page.keyboard.press("Escape")
                    assert page.locator("#menuToggle").get_attribute("aria-expanded") == "false"
                    assert page.locator("#menuToggle").evaluate("el => el === document.activeElement") is True
                    page.locator("#menuToggle").click()
                    page.locator("main").click(position={"x": 10, "y": 600})
                    assert page.locator("#menuToggle").get_attribute("aria-expanded") == "false"

                for target in ("team.html", "talks.html", "links.html", "index.html"):
                    if width <= 1050:
                        page.locator("#menuToggle").click()
                    page.locator(f'#navLinks a[href="{target}"]').click()
                    page.wait_for_function(
                        "name => location.pathname.endsWith('/' + name) && document.querySelector('main') === document.activeElement",
                        arg=target,
                    )
                    assert page.evaluate("() => window.originalHeader === document.querySelector('.site-header')") is True
                    assert page.locator('meta[property="og:title"]').get_attribute("content") == page.title()
                    expected_suffix = "/" if target == "index.html" else f"/{target}"
                    canonical = page.locator('link[rel="canonical"]').get_attribute("href") or ""
                    assert canonical.endswith(expected_suffix), canonical
                    assert page.locator("html").get_attribute("lang") == "zh-CN"
                    assert page.locator('#navLinks [aria-current="page"]').get_attribute("href") == target
                    if target == "talks.html":
                        page.locator("[data-open-talk]").first.click()
                        assert page.locator(".talk-window iframe").count() == 1
                        page.keyboard.press("Escape")
                        assert page.locator(".talk-window iframe").count() == 0

                assert page.locator(".talk-window").count() == 0
                page.go_back()
                page.wait_for_function(
                    "() => location.pathname.endsWith('/links.html')"
                    " && document.querySelector('#navLinks [aria-current=\"page\"]')?.getAttribute('href') === 'links.html'"
                )
                assert page.locator("#menuToggle").get_attribute("aria-expanded") == "false"
                page.go_forward()
                page.locator("#networkCanvas").wait_for(state="attached")

                page.emulate_media(reduced_motion="reduce")
                duration_ms = page.locator("main").evaluate(
                    "el => { const d = getComputedStyle(el).animationDuration;"
                    " return d.endsWith('ms') ? parseFloat(d) : parseFloat(d) * 1000; }"
                )
                assert duration_ms < 1, f"Expected reduced-motion duration < 1ms, got {duration_ms}ms"

                # Theme toggle cycle: system (unset) -> light -> dark -> system (unset)
                assert page.locator("html").get_attribute("data-theme") is None
                page.locator("#themeToggle").click()
                assert page.locator("html").get_attribute("data-theme") == "light"
                page.locator("#themeToggle").click()
                assert page.locator("html").get_attribute("data-theme") == "dark"
                page.locator("#themeToggle").click()
                assert page.locator("html").get_attribute("data-theme") is None

                question = page.locator(".accordion-item button").first
                question.click()
                assert question.get_attribute("aria-expanded") == "true"
                page.locator("#langToggle").click()
                assert page.locator("html").get_attribute("lang") == "en"
                assert page.locator(".accordion-panel").first.evaluate("el => el.inert") is False
                question.click()
                assert page.locator(".accordion-panel").first.evaluate("el => el.inert") is True

                assert errors == [], f"Navigation @ {width}px: {errors}"
                page.close()

            # 5. Restricted localStorage fallback
            restricted = browser.new_context()
            restricted.add_init_script(
                "Object.defineProperty(window, 'localStorage', {"
                "  configurable: true,"
                "  get() { throw new DOMException('Storage blocked', 'SecurityError'); }"
                "});"
            )
            blocked = restricted.new_page()
            blocked_errors: list[str] = []
            blocked.on("pageerror", lambda err: blocked_errors.append(str(err)))
            blocked.goto(f"{origin}/talks.html?lang=zh", wait_until="load")
            blocked.locator(".site-header").wait_for()
            assert blocked.locator("html").get_attribute("lang") == "zh-CN"
            assert blocked.locator('[data-talks-list="past"] article').count() >= 2
            blocked.locator("#langToggle").click()
            assert blocked.locator("html").get_attribute("lang") == "en"
            assert blocked_errors == [], blocked_errors
            restricted.close()
        finally:
            browser.close()

    print(f"Browser smoke passed ({browser_name}): {len(PAGES)} routes x {len(VIEWPORTS)} widths, i18n, navigation, Talks, and restricted storage")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--browser",
        default=os.environ.get("HAI_BROWSER", "chromium"),
        choices=("chromium", "webkit", "firefox", "all"),
        help="Playwright browser engine to exercise; 'all' runs chromium and webkit (default: chromium)",
    )
    args = parser.parse_args()
    browsers = ("chromium", "webkit") if args.browser == "all" else (args.browser,)

    server, origin = start_server(SITE_ROOT)
    try:
        for name in browsers:
            run_browser_smoke(name, origin)
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
