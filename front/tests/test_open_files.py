"""`GET /open/<file>`: the small scripts of the Connect page and of the small window's last
page, and their style sheet, with no sign-in (contracts/onshape-front-server.md, `GET
/open/<file>`). The test builds the folder `open/` of the wizard's built files itself, from
files of its own."""

import pytest

from front_helpers import Lines, front, make_dist

OPEN = {"connect.js": b"import './connect-trip.js';\n",
        "connect-trip.js": b"export function createConnectTrip() {}\n",
        "window-end.js": b"window.close();\n", "open.css": b"body { margin: 0; }\n"}


@pytest.fixture
def client(tmp_path, clock):
    dist = make_dist(tmp_path / "dist")
    (dist / "open").mkdir(exist_ok=True)
    for name, data in OPEN.items():
        (dist / "open" / name).write_bytes(data)
    # Neither a hidden file nor a folder inside is served.
    (dist / "open" / ".hidden.js").write_bytes(b"hidden")
    (dist / "open" / "inner").mkdir()
    return front(tmp_path, clock, Lines()).test_client()


@pytest.mark.parametrize("name, kind", [("connect.js", "text/javascript"),
                                        ("connect-trip.js", "text/javascript"),
                                        ("window-end.js", "text/javascript"),
                                        ("open.css", "text/css")])
def test_each_file_is_served_without_a_sign_in(client, name, kind):
    answer = client.get(f"/open/{name}")
    assert answer.status_code == 200 and answer.get_data() == OPEN[name]
    assert answer.content_type.startswith(kind)
    assert answer.headers["Cache-Control"] == "no-cache"
    assert answer.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize("name", ["missing.js", "panel.3f9a1c2b7e04.js", "index.html",
                                  ".hidden.js", "inner"])
def test_a_name_the_folder_does_not_hold_is_front_no_such_request(client, name):
    answer = client.get(f"/open/{name}")
    assert answer.status_code == 404
    assert answer.get_json()["code"] == "front.no_such_request"


def test_no_file_of_the_wizards_own_code_is_served_without_a_sign_in(client):
    # The wizard's files stay under /assets/, which needs a sign-in.
    assert client.get("/assets/panel.3f9a1c2b7e04.js").status_code == 401


def test_on_one_machine_a_built_folder_without_open_serves_none(tmp_path, clock):
    # Hosted, such a folder stops the start (tests/test_pages.py).
    import shutil

    shutil.rmtree(make_dist(tmp_path / "dist") / "open")
    client = front(tmp_path, clock, Lines()).test_client()
    assert client.get("/open/connect.js").status_code == 404
