"""The calibration run of the stand-in for Onshape (README-details.md, "The calibration run"):
`python -m penguin_front onshape-calibration` serves until one sign-in comes back and writes
its record of shapes, never a token or a personal value. Here it runs against the stand-in,
over loopback; against real Onshape it is run by hand, outside every suite."""

import io
import json
import re
import threading

import pytest

import relay_fake
from front_fakes import BACKSTOP_S, loopback_client
from front_helpers import nobody_listens
from onshape_standin import CLIENT_ID, OnshapeStandIn, query_of
from penguin_front import calibration
from penguin_front.__main__ import parse_args


@pytest.mark.parametrize("value, expected", [
    ("Pat Example", "str(11)"), (3, "int"), (0.5, "float"), (True, "bool"), (None, None),
    ([1, 2, "ab"], {"list_length": 3, "item_shapes": ["int", "str(2)"]}),
    ({"b": {"c": "xyz"}, "a": []}, {"a": {"list_length": 0, "item_shapes": []},
                                    "b": {"c": "str(3)"}}),
])
def test_a_shape_holds_types_and_lengths_never_a_value(value, expected):
    assert calibration.shape(value) == expected


def test_the_values_that_name_no_one_are_kept_and_depth_is_bounded():
    assert calibration.shape({"expires_in": 3600, "token_type": "Bearer", "name": "Pat"}) == {
        "expires_in": 3600, "token_type": "Bearer", "name": "str(3)"}
    assert calibration.shape({"a": {"b": {"c": {"d": {"e": 1}}}}}) == {
        "a": {"b": {"c": {"d": "dict"}}}}


class Said(io.StringIO):
    """Standard output that tells the test when the command says where to go."""

    def __init__(self):
        super().__init__()
        self.ready = threading.Event()

    def write(self, text):
        if text.startswith("onshape-calibration: open "):
            self.ready.set()
        return super().write(text)


def settings_file(tmp_path, client_id=CLIENT_ID):
    """A copy of deploy/settings.toml with the app's client identifier filled in."""
    text, count = re.subn(r'(?m)^PENGUIN_ONSHAPE_CLIENT_ID = ".*"$',
                          f'PENGUIN_ONSHAPE_CLIENT_ID = "{client_id}"',
                          calibration.SETTINGS_FILE.read_text())
    assert count == 1
    path = tmp_path / "settings.toml"
    path.write_text(text)
    return path


def calibrate(tmp_path, onshape, refuse=False):
    """Run the command against the stand-in, make the trip as a browser would, and give
    (its status, what it printed, the record). The shell holds another product's Onshape
    credentials under ONSHAPE_CLIENT_*, as the agents' containers do: the stand-in accepts
    only PenguinSlicer's, so a sign-in shows they were never read."""
    port = int(nobody_listens().rsplit(":", 1)[1])
    base = f"http://127.0.0.1:{port}"
    out = tmp_path / "record.json"
    args = parse_args(["onshape-calibration", "--port", str(port), "--out", str(out)])
    standin = onshape.settings()
    env = {"PENGUIN_DEV_IDENTITY": "1", "PENGUIN_BASE_URL": "http://elsewhere.example",
           "ONSHAPE_CLIENT_ID": "another-products-id",
           "ONSHAPE_CLIENT_SECRET": "another-products-secret",
           calibration.SECRET_VARIABLE: standin.pop("PENGUIN_ONSHAPE_CLIENT_SECRET"),
           **{k: v for k, v in standin.items() if k != "PENGUIN_ONSHAPE_CLIENT_ID"}}
    said, status = Said(), []
    worker = threading.Thread(target=lambda: status.append(calibration.run(
        args, environ=env, stdout=said, stderr=io.StringIO(), relay_package=relay_fake,
        settings_file=settings_file(tmp_path))))
    worker.start()
    try:
        assert said.ready.wait(BACKSTOP_S), said.getvalue()
        onshape.refuse_approval = refuse
        with loopback_client(base) as browser:
            approval = browser.get("/signin").headers["Location"]
            with loopback_client(onshape.url) as at_onshape:
                back = at_onshape.get(approval[len(onshape.url):]).headers["Location"]
            browser.get("/signin/callback", params=query_of(back))
    finally:
        worker.join(BACKSTOP_S)
    assert not worker.is_alive()
    return status[0], said.getvalue(), json.loads(out.read_text()), out


@pytest.fixture
def onshape():
    standin = OnshapeStandIn()
    standin.start()
    yield standin
    standin.stop()


def test_the_command_records_one_sign_in_and_stops(tmp_path, onshape):
    onshape.token_chars = 1000
    status, said, record, out = calibrate(tmp_path, onshape)
    assert status == 0 and f"signed_in; the record is in {out}" in said
    assert record["outcome"] == "signed_in" and record["calls"] == 2
    assert record["token_lengths"] == {"access_token": 1000, "refresh_token": 1000}
    assert 0 < record["cookie_bytes"] and record["groups_kept"] == 1
    assert record["groups_dropped"] == 0 and record["groups_read"] == 1
    assert record["callback_query"] == {"code": "str(24)", "state": "str(43)"}
    requests = [answer["request"] for answer in record["answers"]]
    assert requests == ["token exchange", "/users/sessioninfo", "/companies"]
    session = record["answers"][1]["shape"]
    assert session["id"] == "str(24)" and session["name"] == "str(11)"
    assert session["oauth2Scopes"] == 3 and session["isGuest"] == "bool"
    assert record["answers"][2]["shape"]["items"]["list_length"] == 1
    text = out.read_text()
    for personal in ("Pat Example", "pat@example.com", "Example Robotics",
                     onshape.user["id"], onshape.companies[0]["id"]):
        assert personal not in text
    # The watch of conftest.py holds every token and code the stand-in issued against the
    # lines; the record is held here.
    assert '"access_token": 1000' in text and "Bearer" in text


def test_a_refused_sign_in_is_recorded_and_the_command_fails(tmp_path, onshape):
    status, said, record, _out = calibrate(tmp_path, onshape, refuse=True)
    assert status == 1 and "front.sign_in_refused" in said
    assert record["outcome"] == "front.sign_in_refused" and record["calls"] == 0
    assert record["callback_query"] == {"error": "access_denied", "state": "str(43)"}


def test_a_setting_refused_ends_the_command_with_the_front_servers_status(tmp_path):
    port = nobody_listens().rsplit(":", 1)[1]
    args = parse_args(["onshape-calibration", "--port", port, "--out",
                       str(tmp_path / "record.json")])
    stdout = io.StringIO()
    status = calibration.run(args, environ={calibration.SECRET_VARIABLE: "made-up",
                                            "PENGUIN_FRONT_THREADS": "many"},
                             stdout=stdout, stderr=io.StringIO(), relay_package=relay_fake,
                             settings_file=settings_file(tmp_path))
    assert status == 2 and '"setting": "PENGUIN_FRONT_THREADS"' in stdout.getvalue()
    assert not (tmp_path / "record.json").exists()


def test_it_serves_on_port_6238_of_the_registered_development_address():
    args = parse_args(["onshape-calibration"])
    assert args.port == calibration.PORT == 6238


def test_a_taken_port_stops_it_with_a_plain_message(tmp_path):
    import socket

    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        port = taken.getsockname()[1]
        args = parse_args(["onshape-calibration", "--port", str(port), "--out",
                           str(tmp_path / "r.json")])
        stdout = io.StringIO()
        status = calibration.run(args, environ={calibration.SECRET_VARIABLE: "made-up"},
                                 stdout=stdout, stderr=io.StringIO(),
                                 relay_package=relay_fake, settings_file=settings_file(tmp_path),
                                 serve=lambda *a, **k: pytest.fail("served"))
    assert status == 1
    said = stdout.getvalue()
    assert f"port {port} is taken" in said and "PenguinCAM's development server" in said
    assert calibration.port_is_free("::1", 0) in (True, False)    # the IPv6 form is asked too


@pytest.mark.parametrize("client_id, environ, words", [
    ("", {calibration.SECRET_VARIABLE: "s"}, "PENGUIN_ONSHAPE_CLIENT_ID is empty in "
                                             "deploy/settings.toml"),
    (CLIENT_ID, {"ONSHAPE_CLIENT_SECRET": "another-products-secret"},
     "PENGUINSLICER_ONSHAPE_CLIENT_SECRET is not in this shell's environment"),
])
def test_without_the_apps_credentials_it_stops_naming_what_is_missing(tmp_path, client_id,
                                                                       environ, words):
    args = parse_args(["onshape-calibration", "--port", "0", "--out", str(tmp_path / "r.json")])
    stdout = io.StringIO()
    status = calibration.run(args, environ=environ, stdout=stdout, stderr=io.StringIO(),
                             relay_package=relay_fake,
                             settings_file=settings_file(tmp_path, client_id),
                             serve=lambda *a, **k: pytest.fail("served"))
    assert status == 2 and words in stdout.getvalue()


@pytest.mark.parametrize("text", ["not toml [", "[services]\n", ""])
def test_a_settings_file_it_cannot_read_stops_it(tmp_path, text):
    path = tmp_path / "settings.toml"
    path.write_text(text)
    with pytest.raises(calibration.NotReady, match="could not be read"):
        calibration.client_id_from(path)


def made(environ, tmp_path):
    return calibration.environ_for(environ, tmp_path / "r.json", tmp_path, client_id="id",
                                   client_secret="secret", base_url="http://localhost:6238")


def test_the_command_fills_only_what_the_person_did_not_give(tmp_path):
    env = made({"PENGUIN_DEV_IDENTITY": "1", "PENGUIN_COOKIE_KEY": "mine",
                "PENGUIN_STATE_DIR": "/srv/state", "PENGUIN_BASE_URL": "http://x.example",
                "PENGUIN_ONSHAPE_CLIENT_ID": "given-by-the-shell"}, tmp_path)
    assert "PENGUIN_DEV_IDENTITY" not in env
    assert env["PENGUIN_COOKIE_KEY"] == "mine" and env["PENGUIN_STATE_DIR"] == "/srv/state"
    assert (env["PENGUIN_ONSHAPE_CLIENT_ID"], env["PENGUIN_ONSHAPE_CLIENT_SECRET"],
            env["PENGUIN_BASE_URL"]) == ("id", "secret", "http://localhost:6238")
    assert len(env["PENGUIN_RELAY_SECRET_KEY"]) == 64
    assert env["PENGUIN_LOG_DIR"] == str(tmp_path / "log")
    assert env["PENGUIN_ONSHAPE_RECORD"] == str(tmp_path / "r.json")
    assert (tmp_path / "dist" / "index.html").read_text().count(
        "__PENGUINSLICER_VERSION__") == 1


def test_the_made_cookie_key_is_of_the_form_the_front_server_requires(tmp_path):
    from penguin_front.settings import Settings

    env = made({"PENGUIN_DEV_IDENTITY": "1"}, tmp_path)
    assert Settings.from_environ(env).cookie_key == env["PENGUIN_COOKIE_KEY"]


def test_a_wizard_folder_the_person_gave_is_kept(tmp_path):
    env = made({"PENGUIN_WIZARD_DIST": "/srv/dist"}, tmp_path)
    assert env["PENGUIN_WIZARD_DIST"] == "/srv/dist" and not (tmp_path / "dist").exists()


@pytest.mark.parametrize("body, lengths", [
    (None, {}), (["x"], {}), ({"access_token": 7, "refresh_token": "abc"},
                             {"refresh_token": 3})])
def test_an_odd_token_answer_is_recorded_without_failing(tmp_path, body, lengths):
    record = calibration.Record(tmp_path / "r.json")
    record.token_answer(400, body)
    record.failed("front.sign_in_failed", 0)
    written = json.loads((tmp_path / "r.json").read_text())
    assert written["token_lengths"] == lengths and written["answers"][0]["status"] == 400


def test_the_default_record_is_beside_the_phases_records_of_the_real_services():
    assert calibration.DEFAULT_OUT.parts[-4:] == ("orchestration", "phase-3", "trials",
                                                  "onshape-calibration.json")
