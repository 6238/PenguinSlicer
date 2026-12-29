"""The site's bar over the app in a browser tab, and the landing page in a real browser: what only a
browser shows, the layout at each width and a tab of a release from before the landing page. That the
bar is not in Onshape's panel is in test_onshape_panel.py."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2] / "front" / "src" / "penguin_front"
ASSET = re.compile(r"/docs/assets/([a-z0-9-]+)\.[0-9a-f]{12}\.(css|png)")


def test_the_bar_is_above_the_panel_and_leaves_the_plate_as_it_was(wizard):
    w = wizard()
    bar, panel = (w.page.locator(s).bounding_box() for s in ("#site-bar", "#wizard"))
    assert bar["y"] == 0 and bar["height"] == panel["y"] == 48 and bar["width"] == panel["width"]
    links = w.page.locator("#site-bar a").evaluate_all("all => all.map(a => [a.getAttribute('href'), a.target])")
    # the landing page in this tab, whose work the browser keeps; the others in a tab of their own
    assert links == [["/", ""], ["/docs", "_blank"], ["https://github.com/6238/PenguinSlicer", "_blank"], ["/app", ""]]


@pytest.fixture
def site(browser):
    context = browser.new_context()

    def serve(route):
        path = route.request.url.split("site.test", 1)[1]
        found = ASSET.fullmatch(path)
        if path == "/":
            route.fulfill(body=(ROOT / "landing.html").read_bytes(), content_type="text/html")
        elif path == "/app":
            route.fulfill(body="<title>the app</title>", content_type="text/html")
        elif found:
            folder = ROOT / "docs_pages" / "assets" / ("pictures" if found[2] == "png" else "")
            route.fulfill(body=(folder / f"{found[1]}.{found[2]}").read_bytes(),
                          content_type="image/png" if found[2] == "png" else "text/css")
        else:
            route.fulfill(status=404, body=b"")

    context.route("**/*", serve)
    yield context.new_page()
    context.close()


def test_the_landing_page_fits_every_width(site):
    site.goto("http://site.test/")
    for width in (320, 390, 768, 1280, 1920):
        site.set_viewport_size({"width": width, "height": 800})
        assert site.evaluate("document.documentElement.scrollWidth") == width
        assert site.locator("#site-bar").evaluate("bar => bar.scrollWidth <= bar.clientWidth"), width


def test_a_tab_left_open_on_the_app_at_the_old_address_goes_on_in_the_app(site):
    # The tab held the app at `/` when the new release came: it has no mark of the landing page.
    site.goto("http://site.test/")
    site.evaluate("sessionStorage.clear()")
    site.reload(wait_until="commit")
    site.wait_for_url("http://site.test/app")
    # A visitor who reloads the landing page stays on it.
    site.goto("http://site.test/")
    site.reload()
    assert site.url == "http://site.test/" and "Onshape" in site.locator("h1").inner_text()
