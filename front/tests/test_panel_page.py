"""`GET /` with `in=onshape`: the page id, the line `panel_page`, the Connect page and the
tags of a page in Onshape's panel (README-details.md, "Inside Onshape's panel";
contracts/onshape-front-server.md, "The page id", "The Connect page", "What the front server
writes into a page")."""

import re

import pytest

from front_helpers import VERSION, Lines, front, sign_in
from panel_helpers import PAGE_ID
from penguin_front.panel_rules import is_page_id

CHROME = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like "
          "Gecko) Chrome/143.0.0.0 Safari/537.36")
SAFARI = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like "
          "Gecko) Version/18.1 Safari/605.1.15")
ADDRESS = ("/?in=onshape&documentId=5f0c2a9e1b7d4c3a8e6f0001&workspaceId=5f0c2a9e1b7d4c3a8e6f0002"
           "&versionId={$versionId}&elementId=5f0c2a9e1b7d4c3a8e6f0003"
           "&configuration={$configuration}&server=https://cad.onshape.com")
#: The Connect page as the contract gives it, the page id's tag where the test reads it.
CONNECT = (
    "<!doctype html>\n"
    '<html lang="en"><head><meta charset="utf-8"><title>PenguinSlicer</title>\n'
    f'<meta name="penguinslicer-version" content="{VERSION}">\n'
    '<meta name="penguinslicer-page-id" content="{page_id}">\n'
    '<link rel="stylesheet" href="/open/open.css"></head>\n'
    '<body data-penguinslicer-page="connect">\n'
    "<header><h1>PenguinSlicer</h1></header>\n"
    "<main>\n"
    '<p id="connect-message" hidden></p>\n'
    '<p id="connect-remedy" hidden></p>\n'
    '<p><button id="connect" type="button">Connect</button></p>\n'
    "</main>\n"
    '<script type="module" src="/open/connect.js"></script>\n'
    "</body></html>\n")


@pytest.fixture
def log():
    return Lines()


@pytest.fixture
def client(tmp_path, clock, log):
    return front(tmp_path, clock, log).test_client()


def page_id_of(body):
    found = re.search(r'<meta name="penguinslicer-page-id" content="([^"]+)">', body)
    return found.group(1) if found else None


def test_without_a_cookie_the_connect_page_is_answered_with_exactly_the_contracts_markup(
        client, log):
    answer = client.get(ADDRESS, headers={"User-Agent": CHROME})
    assert answer.status_code == 200 and answer.mimetype == "text/html"
    body = answer.get_data(as_text=True)
    page_id = page_id_of(body)
    assert is_page_id(page_id)
    assert body == CONNECT.format(page_id=page_id)
    assert answer.headers["Cache-Control"] == "private, no-cache"
    assert "frame-ancestors 'self'" in answer.headers["Content-Security-Policy"]
    [line] = log.events("panel_page")
    assert line["page_id"] == page_id and line["answer"] == "connect"
    assert line["cookie"] == "none" and "user_key" not in line


def test_each_load_has_a_page_id_of_its_own(client, log):
    first = page_id_of(client.get(ADDRESS).get_data(as_text=True))
    second = page_id_of(client.get(ADDRESS).get_data(as_text=True))
    assert first != second
    assert [line["page_id"] for line in log.events("panel_page")] == [first, second]


def test_signed_in_the_wizards_page_carries_the_page_id_just_after_the_version(client, log):
    sign_in(client)
    answer = client.get(ADDRESS)
    body = answer.get_data(as_text=True)
    page_id = page_id_of(body)
    assert f'content="{VERSION}"><meta name="penguinslicer-page-id" content="{page_id}">' \
        in body
    assert "/assets/panel.3f9a1c2b7e04.js" in body
    [line] = log.events("panel_page")
    assert (line["answer"], line["cookie"], line["user_key"]) == ("wizard", "read", "dev-user")


def test_the_wizards_page_in_a_tab_has_no_page_id_and_writes_no_line(client, log):
    sign_in(client)
    assert page_id_of(client.get("/").get_data(as_text=True)) is None
    assert log.events("panel_page") == []


def test_a_cookie_that_cannot_be_read_is_said_and_answered_the_connect_page(client, log):
    client.set_cookie("penguinslicer", "not-a-cookie-of-ours")
    assert b"data-penguinslicer-page=\"connect\"" in client.get(ADDRESS).get_data()
    assert log.events("panel_page")[0]["cookie"] == "unreadable"


@pytest.mark.parametrize("signed", [False, True])
def test_safari_gets_its_page_and_the_line_says_so(client, log, signed):
    if signed:
        sign_in(client)
    answer = client.get(ADDRESS, headers={"User-Agent": SAFARI})
    assert b"PenguinSlicer needs Chrome." in answer.get_data()
    assert page_id_of(answer.get_data(as_text=True)) is None
    line = log.events("panel_page")[0]
    assert line["answer"] == "needs_chrome" and is_page_id(line["page_id"])


def test_the_line_describes_every_parameter_and_holds_only_the_values_that_hold_no_secret(
        client, log):
    client.get(ADDRESS + "&code=s3cretVALUE&locale=en-US&" + "x" * 50 + "=1&after=" + PAGE_ID,
               headers={"User-Agent": CHROME, "Sec-Fetch-Site": "cross-site",
                        "Sec-Fetch-Dest": "iframe",
                        "Referer": "https://cad.onshape.com/documents/abc?x=1"})
    [line] = log.events("panel_page")
    by_name = {entry["name"]: entry for entry in line["parameters"]}
    assert by_name["in"]["value"] == "onshape"
    assert by_name["documentId"] == {"name": "documentId", "length": 24,
                                     "classes": ["digit", "lower"], "unfilled": False,
                                     "value": "5f0c2a9e1b7d4c3a8e6f0001"}
    assert by_name["versionId"] == {"name": "versionId", "length": 12,
                                    "classes": ["lower", "upper", "other"], "unfilled": True}
    assert "value" not in by_name["configuration"] and by_name["configuration"]["unfilled"]
    assert by_name["server"]["value"] == "https://cad.onshape.com"
    assert by_name["locale"]["value"] == "en-US"
    assert "value" not in by_name["code"] and by_name["code"]["length"] == 11
    assert "x" * 40 in by_name and "x" * 41 not in by_name
    assert line["after"] == PAGE_ID
    assert (line["sec_fetch_site"], line["sec_fetch_dest"]) == ("cross-site", "iframe")
    assert line["referer_origin"] == "https://cad.onshape.com"
    assert line["user_agent"] == CHROME
    assert "s3cretVALUE" not in str(line)


def test_a_server_that_fails_the_rule_is_described_by_its_shape_alone(client, log):
    client.get("/?in=onshape&server=https://evil.example")
    [entry] = [p for p in log.events("panel_page")[0]["parameters"] if p["name"] == "server"]
    assert "value" not in entry


def test_the_line_holds_at_most_24_parameters_and_cuts_the_browsers_headers(client, log):
    query = "&".join(f"p{n}=v" for n in range(30))
    client.get("/?in=onshape&" + query, headers={"User-Agent": "A" * 300,
                                                 "Sec-Fetch-Site": "s" * 60})
    [line] = log.events("panel_page")
    assert len(line["parameters"]) == 24
    assert line["user_agent"] == "A" * 200 and line["sec_fetch_site"] == "s" * 40
    assert line["referer_origin"] is None and "after" not in line


def test_an_after_not_of_a_page_ids_form_is_left_out_of_the_line(client, log):
    client.get("/?in=onshape&after=nope")
    assert "after" not in log.events("panel_page")[0]


@pytest.mark.parametrize("signed", [False, True])
def test_the_settings_of_one_machine_are_written_after_the_page_id(tmp_path, clock, signed):
    client = front(tmp_path, clock, PENGUIN_ONSHAPE_EXTRA_ORIGIN="http://127.0.0.1:8701",
                   PENGUIN_PANEL_LINES_S="0.05").test_client()
    if signed:
        sign_in(client)
    body = client.get("/?in=onshape").get_data(as_text=True)
    page_id = page_id_of(body)
    expected = (f'<meta name="penguinslicer-page-id" content="{page_id}">'
                '{sep}<meta name="penguinslicer-onshape-extra-origin" '
                'content="http://127.0.0.1:8701">'
                '{sep}<meta name="penguinslicer-panel-lines-s" content="0.05">')
    assert expected.format(sep="\n") in body
    # Unset, as when hosted, neither tag is written.
    plain = front(tmp_path / "plain", clock).test_client()
    if signed:
        sign_in(plain)
    text = plain.get("/?in=onshape").get_data(as_text=True)
    assert "extra-origin" not in text and "panel-lines-s" not in text
