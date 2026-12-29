"""The printer connector as one executable, served from the folder the deploy command fills
(penguin_front/connector_versions.py; contracts/wizard-front-server.md, "The printer connector
as one executable")."""

import hashlib
import io
import json

import httpx
import pytest

import relay_fake
from front_helpers import Lines, environ
from penguin_front import deploy_check
from penguin_front.app import create_app
from penguin_front.connector_versions import load
from penguin_front.settings import CHECKOUT, Settings, SettingError

VERSION = "20261127T221405Z-1a2b3c4"
CODE, BUILT = "0123456789ab", "2026-12-23T16:00:00Z"
NAMES = {"functions": ["update:fetch_new", "main:main"], "classes": ["RunLock"]}
FILES = {"mac": b"\xca\xfe\xba\xbe mac", "mac.zip": b"PK zip", "windows.exe": b"MZ exe",
         "linux": b"\x7fELF linux", "names.json": json.dumps(NAMES).encode()}
EXAMPLES = CHECKOUT / "contracts" / "examples" / "connector-relay"


def sized(data):
    return {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def make_version(folder, files=FILES, **report):
    folder.mkdir(exist_ok=True)
    (folder / "README.md").write_text("what this folder is")
    for name, data in files.items():
        (folder / name).write_bytes(data)
    (folder / "version.json").write_text(json.dumps({
        "format": 1, "code": CODE, "built": BUILT, "commit": "c" * 40,
        "files": {name: sized(data) for name, data in files.items()}, **report}))
    return folder


def app_with(tmp_path, clock, folder=None):
    given = {} if folder is None else {"PENGUIN_CONNECTOR_VERSION_DIR": str(folder)}
    return create_app(Settings.from_environ(environ(tmp_path, **given)), clock=clock,
                      log=Lines(), version=VERSION, relay_package=relay_fake)


@pytest.mark.parametrize("address, name, media_type, saved_as", [
    ("mac", "mac", "application/octet-stream", "penguinslicer-connector"),
    ("mac.zip", "mac.zip", "application/zip", "penguinslicer-connector-mac.zip"),
    ("windows", "windows.exe", "application/octet-stream", "penguinslicer-connector.exe"),
    ("linux", "linux", "application/octet-stream", "penguinslicer-connector"),
    ("names.json", "names.json", "application/json", None)])
def test_each_file_is_served_with_no_sign_in_and_saved_under_its_name(
        tmp_path, clock, address, name, media_type, saved_as):
    app = app_with(tmp_path, clock, make_version(tmp_path / "version"))
    answer = app.test_client().get(f"/connector/{address}")
    assert (answer.status_code, answer.get_data()) == (200, FILES[name])
    assert answer.content_type == media_type
    assert answer.headers["Cache-Control"] == "no-store"
    assert answer.headers["X-Content-Type-Options"] == "nosniff"
    assert answer.headers.get("Content-Disposition") == (
        saved_as and f'attachment; filename="{saved_as}"')


def test_what_is_served_now_is_said_by_address(tmp_path, clock):
    app = app_with(tmp_path, clock, make_version(tmp_path / "version"))
    answer = app.test_client().get("/connector/current")
    assert answer.status_code == 200 and answer.headers["Cache-Control"] == "no-store"
    assert answer.json == {
        "code": CODE, "built": BUILT,
        "files": {"mac": sized(FILES["mac"]), "mac.zip": sized(FILES["mac.zip"]),
                  "windows": sized(FILES["windows.exe"]), "linux": sized(FILES["linux"]),
                  "names.json": sized(FILES["names.json"])}}
    # The contract's example has the same shape.
    example = json.loads((EXAMPLES / "connector-current.json").read_text())
    assert {key: type(value) for key, value in example.items()} == \
        {key: type(value) for key, value in answer.json.items()}
    assert {name: set(file) for name, file in example["files"].items()} == \
        {name: set(file) for name, file in answer.json["files"].items()}


def test_with_no_connector_version_each_address_is_not_found_and_the_wheel_is_served(
        tmp_path, clock):
    # The checkout's own folder, which never holds one.
    app = app_with(tmp_path, clock)
    for name in ("current", "mac", "mac.zip", "windows", "linux", "names.json"):
        answer = app.test_client().get(f"/connector/{name}")
        assert (answer.status_code, answer.json["code"]) == (404, "front.no_such_request")
    assert app.test_client().get(f"/connector/{relay_fake.WHEEL_NAME}").status_code == 200


def test_nothing_else_of_the_folder_is_served_and_a_change_waits_for_the_next_start(
        tmp_path, clock):
    folder = make_version(tmp_path / "version")
    client = app_with(tmp_path, clock, folder).test_client()
    for path in ("version.json", "README.md", "windows.exe", "../version/mac", "%2e%2e/mac",
                 "mac/", "MAC", "current/x"):
        assert client.get(f"/connector/{path}").status_code == 404, path
    (folder / "linux").write_bytes(b"changed")
    assert client.get("/connector/linux").get_data() == FILES["linux"]
    assert client.get(f"/connector/{relay_fake.WHEEL_NAME}").status_code == 200


def test_its_names_join_the_ones_kept_for_sentry(tmp_path, clock):
    app = app_with(tmp_path, clock, make_version(tmp_path / "version"))
    served = app.extensions["penguin_front"]["connector_files"]
    assert {"update:fetch_new", "main:main"} <= served.known_functions
    assert "RunLock" in served.known_classes and len(served.known_functions) > 2


@pytest.mark.parametrize("spoil, named", [
    (lambda f: (f / "linux").unlink(), "linux is missing"),
    (lambda f: (f / "version.json").unlink(), "version.json is missing"),
    (lambda f: (f / "version.json").write_text("{"), "version.json is missing"),
    (lambda f: (f / "mac").write_bytes(b"\xca\xfe\xba\xbe MAC"), "mac is not the file"),
    (lambda f: make_version(f, format=2), "version.json is not of its form"),
    (lambda f: make_version(f, code="0123456789AB"), "version.json is not of its form"),
    (lambda f: make_version(f, files={**FILES, "extra": b"x"}), "version.json is not of its"),
    (lambda f: make_version(f, files={**FILES, "names.json": b'{"functions": ["a b: c"], '
                                                             b'"classes": []}'}),
     "names.json is not of its form"),
    (lambda f: make_version(f, files={**FILES, "names.json": b"[]"}), "names.json is not"),
])
def test_half_a_connector_version_stops_the_start_and_is_named(tmp_path, clock, spoil, named):
    folder = make_version(tmp_path / "version")
    spoil(folder)
    with pytest.raises(SettingError) as refused:
        app_with(tmp_path, clock, folder)
    assert refused.value.setting == "PENGUIN_CONNECTOR_VERSION_DIR"
    assert named in str(refused.value)


def test_the_folder_must_be_there_and_the_checkouts_and_the_images_are_the_default(tmp_path):
    with pytest.raises(SettingError, match="there is no folder"):
        load(tmp_path / "nowhere")
    base = environ(tmp_path)
    folder = Settings.from_environ(base).connector_version_dir
    assert folder == CHECKOUT / "front" / "connector-version"
    # In a checkout it holds only the page that says what it is, so that the image can copy it.
    assert [path.name for path in folder.iterdir()] == ["README.md"]
    assert "COPY front/connector-version front/connector-version\n" in \
        (CHECKOUT / "front" / "Dockerfile").read_text()


def test_the_contracts_example_of_the_report_is_what_the_folder_takes(tmp_path):
    example = json.loads((EXAMPLES / "connector-version.json").read_text())
    made = json.loads((make_version(tmp_path / "version") / "version.json").read_text())
    assert set(example) == set(made) and set(example["files"]) == set(made["files"])


# The deploy check's step, against the front server's own answers.

def step(app, expected):
    out = io.StringIO()
    client = httpx.Client(transport=httpx.WSGITransport(app=app))
    check = deploy_check.Check("http://print.example.org", "1a2b3c4", out, client)
    check.connector(expected)
    return check.failed == [], out.getvalue()


def test_the_deploy_check_reads_the_connector_version_it_is_given(tmp_path, clock):
    app = app_with(tmp_path, clock, make_version(tmp_path / "version"))
    good, said = step(app, CODE)
    assert good and "its 5 files are served as it says" in said
    good, said = step(app, "ba9876543210")
    assert not good and f"naming '{CODE}', expected ba9876543210" in said
    assert not step(app, "none")[0]


def test_the_deploy_check_names_a_file_that_is_not_the_one_said(clock):
    good = {"mac": b"m", "mac.zip": b"z", "windows": b"w", "linux": b"l", "names.json": b"n"}
    said = {"code": CODE, "files": {name: sized(data) for name, data in good.items()}}
    served = {**good, "windows": b"W"}

    def handle(request):
        name = request.url.path.removeprefix("/connector/")
        headers = {"X-PenguinSlicer-Version": VERSION}
        if name == "current":
            return httpx.Response(200, json=said, headers=headers)
        return httpx.Response(404 if name == "linux" else 200, content=served[name],
                              headers=headers)

    out = io.StringIO()
    check = deploy_check.Check("http://print.example.org", "1a2b3c4", out,
                               httpx.Client(transport=httpx.MockTransport(handle)))
    check.connector(CODE)
    assert check.failed == ["connector"]
    assert "not served as it says: windows, linux" in out.getvalue()


@pytest.mark.parametrize("answer", [
    httpx.Response(200, text="<html>"), httpx.Response(200, json=["x"]),
    httpx.Response(502, text="bad gateway")])
def test_the_deploy_check_takes_no_other_answer(answer):
    out = io.StringIO()
    check = deploy_check.Check("http://print.example.org", "1a2b3c4", out, httpx.Client(
        transport=httpx.MockTransport(lambda request: answer)))
    check.connector(CODE)
    check.connector("none")
    assert check.failed == ["connector"] * 2


def test_the_deploy_check_with_no_answer_says_so_once():
    def refuse(request):
        if request.url.path == "/connector/current" and refuse.first:
            return httpx.Response(200, headers={"X-PenguinSlicer-Version": VERSION},
                                  json={"code": CODE, "files": {}})
        raise httpx.ConnectError("refused")

    for refuse.first in (False, True):
        out = io.StringIO()
        check = deploy_check.Check("http://print.example.org", "1a2b3c4", out, httpx.Client(
            transport=httpx.MockTransport(refuse)))
        check.connector(CODE)
        assert check.failed == ["connector"] and "had no answer" in out.getvalue()


def test_the_deploy_check_looks_at_it_only_when_told_what_to_expect(clock):
    asked = []

    def handle(request):
        asked.append(request.url.path)
        return httpx.Response(503)

    given = ["--url", "https://a.example", "--expect", "1a2b3c4", "--expect-slice", "1a2b3c4",
             "--wait-s", "0"]
    for more, status, looked in (([], 1, False), (["--connector-version", CODE], 1, True),
                                 (["--connector-version", "none"], 1, True),
                                 (["--connector-version", "latest"], 2, False)):
        asked.clear()
        assert deploy_check.main(
            [*given, *more], environ={}, stdout=io.StringIO(), stderr=io.StringIO(),
            clock=clock, client=httpx.Client(transport=httpx.MockTransport(handle))) == status
        assert ("/connector/current" in asked) is looked

def test_the_deploy_check_of_a_release_with_no_connector_version(tmp_path, clock):
    app = app_with(tmp_path, clock)
    assert step(app, "none")[0]
    good, said = step(app, CODE)
    assert not good and "answered 404" in said
