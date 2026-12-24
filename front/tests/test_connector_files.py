"""The printer connector's file and its code, served by the front server (README-details.md,
"The printer connector's file and its code"; contracts/wizard-front-server.md, "The
connector's file and its code").

`GET /connector.py` answers the template of the connector's one file with the address the
request came to written in (the setting `PENGUIN_BASE_URL` when the request's `Host` names
it); `GET /connector/<wheel>` answers the connector's code, one wheel packed at start. Both
only with a relay, and neither needs a sign-in. The packing is the relay package's (`pack_connector`); here the stand-in's
(tests/relay_fake.py) packs a stand-in folder (tests/front_helpers.py, `make_connector`)."""

import ast
import io
import json
import re
import threading
import tomllib
import types

import pytest

import relay_fake
from front_helpers import Lines, environ, make_connector
from penguin_front.__main__ import parse_args
from penguin_front.app import create_app
from penguin_front.connector_files import HOST_NOT_USABLE, strict_address
from penguin_front.server import serve, stop_server
from penguin_front.settings import Settings, SettingError

VERSION = "20261127T221405Z-1a2b3c4"
WHEEL = relay_fake.WHEEL_NAME
#: PEP 723's own regular expression for an inline metadata block.
PEP_723 = r"(?m)^# /// (?P<type>[a-zA-Z0-9-]+)$\s(?P<content>(^#(| .*)$\s)+)^# ///$"
SENTENCE = ("This request did not name the address it was sent to in a form that can be "
            "written into the printer connector, so the file was not handed out. Download it "
            "again from this PenguinSlicer's address, a name or numbers with perhaps a port, "
            "such as http://192.168.1.20:8600.")


def app_at(tmp_path, clock, base_url="https://print.example.org", *, relay=True, log=None,
           **extra):
    """The front server's application with the stand-in relay (or none), told its address
    unless `base_url` is None."""
    settings = Settings.from_environ(environ(tmp_path, PENGUIN_BASE_URL=base_url, **extra))
    return create_app(settings, clock=clock, log=log if log is not None else Lines(),
                      version=VERSION, relay_package=relay_fake if relay else None)


def get(app, path, host="print.example.org", method="GET", **extra):
    """A request with no cookie, its `Host` header as given."""
    return app.test_client().open(path, method=method, environ_overrides={"HTTP_HOST": host},
                                  **extra)


def metadata(text):
    """The script's PEP 723 block, read with `tomllib`."""
    [block] = [m for m in re.finditer(PEP_723, text) if m.group("type") == "script"]
    content = "".join(line[2:] if line.startswith("# ") else line[1:]
                      for line in block.group("content").splitlines(keepends=True))
    return tomllib.loads(content)


def started(tmp_path, clock, **extra):
    """Start the front server with the stand-in relay and stop it at once: (its status, its
    lines, what it said on standard error)."""
    stdout, stderr = io.StringIO(), io.StringIO()
    status = serve(parse_args(["serve", "--port", "0"]),
                   environ=environ(tmp_path, PENGUIN_FRONT_THREADS="2", **extra),
                   stdout=stdout, stderr=stderr, clock=clock, relay_package=relay_fake,
                   on_listening=lambda server: threading.Thread(
                       target=stop_server, args=(server,)).start())
    return status, [json.loads(line) for line in stdout.getvalue().splitlines()], \
        stderr.getvalue()


# connector.py

def test_connector_py_is_served_without_a_cookie_and_names_the_address_it_was_asked_at(
        tmp_path, clock):
    # No PENGUIN_BASE_URL: the address written is the request's scheme and `Host`.
    answer = get(app_at(tmp_path, clock, None), "/connector.py", host="192.168.1.20:8600")
    assert answer.status_code == 200
    text = answer.get_data(as_text=True)
    assert "__PENGUINSLICER_ADDRESS__" not in text
    assert text == make_connector(tmp_path / "again").joinpath("connector.py").read_text() \
        .replace("__PENGUINSLICER_ADDRESS__", "http://192.168.1.20:8600")
    assert "Set-Cookie" not in answer.headers


@pytest.mark.parametrize("base_url", [None, "http://100.64.0.7:8600"])
@pytest.mark.parametrize("scheme, host", [
    ("http", "100.64.0.7:8600"), ("http", "127.0.0.1:8600"), ("http", "10.0.0.5"),
    ("https", "other.example.org"), ("http", "[fd7a:115c::1]:8600"),
    ("http", "[::ffff:127.0.0.1]"), ("http", "localhost:65535"),
    ("http", "My-Laptop.local:6230"),
])
def test_not_hosted_the_address_written_is_the_one_the_request_came_to(tmp_path, clock,
                                                                       base_url, scheme, host):
    # Whatever PENGUIN_BASE_URL says, when it is not https: the request's scheme and `Host`.
    app = app_at(tmp_path, clock, base_url)
    answer = app.test_client().get("/connector.py", environ_overrides={
        "HTTP_HOST": host, "wsgi.url_scheme": scheme})
    assert answer.status_code == 200
    text = answer.get_data(as_text=True)
    written = f"{scheme}://{host}"
    assert f'ADDRESS = "{written}"' in text
    assert metadata(text)["dependencies"] == [
        f"penguin-delivery-connector @ {written}/connector/{WHEEL}"]


@pytest.mark.parametrize("scheme, host", [
    ("http", "print.example.org"), ("http", "other.example.org:8080"), ("https", "10.0.0.5"),
    ("http", 'evil"; import os #'), ("http", "evil\nimport os"), ("http", ""), ("http", None),
])
def test_hosted_the_address_written_is_the_setting_whatever_the_request(tmp_path, clock,
                                                                        scheme, host):
    log = Lines()
    app = app_at(tmp_path, clock, "https://print.example.org", log=log)
    answer = app.test_client().get("/connector.py", environ_overrides={
        "HTTP_HOST": host, "wsgi.url_scheme": scheme})
    assert answer.status_code == 200
    text = answer.get_data(as_text=True)
    assert 'ADDRESS = "https://print.example.org"' in text
    assert "evil" not in text
    assert log.events("connector_py_refused") == []


@pytest.mark.parametrize("header, value", [
    ("HTTP_X_FORWARDED_HOST", 'evil"; import os #'), ("HTTP_X_FORWARDED_PROTO", "ftp"),
    ("HTTP_FORWARDED", 'host="evil"'), ("HTTP_X_FORWARDED_PORT", "1"),
])
def test_no_other_header_changes_the_address(tmp_path, clock, header, value):
    app = app_at(tmp_path, clock, None)
    before = get(app, "/connector.py", host="10.0.0.5:6230").get_data()
    hostile = app.test_client().get("/connector.py", environ_overrides={
        "HTTP_HOST": "10.0.0.5:6230", header: value})
    assert hostile.get_data() == before


@pytest.mark.parametrize("host", [
    'evil"; import os #', "evil'x", "evil\\x", "evil\nimport os", "evil\r\nX: y",
    "user@evil.example", "evil.example/path", "evil.example?x", "evil.example#x",
    "evil example", "hôst.example", "evil.example:123456", "evil.example:65536",
    "evil.example:+80", "evil.example:", "evil.example:80:80", "[fd7a::1", "[fd7a::1]x8600",
    "[zz::1]", "[::1]:", "evil_x.example", "", None,
])
# A bracketed literal that is not an IPv6 address, such as [1:2:3], stops Werkzeug's test
# client before the request; the same check (`_usable`) refuses it in
# test_the_strict_form_holds_on_its_own.
def test_not_hosted_a_host_that_is_missing_or_not_of_the_strict_form_is_refused(tmp_path,
                                                                               clock, host):
    log = Lines()
    app = app_at(tmp_path, clock, None, log=log)
    answer = app.test_client().get("/connector.py", environ_overrides={"HTTP_HOST": host})
    assert answer.status_code == 400
    assert answer.headers["Content-Type"] == "text/plain; charset=utf-8"
    assert answer.get_data(as_text=True) == SENTENCE == HOST_NOT_USABLE
    assert "Content-Disposition" not in answer.headers
    [line] = log.events("connector_py_refused")
    assert line["reason"] == "host_not_usable"
    assert (host or "@") not in json.dumps(line, ensure_ascii=False)
    assert "evil" not in json.dumps(line)


@pytest.mark.parametrize("base_url", [
    'http://print"x.example.org', "http://print.example.org\nimport os",
    "http://print example.org", "http://print_x.example.org", "http://[zz::1]",
    "http://[::1", "http://print.example.org/path", "http://print.example.org:8600;x",
    "http://print.example.org\\", "http://print.example.org:+80",
])
def test_a_base_url_that_fails_the_strict_form_stops_the_start(tmp_path, clock, base_url):
    with pytest.raises(SettingError) as refused:
        app_at(tmp_path, clock, base_url)
    assert refused.value.setting == "PENGUIN_BASE_URL"
    status, lines, said = started(tmp_path / "s", clock, PENGUIN_BASE_URL=base_url)
    assert status == 2
    [line] = lines
    assert (line["event"], line["setting"]) == ("start_refused", "PENGUIN_BASE_URL")
    assert said.startswith("penguin_front serve: PENGUIN_BASE_URL: ")


@pytest.mark.parametrize("base_url", ["http://[1:2:3]", "http://[::1]x", "http://[::1]:",
                                      "ftp://print.example.org", "http://print.example.org/",
                                      "http://user@print.example.org", "http://print.example.org:123456",
                                      "http://print.example.org:65536"])
def test_the_strict_form_holds_on_its_own(base_url):
    # Checked again where the address is written, whatever the reading of the setting let by.
    with pytest.raises(SettingError) as refused:
        strict_address(base_url)
    assert refused.value.setting == "PENGUIN_BASE_URL" and repr(base_url) in str(refused.value)


def test_a_packing_whose_template_lacks_the_placeholder_stops_the_start(tmp_path, clock):
    # The front server writes the address where its own placeholder stands, so it holds the
    # packing to it, whatever the relay package checked.
    def pack_connector(folder):
        files = relay_fake.pack_connector(folder)
        return relay_fake.ConnectorFiles(script_template="# no address\n",
                                         wheel_name=files.wheel_name, wheel=files.wheel,
                                         code_of=files.code_of)

    package = types.SimpleNamespace(**vars(relay_fake))
    package.pack_connector = pack_connector
    make_connector(tmp_path / "connector")
    settings = Settings.from_environ(environ(tmp_path, PENGUIN_BASE_URL="http://h.example"))
    with pytest.raises(SettingError) as refused:
        create_app(settings, clock=clock, log=Lines(), version=VERSION, relay_package=package)
    assert refused.value.setting == "PENGUIN_CONNECTOR_DIR"
    assert "__PENGUINSLICER_ADDRESS__" in str(refused.value)
    assert str(tmp_path / "connector") in str(refused.value)


@pytest.mark.parametrize("base_url", ["http://print.example.org", "https://print-1.example.org:8443",
                                      "http://100.64.0.7:8600", "http://[fd7a:115c::1]:8600",
                                      "http://localhost:6230", "http://[::ffff:127.0.0.1]"])
def test_a_base_url_of_the_strict_form_is_taken(tmp_path, clock, base_url):
    host = base_url.split("://", 1)[1]
    answer = get(app_at(tmp_path, clock, base_url), "/connector.py", host=host)
    assert answer.status_code == 200, answer.get_data(as_text=True)


def test_the_served_file_parses_as_python_and_its_metadata_block_names_the_wheels_route(
        tmp_path, clock):
    text = get(app_at(tmp_path, clock), "/connector.py").get_data(as_text=True)
    ast.parse(text)
    assert metadata(text)["dependencies"] == [
        f"penguin-delivery-connector @ https://print.example.org/connector/{WHEEL}"]


def test_the_real_relay_packs_the_checkouts_connector_and_both_files_agree(tmp_path, clock):
    """The joined pair: printer delivery's real packing of the real `delivery/connector/`,
    served as the contract says, its file naming the wheel this server hands out."""
    import penguin_delivery_relay

    from penguin_front.settings import CHECKOUT

    settings = Settings.from_environ(environ(tmp_path, PENGUIN_CONNECTOR_DIR=None))
    app = create_app(settings, clock=clock, log=Lines(), version=VERSION,
                     relay_package=penguin_delivery_relay)
    text = get(app, "/connector.py", host="10.0.0.5:6230").get_data(as_text=True)
    ast.parse(text)
    wheel_name = penguin_delivery_relay.WHEEL_NAME
    assert wheel_name == WHEEL
    assert metadata(text)["dependencies"] == [
        f"penguin-delivery-connector @ http://10.0.0.5:6230/connector/{wheel_name}"]
    assert 'ADDRESS = "http://10.0.0.5:6230"' in text
    wheel = get(app, f"/connector/{wheel_name}", host="10.0.0.5:6230")
    assert wheel.status_code == 200
    assert wheel.get_data() == penguin_delivery_relay.pack_connector(
        CHECKOUT / "delivery" / "connector").wheel


# The wheel.

def test_the_wheel_is_the_packing_of_the_folder_at_start_and_does_not_change_while_running(
        tmp_path, clock):
    folder = make_connector(tmp_path / "connector")
    app = app_at(tmp_path, clock)
    packed = relay_fake.pack_connector(folder).wheel
    first = get(app, f"/connector/{WHEEL}", host="anything.example.org")
    assert first.status_code == 200 and first.get_data() == packed
    template_before = get(app, "/connector.py").get_data()
    (folder / "penguin_delivery_connector" / "__init__.py").write_text("changed = 1\n")
    (folder / "connector.py").write_text("# __PENGUINSLICER_ADDRESS__ changed\n")
    assert get(app, f"/connector/{WHEEL}").get_data() == packed
    assert get(app, "/connector.py").get_data() == template_before


def test_after_a_start_with_the_folder_changed_the_wheel_has_changed(tmp_path, clock):
    make_connector(tmp_path / "connector")
    before = get(app_at(tmp_path, clock), f"/connector/{WHEEL}").get_data()
    (tmp_path / "connector" / "penguin_delivery_connector" / "__init__.py").write_text(
        "changed = 1\n")
    after = get(app_at(tmp_path, clock), f"/connector/{WHEEL}").get_data()
    assert after != before
    assert after == relay_fake.pack_connector(tmp_path / "connector").wheel


# Both.

def test_head_is_answered(tmp_path, clock):
    app = app_at(tmp_path, clock)
    for path in ("/connector.py", f"/connector/{WHEEL}"):
        got, head = get(app, path), get(app, path, method="HEAD")
        assert head.status_code == 200 and head.get_data() == b""
        assert head.headers["Content-Length"] == got.headers["Content-Length"]
        assert head.headers["Content-Type"] == got.headers["Content-Type"]


def test_the_headers(tmp_path, clock):
    app = app_at(tmp_path, clock)
    script = get(app, "/connector.py")
    assert script.headers["Content-Type"] == "text/x-python; charset=utf-8"
    assert script.headers["Content-Disposition"] == 'attachment; filename="connector.py"'
    wheel = get(app, f"/connector/{WHEEL}")
    assert wheel.headers["Content-Type"] == "application/octet-stream"
    refused = get(app_at(tmp_path / "n", clock, None), "/connector.py", host="no host")
    for answer in (script, wheel, refused):
        assert answer.headers["Cache-Control"] == "no-store"
        assert answer.headers["X-Content-Type-Options"] == "nosniff"
        assert answer.headers["X-PenguinSlicer-Version"] == VERSION


def test_neither_is_offered_without_a_relay(tmp_path, clock):
    app = app_at(tmp_path, clock, relay=False)
    for path in ("/connector.py", f"/connector/{WHEEL}"):
        answer = get(app, path)
        assert (answer.status_code, answer.get_json()["code"]) == \
            (404, "front.no_such_request")


@pytest.mark.parametrize("break_it, words", [
    (lambda folder: (folder / "connector.py").unlink(), "connector.py"),
    (lambda folder: (folder / "connector.py").write_text("# no placeholder\n"),
     "__PENGUINSLICER_ADDRESS__"),
    (lambda folder: (folder / "connector.py").write_bytes(b"\xff\xfe"), "connector.py"),
    (lambda folder: [p.unlink() for p in (folder / "penguin_delivery_connector").iterdir()]
     and (folder / "penguin_delivery_connector").rmdir(), "penguin_delivery_connector"),
])
def test_a_folder_that_cannot_be_packed_stops_the_start_with_its_line(tmp_path, clock,
                                                                      break_it, words):
    folder = make_connector(tmp_path / "connector")
    break_it(folder)
    with pytest.raises(SettingError) as refused:
        app_at(tmp_path, clock)
    assert refused.value.setting == "PENGUIN_CONNECTOR_DIR"
    status, lines, said = started(tmp_path, clock, PENGUIN_BASE_URL="https://print.example.org")
    assert status == 2
    [line] = lines
    assert (line["event"], line["setting"]) == ("start_refused", "PENGUIN_CONNECTOR_DIR")
    assert str(folder) in line["detail"] and words in line["detail"]
    assert said.startswith("penguin_front serve: PENGUIN_CONNECTOR_DIR: ")


def test_a_folder_that_cannot_be_packed_does_not_stop_a_start_without_a_relay(tmp_path, clock):
    (make_connector(tmp_path / "connector") / "connector.py").unlink()
    assert app_at(tmp_path, clock, relay=False) is not None


@pytest.mark.parametrize("path", [
    "/connector/../settings.py", "/connector/other.whl", "/connector/", "/connector",
    f"/connector/{WHEEL}/x", f"/connector/{WHEEL.upper()}", "/connector.py/x",
    f"/connector/%2e%2e/{WHEEL}", "/connector/connector.py",
])
def test_no_other_path_under_connector_is_served(tmp_path, clock, path):
    answer = get(app_at(tmp_path, clock), path)
    assert (answer.status_code, answer.get_json()["code"]) == (404, "front.no_such_request")


# The settings.

def test_the_connectors_folder_is_the_checkouts_unless_set_and_must_be_absolute(tmp_path):
    from penguin_front.settings import CHECKOUT

    base = {"PENGUIN_DEV_IDENTITY": "1"}
    assert Settings.from_environ(base).connector_dir == CHECKOUT / "delivery" / "connector"
    given = Settings.from_environ(dict(base, PENGUIN_CONNECTOR_DIR=str(tmp_path)))
    assert given.connector_dir == tmp_path
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(dict(base, PENGUIN_CONNECTOR_DIR="delivery/connector"))
    assert refused.value.setting == "PENGUIN_CONNECTOR_DIR"
