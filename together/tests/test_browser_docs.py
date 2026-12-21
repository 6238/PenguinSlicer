"""The help link, from the built wizard to the real documentation page, in Chromium.

What only a real browser and the real front server together show: the page the help overlay's
link opens in a new tab is served by the front server under its page policy (no script, styles
and pictures from its own address only), and the browser, holding the page to that policy, still
loads its stylesheet and its pictures; and the front server writes `docs_page` with `from` `help`
for that visit. The front server's fast tests read the headers and the line from a test client,
and the wizard's tests read the link from a fake document and from the fake front server: neither
has a browser hold a real page to the real policy. The link's `target` and `rel` are the wizard's
browser test's. The run's shared servers serve it (`shared_wizard`), since it changes nothing."""


def test_the_help_link_opens_the_documentation_page_with_its_style_and_pictures(
        shared_wizard, shared_front):
    since = len(shared_front.running.lines)
    w = shared_wizard()
    page = w.page
    page.click("#screen-help-open")
    link = page.locator("#screen-help-foot a")
    link.wait_for()
    href = link.get_attribute("href")
    assert href.startswith("/docs/") and "from=help" in href, href
    page_id = href.split("?")[0].split("#")[0].removeprefix("/docs/")

    answers = []
    w.context.on("response", lambda r: answers.append(r) if "/docs/" in r.url else None)
    with w.context.expect_page() as opened:
        link.click()
    docs = opened.value
    refused = []
    docs.on("console", lambda m: refused.append(m.text) if m.type == "error" else None)
    docs.wait_for_load_state("load")
    assert docs.url.startswith(f"{shared_front.url}/docs/{page_id}?"), docs.url

    # The page arrived under its policy, and its stylesheet and pictures under their hashed names.
    [answer] = [a for a in answers if a.url == docs.url]
    assert answer.status == 200
    assert "default-src 'none'" in answer.headers["content-security-policy"], answer.headers
    assets = [(a.url.removeprefix(shared_front.url), a.status) for a in answers
              if "/docs/assets/" in a.url]
    assert any(path.endswith(".css") for path, _ in assets), assets
    assert any(path.endswith(".png") for path, _ in assets), assets
    assert all(status == 200 for _, status in assets), assets
    # The browser applied the stylesheet: the page's own rules are read, and its column takes them.
    assert docs.evaluate("[...document.styleSheets].reduce((n, s) => n + s.cssRules.length, 0)") > 0
    assert docs.evaluate("getComputedStyle(document.querySelector('main.docs')).maxWidth") != "none"
    # And drew every picture at its size, none blocked by the policy.
    images = docs.evaluate("[...document.images].map((i) => [i.complete, i.naturalWidth])")
    assert images and all(complete and width > 0 for complete, width in images), images
    assert refused == [], refused

    # The visit is in the front server's log: the page, from the help overlay.
    line = shared_front.running.wait_for_event("docs_page", since=since, page=page_id)
    assert line["from"] == "help", line
    assert w.problems == []
