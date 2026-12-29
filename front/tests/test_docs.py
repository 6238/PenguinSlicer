"""The documentation site, `GET /docs`, `GET /docs/<page>` and `GET /docs/assets/<file>`, and
the redirects of the old guide pages, `GET /guides/<guide>` (docs/specs/2026-12-21-
documentation-design-details.md, "Serving" and "Redirects, the anchors they keep, and
published addresses"; contracts/wizard-front-server.md, "The user documentation").

Each page is served to anyone, byte for byte as rendered, under a policy that allows only its
own stylesheet and pictures; an asset only under this release's hash; a missing page as an HTML
page of its own and one line. Each rendered page is held to its sources (the renderer's
recorded inputs), the pictures to their budget, and the models list to printer delivery's table
of model families. The folder is read once per process."""

import hashlib
import importlib.util
import json
import re
from html import unescape
from pathlib import Path

import pytest
from penguin_delivery_relay import model_families

from front_fakes import FakeClock
from front_helpers import Lines, front, sign_in
from penguin_front import docs, guides, requests_timing, sentry
from penguin_front.cookie import COOKIE_EXTEND_AFTER_S

CHECKOUT = Path(__file__).resolve().parents[2]
USER = CHECKOUT / "docs" / "user"
ORDER = json.loads((USER / "order.json").read_text(encoding="utf-8"))
REDIRECTS = json.loads((USER / "redirects.json").read_text(encoding="utf-8"))
SOURCES = sorted(path.stem for path in (USER / "pages").glob("*.md"))
FOLDER = docs.FOLDER
PAGES = {path.stem: path.read_bytes() for path in sorted(FOLDER.glob("*.html"))}
#: The pages served at `/docs/<page>`: all but the contents page and the missing-page page.
SERVED = sorted(set(PAGES) - {"index", "not-found"})
ASSETS = sorted([FOLDER / "assets" / "docs.css",
                 *sorted((FOLDER / "assets" / "pictures").glob("*.png"))])
#: The budget of the pictures (the design, "Pictures"): each, and all together.
PICTURE_BYTES, PICTURES_BYTES = 300 * 1024, 8 * 1024 * 1024
ADDRESS = re.compile(r'(?:href|src)="(/docs/assets/[^"]+)"')


def _render():
    """docs/user/render.py, loaded by its path: its `recorded_inputs` is the one definition of
    a page's recorded inputs, and needs the standard library only."""
    spec = importlib.util.spec_from_file_location("penguin_docs_render", USER / "render.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def address(path):
    data = path.read_bytes()
    return f"/docs/assets/{path.stem}.{hashlib.sha256(data).hexdigest()[:12]}{path.suffix}"


def ids_of(page):
    return set(re.findall(r'\bid="([^"]+)"', PAGES[page].decode("utf-8")))


@pytest.fixture(scope="module")
def shared(tmp_path_factory):
    """One application for the tests that only read answers: (client, its log)."""
    log = Lines()
    app = front(tmp_path_factory.mktemp("docs"), FakeClock(), log)
    return app.test_client(), log


@pytest.fixture
def served(shared):
    client, log = shared
    log.lines.clear()
    return client


def assert_page_answer(answer, status, body):
    assert answer.status_code == status
    assert answer.headers["Content-Type"] == "text/html; charset=utf-8"
    assert answer.get_data() == body
    assert answer.headers["Content-Security-Policy"] == docs.CSP == (
        "default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; "
        "form-action 'none'; frame-ancestors 'none'")
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert answer.headers["Referrer-Policy"] == "no-referrer"
    assert answer.headers["Cache-Control"] == "no-cache"
    assert "X-PenguinSlicer-Version" in answer.headers
    assert "Set-Cookie" not in answer.headers
    assert not any(name.lower().startswith("access-control-") for name in answer.headers.keys())


# -- the pages -------------------------------------------------------------------------------

def test_the_rendered_folder_holds_every_page_of_the_order():
    named = {ORDER["contents"], ORDER["not_found"], *ORDER["how_to"], *ORDER.get("unlinked", []),
             *(page for group in ORDER["reference"] for page in group["pages"])}
    assert set(PAGES) == named == set(SOURCES)


def test_the_contents_page_is_served_at_docs_without_a_sign_in(served):
    answer = served.get("/docs")
    assert_page_answer(answer, 200, PAGES["index"])
    assert answer.headers["ETag"] == f'"{hashlib.sha256(PAGES["index"]).hexdigest()[:32]}"'


@pytest.mark.parametrize("page", SERVED)
def test_each_page_is_served_without_a_sign_in_byte_for_byte(served, page):
    answer = served.get(f"/docs/{page}")
    assert_page_answer(answer, 200, PAGES[page])
    assert answer.headers["ETag"] == f'"{hashlib.sha256(PAGES[page]).hexdigest()[:32]}"'


def test_a_signed_in_browser_is_given_no_cookie_even_when_its_cookie_is_due(tmp_path):
    clock = FakeClock()
    client = front(tmp_path, clock).test_client()
    sign_in(client)
    clock.advance(COOKIE_EXTEND_AFTER_S + 1)
    for path in ("/docs", "/docs/glossary", address(ASSETS[0]), "/docs/no-such-page"):
        assert "Set-Cookie" not in client.get(path).headers, path
    # The same browser on a route that reads the cookie is given its thirty days again.
    assert "Set-Cookie" in client.get("/api/me").headers


@pytest.mark.parametrize("given", ['"{tag}"', 'W/"{tag}"', '"other", "{tag}"', "*"])
def test_a_matching_etag_is_answered_304_with_no_body(served, given):
    tag = hashlib.sha256(PAGES["glossary"]).hexdigest()[:32]
    answer = served.get("/docs/glossary", headers={"If-None-Match": given.format(tag=tag)})
    assert answer.status_code == 304 and answer.get_data() == b""
    assert answer.headers["ETag"] == f'"{tag}"'
    assert answer.headers["Cache-Control"] == "no-cache"
    assert answer.headers["Content-Security-Policy"] == docs.CSP
    assert answer.headers["X-Content-Type-Options"] == "nosniff"


def test_an_etag_of_other_bytes_is_answered_200(served):
    tag = hashlib.sha256(PAGES["errors"]).hexdigest()[:32]
    answer = served.get("/docs/glossary", headers={"If-None-Match": f'"{tag}"'})
    assert answer.status_code == 200 and answer.get_data() == PAGES["glossary"]


def test_docs_with_a_slash_is_redirected_to_docs(served):
    answer = served.get("/docs/")
    assert answer.status_code == 308 and answer.headers["Location"] == "/docs"


def test_a_head_is_answered_as_the_get_is(served):
    answer = served.head("/docs/glossary")
    assert answer.status_code == 200 and answer.headers["ETag"]


@pytest.mark.parametrize("page", sorted(PAGES))
def test_no_page_holds_a_script_or_a_form(page):
    text = PAGES[page].decode("utf-8").lower()
    assert "<script" not in text and "<form" not in text and " on" + "click=" not in text
    assert "style=" not in text and "<style" not in text


def test_a_hosted_front_server_serves_the_pages_with_no_mark_and_refuses_a_post(tmp_path):
    # The rules for every request when hosted (from_wizard.py): a GET needs no wizard's mark;
    # a method not offered is answered 404 as anywhere else.
    client = front(tmp_path, FakeClock(), PENGUIN_BASE_URL="https://penguinslicer.example"
                   ).test_client()
    assert_page_answer(client.get("/docs/limits"), 200, PAGES["limits"])
    assert client.get(address(ASSETS[0])).status_code == 200
    assert client.get("/guides/petg-profiles").status_code == 301
    for path in ("/docs", "/docs/limits", address(ASSETS[0])):
        answer = client.post(path, data=b"{}", headers={"Origin": "https://elsewhere.invalid"})
        assert answer.status_code == 404 and answer.get_json()["code"] == \
            "front.no_such_request", path


# -- the assets ------------------------------------------------------------------------------

@pytest.mark.parametrize("path", ASSETS, ids=lambda path: path.name)
def test_each_asset_is_served_under_its_hash_with_its_kind_and_a_years_cache(served, path):
    answer = served.get(address(path))
    assert answer.status_code == 200 and answer.get_data() == path.read_bytes()
    assert answer.headers["Content-Type"] == {".css": "text/css", ".png": "image/png"}[path.suffix]
    assert answer.headers["Cache-Control"] == "public, max-age=31536000, immutable"
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert answer.headers["Referrer-Policy"] == "no-referrer"
    assert "Set-Cookie" not in answer.headers


def test_every_asset_a_page_names_is_served(served):
    named = {found for page in PAGES.values()
             for found in ADDRESS.findall(page.decode("utf-8"))}
    assert named and named <= {address(path) for path in ASSETS}
    for found in sorted(named):
        assert served.get(found).status_code == 200, found


CSS = ASSETS[0]
CSS_HASH = address(CSS).split(".")[-2]


@pytest.mark.parametrize("path", [
    "/docs/assets/docs.000000000000.css",              # another release's hash
    "/docs/assets/docs." + CSS_HASH[:-1] + "0.css" if CSS_HASH[-1] != "0"
    else "/docs/assets/docs." + CSS_HASH[:-1] + "1.css",
    "/docs/assets/docs." + CSS_HASH.upper() + ".css",  # upper case
    "/docs/assets/docs." + CSS_HASH + ".png",          # another kind
    "/docs/assets/docs." + CSS_HASH[:11] + ".css",     # a short hash
    "/docs/assets/docs.css", "/docs/assets/docs",      # bare names
    "/docs/assets/nothing." + CSS_HASH + ".css",
    "/docs/assets/..", "/docs/assets/%2e%2e", "/docs/assets/.." + CSS_HASH + ".css",
    "/docs/assets/pictures/" + ASSETS[1].name,
    "/docs/assets/%2e%2e%2fdocs." + CSS_HASH + ".css",
    "/docs/assets/DOCS." + CSS_HASH + ".CSS",
    "/docs/assets/docs." + CSS_HASH + ".css.map"])
def test_an_asset_under_any_other_hash_or_name_is_not_offered(served, path):
    answer = served.get(path)
    assert answer.status_code == 404
    assert answer.get_json()["code"] == "front.no_such_request"
    assert answer.headers["Cache-Control"] == "no-store"


def test_only_the_stylesheet_and_the_pictures_are_assets(served, tmp_path):
    # The pictures command writes manifest.json beside the pictures: a record of the command's,
    # never served. Neither is any other kind the wizard's pages serve.
    manifest = FOLDER / "assets" / "pictures" / "manifest.json"
    assert manifest.is_file()
    assert served.get(address(manifest)).status_code == 404
    folder = tmp_path / "docs_pages"
    (folder / "assets" / "pictures").mkdir(parents=True)
    for name in ("index", "not-found"):
        (folder / f"{name}.html").write_bytes(b"<p>")
    for name in ("docs.css", "a.js", "b.json", "c.svg", "d.woff2", "e.map", "f.wasm"):
        (folder / "assets" / name).write_bytes(b"x")
    (folder / "assets" / "pictures" / "g.png").write_bytes(b"x")
    assert sorted(served_name.split(".")[0] for served_name in docs.load(folder).assets) == \
        ["docs", "g"]


def test_an_asset_of_another_hash_never_gets_a_years_cache(tmp_path):
    # A folder of this test's own: a stylesheet changed after a page named it under its old
    # hash. The old address answers 404, never the new bytes marked immutable.
    folder = tmp_path / "docs_pages"
    (folder / "assets" / "pictures").mkdir(parents=True)
    for name in ("index", "not-found"):
        (folder / f"{name}.html").write_bytes(b"<!DOCTYPE html><p>" + name.encode())
    (folder / "assets" / "docs.css").write_bytes(b"a {}")
    old = address(folder / "assets" / "docs.css")
    (folder / "assets" / "docs.css").write_bytes(b"b {}")
    loaded = docs.load(folder)
    assert loaded.asset(old.rsplit("/", 1)[1]) is None
    assert loaded.asset(address(folder / "assets" / "docs.css").rsplit("/", 1)[1]) == \
        (b"b {}", "text/css")


# -- a missing page --------------------------------------------------------------------------

@pytest.mark.parametrize("asked, written", [
    ("no-such-page", "no-such-page"), ("index", "index"), ("not-found", "not-found"),
    ("Glossary", "?lossary"), ("glossary.html", "glossary?html"), ("%2e%2e", "??"),
    ("a" * 100, "a" * 64), ("%3Cscript%3E", "?script?"), ("%C3%A9t%C3%A9", "?t?"),
    ("assets", "assets")])
def test_a_missing_page_is_the_missing_page_page_and_one_line(served, shared, asked, written):
    answer = served.get(f"/docs/{asked}")
    assert_page_answer(answer, 404, PAGES["not-found"])
    lines = shared[1].lines
    assert lines == [{"event": "docs_not_found", "asked": written}]
    assert "error" not in {line["event"] for line in lines}


def test_a_path_below_a_page_is_not_offered(served):
    answer = served.get("/docs/glossary/x")
    assert answer.status_code == 404 and answer.get_json()["code"] == "front.no_such_request"


def test_a_page_moved_inside_docs_is_redirected(served, monkeypatch):
    # redirects.json's `docs` rows of a page, from then on.
    monkeypatch.setattr(docs, "MOVED", {"old-glossary": "glossary"})
    answer = served.get("/docs/old-glossary?from=help")
    assert answer.status_code == 301 and answer.headers["Location"] == "/docs/glossary"
    assert answer.headers["Cache-Control"] == "public, max-age=86400"


def test_the_pages_moved_inside_docs_are_redirects_json_rows():
    pages = {row["from"]: row["to"] for row in REDIRECTS["docs"] if "#" not in row["from"]}
    assert docs.MOVED == pages


# -- the lines -------------------------------------------------------------------------------

@pytest.mark.parametrize("query, came", [("", None), ("?from=help", "help"),
                                         ("?from=help&x=1", "help"), ("?from=elsewhere", None),
                                         ("?from=HELP", None), ("?x=help", None)])
def test_each_page_served_writes_docs_page_with_where_it_came_from(served, shared, query,
                                                                   came):
    answer = served.get(f"/docs/print-parts{query}")
    assert answer.status_code == 200 and answer.get_data() == PAGES["print-parts"]
    assert shared[1].lines == [{"event": "docs_page", "page": "print-parts", "from": came}]


def test_the_contents_page_and_a_304_write_docs_page_and_an_asset_none(served, shared):
    tag = served.get("/docs").headers["ETag"]
    served.get("/docs", headers={"If-None-Match": tag})
    served.get(address(CSS))
    assert shared[1].lines == [{"event": "docs_page", "page": "index", "from": None}] * 2


def test_the_lines_past_the_hours_limit_are_counted_and_written_when_the_hour_ends():
    clock, log = FakeClock(now=3600 * 500_000), Lines()
    lines = docs.DocsLines(clock, log)
    assert lines.per_hour == docs.DOCS_LINES_PER_HOUR == 600
    for n in range(600):
        lines.write("docs_page", page="glossary", **{"from": None})
    for n in range(5):
        lines.write("docs_not_found", asked="x")
    lines.round()
    assert len(log.lines) == 600 and not log.events("docs_lines_dropped")
    clock.advance(3599)
    lines.round()
    assert not log.events("docs_lines_dropped")
    clock.advance(1)
    lines.round()
    assert log.lines[-1] == {"event": "docs_lines_dropped", "count": 5}
    lines.round()
    assert len(log.events("docs_lines_dropped")) == 1
    # The new hour has its own 600.
    lines.write("docs_page", page="glossary", **{"from": "help"})
    assert log.lines[-1] == {"event": "docs_page", "page": "glossary", "from": "help"}


def test_a_line_in_a_new_hour_writes_the_count_before_itself():
    clock, log = FakeClock(now=3600 * 500_000), Lines()
    lines = docs.DocsLines(clock, log, per_hour=1)
    lines.write("docs_page", page="a", **{"from": None})
    lines.write("docs_page", page="b", **{"from": None})
    clock.advance(3600)
    lines.write("docs_page", page="c", **{"from": None})
    assert [line["event"] for line in log.lines] == ["docs_page", "docs_lines_dropped",
                                                     "docs_page"]
    assert log.lines[1]["count"] == 1 and log.lines[2]["page"] == "c"


def test_the_count_is_written_at_the_stop_and_nothing_when_none_was_dropped():
    clock, log = FakeClock(now=3600 * 500_000 + 10), Lines()
    lines = docs.DocsLines(clock, log, per_hour=1)
    lines.stop()
    assert log.lines == []
    lines.write("docs_not_found", asked="a")
    lines.write("docs_not_found", asked="b")
    lines.write("docs_not_found", asked="c")
    lines.stop()
    assert log.lines[-1] == {"event": "docs_lines_dropped", "count": 2}
    lines.stop()
    assert len(log.events("docs_lines_dropped")) == 1


def test_the_application_counts_its_lines_on_one_limit_with_its_round_and_its_stop(tmp_path):
    clock, log = FakeClock(now=3600 * 500_000), Lines()
    app = front(tmp_path, clock, log)
    ctx = app.extensions["penguin_front"]
    lines = ctx["docs_lines"]
    assert lines.loop in ctx["loops"] and lines.loop.name == "docs_lines"
    assert lines.loop.seconds == docs.DOCS_LINES_ROUND_S and lines.stop in ctx["at_drain_end"]
    lines.per_hour = 1
    client = app.test_client()
    client.get("/docs/glossary")
    client.get("/docs/nothing-here")
    client.get("/docs?from=help")
    assert [line["event"] for line in log.lines] == ["docs_page"]
    clock.advance(3600)
    lines.round()
    assert log.lines[-1] == {"event": "docs_lines_dropped", "count": 2}


def test_the_three_lines_send_nothing_to_sentry():
    for event in ("docs_page", "docs_not_found", "docs_lines_dropped"):
        assert sentry.ROUTES["front"][event] is sentry.NONE, event


def test_a_request_under_docs_that_no_route_matches_is_named_by_its_prefix():
    assert requests_timing.unmatched_route("GET", "/docs/glossary/x") == "GET /docs"
    assert "docs" in sentry.FIXED_PREFIXES and "guides" in sentry.FIXED_PREFIXES
    assert requests_timing.unmatched_route("GET", "/guides/a/b") == "GET /guides"


# -- reading the folder ----------------------------------------------------------------------

def test_the_folder_is_read_once_for_two_applications(tmp_path):
    first = front(tmp_path / "a", FakeClock()).extensions["penguin_front"]["docs"]
    second = front(tmp_path / "b", FakeClock()).extensions["penguin_front"]["docs"]
    assert first is second is docs.load()


def test_a_folder_without_its_two_pages_stops_the_start_naming_the_folder(tmp_path):
    (tmp_path / "index.html").write_bytes(b"<p>")
    with pytest.raises(docs.DocsUnusable) as raised:
        docs.load(tmp_path)
    assert str(tmp_path) in str(raised.value) and "not-found.html" in str(raised.value)
    with pytest.raises(docs.DocsUnusable) as raised:
        docs.load(tmp_path / "missing")
    assert str(tmp_path / "missing") in str(raised.value)


def test_two_assets_of_one_name_stop_the_start(tmp_path):
    (tmp_path / "assets" / "pictures").mkdir(parents=True)
    for name in ("index", "not-found"):
        (tmp_path / f"{name}.html").write_bytes(b"<p>")
    (tmp_path / "assets" / "docs.css").write_bytes(b"a {}")
    (tmp_path / "assets" / "pictures" / "docs.css").write_bytes(b"b {}")
    with pytest.raises(docs.DocsUnusable, match="docs.css"):
        docs.load(tmp_path)


def test_only_files_named_as_a_page_is_named_are_pages(tmp_path):
    for name in ("index", "not-found", "a-page", "Not_A_Page"):
        (tmp_path / f"{name}.html").write_bytes(name.encode())
    assert sorted(docs.load(tmp_path).pages) == ["a-page", "index", "not-found"]


# -- the sources -----------------------------------------------------------------------------

@pytest.mark.parametrize("page", SOURCES)
def test_each_page_is_made_from_its_sources_as_they_stand(page):
    # Fails when a page's Markdown, order.json, docs.css, a picture it shows, the table of
    # settings or the next how-to page's title changed and the page was not rendered again
    # (make -C docs/user render).
    found = re.search(rb'<meta name="penguin-docs-inputs" content="([0-9a-f]{64})">',
                      PAGES[page])
    assert found, page
    assert found.group(1).decode() == _render().recorded_inputs(CHECKOUT, page)


def test_every_picture_shown_exists_and_every_picture_is_shown():
    shown = {found.rsplit("/", 1)[1].split(".")[0] for page in PAGES.values()
             for found in ADDRESS.findall(page.decode("utf-8")) if found.endswith(".png")}
    taken = {path.stem for path in ASSETS if path.suffix == ".png"}
    assert shown == taken


def test_the_pictures_are_within_their_budget():
    sizes = {path.name: path.stat().st_size for path in ASSETS if path.suffix == ".png"}
    over = {name: size for name, size in sizes.items() if size > PICTURE_BYTES}
    assert not over, f"each picture is at most {PICTURE_BYTES:,} bytes"
    assert sum(sizes.values()) <= PICTURES_BYTES


def _section(markdown, heading):
    lines = markdown.splitlines()
    start = lines.index(f"## {heading}") + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


#: Each standing a model of the family table can have, as the page says it.
STANDING_WORDS = {"seen": "slicing and sending", "believed": "slicing and sending",
                  "slicing_only": "slicing and download only"}
MODELS_PAGE = USER / "pages" / "printer-models.md"


def test_the_list_of_models_is_the_relays_family_table():
    # A change of what PenguinSlicer does with a model fails here until the page says the same.
    listed = {}
    for line in _section(MODELS_PAGE.read_text(encoding="utf-8"),
                         "Which models PenguinSlicer sends to"):
        found = re.match(r"^- ((?:Bambu Lab|Prusa) [^:]+): (.+)$", line)
        if found:
            listed[found.group(1)] = found.group(2)
    table = {model_families.one_form(model): STANDING_WORDS[fact.value]
             for family in model_families.MODEL_FAMILIES.values()
             for model, fact in family["models"].items()}
    assert listed == table


def test_every_family_has_its_section_naming_every_model():
    headings = [line[4:] for line in MODELS_PAGE.read_text(encoding="utf-8").splitlines()
                if line.startswith("### ")]
    for name, family in model_families.MODEL_FAMILIES.items():
        assert [h for h in headings if all(model in h for model in family["models"])], name


# -- the redirects of the old guide pages ----------------------------------------------------

def test_the_redirects_are_redirects_json_rows():
    assert guides.REDIRECTS == {row["from"].removeprefix("/guides/"): row["to"]
                                for row in REDIRECTS["guides"]}


@pytest.mark.parametrize("row", REDIRECTS["guides"], ids=lambda row: row["from"])
def test_each_old_guide_page_is_a_permanent_redirect_keeping_its_anchors(served, row):
    answer = served.get(row["from"])
    assert answer.status_code == 301
    assert answer.headers["Location"] == row["to"]
    assert answer.headers["Cache-Control"] == "public, max-age=86400"
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert "Set-Cookie" not in answer.headers
    page, _, fragment = row["to"].removeprefix("/docs/").partition("#")
    assert page in SERVED and (not fragment or fragment in row["anchors"])
    assert set(row["anchors"]) <= ids_of(page)


#: Every `/guides/` address a page of before, the contract or an old guide page linked: a
#: page still open in someone's tab, or a link someone kept, lands on the section it named.
OLD_ADDRESSES = [
    "/guides/printer-connector", "/guides/printer-connector#check-that-it-is-running",
    "/guides/printer-connector#restart-it",
    "/guides/printer-connector#after-the-update-getting-your-printer-back",
    "/guides/printer-connector#start-it",
    "/guides/printer-connector#moving-the-printer-connector-to-another-computer",
    "/guides/bambu-lab-printer-ready",
    "/guides/bambu-lab-printer-ready#what-this-changes-on-the-printer",
    "/guides/bambu-lab-printer-ready#turning-the-two-modes-on",
    "/guides/bambu-lab-printer-ready#the-h2-family-the-bambu-lab-h2s",
    "/guides/bambu-lab-printer-ready#the-x1-family-the-bambu-lab-x1-carbon-x1-and-x1e",
    "/guides/bambu-lab-printer-ready#the-p1-family-the-bambu-lab-p1p-and-p1s",
    "/guides/bambu-lab-printer-ready#the-a1-family-the-bambu-lab-a1-and-a1-mini",
    "/guides/bambu-lab-printer-ready#the-bambu-lab-p2s",
    "/guides/bambu-lab-printer-ready#which-models-penguinslicer-sends-to",
    "/guides/first-prints-on-a-new-model", "/guides/petg-profiles"]


def _linked_now():
    """Every `/guides/<name>[#anchor]` the wizard's code, the front server's, printer
    delivery's (the printer connector's screen and the relay's steps) and the contracts link
    today."""
    found = set()
    for folder, pattern in (("wizard/src", "*.js"), ("front/src", "*.py"),
                            ("delivery", "*.py"), ("contracts", "*.md"),
                            ("contracts/examples", "*.json")):
        for path in (CHECKOUT / folder).rglob(pattern):
            if "tests" in path.parts or ".venv" in path.parts:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for name, anchor in re.findall(r"(?<![\w/.])(?:https://[a-z.]+)?/guides/"
                                           r"([a-z0-9-]+)(#[A-Za-z0-9_-]+)?", text):
                found.add(f"/guides/{name}{anchor}")
    # The project's own documents, never served, are no address of the documentation site.
    return {address for address in found if not address.startswith(
        ("/guides/how-to-pair-a-printer", "/guides/session-at-the-h2s", "/guides/hosting"))}


@pytest.mark.parametrize("old", sorted(set(OLD_ADDRESSES) | _linked_now()))
def test_every_old_address_lands_on_its_section(served, old):
    path, _, fragment = old.partition("#")
    answer = served.get(path)
    assert answer.status_code == 301, old
    location = answer.headers["Location"]
    # A browser keeps the old fragment over a Location that has none.
    page, _, own = location.removeprefix("/docs/").partition("#")
    landing = own or fragment
    assert page in SERVED, old
    assert not landing or landing in ids_of(page), old


@pytest.mark.parametrize("path", ["/guides/no-such-guide", "/guides/petg-profiles.html",
                                  "/guides/PETG-PROFILES", "/guides/", "/guides",
                                  "/guides/petg-profiles/x", "/guides/%2e%2e",
                                  "/guides/how-to-pair-a-printer"])
def test_any_other_guide_name_is_not_offered(served, path):
    answer = served.get(path)
    assert answer.status_code == 404
    assert answer.get_json()["code"] == "front.no_such_request"
