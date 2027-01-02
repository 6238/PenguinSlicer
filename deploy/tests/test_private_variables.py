"""A private variable: a value at the host that identifies people, so that the public
repository holds only its name. The setup command sets it when it is given, prints it never,
and leaves what is at the host when it is not given."""

import pytest

from fakes import PROJECT_DSN, FakeCloudflare, FakeRailway, filled_settings
from penguin_deploy import config
from penguin_deploy.sentry import secrets_in
from penguin_deploy.setup import owner_secrets_missing, setup

SETTINGS = filled_settings()
USERS = "made-up-user-one,made-up-user-two"
OWNER = {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct-0123456789abcdef",
         "PENGUINSLICER_ONSHAPE_CLIENT_SECRET": "made-up-secret",
         "PENGUINSLICER_R2_ACCESS_KEY_ID": "made-up-key-id",
         "PENGUINSLICER_R2_SECRET_ACCESS_KEY": "made-up-key"}
GIVEN = {**OWNER, "PENGUINSLICER_CLAUDE_USERS": USERS}


def run(railway, environ):
    said = []
    setup(SETTINGS, railway, FakeCloudflare(), environ, say=said.append,
          try_credentials=lambda: 0, read_dsn=lambda: PROJECT_DSN)
    return said


def stored(railway):
    return railway.variables("penguinslicer-front", "production").get("PENGUIN_CLAUDE_USERS")


def test_given_it_is_set_at_the_host_and_said_by_name_alone():
    railway = FakeRailway()
    said = run(railway, GIVEN)
    assert stored(railway) == USERS
    assert "penguinslicer-front: PENGUIN_CLAUDE_USERS set from PENGUINSLICER_CLAUDE_USERS " \
           "(never shown)" in said
    assert "made-up-user" not in "\n".join(said)
    assert "PENGUIN_CLAUDE_USERS" not in railway.variables("penguinslicer-slice", "production")


def test_not_given_what_is_at_the_host_stays_and_nothing_is_said_of_it():
    railway = FakeRailway()
    run(railway, GIVEN)
    said = run(railway, OWNER)
    assert stored(railway) == USERS
    assert not any("CLAUDE_USERS" in line for line in said)


def test_the_word_none_takes_it_away_at_the_host_and_a_second_time_says_nothing():
    railway = FakeRailway()
    run(railway, GIVEN)
    nobody = {**OWNER, "PENGUINSLICER_CLAUDE_USERS": "none"}
    assert "penguinslicer-front: PENGUIN_CLAUDE_USERS removed (PENGUINSLICER_CLAUDE_USERS is none)" \
        in run(railway, nobody)
    assert stored(railway) is None
    assert not any("CLAUDE_USERS" in line for line in run(railway, nobody))
    assert "none" not in secrets_in(nobody, SETTINGS)       # no secret: it would be cut from every text


def test_never_given_it_is_not_set_and_not_among_what_the_owner_has_still_to_give():
    railway = FakeRailway()
    said = run(railway, OWNER)
    assert stored(railway) is None
    assert not any("CLAUDE_USERS" in line for line in said)
    assert owner_secrets_missing(SETTINGS, OWNER) == []


def test_the_settings_file_holds_its_name_and_no_value_and_what_is_sent_to_sentry_drops_it():
    assert SETTINGS.private_variables("penguinslicer-front") == {
        "PENGUIN_CLAUDE_USERS": "PENGUINSLICER_CLAUDE_USERS"}
    assert SETTINGS.private_variables("penguinslicer-slice") == {}
    assert USERS in secrets_in(GIVEN, SETTINGS)


def test_a_refused_name_is_refused_there_too(tmp_path):
    header = "[services.penguinslicer-front.private_variables]\n"
    path = tmp_path / "settings.toml"
    path.write_text(config.SETTINGS.read_text().replace(
        header, header + 'PENGUIN_DEV_IDENTITY = "ANY"\n', 1))
    with pytest.raises(config.Refused, match="PENGUIN_DEV_IDENTITY"):
        config.load(path)
