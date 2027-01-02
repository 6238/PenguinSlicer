"""The settings and their defaults (README-details.md, "Secrets and settings" and "Running
phase 2 on one machine")."""

import re
from pathlib import Path

import pytest

from front_helpers import ONSHAPE_MADE_UP
from penguin_front import settings as settings_module
from penguin_front.__main__ import DEFAULT_HOST, DEFAULT_PORT, parse_args
from penguin_front.settings import Settings, SettingError
from penguin_front.version import version_at

REPOSITORY = Path(__file__).resolve().parents[2]
DEV = {"PENGUIN_DEV_IDENTITY": "1"}
KEY = "7f3a" * 16
PREVIOUS_KEY = "0b9e" * 16
RELAY_KEY = "5a" * 32


def test_with_no_setting_given_the_front_server_uses_the_tables_defaults():
    s = Settings.from_environ(DEV)
    assert s.dev_identity is True
    assert s.slice_url == "http://127.0.0.1:8640"
    assert s.state_dir == Path("/var/tmp/penguin-front/state")
    assert s.log_dir == Path("/var/tmp/penguin-front/log")
    assert s.wizard_dist == REPOSITORY / "wizard" / "dist"
    assert s.version is None
    assert s.base_url == "http://127.0.0.1:8600"
    assert s.cookie_key is None
    assert s.groups_reread_s is None
    assert s.threads == 100
    assert s.stop_s is None


def test_with_no_argument_given_the_front_server_listens_on_8600_of_the_loopback_address():
    args = parse_args(["serve"])
    assert (args.host, args.port) == ("127.0.0.1", 8600) == (DEFAULT_HOST, DEFAULT_PORT)
    args = parse_args(["serve", "--host", "0.0.0.0", "--port", "20001"])
    assert (args.host, args.port) == ("0.0.0.0", 20001)


def test_each_setting_is_read():
    s = Settings.from_environ({
        "PENGUIN_DEV_IDENTITY": "", "PENGUIN_COOKIE_KEY": KEY,
        "PENGUIN_RELAY_SECRET_KEY": RELAY_KEY,
        "PENGUIN_SLICE_URL": "http://slice.internal:8640/",
        "PENGUIN_STATE_DIR": "/srv/state", "PENGUIN_LOG_DIR": "/srv/log",
        "PENGUIN_WIZARD_DIST": "/srv/dist", "PENGUIN_VERSION": "20261127T221405Z-1a2b3c4",
        "PENGUIN_BASE_URL": "https://penguinslicer.popcornpenguins.com/",
        "PENGUIN_GROUPS_REREAD": "86400", "PENGUIN_FRONT_THREADS": "40",
        "PENGUIN_FRONT_STOP_S": "25", **ONSHAPE_MADE_UP})
    assert s.dev_identity is False
    assert s.cookie_key == KEY
    assert s.relay_key == bytes.fromhex(RELAY_KEY)
    assert s.slice_url == "http://slice.internal:8640"
    assert (s.state_dir, s.log_dir, s.wizard_dist) == (Path("/srv/state"), Path("/srv/log"),
                                                       Path("/srv/dist"))
    assert s.version == "20261127T221405Z-1a2b3c4"
    assert s.base_url == "https://penguinslicer.popcornpenguins.com"
    assert (s.groups_reread_s, s.threads, s.stop_s) == (86400, 40, 25)


def test_the_intervals_a_joined_run_shortens_are_the_defaults_unless_given():
    s = Settings.from_environ(DEV)
    assert s.log_gather_s == 5.0
    assert (s.relay_held_wait_s, s.relay_stale_after_s, s.printer_poll_s) == (None, None, None)
    s = Settings.from_environ(dict(DEV, PENGUIN_LOG_GATHER_S="0.05",
                                   PENGUIN_RELAY_HELD_WAIT_S="1", PENGUIN_RELAY_STALE_AFTER_S="4.5",
                                   PENGUIN_PRINTER_POLL_S="0.25"))
    assert (s.log_gather_s, s.relay_held_wait_s, s.relay_stale_after_s, s.printer_poll_s) == \
        (0.05, 1.0, 4.5, 0.25)


def test_the_pages_first_wait_of_retrying_is_the_pages_own_unless_given():
    assert Settings.from_environ(DEV).retry_first_wait_s is None
    assert Settings.from_environ(dict(DEV, PENGUIN_RETRY_FIRST_WAIT_S="0.05")) \
        .retry_first_wait_s == 0.05


def test_the_pages_loop_guard_ceilings_are_its_own_unless_a_joined_run_raises_them():
    assert Settings.from_environ(DEV).loop_guard_times is None
    assert Settings.from_environ(dict(DEV, PENGUIN_LOOP_GUARD_TIMES="20")).loop_guard_times == 20
    with pytest.raises(SettingError):
        Settings.from_environ(dict(DEV, PENGUIN_LOOP_GUARD_TIMES="0"))


def test_the_relays_rate_limits_are_its_own_unless_given():
    # A joined run whose intervals are near zero makes more requests a minute than the relay's
    # counts allow; it raises those counts (PENGUIN_RELAY_RATE_LIMITS) rather than wait.
    assert Settings.from_environ(DEV).relay_rate_limits == {}
    s = Settings.from_environ(dict(DEV, PENGUIN_RELAY_RATE_LIMITS=(
        "syncs_per_minute=6000,status_per_minute=6000,offers_per_address_per_minute=600")))
    assert s.relay_rate_limits == {"syncs_per_minute": 6000, "status_per_minute": 6000,
                                   "offers_per_address_per_minute": 600}


@pytest.mark.parametrize("value", [
    "syncs=5", "syncs_per_minute=0", "syncs_per_minute=1.5", "syncs_per_minute",
    "syncs_per_minute=-1", "syncs_per_minute=1000001", "syncs_per_minute=1,syncs_per_minute=2",
    "syncs_per_minute=1,", " syncs_per_minute=1", "Syncs_per_minute=1",
])
def test_a_rate_limit_of_the_wrong_form_stops_the_start_naming_it(value):
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(dict(DEV, PENGUIN_RELAY_RATE_LIMITS=value))
    assert str(refused.value).startswith("PENGUIN_RELAY_RATE_LIMITS: ")


def test_the_development_identity_is_off_when_unset_or_zero():
    for value in (None, "", "0"):
        env = {"PENGUIN_COOKIE_KEY": KEY, "PENGUIN_RELAY_SECRET_KEY": RELAY_KEY,
               **ONSHAPE_MADE_UP}
        if value is not None:
            env["PENGUIN_DEV_IDENTITY"] = value
        assert Settings.from_environ(env).dev_identity is False


def test_unset_is_on():
    assert Settings.from_environ(DEV).printer_messages is True
    assert Settings.from_environ(dict(DEV, PENGUIN_PRINTER_MESSAGES="")).printer_messages is True
    assert Settings.from_environ(dict(DEV, PENGUIN_PRINTER_MESSAGES="on")).printer_messages \
        is True
    assert Settings.from_environ(dict(DEV, PENGUIN_PRINTER_MESSAGES="off")).printer_messages \
        is False


@pytest.mark.parametrize("value", ["1", "0", "true", "false", "ON", "Off", " on", "yes"])
def test_a_value_that_is_neither_on_nor_off_stops_the_start(value):
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(dict(DEV, PENGUIN_PRINTER_MESSAGES=value))
    assert str(refused.value).startswith("PENGUIN_PRINTER_MESSAGES: ")


def test_groups_reread_never_is_none():
    assert Settings.from_environ(dict(DEV, PENGUIN_GROUPS_REREAD="never")).groups_reread_s is None


def test_a_missing_cookie_key_with_the_development_identity_off_stops_the_start():
    with pytest.raises(SettingError) as refused:
        Settings.from_environ({})
    assert "PENGUIN_COOKIE_KEY" in str(refused.value)
    with pytest.raises(SettingError, match="PENGUIN_COOKIE_KEY"):
        Settings.from_environ({"PENGUIN_COOKIE_KEY": ""})


@pytest.mark.parametrize("name, value", [
    ("PENGUIN_DEV_IDENTITY", "yes"),
    ("PENGUIN_SLICE_URL", "127.0.0.1:8640"),
    ("PENGUIN_SLICE_URL", "ftp://127.0.0.1"),
    ("PENGUIN_SLICE_URL", "http://"),
    ("PENGUIN_SLICE_URL", "http://127.0.0.1:8640/slices"),
    ("PENGUIN_SLICE_URL", "http://127.0.0.1:99999"),
    ("PENGUIN_SLICE_URL", "http://127.0.0.1:0"),
    ("PENGUIN_SLICE_URL", "http://127.0.0.1:port"),
    ("PENGUIN_BASE_URL", "https://user:password@penguinslicer.example"),
    ("PENGUIN_BASE_URL", "https://user@penguinslicer.example"),
    ("PENGUIN_VERSION", "20261327T221405Z-1a2b3c4"),
    ("PENGUIN_VERSION", "20261131T221405Z-1a2b3c4"),
    ("PENGUIN_VERSION", "20261127T251405Z-1a2b3c4"),
    ("PENGUIN_BASE_URL", "penguinslicer.popcornpenguins.com"),
    ("PENGUIN_STATE_DIR", "relative/state"),
    ("PENGUIN_LOG_DIR", "relative/log"),
    ("PENGUIN_WIZARD_DIST", "relative/dist"),
    ("PENGUIN_VERSION", "20261127-1a2b3c4"),
    ("PENGUIN_VERSION", "20261127T221405Z-1A2B3C4"),
    ("PENGUIN_VERSION", "20261127T221405Z-1a2b3c4 "),
    ("PENGUIN_GROUPS_REREAD", "daily"),
    ("PENGUIN_GROUPS_REREAD", "0"),
    ("PENGUIN_FRONT_THREADS", "0"),
    ("PENGUIN_FRONT_THREADS", "1001"),
    ("PENGUIN_FRONT_THREADS", "many"),
    ("PENGUIN_FRONT_STOP_S", "-1"),
    ("PENGUIN_FRONT_STOP_S", "1.5"),
    ("PENGUIN_LOG_GATHER_S", "0"),
    ("PENGUIN_LOG_GATHER_S", "0.0"),
    ("PENGUIN_RELAY_HELD_WAIT_S", "-1"),
    ("PENGUIN_RELAY_STALE_AFTER_S", "soon"),
    ("PENGUIN_PRINTER_POLL_S", "0.0001"),
    ("PENGUIN_CLAUDE_ASK_S", "0.0001"),
    ("PENGUIN_PRINTER_POLL_S", "1e3"),
    ("PENGUIN_RETRY_FIRST_WAIT_S", "0"),
    ("PENGUIN_RETRY_FIRST_WAIT_S", "soon"),
    ("PENGUIN_CLAUDE_FILES", "1"),
    ("PENGUIN_ENGINE", "bin/node"),
])
def test_a_setting_of_the_wrong_form_stops_the_start_naming_it(name, value):
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(dict(DEV, **{name: value}))
    assert str(refused.value).startswith(f"{name}: ")


def test_a_secret_is_never_in_the_settings_printed_form():
    s = Settings.from_environ({"PENGUIN_COOKIE_KEY": KEY, "PENGUIN_RELAY_SECRET_KEY": RELAY_KEY,
                               "PENGUIN_COOKIE_KEY_PREVIOUS": PREVIOUS_KEY,
                               **ONSHAPE_MADE_UP})
    assert s.cookie_key_previous == PREVIOUS_KEY
    for secret in (KEY, PREVIOUS_KEY, ONSHAPE_MADE_UP["PENGUIN_ONSHAPE_CLIENT_SECRET"],
                   ONSHAPE_MADE_UP["PENGUIN_ONSHAPE_CLIENT_ID"]):
        assert secret not in repr(s) and secret not in str(s)


ENGINE = {"PENGUIN_ENGINE": "/usr/bin/node"}


@pytest.mark.parametrize("env, users, offered, reductions", [
    ({}, None, False, ()),
    (ENGINE, None, False, ()),
    ({"PENGUIN_CLAUDE_USERS": "", **ENGINE}, None, False, ()),
    ({"PENGUIN_CLAUDE_USERS": "one,two", **ENGINE}, ("one", "two"), True, ()),
    ({"PENGUIN_CLAUDE_USERS": "everyone", **ENGINE}, "everyone", True, ()),
    ({"PENGUIN_CLAUDE_USERS": "one"}, ("one",), False, ("claude",)),
])
def test_who_may_use_penguinslicer_through_claude(env, users, offered, reductions):
    s = Settings.from_environ(dict(DEV, **env))
    assert (s.claude_users, s.claude_offered, s.reductions) == (users, offered, reductions)


@pytest.mark.parametrize("value", ["person-one,", ",person-one", "person-one, person-two",
                                   "person-one,everyone", " ", "person-one\n"])
def test_a_list_of_users_of_the_wrong_form_stops_the_start_quoting_no_id(value):
    with pytest.raises(SettingError, match="^PENGUIN_CLAUDE_USERS: ") as refused:
        Settings.from_environ(dict(DEV, PENGUIN_CLAUDE_USERS=value))
    assert "person-" not in str(refused.value)
    assert "person-" not in repr(Settings.from_environ(
        dict(DEV, PENGUIN_CLAUDE_USERS="person-one")))


def test_the_file_exchange_with_claude_is_off_unless_it_is_on():
    assert [Settings.from_environ(dict(DEV, PENGUIN_CLAUDE_FILES=value)).claude_files
            for value in ("", "off", "on")] == [False, False, True]


@pytest.mark.parametrize("name", ["PENGUIN_COOKIE_KEY", "PENGUIN_COOKIE_KEY_PREVIOUS"])
@pytest.mark.parametrize("value", ["a", "0", " ", "7f3a" * 15, "7f3a" * 16 + "0", "g" * 64,
                                   "a-cookie-key-only-the-tests-use-7f3a", "7f3a" * 16 + "\n"])
def test_a_cookie_key_not_of_the_relays_keys_form_stops_the_start_unquoted(name, value):
    # The security review's F5: the setup command makes 64 hexadecimal digits; a short or
    # mistyped key set by hand could be guessed from one cookie.
    env = {"PENGUIN_COOKIE_KEY": KEY, "PENGUIN_RELAY_SECRET_KEY": RELAY_KEY,
           **ONSHAPE_MADE_UP, name: value}
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(env)
    # The whole message: the value's length, never the value.
    assert str(refused.value) == (f"{name}: a value of {len(value)} characters that is not "
                                  "64 hexadecimal digits")


def test_a_cookie_key_of_either_case_is_taken():
    s = Settings.from_environ(dict(DEV, PENGUIN_COOKIE_KEY="7F3A" * 16))
    assert s.cookie_key == "7F3A" * 16


@pytest.mark.parametrize("base", ["https://penguinslicer.popcornpenguins.com",
                                  "https://127.0.0.1:8600", "https://localhost"])
def test_the_development_identity_on_an_https_address_stops_the_start(base):
    # The security review's F3: hosted is the code's own notion (an https address), and the
    # development identity is refused there whatever variables Railway gives or not.
    with pytest.raises(SettingError, match="^PENGUIN_DEV_IDENTITY: .*hosted"):
        Settings.from_environ(dict(DEV, PENGUIN_BASE_URL=base))


@pytest.mark.parametrize("name", ["ONSHAPE_CLIENT_ID", "ONSHAPE_CLIENT_SECRET"])
def test_another_products_onshape_names_are_never_read(name):
    # They carry another product's credentials (PenguinCAM's) on the owner's and the agents'
    # machines: with PenguinSlicer's own names absent the start stops, naming its own.
    env = {"PENGUIN_COOKIE_KEY": KEY, "PENGUIN_RELAY_SECRET_KEY": RELAY_KEY,
           **ONSHAPE_MADE_UP, "ONSHAPE_CLIENT_ID": "another-products-id",
           "ONSHAPE_CLIENT_SECRET": "another-products-secret"}
    s = Settings.from_environ(env)
    assert (s.onshape_client_id, s.onshape_client_secret) == (
        ONSHAPE_MADE_UP["PENGUIN_ONSHAPE_CLIENT_ID"],
        ONSHAPE_MADE_UP["PENGUIN_ONSHAPE_CLIENT_SECRET"])
    assert s.reductions == ()
    del env[f"PENGUIN_{name}"]
    # PenguinSlicer's own absent: the reduced form, signing in not set up, never the other's.
    s = Settings.from_environ(env)
    assert (s.onshape_client_id, s.onshape_client_secret) == (None, None)
    assert s.reductions == ("sign_in",)


# The reduced form (the owner's decision of Sat 2026-12-05).

HOSTED_WHOLE = {"PENGUIN_COOKIE_KEY": KEY, "PENGUIN_RELAY_SECRET_KEY": RELAY_KEY,
                "PENGUIN_BASE_URL": "https://penguinslicer.example",
                "PENGUIN_R2_ENDPOINT": "https://account.r2.example",
                "PENGUIN_R2_ACCESS_KEY_ID": "key-id", "PENGUIN_R2_SECRET_ACCESS_KEY": "secret",
                "PENGUIN_STATE_BUCKET": "penguin-state", "PENGUIN_LOG_BUCKET": "penguin-log",
                **ONSHAPE_MADE_UP}


def test_hosted_with_every_value_it_runs_whole():
    assert Settings.from_environ(HOSTED_WHOLE).reductions == ()


@pytest.mark.parametrize("absent, reductions", [
    (("PENGUIN_ONSHAPE_CLIENT_SECRET",), ("sign_in",)),
    (("PENGUIN_ONSHAPE_CLIENT_ID",), ("sign_in",)),
    (("PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY"), ("buckets",)),
    (("PENGUIN_ONSHAPE_CLIENT_SECRET", "PENGUIN_R2_ACCESS_KEY_ID",
      "PENGUIN_R2_SECRET_ACCESS_KEY"), ("sign_in", "buckets"))])
def test_hosted_without_the_owners_values_it_starts_reduced(absent, reductions):
    env = {k: ("" if k in absent and k.endswith("SECRET") else v)
           for k, v in HOSTED_WHOLE.items() if not (k in absent and not k.endswith("SECRET"))}
    s = Settings.from_environ(env)
    assert s.reductions == reductions
    if "buckets" in reductions:
        # Both buckets in their folder form on the container's own disk, which the image's
        # user can write (/var/tmp), the R2 settings given beside them ignored.
        assert s.r2 is None
        assert (s.state_dir, s.log_dir) == (settings_module.DEFAULT_STATE_DIR,
                                            settings_module.DEFAULT_LOG_DIR)


@pytest.mark.parametrize("given", ["PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY"])
def test_one_r2_value_without_the_other_still_stops_the_start_naming_the_missing_one(given):
    missing = ({"PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY"} - {given}).pop()
    env = {k: v for k, v in HOSTED_WHOLE.items() if k != missing}
    with pytest.raises(SettingError, match=f"^{missing}: "):
        Settings.from_environ(env)


@pytest.mark.parametrize("name", ["PENGUIN_COOKIE_KEY", "PENGUIN_RELAY_SECRET_KEY"])
def test_the_keys_still_stop_a_hosted_start_when_absent(name):
    env = {k: v for k, v in HOSTED_WHOLE.items() if k != name}
    with pytest.raises(SettingError, match=f"^{name}: "):
        Settings.from_environ(env)


def test_the_development_identity_on_one_machine_is_no_reduction():
    assert Settings.from_environ(DEV).reductions == ()
    # Nor is a front server on one machine with its folders: only hosted are they reduced.
    assert Settings.from_environ({"PENGUIN_COOKIE_KEY": KEY, "PENGUIN_RELAY_SECRET_KEY":
                                  RELAY_KEY, **ONSHAPE_MADE_UP}).reductions == ()


#: The folders whose code may never read another product's Onshape names.
CODE_FOLDERS = ("front", "deploy", "wizard", "slice", "delivery")
#: The names, as a reader of them would write them: not preceded by a letter, a digit or `_`
#: (so `PENGUIN_ONSHAPE_CLIENT_ID` and `PENGUINSLICER_ONSHAPE_CLIENT_SECRET` are not them).
OLD_NAMES = re.compile(r"(?<![A-Za-z0-9_])ONSHAPE_CLIENT_(ID|SECRET)(?![A-Za-z0-9_])")
#: The files that name them to refuse them or to say they are refused: never a reader.
NAMING_TO_REFUSE = {"front/tests/test_settings.py", "front/tests/test_dev_identity_hosted.py",
                    "front/tests/test_calibration.py", "front/src/penguin_front/calibration.py",
                    "front/src/penguin_front/settings.py", "deploy/penguin_deploy/config.py",
                    "deploy/settings.toml", "deploy/tests/test_settings.py",
                    "deploy/tests/test_setup.py"}


def test_no_file_of_the_code_reads_another_products_onshape_names():
    import subprocess

    listed = subprocess.run(["git", "-C", str(REPOSITORY), "ls-files", "--", *CODE_FOLDERS],
                            check=True, capture_output=True, text=True).stdout.splitlines()
    assert "front/src/penguin_front/settings.py" in listed       # not vacuous
    readers = []
    for name in listed:
        if name.endswith(".md") or name in NAMING_TO_REFUSE:
            continue                      # documents say what to do; they read nothing
        path = REPOSITORY / name
        if not path.is_file():
            continue
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        if OLD_NAMES.search(text):
            readers.append(name)
    assert readers == []


@pytest.mark.parametrize("text, found", [
    ('os.environ["ONSHAPE_CLIENT_ID"]', True), ("env.get('ONSHAPE_CLIENT_SECRET')", True),
    ("$ONSHAPE_CLIENT_ID", True), ("PENGUIN_ONSHAPE_CLIENT_ID", False),
    ("PENGUINSLICER_ONSHAPE_CLIENT_SECRET", False), ("ONSHAPE_CLIENT_IDS", False)])
def test_the_search_for_the_old_names(text, found):
    assert bool(OLD_NAMES.search(text)) is found


def test_the_repository_default_for_the_wizards_files_is_the_checkouts_wizard_dist():
    assert settings_module.CHECKOUT == REPOSITORY


def test_a_version_from_a_checkout_is_the_start_moment_in_utc_then_seven_zeros():
    assert version_at(1_795_817_645.9) =="20261127T221405Z-0000000"


# --- Sentry's settings (contracts/sentry-events.md, "Settings") ---------------------------

#: A made-up DSN key, 32 hexadecimal digits, and the two forms a DSN takes.
DSN_KEY = "0123456789abcdef0123456789abcdef"
HOSTED_DSN = f"https://{DSN_KEY}@o1.ingest.example/42"
LOOPBACK_DSNS = [f"http://{DSN_KEY}@127.0.0.1:43210/1", f"http://{DSN_KEY}@localhost:9/1",
                 f"http://{DSN_KEY}@[::1]:65535/7"]
#: Values of neither form: no key, a short or upper-case key, no project, a path after it, a
#: query, a hosted form over http, a loopback form over https or without a port, a host that
#: is loopback in the hosted form, a port of 0 or past 65535, and words.
NOT_A_DSN = [
    "https://o1.ingest.example/42", f"https://{DSN_KEY[:31]}@o1.ingest.example/42",
    f"https://{DSN_KEY.upper()}@o1.ingest.example/42", f"https://{DSN_KEY}@o1.ingest.example/",
    f"https://{DSN_KEY}@o1.ingest.example/42/x", f"https://{DSN_KEY}@o1.ingest.example/42?a=1",
    f"http://{DSN_KEY}@o1.ingest.example/42", f"https://{DSN_KEY}@127.0.0.1:43210/1",
    f"http://{DSN_KEY}@127.0.0.1/1", f"https://{DSN_KEY}@localhost/1",
    f"https://{DSN_KEY}@127.0.0.1/1", f"https://{DSN_KEY}@[::1]/1",
    f"http://{DSN_KEY}@127.0.0.1:0/1", f"http://{DSN_KEY}@127.0.0.1:65536/1",
    f"https://{DSN_KEY}:secret@o1.ingest.example/42", "a-dsn", " ",
]


def test_with_no_sentry_setting_nothing_is_sent_and_nothing_is_required():
    s = Settings.from_environ(DEV)
    assert s.sentry_dsn is None and s.sentry_dsn_refused is False
    assert s.sentry_required is False
    assert s.sentry_log_flush_s == 5.0
    assert s.sentry_summary_s == 300.0
    assert s.sentry_slow_s == settings_module.SENTRY_SLOW_S_DEFAULTS
    assert s.sentry_slow_s == {"page": 1.0, "entry": 2.0, "transfer": 10.0, "stream_first": 2.0,
                               "connector": 1.0, "connector_fetch": 30.0, "call": 2.0,
                               "store": 10.0, "onshape": 5.0}


def test_the_slow_types_are_the_contracts():
    import json
    example = json.loads((REPOSITORY / "contracts" / "examples" / "sentry-events.json")
                         .read_text())
    assert list(settings_module.SENTRY_SLOW_S_DEFAULTS) == example["slow_types"]


@pytest.mark.parametrize("required", ["1", "0", "", None])
def test_the_hosted_dsn_is_taken_whatever_the_requirement(required):
    env = dict(DEV, PENGUIN_SENTRY_DSN=HOSTED_DSN)
    if required is not None:
        env["PENGUIN_SENTRY_REQUIRED"] = required
    s = Settings.from_environ(env)
    assert s.sentry_dsn == HOSTED_DSN and s.sentry_dsn_refused is False
    assert s.sentry_required is (required == "1")


@pytest.mark.parametrize("dsn", LOOPBACK_DSNS)
def test_a_loopback_dsn_is_taken_with_the_requirement_off(dsn):
    s = Settings.from_environ(dict(DEV, PENGUIN_SENTRY_DSN=dsn, PENGUIN_SENTRY_REQUIRED="0"))
    assert s.sentry_dsn == dsn and s.sentry_dsn_refused is False


@pytest.mark.parametrize("dsn", LOOPBACK_DSNS + NOT_A_DSN + ["", None])
def test_with_the_requirement_on_only_the_hosted_dsn_starts_and_the_refusal_quotes_nothing(dsn):
    env = dict(DEV, PENGUIN_SENTRY_REQUIRED="1")
    if dsn is not None:
        env["PENGUIN_SENTRY_DSN"] = dsn
    with pytest.raises(SettingError) as refused:
        Settings.from_environ(env)
    assert str(refused.value).startswith("PENGUIN_SENTRY_DSN: ")
    assert refused.value.setting == "PENGUIN_SENTRY_DSN"
    if dsn and dsn.strip():
        assert dsn not in str(refused.value) and DSN_KEY not in str(refused.value)


@pytest.mark.parametrize("dsn", NOT_A_DSN)
def test_a_dsn_of_neither_form_with_the_requirement_off_sends_nothing(dsn):
    s = Settings.from_environ(dict(DEV, PENGUIN_SENTRY_DSN=dsn))
    assert s.sentry_dsn is None and s.sentry_dsn_refused is True


def test_the_dsn_is_never_in_the_settings_printed_form():
    s = Settings.from_environ(dict(DEV, PENGUIN_SENTRY_DSN=HOSTED_DSN))
    assert DSN_KEY not in repr(s) and DSN_KEY not in str(s)


@pytest.mark.parametrize("value", ["2", "yes", "true", "on", " 1", "01"])
def test_a_requirement_of_another_value_stops_the_start_naming_it(value):
    with pytest.raises(SettingError, match="^PENGUIN_SENTRY_REQUIRED: "):
        Settings.from_environ(dict(DEV, PENGUIN_SENTRY_DSN=HOSTED_DSN,
                                   PENGUIN_SENTRY_REQUIRED=value))


@pytest.mark.parametrize("name, value, read", [
    ("PENGUIN_SENTRY_LOG_FLUSH_S", "0.05", 0.05), ("PENGUIN_SENTRY_LOG_FLUSH_S", "60", 60.0),
    ("PENGUIN_SENTRY_SUMMARY_S", "0.05", 0.05), ("PENGUIN_SENTRY_SUMMARY_S", "3600", 3600.0),
    ("PENGUIN_SENTRY_SUMMARY_S", "12.5", 12.5)])
def test_the_sentry_intervals_are_read(name, value, read):
    s = Settings.from_environ(dict(DEV, **{name: value}))
    field = {"PENGUIN_SENTRY_LOG_FLUSH_S": "sentry_log_flush_s",
             "PENGUIN_SENTRY_SUMMARY_S": "sentry_summary_s"}[name]
    assert getattr(s, field) == read


@pytest.mark.parametrize("name, value", [
    ("PENGUIN_SENTRY_LOG_FLUSH_S", "0"), ("PENGUIN_SENTRY_LOG_FLUSH_S", "60.001"),
    ("PENGUIN_SENTRY_LOG_FLUSH_S", "61"), ("PENGUIN_SENTRY_LOG_FLUSH_S", "-1"),
    ("PENGUIN_SENTRY_LOG_FLUSH_S", "soon"), ("PENGUIN_SENTRY_SUMMARY_S", "0"),
    ("PENGUIN_SENTRY_SUMMARY_S", "0.0"), ("PENGUIN_SENTRY_SUMMARY_S", "3600.5"),
    ("PENGUIN_SENTRY_SUMMARY_S", "1e3"), ("PENGUIN_SENTRY_SLOW_S", "page"),
    ("PENGUIN_SENTRY_SLOW_S", "page=0"), ("PENGUIN_SENTRY_SLOW_S", "page=-1"),
    ("PENGUIN_SENTRY_SLOW_S", "pages=1"), ("PENGUIN_SENTRY_SLOW_S", "page=1,page=2"),
    ("PENGUIN_SENTRY_SLOW_S", "page=1,"), ("PENGUIN_SENTRY_SLOW_S", "page=soon"),
    ("PENGUIN_SENTRY_SLOW_S", "page = 1")])
def test_a_sentry_setting_of_the_wrong_form_stops_the_start_naming_it(name, value):
    with pytest.raises(SettingError, match=f"^{name}: "):
        Settings.from_environ(dict(DEV, **{name: value}))


def test_the_slow_thresholds_given_replace_their_types_defaults_alone():
    s = Settings.from_environ(dict(DEV, PENGUIN_SENTRY_SLOW_S="page=0.5,onshape=12,call=0.001"))
    assert s.sentry_slow_s == dict(settings_module.SENTRY_SLOW_S_DEFAULTS,
                                   page=0.5, onshape=12.0, call=0.001)
