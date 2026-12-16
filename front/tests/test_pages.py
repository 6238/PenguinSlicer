"""Serving the wizard's pages (README-details.md, "Serving the wizard's pages"; contracts/
wizard-front-server.md, "The page files and the version" and "The wizard's built files")."""

import io
import json
import re

import pytest

from front_helpers import ASSETS, PLACEHOLDER, VERSION, environ, front, make_dist, sign_in
from penguin_front.pages import CSP_HOSTED, CSP_ONE_MACHINE, PagesUnusable, load_pages
from penguin_front.server import serve
from penguin_front.__main__ import parse_args

#: The contract's whole content security policy, as it stands in the contract.
CONTRACT_CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; "
                "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; "
                "worker-src 'self' blob:; object-src 'none'; base-uri 'none'; "
                "form-action 'self'; frame-ancestors 'self'")
ASSET = "panel.3f9a1c2b7e04.js"


@pytest.fixture
def app(tmp_path, clock):
    return front(tmp_path, clock)


@pytest.fixture
def client(app):
    return app.test_client()


def wizard_bytes():
    """Byte strings that occur only in the wizard's built files."""
    return [b"/assets/panel.3f9a1c2b7e04.js", b"penguinslicer-version"] + \
        [data for data in ASSETS.values()]


# Not signed in.

@pytest.mark.parametrize("target, back", [
    ("/", "/"), ("/?plate=2", "/?plate=2"), ("/?in=x&a=%2F", "/?in=x&a=%2F"),
])
def test_the_page_without_a_cookie_sends_the_browser_to_signin_with_return(client, target,
                                                                         back):
    answer = client.get(target)
    assert answer.status_code == 302
    location = answer.headers["Location"]
    assert location.startswith("/signin?return=")
    followed = client.get(location)
    assert followed.headers["Location"] == back
    assert not any(part in answer.data for part in wizard_bytes())
    assert answer.headers["Cache-Control"] == "no-store"


def test_raw_bytes_in_the_query_are_kept_as_sent_through_the_sign_in(client):
    # A client that is not a browser may send "é" as its two UTF-8 bytes, unencoded; the
    # server gives them as the Latin-1 text WSGI uses for bytes.
    answer = client.get("/", environ_overrides={"QUERY_STRING": "q=\xc3\xa9"})
    assert answer.headers["Location"] == "/signin?return=%2F%3Fq%3D%C3%A9"
    assert client.get(answer.headers["Location"]).headers["Location"] == "/?q=%C3%A9"


def test_the_trip_from_the_page_comes_back_signed_in_to_the_page(client):
    first = client.get("/?plate=2")
    back = client.get(first.headers["Location"]).headers["Location"]
    page = client.get(back)
    assert page.status_code == 200 and b"/assets/panel.3f9a1c2b7e04.js" in page.data


def test_an_asset_without_a_cookie_is_front_not_signed_in(client):
    answer = client.get(f"/assets/{ASSET}")
    assert answer.status_code == 401
    assert answer.get_json()["code"] == "front.not_signed_in"
    assert ASSETS[ASSET] not in answer.data


# Signed in.

def test_the_page_carries_its_version_in_its_meta_and_is_private_no_cache(client):
    sign_in(client)
    answer = client.get("/")
    assert answer.status_code == 200 and answer.mimetype == "text/html"
    text = answer.get_data(as_text=True)
    assert f'<meta name="penguinslicer-version" content="{VERSION}">' in text
    assert "__PENGUINSLICER_VERSION__" not in text
    assert answer.headers["Cache-Control"] == "private, no-cache"
    assert answer.headers["X-PenguinSlicer-Version"] == VERSION


def test_a_head_of_the_page_is_answered(client):
    sign_in(client)
    answer = client.head("/")
    assert answer.status_code == 200 and answer.data == b""


@pytest.mark.parametrize("name", sorted(ASSETS))
def test_an_asset_is_served_as_built_and_kept_for_a_year(client, name):
    sign_in(client)
    answer = client.get(f"/assets/{name}")
    assert answer.status_code == 200 and answer.data == ASSETS[name]
    assert answer.headers["Cache-Control"] == "private, max-age=31536000, immutable"
    assert answer.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize("name, kind", [
    ("panel.3f9a1c2b7e04.js", "text/javascript"), ("panel.0a1b2c3d4e5f.css", "text/css"),
    ("plex-sans.9f8e7d6c5b4a.woff2", "font/woff2"),
])
def test_an_asset_is_served_with_its_kind(client, name, kind):
    sign_in(client)
    assert client.get(f"/assets/{name}").mimetype == kind


@pytest.mark.parametrize("name", ["panel.000000000000.js", "index.html", "..", ".hidden",
                                  "panel.3F9A1C2B7E04.js", "sub", "%2e%2e"])
def test_an_asset_this_release_does_not_have_is_404(client, name):
    sign_in(client)
    answer = client.get(f"/assets/{name}")
    assert answer.status_code == 404
    assert answer.get_json()["code"] == "front.no_such_request"


def test_an_asset_path_with_a_folder_is_404(client):
    sign_in(client)
    assert client.get("/assets/sub/x.js").get_json()["code"] == "front.no_such_request"


def test_the_assets_are_read_at_start_and_a_rebuild_changes_nothing_served(tmp_path, clock):
    app = front(tmp_path, clock)
    client = app.test_client()
    sign_in(client)
    (tmp_path / "dist" / "assets" / ASSET).write_bytes(b"rebuilt")
    (tmp_path / "dist" / "assets" / "new.111111111111.js").write_bytes(b"new")
    (tmp_path / "dist" / "index.html").write_text("rebuilt " + PLACEHOLDER)
    assert client.get(f"/assets/{ASSET}").data == ASSETS[ASSET]
    assert client.get("/assets/new.111111111111.js").status_code == 404
    assert b"rebuilt" not in client.get("/").data


# The content security policy.

def test_every_page_answer_carries_the_contracts_whole_policy_on_one_machine(client):
    assert CSP_ONE_MACHINE == CONTRACT_CSP
    sign_in(client)
    assert client.get("/").headers["Content-Security-Policy"] == CONTRACT_CSP


def test_the_policy_names_onshape_alone_as_frame_ancestor_hosted(tmp_path, clock):
    # From phase 4, every https host under onshape.com (contracts/wizard-front-server.md,
    # "The wizard's built files").
    assert CSP_HOSTED == CONTRACT_CSP.replace(
        "frame-ancestors 'self'", "frame-ancestors https://onshape.com https://*.onshape.com")
    app = front(tmp_path, clock, PENGUIN_BASE_URL="https://penguinslicer.popcornpenguins.com")
    client = app.test_client()
    sign_in(client)
    assert client.get("/").headers["Content-Security-Policy"] == CSP_HOSTED


def test_the_contract_states_the_policy_this_file_checks():
    from test_rules import CONTRACT

    assert f"Content-Security-Policy: {CONTRACT_CSP}" in CONTRACT.read_text()


# Starting without the page files.

def test_a_folder_without_index_html_cannot_be_loaded(tmp_path):
    folder = make_dist(tmp_path / "dist", index=False)
    with pytest.raises(PagesUnusable, match=re.escape(str(folder))):
        load_pages(folder, VERSION)


def test_an_index_html_without_the_placeholder_cannot_be_loaded(tmp_path):
    folder = make_dist(tmp_path / "dist", placeholder=False)
    with pytest.raises(PagesUnusable, match="placeholder"):
        load_pages(folder, VERSION)


@pytest.mark.parametrize("missing", ["connect.js", "window-end.js", "the folder"])
def test_hosted_a_folder_without_the_two_small_scripts_stops_the_start(tmp_path, clock,
                                                                       missing):
    # Without them the Connect page's button would do nothing inside Onshape's panel.
    import shutil

    folder = make_dist(tmp_path / "dist")
    if missing == "the folder":
        shutil.rmtree(folder / "open")
    else:
        (folder / "open" / missing).unlink()
    with pytest.raises(PagesUnusable, match="open/"):
        front(tmp_path, clock, PENGUIN_BASE_URL="https://penguinslicer.example")
    assert load_pages(folder, VERSION).open_files is not None


def test_a_folder_that_is_not_there_cannot_be_loaded(tmp_path):
    with pytest.raises(PagesUnusable, match="index.html"):
        load_pages(tmp_path / "nothing", VERSION)


def test_a_folder_without_assets_serves_the_page_and_no_asset(tmp_path):
    folder = tmp_path / "dist"
    folder.mkdir()
    (folder / "index.html").write_text(PLACEHOLDER)
    pages = load_pages(folder, VERSION)
    assert pages.assets == {} and VERSION.encode() in pages.index


def test_an_index_html_that_is_not_utf8_cannot_be_loaded(tmp_path):
    folder = make_dist(tmp_path / "dist")
    (folder / "index.html").write_bytes(b"\xff\xfe" + PLACEHOLDER.encode())
    with pytest.raises(PagesUnusable, match="UTF-8"):
        load_pages(folder, VERSION)


def test_the_printer_poll_setting_given_is_written_into_the_page_after_the_version(tmp_path):
    folder = make_dist(tmp_path / "dist")
    plain = load_pages(folder, VERSION).index.decode()
    assert "penguinslicer-printer-poll-s" not in plain
    given = load_pages(folder, VERSION, printer_poll_s=0.5).index.decode()
    version_tag = f'<meta name="penguinslicer-version" content="{VERSION}">'
    assert given == plain.replace(
        version_tag, version_tag + '<meta name="penguinslicer-printer-poll-s" content="0.5">')


@pytest.mark.parametrize("seconds, written", [
    (999999.5, "999999.5"), (123456.789, "123456.789"), (0.001, "0.001"), (40.0, "40")])
def test_the_printer_poll_setting_is_written_whole_in_the_form_the_page_reads(
        tmp_path, seconds, written):
    folder = make_dist(tmp_path / "dist")
    page = load_pages(folder, VERSION, printer_poll_s=seconds).index.decode()
    assert f'<meta name="penguinslicer-printer-poll-s" content="{written}">' in page


def test_a_placeholder_with_no_end_of_its_tag_cannot_carry_the_printer_poll_setting(tmp_path):
    folder = make_dist(tmp_path / "dist")
    (folder / "index.html").write_text('<html><meta content="__PENGUINSLICER_VERSION__')
    load_pages(folder, VERSION)  # without the setting nothing is put after the tag
    with pytest.raises(PagesUnusable, match="no end to the tag"):
        load_pages(folder, VERSION, printer_poll_s=1.0)


def test_the_retry_setting_given_is_written_into_the_page_after_the_version(tmp_path):
    folder = make_dist(tmp_path / "dist")
    plain = load_pages(folder, VERSION).index.decode()
    assert "penguinslicer-retry-first-wait-s" not in plain
    version_tag = f'<meta name="penguinslicer-version" content="{VERSION}">'
    given = load_pages(folder, VERSION, retry_first_wait_s=0.05).index.decode()
    assert given == plain.replace(
        version_tag, version_tag + '<meta name="penguinslicer-retry-first-wait-s" content="0.05">')
    both = load_pages(folder, VERSION, printer_poll_s=0.5, retry_first_wait_s=0.05).index.decode()
    assert both == plain.replace(
        version_tag, version_tag + '<meta name="penguinslicer-printer-poll-s" content="0.5">'
                                   '<meta name="penguinslicer-retry-first-wait-s" content="0.05">')


def test_the_loop_guard_setting_given_is_written_into_the_page(tmp_path):
    folder = make_dist(tmp_path / "dist")
    plain = load_pages(folder, VERSION).index.decode()
    assert "penguinslicer-loop-guard-times" not in plain
    given = load_pages(folder, VERSION, loop_guard_times=20).index.decode()
    assert '<meta name="penguinslicer-loop-guard-times" content="20">' in given


def test_a_placeholder_with_no_end_of_its_tag_cannot_carry_the_retry_setting(tmp_path):
    folder = make_dist(tmp_path / "dist")
    (folder / "index.html").write_text('<html><meta content="__PENGUINSLICER_VERSION__')
    with pytest.raises(PagesUnusable, match="no end to the tag"):
        load_pages(folder, VERSION, retry_first_wait_s=1.0)


def test_the_front_server_serves_the_page_with_its_retry_setting(tmp_path, clock):
    client = front(tmp_path, clock, PENGUIN_RETRY_FIRST_WAIT_S="0.05").test_client()
    sign_in(client)
    page = client.get("/").get_data(as_text=True)
    assert '<meta name="penguinslicer-retry-first-wait-s" content="0.05">' in page


def test_the_front_server_serves_the_page_with_its_printer_poll_setting(tmp_path, clock):
    client = front(tmp_path, clock, PENGUIN_PRINTER_POLL_S="1").test_client()
    sign_in(client)
    page = client.get("/").get_data(as_text=True)
    assert '<meta name="penguinslicer-printer-poll-s" content="1">' in page


def test_folders_inside_assets_are_not_served(tmp_path):
    folder = make_dist(tmp_path / "dist")
    (folder / "assets" / "sub").mkdir()
    (folder / "assets" / "sub" / "x.js").write_bytes(b"x")
    assert "sub" not in load_pages(folder, VERSION).assets


@pytest.mark.parametrize("index, placeholder", [(False, True), (True, False)])
def test_a_start_without_usable_page_files_stops_with_a_line_naming_the_folder(tmp_path, clock,
                                                                             index,
                                                                             placeholder):
    folder = make_dist(tmp_path / "dist", index=index, placeholder=placeholder)
    stdout, stderr = io.StringIO(), io.StringIO()
    status = serve(parse_args(["serve", "--port", "0"]), environ=environ(tmp_path),
                   stdout=stdout, stderr=stderr, clock=clock)
    assert status == 2
    [line] = [json.loads(text) for text in stdout.getvalue().splitlines()]
    assert line["event"] == "start_refused" and line["setting"] == "PENGUIN_WIZARD_DIST"
    assert str(folder) in line["detail"] and str(folder) in stderr.getvalue()


def test_with_the_version_unset_the_page_carries_the_start_moment(tmp_path, clock):
    app = front(tmp_path, clock, version=None, PENGUIN_VERSION=None)
    client = app.test_client()
    sign_in(client)
    assert 'content="20261127T221405Z-0000000"' in client.get("/").get_data(as_text=True)


# Safari (phase 3).

SAFARI = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like "
          "Gecko) Version/18.1 Safari/605.1.15")
SAFARI_IPAD = ("Mozilla/5.0 (iPad; CPU OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like "
               "Gecko) Version/18.1 Mobile/15E148 Safari/604.1")
CHROME = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like "
          "Gecko) Chrome/131.0.0.0 Safari/537.36")
EDGE = CHROME + " Edg/131.0.0.0"
CHROME_IOS = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
              "(KHTML, like Gecko) CriOS/131.0.6778.73 Mobile/15E148 Safari/604.1")


@pytest.mark.parametrize("agent", [SAFARI, SAFARI_IPAD])
@pytest.mark.parametrize("signed", [False, True])
def test_safari_gets_the_plain_page_signed_in_or_not_with_no_wizard_code(tmp_path, clock, agent,
                                                                        signed):
    client = front(tmp_path, clock,
                   PENGUIN_BASE_URL="https://penguinslicer.popcornpenguins.com").test_client()
    if signed:
        sign_in(client)
    for target in ("/", "/?in=onshape"):
        answer = client.get(target, headers={"User-Agent": agent})
        assert answer.status_code == 200 and answer.mimetype == "text/html"
        body = answer.get_data()
        assert b"PenguinSlicer needs Chrome." in body
        assert not any(piece in body for piece in wizard_bytes())
        assert answer.headers["Content-Security-Policy"].endswith(
            "frame-ancestors https://onshape.com https://*.onshape.com")


#: The wizard's mark as the wizard's build leaves it in `assets/` (its name holding its hash).
MARK = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"></svg>\n'


def test_the_favicon_is_the_wizards_mark_with_no_sign_in(tmp_path, clock):
    # A browser asks /favicon.ico of every site by itself, signed in or not (the Sentry
    # design's details, "Where each stream goes"): answered, not a refusal that would be an
    # error line.
    make_dist(tmp_path / "dist")
    (tmp_path / "dist" / "assets" / "favicon.4b5c6d7e8f90.svg").write_bytes(MARK)
    answer = front(tmp_path, clock).test_client().get("/favicon.ico")
    assert answer.status_code == 200 and answer.get_data() == MARK
    assert answer.mimetype == "image/svg+xml"
    assert answer.headers["X-Content-Type-Options"] == "nosniff"


def test_a_build_without_the_mark_answers_the_favicon_not_offered(client):
    answer = client.get("/favicon.ico")
    assert answer.status_code == 404 and answer.get_json()["code"] == "front.no_such_request"


def test_robots_txt_asks_every_crawler_to_stay_away_with_no_sign_in(client):
    answer = client.get("/robots.txt")
    assert answer.status_code == 200 and answer.mimetype == "text/plain"
    assert answer.get_data(as_text=True) == "User-agent: *\nDisallow: /\n"


@pytest.mark.parametrize("agent", [CHROME, EDGE, CHROME_IOS, None])
def test_chrome_and_edge_get_the_wizard(client, agent):
    headers = {} if agent is None else {"User-Agent": agent}
    assert client.get("/", headers=headers).status_code == 302
    sign_in(client)
    answer = client.get("/", headers=headers)
    assert answer.status_code == 200 and b"/assets/panel.3f9a1c2b7e04.js" in answer.get_data()
