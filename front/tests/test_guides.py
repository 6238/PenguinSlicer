"""Guide pages, `GET /guides/<guide>` (README-details.md, "Guide pages";
contracts/wizard-front-server.md, "`GET /guides/<guide>`").

A guide page is served to anyone with its address, whole in its one file, under a content
security policy that allows only what such a file needs. Each page of the repository is
held to the guide of `docs/guides/` it was made from."""

import hashlib
import re
from pathlib import Path

import pytest

from front_helpers import front
from penguin_front import guides

CHECKOUT = Path(__file__).resolve().parents[2]
PAGES = guides.load()


@pytest.fixture
def client(tmp_path, clock):
    return front(tmp_path, clock).test_client()


def test_the_repository_holds_the_petg_profiles_guide_page():
    assert "petg-profiles" in PAGES


@pytest.mark.parametrize("name", sorted(PAGES))
def test_a_guide_page_is_served_to_a_browser_with_no_sign_in(client, name):
    answer = client.get(f"/guides/{name}")
    assert answer.status_code == 200
    assert answer.headers["Content-Type"] == "text/html; charset=utf-8"
    assert answer.get_data() == PAGES[name]
    assert answer.headers["Content-Security-Policy"] == guides.CSP
    assert "frame-ancestors 'none'" in guides.CSP and "default-src 'none'" in guides.CSP
    assert "script-src" not in guides.CSP            # so no script runs: default-src 'none'
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert answer.headers["Referrer-Policy"] == "no-referrer"
    assert "Set-Cookie" not in answer.headers
    assert not any(header.lower().startswith("access-control-") for header in answer.headers.keys())


@pytest.mark.parametrize("name", sorted(PAGES))
def test_a_guide_page_is_whole_in_its_one_file(name):
    page = PAGES[name].decode("utf-8")
    assert "<script" not in page.lower()
    # Nothing fetched: no stylesheet, image, frame or font from an address, only links to follow.
    assert not re.search(r"<(link|img|iframe|object|embed|base|form)\b", page, re.I)
    fetched = re.findall(r"url\(\s*['\"]?([^)'\"]+)", page)
    assert fetched and all(target.startswith("data:font/woff2;base64,") for target in fetched)
    # Every link leads to the open web or to a place in the page that exists.
    targets = re.findall(r'<a\b[^>]*\bhref="([^"]*)"', page)
    places = set(re.findall(r'\bid="([^"]+)"', page))
    for target in targets:
        assert target.startswith("https://") or (target.startswith("#")
                                                 and target[1:] in places), target


@pytest.mark.parametrize("name", sorted(PAGES))
def test_a_guide_page_is_made_from_the_guide_as_it_stands(name):
    # Fails when docs/guides/<name>.md changed and the page was not rendered again
    # (front/scripts/render_guide.py).
    markdown = (CHECKOUT / "docs" / "guides" / f"{name}.md").read_bytes()
    assert guides.source_of(PAGES[name]) == hashlib.sha256(markdown).hexdigest()


@pytest.mark.parametrize("path", ["/guides/no-such-guide", "/guides/petg-profiles.html",
                                  "/guides/PETG-PROFILES", "/guides/", "/guides",
                                  "/guides/petg-profiles/x", "/guides/%2e%2e"])
def test_a_name_that_is_no_guide_page_is_not_offered(client, path):
    answer = client.get(path)
    assert answer.status_code == 404
    assert answer.get_json()["code"] == "front.no_such_request"


def test_only_files_named_as_a_guide_is_named_are_loaded(tmp_path):
    (tmp_path / "a-guide.html").write_bytes(b"<p>a</p>")
    (tmp_path / "Not_A_Name.html").write_bytes(b"<p>b</p>")
    (tmp_path / "notes.txt").write_bytes(b"c")
    assert guides.load(tmp_path) == {"a-guide": b"<p>a</p>"}
    assert guides.source_of(b"<p>a</p>") is None
