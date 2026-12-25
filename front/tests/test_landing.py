"""The landing page (landing.py): `GET /` for anyone, its policy, and the panel's page at the same
address with `in=onshape`."""

import re

import pytest
from front_helpers import front

from penguin_front import docs, landing


@pytest.fixture
def client(tmp_path, clock):
    return front(tmp_path, clock).test_client()


def test_anyone_gets_the_landing_page_with_its_links_and_no_cookie(client):
    answer = client.get("/")
    text = answer.get_data(as_text=True)
    assert answer.status_code == 200 and answer.mimetype == "text/html"
    assert "Set-Cookie" not in answer.headers
    for href in ("/app", "/docs", "https://github.com/6238/PenguinSlicer",
                 "https://github.com/6238/PenguinCAM", "https://www.popcornpenguins.com/"):
        assert f'href="{href}"' in text
    again = client.get("/", headers={"If-None-Match": answer.headers["ETag"]})
    assert again.status_code == 304 and again.data == b""


def test_every_file_and_documentation_page_it_names_is_served(client):
    text = client.get("/").get_data(as_text=True)
    named = set(re.findall(r'(?:src|href)="(/docs[^"#]*)', text))
    assert len(named) >= 6
    for address in named:
        assert client.get(address).status_code == 200, address
    [anchor] = re.findall(r'href="/docs/getting-started#([^"]+)"', text)
    assert f'id="{anchor}"'.encode() in docs.load().pages["getting-started"]


def test_the_policy_allows_its_own_script_alone(client):
    policy = client.get("/").headers["Content-Security-Policy"]
    assert re.search(r"script-src 'sha256-[A-Za-z0-9+/]{43}='; ", policy)
    assert policy == landing.policy_of(landing.FILE.read_bytes())
    assert "script-src 'none'" in landing.policy_of(b"<p>no script</p>")


def test_the_panels_address_is_still_the_panel(client):
    answer = client.get("/?in=onshape")
    assert b'id="connect"' in answer.data and b"site-bar" not in answer.data
    assert client.get("/app?in=onshape").data.count(b'id="connect"') == 1


def test_the_app_with_a_slash_goes_to_the_app(client):
    answer = client.get("/app/?a=b%2Fc")
    assert answer.status_code == 308 and answer.headers["Location"] == "/app?a=b%2Fc"
