"""The printer connector as one executable, served from the folder the deploy command fills
(penguin_front/connector_versions.py; contracts/wizard-front-server.md, "The printer connector
as one executable")."""

import hashlib
import io
import json

import functools

import httpx
import minisign
import pytest

import relay_fake
from front_helpers import Lines, environ
from penguin_front import deploy_check
from penguin_front.app import create_app
from penguin_front.connector_signing import checked
from penguin_front.connector_versions import DOWNLOADS, FORMER_NAMES, load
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


@functools.cache
def key_pair(name):
    """A made-up key pair of this run."""
    return minisign.KeyPair.generate()


def write_keys(path, *names):
    path.write_text("# a remark\n\n" + "".join(
        key_pair(name).public_key.to_base64().decode() + "\n" for name in names or ("ours",)))
    return path


def signed_by(name, folder):
    """The signature of the folder's connector version with the key of this name."""
    return bytes(key_pair(name).secret_key.sign((folder / "version.json").read_bytes())) + b"\n"


def app_with(tmp_path, clock, folder=None, **given):
    if folder is not None:
        given["PENGUIN_CONNECTOR_VERSION_DIR"] = str(folder)
    return create_app(Settings.from_environ(environ(tmp_path, **given)), clock=clock,
                      log=Lines(), version=VERSION, relay_package=relay_fake)


@pytest.mark.parametrize("address, name, media_type, saved_as", [
    ("mac", "mac", "application/octet-stream", "penguinslicer-connector"),
    ("mac.zip", "mac.zip", "application/zip", "penguinslicer-connector-mac.zip"),
    ("windows.exe", "windows.exe", "application/octet-stream", "penguinslicer-connector.exe"),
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


def test_what_is_served_now_is_said_by_name(tmp_path, clock):
    app = app_with(tmp_path, clock, make_version(tmp_path / "version", abilities=["prusa_link"]))
    answer = app.test_client().get("/connector/current")
    assert answer.status_code == 200 and answer.headers["Cache-Control"] == "no-store"
    assert "signed" not in answer.json
    assert answer.json == {
        "code": CODE, "built": BUILT, "abilities": ["prusa_link"],
        "files": {"mac": sized(FILES["mac"]), "mac.zip": sized(FILES["mac.zip"]),
                  "windows.exe": sized(FILES["windows.exe"]),
                  "windows": sized(FILES["windows.exe"]), "linux": sized(FILES["linux"]),
                  "names.json": sized(FILES["names.json"])}}
    # The contract's example has the same shape, and one name for each file in the statement too.
    example = json.loads((EXAMPLES / "connector-current.json").read_text())
    signed = example.pop("signed")
    assert {key: type(value) for key, value in example.items()} == \
        {key: type(value) for key, value in answer.json.items()}
    assert {name: set(file) for name, file in example["files"].items()} == \
        {name: set(file) for name, file in answer.json["files"].items()}
    statement = json.loads(signed["statement"])
    assert statement["code"] == example["code"]
    assert statement["files"] == {name: file for name, file in example["files"].items()
                                  if name not in FORMER_NAMES}
    assert set(signed) == {"statement", "signature"}


# The Mac's program of an earlier code than the others.

EARLIER, EARLIER_BUILT, OLDEST = "ba9876543210", "2026-12-20T16:00:00Z", "aaaaaaaaaaaa"
#: The word each system's telemetry has for it, and how its program begins.
ON = {"mac": ("macOS", b"\xca\xfe\xba\xbe"), "windows": ("Windows", b"MZ"),
      "linux": ("Linux", b"\x7fELF")}


def without_mac(folder):
    marked = {name: start + f" penguinslicer-connector code {code}".encode() for name, start, code
              in (("mac", ON["mac"][1], EARLIER), ("windows.exe", b"MZ", CODE),
                  ("linux", b"\x7fELF", CODE))}
    return make_version(folder, {**FILES, **marked},
                        earlier={"mac": {"code": EARLIER, "built": EARLIER_BUILT}})


def start_of_a_released_connector(client, system, own):
    """What every connector released so far does at a start, `(the code it then runs, how often it
    asked)`: update.rs, `fetch_new`, `read_current`, `download` and `try_new`, as of Tue
    2026-12-29. No word of this may follow a later change of update.rs: those programs stay."""
    asked = []

    def get(path):
        asked.append(path)
        return client.get(f"/connector/{path}")

    for _ in range(2):
        current = get("current").json
        if not isinstance(current.get("files", {}).get(system), dict):
            return own, asked                              # "not of the form expected"
        if current["code"] == own:
            return own, asked
        data = get(system).get_data()
        if sized(data) == current["files"][system] and data.startswith(ON[system][1]):
            said = data.rpartition(b"penguinslicer-connector code ")[2].decode()
            return (said if said == current["code"] else own), asked
    return own, asked


def update_of_19128e7db129(client, system):
    """What the program of this code takes at an update, held as it holds it: update.rs at commit
    f440683a, `read_current` and `download`. The one size and SHA-256 are those beside the signed
    statement, by the system's name."""
    current = client.get("/connector/current").json
    own = current if system in current["files"] else current["earlier"][system]
    return own["code"], own["files"][system], client.get(f"/connector/{system}")


def update_of_b2da336e6e71(client, system):
    """The same of this code: update.rs and signed.rs at commit 91c6c15e, `read_current`, `signed::read`
    and `download`. Only the signed statement is read, by the file's name; the address has the system's."""
    signed = client.get("/connector/current").json["signed"]
    checked(signed["statement"].encode(), signed["signature"].encode(), [key_pair("ours").public_key])
    statement = json.loads(signed["statement"])
    file = {"windows": "windows.exe"}.get(system, system)
    return statement["code"], statement["files"][file], client.get(f"/connector/{system}")


@pytest.mark.parametrize("update", [update_of_19128e7db129, update_of_b2da336e6e71])
@pytest.mark.parametrize("system", ON)
def test_the_two_printer_connectors_in_peoples_hands_go_on_updating(tmp_path, clock, system, update):
    """No word of the two readings may follow a later change of the connector: those programs stay."""
    folder = make_version(tmp_path / "version")
    (folder / "version.json.minisig").write_bytes(signed_by("ours", folder))
    app = app_with(tmp_path, clock, folder,
                   PENGUIN_CONNECTOR_KEYS_FILE=str(write_keys(tmp_path / "keys")))
    code, named, answer = update(app.test_client(), system)
    assert (code, answer.status_code, sized(answer.get_data())) == (CODE, 200, named)
    assert answer.get_data().startswith(ON[system][1])


@pytest.mark.parametrize("own", [CODE, EARLIER, OLDEST])
@pytest.mark.parametrize("system", ON)
def test_with_an_earlier_mac_program_each_released_connector_goes_on_or_updates_once(
        tmp_path, clock, system, own):
    app = app_with(tmp_path, clock, without_mac(tmp_path / "version"))
    then, asked = start_of_a_released_connector(app.test_client(), system, own)
    # A Mac's asks once and downloads nothing, whichever code it runs; the others update.
    assert then == (own if system == "mac" else CODE)
    assert asked == ["current"] + ([system] if then != own else [])
    # The front server knows the same of a restart, in its own process.
    version = app.extensions["penguin_front"]["connector_versions"].offered
    brings = version.restart_brings(ON[system][0], own)
    assert (brings and brings.code) == (then if then != own else None)


def test_which_code_each_systems_program_is_of_is_known_and_said(tmp_path, clock):
    app = app_with(tmp_path, clock, without_mac(tmp_path / "version"))
    version = app.extensions["penguin_front"]["connector_versions"].offered
    assert {system: (each.code, each.built) for system, each in version.programs.items()} == {
        "mac": (EARLIER, EARLIER_BUILT), "windows": (CODE, BUILT), "linux": (CODE, BUILT)}
    assert version.restart_brings("Plan 9", OLDEST) is None
    client = app.test_client()
    said = client.get("/connector/current").json
    assert (said["code"], set(said["files"])) == (
        CODE, {"windows.exe", "windows", "linux", "names.json"})
    assert {name: sized(client.get(f"/connector/{name}").get_data())
            for name in ("mac", "mac.zip")} == said["earlier"]["mac"]["files"]
    assert (said["earlier"]["mac"]["code"], said["earlier"]["mac"]["built"]) == (
        EARLIER, EARLIER_BUILT)


def test_every_answer_to_a_connector_names_the_program_served_for_each_system(tmp_path, clock):
    def named(folder):
        app = app_with(tmp_path, clock, folder)
        relay = app.extensions["penguin_front"]["relay"]
        relay.connector_answer = ("401 Unauthorized", [("X-PenguinSlicer-Connector", "its own")], b"")
        refused = app.test_client().post("/printer/connector/sync")
        relay.connector_answer = RuntimeError("a fault")
        fault = app.test_client().post("/printer/connector/sync")
        assert (refused.status_code, fault.status_code) == (401, 500)
        assert "X-PenguinSlicer-Connector" not in app.test_client().get("/connector/mac").headers
        return [answer.headers.getlist("X-PenguinSlicer-Connector") for answer in (refused, fault)]

    # Read by every connector from then on: src/update_when_idle.rs, `Served::parse`.
    line = f"linux={CODE} {BUILT}, mac={EARLIER} {EARLIER_BUILT}, windows={CODE} {BUILT}"
    assert named(without_mac(tmp_path / "version")) == [[line], [line]]
    assert named(None) == [[], []]


def test_with_every_program_of_one_code_a_restart_brings_a_mac_the_new_one(tmp_path):
    version = load(make_version(tmp_path / "version"))
    assert version.restart_brings("macOS", EARLIER).code == CODE
    assert version.restart_brings("macOS", CODE) is None


def test_with_no_connector_version_each_address_is_not_found(
        tmp_path, clock):
    # The checkout's own folder, which never holds one.
    app = app_with(tmp_path, clock)
    for name in ("current", "mac", "mac.zip", "windows.exe", "windows", "linux", "names.json"):
        answer = app.test_client().get(f"/connector/{name}")
        assert (answer.status_code, answer.json["code"]) == (404, "front.no_such_request")


def test_nothing_else_of_the_folder_is_served_and_a_change_waits_for_the_next_start(
        tmp_path, clock):
    folder = make_version(tmp_path / "version")
    client = app_with(tmp_path, clock, folder).test_client()
    for path in ("version.json", "README.md", "../version/mac", "%2e%2e/mac",
                 "mac/", "MAC", "current/x"):
        assert client.get(f"/connector/{path}").status_code == 404, path
    (folder / "linux").write_bytes(b"changed")
    assert client.get("/connector/linux").get_data() == FILES["linux"]


def test_its_names_are_the_ones_kept_for_sentry(tmp_path, clock):
    app = app_with(tmp_path, clock, make_version(tmp_path / "version"))
    connector = app.extensions["penguin_front"]["sentry"].connector
    assert connector.known_functions == {"update:fetch_new", "main:main"}
    assert connector.known_classes == {"RunLock"}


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
    *((lambda f, earlier=earlier: make_version(f, earlier=earlier), "not of its form in earlier")
      for earlier in ([], {"mac": EARLIER}, {"mac": {"code": CODE, "built": BUILT}},
                      {"amiga": {"code": EARLIER, "built": BUILT}},
                      {name: {"code": EARLIER, "built": BUILT} for name in ON})),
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
    copied = (CHECKOUT / "front" / "Dockerfile").read_text()
    for path in (folder, Settings.from_environ(base).connector_keys_file):
        path = path.relative_to(CHECKOUT).as_posix()
        assert f"COPY {path} {path}\n" in copied


def test_the_contracts_example_of_the_report_is_what_the_folder_takes(tmp_path):
    example = json.loads((EXAMPLES / "connector-version.json").read_text())
    made = json.loads((make_version(tmp_path / "version", abilities=["prusa_link"]) / "version.json").read_text())
    assert set(example) == set(made)
    assert set(example["files"]) == {download.name for download in DOWNLOADS}


# The deploy check's step, against the front server's own answers.

def step(app, expected, mac=None, waiting=()):
    out = io.StringIO()
    client = httpx.Client(transport=httpx.WSGITransport(app=app))
    check = deploy_check.Check("http://print.example.org", "1a2b3c4", out, client)
    check.connector(expected, mac, waiting)
    return check.failed == [], out.getvalue()


def test_the_deploy_check_holds_the_macs_earlier_code_to_the_one_it_is_given(tmp_path, clock):
    app = app_with(tmp_path, clock, without_mac(tmp_path / "version"))
    good, said = step(app, CODE, EARLIER)
    assert good and f"the Mac's program of the earlier code {EARLIER}; its 5 files" in said
    good, said = step(app, CODE)
    assert not good and f"{{'mac': '{EARLIER}'}}, expected none" in said
    whole = app_with(tmp_path, clock, make_version(tmp_path / "whole"))
    good, said = step(whole, CODE, EARLIER)
    assert not good and f"expected the Mac's of {EARLIER}" in said


def test_the_deploy_check_takes_no_earlier_of_another_form():
    out = io.StringIO()
    check = deploy_check.Check("http://print.example.org", "1a2b3c4", out, httpx.Client(
        transport=httpx.MockTransport(lambda request: httpx.Response(
            200, headers={"X-PenguinSlicer-Version": VERSION},
            json={"code": CODE, "files": {}, "earlier": ["mac"]}))))
    check.connector(CODE)
    assert check.failed == ["connector"] and "not of its form" in out.getvalue()


def test_the_deploy_check_reads_the_connector_version_it_is_given(tmp_path, clock):
    app = app_with(tmp_path, clock, make_version(tmp_path / "version"))
    good, said = step(app, CODE)
    assert good and "its 5 files are served as it says" in said
    good, said = step(app, "ba9876543210")
    assert not good and f"naming '{CODE}', expected ba9876543210" in said
    assert not step(app, "none")[0]
    # The one that waited may have its signature by now.
    assert step(app, "ba9876543210", waiting=["c" * 12, CODE])[0]


def test_the_deploy_check_names_a_file_that_is_not_the_one_said(clock):
    good = {"mac": b"m", "mac.zip": b"z", "windows.exe": b"w", "windows": b"w", "linux": b"l",
            "names.json": b"n"}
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


def test_the_deploy_check_takes_a_front_server_of_before_that_says_the_former_name_alone():
    files = {"mac": b"m", "mac.zip": b"z", "windows": b"w", "linux": b"l", "names.json": b"n"}

    def handle(request):
        name = request.url.path.removeprefix("/connector/")
        headers = {"X-PenguinSlicer-Version": VERSION}
        if name == "current":
            return httpx.Response(200, headers=headers, json={
                "code": CODE, "files": {name: sized(data) for name, data in files.items()}})
        return httpx.Response(200 if name in files else 404, content=files.get(name, b""),
                              headers=headers)

    check = deploy_check.Check("http://print.example.org", "1a2b3c4", io.StringIO(), httpx.Client(
        transport=httpx.MockTransport(handle)))
    check.connector(CODE)
    assert check.failed == []
    del files["windows"]
    check.connector(CODE)
    assert check.failed == ["connector"]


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
