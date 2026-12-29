"""The framing rule and the two settings of one machine of phase 4 (README-details.md,
"Inside Onshape's panel"; contracts/onshape-front-server.md, "What the front server writes
into a page"; contracts/wizard-front-server.md, "The wizard's built files")."""

import tomllib

import pytest

from front_helpers import Lines, environ, front, sign_in
from penguin_front.panel_rules import is_onshape_origin
from penguin_front.settings import Settings, SettingError
from test_rules import CONTRACT

HOSTED = "https://penguinslicer.popcornpenguins.com"
EXTRA = "http://127.0.0.1:8701"


@pytest.mark.parametrize("origin, passes", [
    ("https://cad.onshape.com", True), ("https://onshape.com", True),
    ("https://acme.onshape.com", True), ("https://a.b.onshape.com", True),
    ("http://cad.onshape.com", False), ("https://cad.onshape.com:443", False),
    ("https://cad.onshape.com/", False), ("https://evilonshape.com", False),
    ("https://onshape.com.evil.example", False), ("https://.onshape.com", False),
    ("https://a..onshape.com", False), ("https://onshape.co", False), ("", False),
    (None, False), (EXTRA, False),
])
def test_the_rule_for_an_onshape_host(origin, passes):
    assert is_onshape_origin(origin) is passes


@pytest.mark.parametrize("address, origin", [
    ("https://cad.onshape.com/documents/x?y=1", "https://cad.onshape.com"),
    ("http://u:p@127.0.0.1:8701/x", "http://127.0.0.1:8701"), ("ftp://h/x", None),
    ("https://h:port/x", None), ("/relative", None), (None, None)])
def test_the_origin_of_an_address(address, origin):
    from penguin_front.panel_rules import origin_of

    assert origin_of(address) == origin


def test_the_extra_origin_passes_the_rule_exactly(tmp_path):
    assert is_onshape_origin(EXTRA, EXTRA)
    assert not is_onshape_origin(EXTRA + "1", EXTRA)


def policy_of(client, path="/app"):
    return client.get(path).headers["Content-Security-Policy"]


def test_hosted_every_onshape_host_may_frame_every_page(tmp_path, clock):
    client = front(tmp_path, clock, PENGUIN_BASE_URL=HOSTED).test_client()
    for path in ("/signed-out", "/?in=onshape"):
        assert policy_of(client, path).endswith(
            "; frame-ancestors https://onshape.com https://*.onshape.com")
    sign_in(client)
    assert policy_of(client).endswith(
        "; frame-ancestors https://onshape.com https://*.onshape.com")


def test_the_contract_states_the_framing_rule_of_phase_4():
    assert "`frame-ancestors https://onshape.com https://*.onshape.com` from phase 4" in \
        CONTRACT.read_text().replace("\n  ", " ")


def test_on_one_machine_the_extra_origin_follows_self(tmp_path, clock):
    client = front(tmp_path, clock, PENGUIN_ONSHAPE_EXTRA_ORIGIN=EXTRA).test_client()
    for path in ("/signed-out", "/?in=onshape"):
        assert policy_of(client, path).endswith(f"; frame-ancestors 'self' {EXTRA}")
    assert policy_of(front(tmp_path / "b", clock).test_client(), "/signed-out").endswith(
        "; frame-ancestors 'self'")


def test_a_hosted_front_server_given_the_extra_origin_stops_naming_it(tmp_path):
    with pytest.raises(SettingError, match="PENGUIN_ONSHAPE_EXTRA_ORIGIN") as refused:
        Settings.from_environ(environ(tmp_path, PENGUIN_BASE_URL=HOSTED,
                                      PENGUIN_ONSHAPE_EXTRA_ORIGIN="https://fake.example"))
    assert refused.value.setting == "PENGUIN_ONSHAPE_EXTRA_ORIGIN"


@pytest.mark.parametrize("value", ["127.0.0.1:8701", "ftp://h", "http://h/", "http://h/x",
                                   "http://h?x", "http://h#x", "http://u@h", "http://h:0",
                                   "http://h:99999", "http://h p", "https://"])
def test_an_extra_origin_of_another_form_is_refused(tmp_path, value):
    with pytest.raises(SettingError, match="PENGUIN_ONSHAPE_EXTRA_ORIGIN"):
        Settings.from_environ(environ(tmp_path, PENGUIN_ONSHAPE_EXTRA_ORIGIN=value))


@pytest.mark.parametrize("value", ["http://127.0.0.1:8701", "https://fake.example",
                                   "http://[::1]:9000", "http://localhost"])
def test_an_origin_is_taken(tmp_path, value):
    assert Settings.from_environ(environ(
        tmp_path, PENGUIN_ONSHAPE_EXTRA_ORIGIN=value)).onshape_extra_origin == value


@pytest.mark.parametrize("value", ["0", "-1", "x", "0.0001"])
def test_the_lines_interval_is_seconds_above_zero(tmp_path, value):
    with pytest.raises(SettingError, match="PENGUIN_PANEL_LINES_S"):
        Settings.from_environ(environ(tmp_path, PENGUIN_PANEL_LINES_S=value))
    assert Settings.from_environ(environ(tmp_path)).panel_lines_s is None


def test_the_hosted_settings_hold_neither_setting_of_one_machine():
    settings = tomllib.loads((CONTRACT.parents[1] / "deploy" / "settings.toml").read_text())
    for service in settings["services"].values():
        assert "PENGUIN_ONSHAPE_EXTRA_ORIGIN" not in service.get("variables", {})
        assert "PENGUIN_PANEL_LINES_S" not in service.get("variables", {})


def test_the_settings_are_unused_by_a_page_in_a_tab(tmp_path, clock):
    client = front(tmp_path, clock, Lines(), PENGUIN_ONSHAPE_EXTRA_ORIGIN=EXTRA,
                   PENGUIN_PANEL_LINES_S="0.05").test_client()
    sign_in(client)
    assert b"extra-origin" not in client.get("/app").get_data()
