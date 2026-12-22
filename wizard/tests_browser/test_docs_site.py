"""The documentation site's layout in Chromium: what no test of the renderer can show, that the
rendered pages lay out without sideways scroll at each width, that a table's short values stay
on one line and its columns of sentences are not ribbons, and that the navigation is where each
width puts it. The pages are the rendered files of front/src/penguin_front/docs_pages, served
to the browser by a route as the front server addresses them, with no server."""
import re
from pathlib import Path

import pytest

PAGES = Path(__file__).resolve().parents[2] / "front" / "src" / "penguin_front" / "docs_pages"
ASSET = re.compile(r"^(?P<name>.+)\.[0-9a-f]{12}\.(?P<ext>css|png)$")
WIDTHS = (400, 800, 1280, 1440)
# every page with a table or a picture wider than a phone, and the plainest ones
SAMPLE = ("index", "not-found", "getting-started", "errors", "advanced-settings",
          "built-in-profiles", "limits", "printer-models", "printer-connector",
          "run-the-printer-connector", "set-up-a-printer", "glossary")

MEASURE = """() => {
  const doc = document.documentElement;
  const box = (el) => el ? el.getBoundingClientRect() : null;
  const nav = box(document.querySelector('.site-nav')), main = box(document.querySelector('main'));
  const toc = document.querySelector('.page-toc');
  const tables = [...document.querySelectorAll('.table-wrap')];
  const lineOf = (el) => parseFloat(getComputedStyle(el).lineHeight);
  return {
    scroll: doc.scrollWidth, client: doc.clientWidth,
    nav: nav && {left: nav.left, top: nav.top, right: nav.right},
    main: main && {left: main.left, top: main.top, width: main.width},
    toc: !!toc && getComputedStyle(toc).display !== 'none',
    jump: getComputedStyle(document.getElementById('site-jump')).display !== 'none',
    current: document.querySelectorAll('.site-nav a[aria-current="page"]').length,
    scrolling: tables.filter((w) => w.scrollWidth > w.clientWidth + 1).length,
    tables: tables.length,
    // a cell is as tall as its row, so the cell's own text is measured: its lines' tops
    wrappedShort: [...document.querySelectorAll('td.cell-short')].filter((td) => {
      const range = document.createRange();
      range.selectNodeContents(td);
      const tops = [...range.getClientRects()].map((r) => r.top);
      return tops.length > 0 && Math.max(...tops) - Math.min(...tops) > lineOf(td) * 0.7;
    }).length,
    ribbons: [...document.querySelectorAll('td.cell-text')].filter((td) => td.clientWidth < 200).length,
  };
}"""


@pytest.fixture(scope="module")
def site(browser):
    context = browser.new_context()

    def serve(route):
        path = route.request.url.split("docs.test", 1)[1].split("#")[0].split("?")[0]
        if path in ("/docs", "/docs/"):
            return route.fulfill(body=(PAGES / "index.html").read_bytes(), content_type="text/html")
        found = ASSET.match(path.removeprefix("/docs/assets/")) if path.startswith("/docs/assets/") else None
        if found:
            folder = PAGES / "assets" / ("pictures" if found["ext"] == "png" else "")
            kind = "image/png" if found["ext"] == "png" else "text/css"
            return route.fulfill(body=(folder / f"{found['name']}.{found['ext']}").read_bytes(), content_type=kind)
        page = PAGES / f"{path.removeprefix('/docs/')}.html"
        if page.is_file():
            return route.fulfill(body=page.read_bytes(), content_type="text/html")
        return route.fulfill(status=404, body=b"")

    context.route("**/*", serve)
    page = context.new_page()
    yield page
    context.close()


@pytest.mark.parametrize("width", WIDTHS)
def test_each_page_fits_its_window_and_its_tables_are_laid_out(site, width):
    site.set_viewport_size({"width": width, "height": 900})
    for name in SAMPLE:
        site.goto(f"http://docs.test/docs/{name}")
        got = site.evaluate(MEASURE)
        where = f"{name} at {width} px: {got}"
        assert got["scroll"] == got["client"], f"the page scrolls sideways: {where}"
        assert got["wrappedShort"] == 0, f"a short value is on two lines: {where}"
        assert got["current"] == (0 if name in ("index", "not-found") else 1), where
        if width >= 900:
            # the navigation beside the page, the page to its right
            assert got["nav"]["left"] == 0 and got["main"]["left"] >= got["nav"]["right"] - 1, where
            assert not got["jump"], where
        else:
            # the page first, as wide as the window, the navigation under it, reached by All pages
            assert got["main"]["left"] == 0 and abs(got["main"]["width"] - width) < 1, where
            assert got["nav"]["top"] > got["main"]["top"] and got["jump"], where
        assert got["toc"] == (width >= 1360 and name not in ("not-found",)) or not got["toc"], where
        if width >= 1280:
            # with room for it, no table hides a column behind a scroll of its own, and no
            # column of sentences is a ribbon
            assert got["scrolling"] == 0, f"{got['scrolling']} of {got['tables']} tables scroll: {where}"
            assert got["ribbons"] == 0, where


def test_the_section_list_shows_only_in_a_wide_window(site):
    for width, shown in ((1440, True), (1280, False)):
        site.set_viewport_size({"width": width, "height": 900})
        site.goto("http://docs.test/docs/errors")
        assert site.evaluate(MEASURE)["toc"] is shown, width
