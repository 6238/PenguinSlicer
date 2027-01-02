"""The front server's settings, read once at start from its environment.

The names and the defaults on one machine are those of README-details.md, "Running phase 2
on one machine". A setting of the wrong form, or a secret the front server needs and lacks,
stops the start with a `SettingError` whose message names the setting and never quotes a
secret's value.
"""

import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from .version import is_version

#: The checkout the front server runs from: front/src/penguin_front/ is three folders down.
CHECKOUT = Path(__file__).resolve().parents[3]

DEFAULT_SLICE_URL = "http://127.0.0.1:8640"
DEFAULT_STATE_DIR = Path("/var/tmp/penguin-front/state")
DEFAULT_LOG_DIR = Path("/var/tmp/penguin-front/log")
DEFAULT_BASE_URL = "http://127.0.0.1:8600"
DEFAULT_THREADS = 100
#: The most threads the setting allows: ten times the design's figure, far past what one
#: process's memory is sized for, and a bound against a typing mistake.
MAX_THREADS = 1000


#: The PenguinSlicer Onshape app's client id and secret. Never `ONSHAPE_CLIENT_ID` or
#: `ONSHAPE_CLIENT_SECRET`, which carry another product's credentials in the owner's shells
#: and the agents' containers (tests/test_settings.py holds that nothing reads them).
ONSHAPE_CLIENT_ID = "PENGUIN_ONSHAPE_CLIENT_ID"
ONSHAPE_CLIENT_SECRET = "PENGUIN_ONSHAPE_CLIENT_SECRET"

#: Each reduction of the reduced form (`Settings.reductions`) in plain words, as the start's
#: warning line and the deploy check say it.
REDUCED_WORDS = {
    "sign_in": "signing in with Onshape is not set up: PENGUIN_ONSHAPE_CLIENT_ID or "
               "PENGUIN_ONSHAPE_CLIENT_SECRET is not given, so nobody can sign in; a browser "
               "already signed in goes on working",
    "buckets": "the buckets are on this container's own disk: no R2 credential is given, so "
               "sliced files, configurations, paired printers and the log beyond the host's "
               "own log view are lost at every deploy or restart",
    "claude": "PENGUIN_CLAUDE_USERS names who may use PenguinSlicer through Claude, and "
              "PENGUIN_ENGINE, the path of Node, is not given, so the plate engine cannot run "
              "and nobody is let in",
}

#: PENGUIN_CLAUDE_USERS's word for every user.
EVERYONE = "everyone"

#: The settings of the R2 form of the buckets (README-details.md, "Secrets and settings"),
#: in the order a missing one is named.
R2_SETTINGS = ("PENGUIN_R2_ENDPOINT", "PENGUIN_R2_ACCESS_KEY_ID", "PENGUIN_R2_SECRET_ACCESS_KEY",
               "PENGUIN_STATE_BUCKET", "PENGUIN_LOG_BUCKET")
#: A bucket's name as R2 takes it: 3 to 63 lowercase letters, digits and hyphens, a hyphen
#: neither first nor last.
_BUCKET_NAME = re.compile(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]")


class SettingError(ValueError):
    """A setting the front server cannot start with. The message starts with its name."""

    def __init__(self, name, reason):
        super().__init__(f"{name}: {reason}")
        self.setting = name


@dataclass(frozen=True)
class R2:
    """Where the R2 form of the buckets reaches R2, and with which credential."""

    endpoint: str
    access_key_id: str = field(repr=False)
    secret_access_key: str = field(repr=False)
    #: The bucket's name, or None for a bucket in its folder form.
    state_bucket: str | None
    log_bucket: str | None


@dataclass(frozen=True)
class Settings:
    dev_identity: bool
    slice_url: str
    #: The folder that stands for the state bucket; None: the state bucket at R2 (`r2`).
    state_dir: Path | None
    #: The folder that stands for the log bucket; None: the log bucket at R2 (`r2`).
    log_dir: Path | None
    wizard_dist: Path
    #: None: made from the start moment (version.version_at).
    version: str | None
    base_url: str
    #: None only with the development identity on: a key is then made at start.
    cookie_key: str | None = field(repr=False)
    #: None: never read the groups again on a schedule.
    groups_reread_s: int | None
    threads: int
    #: None: no bound of the front server's own on a stop.
    stop_s: int | None
    #: The relay's current secret key, 32 bytes (from phase 5); None only with the
    #: development identity on: a key is then made at start.
    relay_key: bytes | None = field(default=None, repr=False)
    #: The ids of the Onshape groups whose record the log keeps in full (`reduced_log`); None:
    #: every line whole.
    log_in_full: tuple | None = None
    #: The relay's previous secret key, during a replacement only.
    relay_key_previous: bytes | None = field(default=None, repr=False)
    #: Whether the relay tells a connector to send the printer's messages and takes those it
    #: sends (PENGUIN_PRINTER_MESSAGES, `on` or `off`, unset meaning on).
    printer_messages: bool = True
    #: The folder of the connector version served, which may hold none (connector_versions.py).
    connector_version_dir: Path = CHECKOUT / "front" / "connector-version"
    #: The public keys one of which signs a connector version (connector_signing.py), the ones built into
    #: the printer connector.
    connector_keys_file: Path = CHECKOUT / "delivery" / "connector-rust" / "public-keys.txt"
    #: Seconds between two gatherings of the slice service's lines (PENGUIN_LOG_GATHER_S,
    #: gathering.LOG_GATHER_S unset).
    log_gather_s: float = 5.0
    #: The relay's longest hold of an idle connector's sync (PENGUIN_RELAY_HELD_WAIT_S) and the
    #: connector's silence before a running print's report is stale
    #: (PENGUIN_RELAY_STALE_AFTER_S); None, the relay's own defaults.
    relay_held_wait_s: float | None = None
    relay_stale_after_s: float | None = None
    #: The relay's counts of requests a minute that the settings raise
    #: (PENGUIN_RELAY_RATE_LIMITS, `name=count,...`, each name a field of the relay's settings
    #: ending in `_per_minute`); empty, the relay's own. A joined run whose intervals are near
    #: zero makes more requests a minute than production does.
    relay_rate_limits: dict = field(default_factory=dict)
    #: Seconds between the page's asks of the printer's status (PENGUIN_PRINTER_POLL_S); None,
    #: the page's own figure. Given, the front server writes it into the page it serves
    #: (pages.py).
    printer_poll_s: float | None = None
    #: Seconds between two looks at a slice or a print that a tool call of Claude's waits for
    #: (PENGUIN_CLAUDE_ASK_S).
    claude_ask_s: float = 2.0
    #: The page's first wait before it tries a failed request again, or opens a closed progress
    #: stream again (PENGUIN_RETRY_FIRST_WAIT_S); None, the page's own figure. Given, the front
    #: server writes it into the page it serves (pages.py).
    retry_first_wait_s: float | None = None
    #: How many times the page's loop guard's ceilings are raised (PENGUIN_LOOP_GUARD_TIMES, a
    #: whole number from 1 to 1,000); None, the page's own. Only a joined run, whose intervals are
    #: near zero, gives it; the front server writes it into the page it serves (pages.py).
    loop_guard_times: int | None = None
    #: The R2 form's endpoint, credential and buckets; None when both buckets are folders.
    r2: R2 | None = None
    #: Whether the front server is reached through Railway's edge (PENGUIN_BEHIND_RAILWAY_EDGE,
    #: `1`): a client's address is then the one Railway's edge writes in `X-Real-IP`
    #: (`connector_routes.client_of`).
    behind_railway_edge: bool = False
    #: Who may use PenguinSlicer through Claude (PENGUIN_CLAUDE_USERS): the users' ids, or
    #: EVERYONE; None, nobody. Never in the settings' own text: the ids are people's.
    claude_users: tuple | str | None = field(default=None, repr=False)
    #: Whether the file exchange with Claude is on (PENGUIN_CLAUDE_FILES, `on`; unset off).
    claude_files: bool = False
    #: The path of Node, which runs the plate engine (PENGUIN_ENGINE); None: no plate engine,
    #: and nobody is let in through Claude.
    engine: Path | None = None

    @property
    def claude_offered(self):
        """Whether anybody can be let in through Claude at all."""
        return self.claude_users is not None and self.engine is not None

    @property
    def hosted(self):
        """Whether the front server serves its public address over HTTPS: the notion of
        hosted that the cookie, the pages and the connector's file already use."""
        return self.base_url.startswith("https://")

    @property
    def reductions(self):
        """What this front server runs without, in its reduced form (the owner's decision of
        Sat 2026-12-05: production brought up and tested before the owner's values exist),
        each said at start, in the report of its joints and by the deploy check, never
        silently: `sign_in`, the Onshape app's identifier or secret absent with the
        development identity off (no sign-in can be made; a valid cookie still works);
        `buckets`, hosted with no R2 credential (both buckets on the container's own disk,
        which nothing outlasts a deploy or a restart of); `claude`, people named who may use
        PenguinSlicer through Claude and no plate engine to do it with."""
        found = []
        if not self.dev_identity and (self.onshape_client_id is None
                                      or self.onshape_client_secret is None):
            found.append("sign_in")
        if self.hosted and self.r2 is None:
            found.append("buckets")
        if self.claude_users is not None and self.engine is None:
            found.append("claude")
        return tuple(found)

    #: The previous cookie key, kept for reading only during a replacement (from phase 3).
    cookie_key_previous: str | None = field(default=None, repr=False)
    #: The Onshape app's client id and secret (from phase 3); None with the development
    #: identity on, which signs in without Onshape and ignores them.
    onshape_client_id: str | None = field(default=None, repr=False)
    onshape_client_secret: str | None = field(default=None, repr=False)
    #: Onshape's addresses: its approval page, its token exchange and its interface, each a
    #: constant of onshape.py unless a setting replaces it (the tests' stand-in does).
    onshape_authorize_url: str | None = None
    onshape_token_url: str | None = None
    onshape_api_url: str | None = None
    #: A file the sign-in's calibration record is written to (PENGUIN_ONSHAPE_RECORD), given
    #: only by the calibration command (calibration.py); None, nothing recorded.
    onshape_record: Path | None = None
    #: From phase 4, for runs on one machine only: the origin of the fake Onshape's page
    #: (PENGUIN_ONSHAPE_EXTRA_ORIGIN), added to `frame-ancestors` and written into the page
    #: in Onshape's panel as one more origin that passes the rule for an Onshape host. A
    #: hosted front server given it stops at its start.
    onshape_extra_origin: str | None = None
    #: From phase 4, for runs on one machine only: the seconds between the page's batches of
    #: lines (PENGUIN_PANEL_LINES_S), written into the page; None, the page's own 2.
    panel_lines_s: float | None = None
    #: The Sentry project's DSN (PENGUIN_SENTRY_DSN); None: nothing is sent
    #: (contracts/sentry-events.md, "Settings").
    sentry_dsn: str | None = field(default=None, repr=False)
    #: Whether a DSN was given that is of neither form, with the requirement off: nothing is
    #: sent, and the sender says so once.
    sentry_dsn_refused: bool = False
    #: Whether a DSN of the hosted form is required to start (PENGUIN_SENTRY_REQUIRED `1`).
    sentry_required: bool = False
    #: Seconds the Sentry library's batcher of log lines waits (PENGUIN_SENTRY_LOG_FLUSH_S).
    sentry_log_flush_s: float = 5.0
    #: Each request type's slow threshold in seconds (PENGUIN_SENTRY_SLOW_S), every type of
    #: SENTRY_SLOW_S_DEFAULTS present.
    sentry_slow_s: dict = field(default_factory=lambda: dict(SENTRY_SLOW_S_DEFAULTS))
    #: Seconds between two summary lines of the requests (PENGUIN_SENTRY_SUMMARY_S).
    sentry_summary_s: float = 300.0

    @classmethod
    def from_environ(cls, environ=None):
        env = os.environ if environ is None else environ
        dev_identity = _flag(env, "PENGUIN_DEV_IDENTITY")
        base_url = _address(env, "PENGUIN_BASE_URL", DEFAULT_BASE_URL)
        if dev_identity:
            _not_hosted(env, base_url)
        cookie_key = _cookie_key(env, "PENGUIN_COOKIE_KEY")
        if cookie_key is None and not dev_identity:
            raise SettingError("PENGUIN_COOKIE_KEY", "the cookie key is required unless the "
                                                     "development identity is on")
        cookie_key_previous = _cookie_key(env, "PENGUIN_COOKIE_KEY_PREVIOUS")
        if cookie_key_previous is not None and cookie_key is None:
            raise SettingError("PENGUIN_COOKIE_KEY_PREVIOUS",
                               "a previous key is set without PENGUIN_COOKIE_KEY, the current "
                               "one it is replaced by")
        relay_key = _relay_key(env, "PENGUIN_RELAY_SECRET_KEY")
        if relay_key is None and not dev_identity:
            raise SettingError("PENGUIN_RELAY_SECRET_KEY", "the relay's secret key is "
                                                           "required unless the development "
                                                           "identity is on")
        relay_key_previous = _relay_key(env, "PENGUIN_RELAY_SECRET_KEY_PREVIOUS")
        if relay_key_previous is not None and relay_key is None:
            raise SettingError("PENGUIN_RELAY_SECRET_KEY_PREVIOUS",
                               "a previous key is set without PENGUIN_RELAY_SECRET_KEY, the "
                               "current one it is replaced by")
        onshape_id = onshape_secret = None
        if not dev_identity:
            # PenguinSlicer's own names only: ONSHAPE_CLIENT_ID and ONSHAPE_CLIENT_SECRET
            # carry another product's credentials on the owner's and the agents' machines.
            # Either absent: the reduced form, signing in not set up (`reductions`), never a
            # refusal to start (the owner's decision of Sat 2026-12-05).
            onshape_id = env.get(ONSHAPE_CLIENT_ID) or None
            onshape_secret = env.get(ONSHAPE_CLIENT_SECRET) or None
            if onshape_id is None or onshape_secret is None:
                onshape_id = onshape_secret = None
        version = env.get("PENGUIN_VERSION") or None
        if version is not None and not _real_version(version):
            raise SettingError("PENGUIN_VERSION", f"{version!r} is not of the form "
                                                  "YYYYMMDDTHHMMSSZ-<seven hex digits> "
                                                  "with a real date and time")
        state_dir, log_dir, r2 = _buckets(env, hosted=base_url.startswith("https://"))
        return cls(
            dev_identity=dev_identity,
            slice_url=_address(env, "PENGUIN_SLICE_URL", DEFAULT_SLICE_URL),
            state_dir=state_dir,
            log_dir=log_dir,
            r2=r2,
            behind_railway_edge=_flag(env, "PENGUIN_BEHIND_RAILWAY_EDGE"),
            claude_users=_claude_users(env, "PENGUIN_CLAUDE_USERS"),
            claude_files=_on_or_off(env, "PENGUIN_CLAUDE_FILES", unset=False),
            engine=_folder(env, "PENGUIN_ENGINE", None),
            wizard_dist=_folder(env, "PENGUIN_WIZARD_DIST", CHECKOUT / "wizard" / "dist"),
            version=version,
            base_url=base_url,
            cookie_key=cookie_key,
            groups_reread_s=_seconds_or_never(env, "PENGUIN_GROUPS_REREAD"),
            log_in_full=_groups_in_full(env, hosted=base_url.startswith("https://")),
            threads=_whole(env, "PENGUIN_FRONT_THREADS", DEFAULT_THREADS, 1, MAX_THREADS),
            stop_s=_whole(env, "PENGUIN_FRONT_STOP_S", None, 1, None),
            relay_key=relay_key,
            relay_key_previous=relay_key_previous,
            printer_messages=_on_or_off(env, "PENGUIN_PRINTER_MESSAGES"),
            connector_version_dir=_folder(env, "PENGUIN_CONNECTOR_VERSION_DIR",
                                          CHECKOUT / "front" / "connector-version"),
            connector_keys_file=_folder(env, "PENGUIN_CONNECTOR_KEYS_FILE",
                                        CHECKOUT / "delivery" / "connector-rust" / "public-keys.txt"),
            log_gather_s=_seconds(env, "PENGUIN_LOG_GATHER_S", 5.0),
            relay_held_wait_s=_seconds(env, "PENGUIN_RELAY_HELD_WAIT_S", None),
            relay_stale_after_s=_seconds(env, "PENGUIN_RELAY_STALE_AFTER_S", None),
            relay_rate_limits=_rate_limits(env, "PENGUIN_RELAY_RATE_LIMITS"),
            printer_poll_s=_seconds(env, "PENGUIN_PRINTER_POLL_S", None),
            claude_ask_s=_seconds(env, "PENGUIN_CLAUDE_ASK_S", 2.0),
            retry_first_wait_s=_seconds(env, "PENGUIN_RETRY_FIRST_WAIT_S", None),
            loop_guard_times=_whole(env, "PENGUIN_LOOP_GUARD_TIMES", None, 1, 1000),
            cookie_key_previous=cookie_key_previous,
            onshape_client_id=onshape_id,
            onshape_client_secret=onshape_secret,
            onshape_authorize_url=_url(env, "PENGUIN_ONSHAPE_AUTHORIZE_URL"),
            onshape_token_url=_url(env, "PENGUIN_ONSHAPE_TOKEN_URL"),
            onshape_api_url=_url(env, "PENGUIN_ONSHAPE_API_URL"),
            onshape_record=_folder(env, "PENGUIN_ONSHAPE_RECORD", None),
            onshape_extra_origin=_extra_origin(env, "PENGUIN_ONSHAPE_EXTRA_ORIGIN",
                                               hosted=base_url.startswith("https://")),
            panel_lines_s=_seconds(env, "PENGUIN_PANEL_LINES_S", None),
            **_sentry(env),
        )


def _extra_origin(env, name, *, hosted):
    """The fake Onshape's origin: `http://` or `https://`, a host, an optional port, nothing
    after (contracts/onshape-front-server.md, "What the front server writes into a page").
    For one machine only: a hosted front server given it stops at its start, so that no
    setting can let another site frame the hosted pages."""
    value = env.get(name) or None
    if value is None:
        return None
    if hosted:
        raise SettingError(name, "is for runs on one machine only, and this front server is "
                                 "hosted (PENGUIN_BASE_URL is https): only Onshape's own hosts "
                                 "may show its pages in a frame; unset it")
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        raise SettingError(name, f"{value!r} is not an origin such as http://127.0.0.1:8700") \
            from None
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.path \
            or parts.query or parts.fragment or "@" in parts.netloc or port == 0 \
            or value.endswith("?") or value.endswith("#") \
            or not re.fullmatch(r"https?://[A-Za-z0-9.\-\[\]:]+", value):
        raise SettingError(name, f"{value!r} is not an origin such as http://127.0.0.1:8700: "
                                 "a scheme, a host and perhaps a port, nothing after")
    return value


def _buckets(env, *, hosted):
    """(state folder, log folder, R2) of the settings. A bucket whose folder is set is that
    folder. A bucket whose folder is unset is at R2 when the front server is hosted
    (`PENGUIN_BASE_URL` https) or any R2 setting is given, and is otherwise the folder of the
    table on one machine. A bucket at R2 needs the endpoint, the credential and its bucket's
    name; the first missing one stops the start, named. A secret is never quoted."""
    state_dir = _folder(env, "PENGUIN_STATE_DIR", None)
    log_dir = _folder(env, "PENGUIN_LOG_DIR", None)
    at_r2 = hosted or any(env.get(name) for name in R2_SETTINGS)
    if not at_r2 or (state_dir is not None and log_dir is not None):
        return state_dir or DEFAULT_STATE_DIR, log_dir or DEFAULT_LOG_DIR, None
    if hosted and not env.get("PENGUIN_R2_ACCESS_KEY_ID") \
            and not env.get("PENGUIN_R2_SECRET_ACCESS_KEY"):
        # The reduced form (the owner's decision of Sat 2026-12-05): hosted with no R2
        # credential at all, both buckets in their folder form on the container's own disk,
        # which nothing outlasts a deploy or a restart of; `REDUCED_BUCKETS` says so at start.
        return state_dir or DEFAULT_STATE_DIR, log_dir or DEFAULT_LOG_DIR, None
    which = " and ".join(name for name, folder in (("the state bucket", state_dir),
                                                   ("the log bucket", log_dir))
                         if folder is None)
    why = ("the front server is hosted (PENGUIN_BASE_URL is https)" if hosted
           else "an R2 setting is given")

    def needed(name):
        value = env.get(name)
        if not value:
            unset = " and ".join(folder for folder, given in (("PENGUIN_STATE_DIR", state_dir),
                                                              ("PENGUIN_LOG_DIR", log_dir))
                                 if given is None)
            raise SettingError(name, f"is needed for {which} at R2: {why} and {unset} "
                                     "unset")
        return value

    endpoint = _address({"PENGUIN_R2_ENDPOINT": needed("PENGUIN_R2_ENDPOINT")},
                        "PENGUIN_R2_ENDPOINT", "https://<account>.r2.cloudflarestorage.com")
    key_id = needed("PENGUIN_R2_ACCESS_KEY_ID")
    if not re.fullmatch(r"[!-~]{1,256}", key_id):
        raise SettingError("PENGUIN_R2_ACCESS_KEY_ID", f"a value of {len(key_id)} characters "
                                                       "that is not printable without spaces")
    secret = needed("PENGUIN_R2_SECRET_ACCESS_KEY")
    if not re.fullmatch(r"[!-~]{1,256}", secret):
        raise SettingError("PENGUIN_R2_SECRET_ACCESS_KEY",
                           f"a value of {len(secret)} characters that is not printable "
                           "without spaces")
    names = {}
    for name, folder in (("PENGUIN_STATE_BUCKET", state_dir), ("PENGUIN_LOG_BUCKET", log_dir)):
        if folder is None:
            names[name] = needed(name)
            if not _BUCKET_NAME.fullmatch(names[name]):
                raise SettingError(name, f"{names[name]!r} is not a bucket's name: 3 to 63 "
                                         "lowercase letters, digits and hyphens")
    if names.get("PENGUIN_STATE_BUCKET") is not None and \
            names.get("PENGUIN_STATE_BUCKET") == names.get("PENGUIN_LOG_BUCKET"):
        raise SettingError("PENGUIN_LOG_BUCKET", "names the state bucket: the log bucket is "
                                                 "a bucket of its own")
    return state_dir, log_dir, R2(endpoint, key_id, secret,
                                  names.get("PENGUIN_STATE_BUCKET"),
                                  names.get("PENGUIN_LOG_BUCKET"))


#: Variables Railway gives every deployment's container (docs.railway.com/variables/reference,
#: "Railway-provided variables", read Sat 2026-12-05): any one of them present means the front
#: server runs on Railway. `RAILWAY_API_TOKEN` and `RAILWAY_TOKEN` are not among them: they are
#: a person's credentials for Railway's command line, found on machines that are not Railway.
RAILWAY_VARIABLES = ("RAILWAY_PROJECT_ID", "RAILWAY_ENVIRONMENT_ID", "RAILWAY_ENVIRONMENT_NAME",
                     "RAILWAY_SERVICE_ID", "RAILWAY_DEPLOYMENT_ID", "RAILWAY_REPLICA_ID")


def _not_hosted(env, base_url):
    """The development identity is never on in the hosted service: the start stops when the
    front server is hosted (`PENGUIN_BASE_URL` https, the code's own notion of hosted) and,
    whatever the address, on Railway (README-details.md, "The development identity")."""
    if base_url.startswith("https://"):
        raise SettingError("PENGUIN_DEV_IDENTITY",
                           "the development identity is on, and this front server is hosted "
                           "(PENGUIN_BASE_URL is https): the hosted service never signs in "
                           "the made-up user; unset PENGUIN_DEV_IDENTITY")
    found = [name for name in RAILWAY_VARIABLES if env.get(name)]
    if found:
        raise SettingError("PENGUIN_DEV_IDENTITY",
                           f"the development identity is on, and this front server runs on "
                           f"Railway ({found[0]} is set): the hosted service never signs in "
                           "the made-up user; unset PENGUIN_DEV_IDENTITY")


def _url(env, name):
    """An http or https address with a path (one of Onshape's), or None when unset."""
    value = env.get(name) or None
    if value is None:
        return None
    try:
        parts = urlsplit(value)
        parts.port  # noqa: B018 - raises for a port that is not a number
    except ValueError:
        raise SettingError(name, f"{value!r} is not an address") from None
    if parts.scheme not in ("http", "https") or not parts.hostname or "@" in parts.netloc \
            or parts.query or parts.fragment:
        raise SettingError(name, f"{value!r} is not an http or https address without a query")
    return value.rstrip("/")


def _flag(env, name):
    value = env.get(name, "")
    if value in ("", "0"):
        return False
    if value == "1":
        return True
    raise SettingError(name, f"{value!r} is neither 1 (on) nor unset (off)")


def _on_or_off(env, name, unset=True):
    """`on` or `off`, unset (or empty) meaning `unset`. Unlike `_flag`, `1` and `0` are
    refused here rather than read as a flag would read them."""
    value = env.get(name, "")
    if value == "":
        return unset
    if value in ("on", "off"):
        return value == "on"
    raise SettingError(name, f"{value!r} is neither on nor off (unset is "
                             f"{'on' if unset else 'off'})")


def _claude_users(env, name):
    """The users' ids, separated by commas; `everyone`; or None when unset or empty. An id's
    own form is not checked, since a sign-in of another kind may give another; but it holds
    no space, and it is not empty. A refusal quotes no id: they are people's."""
    value = env.get(name) or None
    if value is None or value == EVERYONE:
        return value
    ids = value.split(",")
    for number, one in enumerate(ids, start=1):
        if not one or any(c.isspace() for c in one) or one == EVERYONE:
            raise SettingError(name, f"entry {number} of {len(ids)} is not a user's id: the "
                                     "ids are separated by commas alone, with no space and "
                                     f"none empty, or the whole value is {EVERYONE}")
    return tuple(ids)


#: A relay secret key's form: 64 hexadecimal digits, which decode to 32 bytes.
_RELAY_KEY = re.compile(r"[0-9a-fA-F]{64}")


def _relay_key(env, name):
    """A relay secret key's 32 bytes, or None when unset or empty. A value of another form
    is refused without quoting it: it is a secret."""
    value = env.get(name) or None
    if value is None:
        return None
    if not _RELAY_KEY.fullmatch(value):
        raise SettingError(name, f"a value of {len(value)} characters that is not 64 "
                                 "hexadecimal digits")
    return bytes.fromhex(value)


def _cookie_key(env, name):
    """A cookie key's text, or None when unset or empty. Held to the form of the relay's keys,
    which the setup command makes (64 hexadecimal digits, 32 random bytes): a short or
    mistyped key could be guessed from one cookie. Refused without quoting it."""
    value = env.get(name) or None
    if value is not None and not _RELAY_KEY.fullmatch(value):
        raise SettingError(name, f"a value of {len(value)} characters that is not 64 "
                                 "hexadecimal digits")
    return value


def _real_version(text):
    """The version's form, and its moment a real one (no month 13, no 25 o'clock)."""
    if not is_version(text):
        return False
    try:
        datetime.strptime(text[:16], "%Y%m%dT%H%M%SZ")
    except ValueError:
        return False
    return True


def _address(env, name, default):
    """An http or https address with no path and no user: a scheme, a host and perhaps a
    port from 1 to 65535."""
    value = env.get(name) or default
    try:
        parts = urlsplit(value)
        port = parts.port  # None when no port is given
    except ValueError:  # a port that is not a number or past 65535, or a bracket not closed
        raise SettingError(name, f"{value!r} is not an address such as {default}") from None
    if parts.scheme not in ("http", "https") or not parts.hostname \
            or parts.path not in ("", "/") or parts.query or parts.fragment \
            or "@" in parts.netloc or port == 0:
        raise SettingError(name, f"{value!r} is not an address such as {default}")
    return value.rstrip("/")


def _folder(env, name, default):
    value = env.get(name)
    if not value:
        return default
    path = Path(value)
    if not path.is_absolute():
        raise SettingError(name, f"{value!r} is not an absolute path")
    return path


def _whole(env, name, default, low, high):
    value = env.get(name)
    if not value:
        return default
    if not re.fullmatch(r"[0-9]{1,9}", value) or int(value) < low or (high is not None and int(value) > high):
        bound = f"from {low} to {high}" if high is not None else f"of at least {low}"
        raise SettingError(name, f"{value!r} is not a whole number {bound}")
    return int(value)


def _seconds(env, name, default):
    """A number of seconds above zero, with at most three decimals (`0.05`, `40`): the
    intervals a joined run on one machine shortens."""
    value = env.get(name)
    if not value:
        return default
    if not re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,3})?", value) or float(value) <= 0:
        raise SettingError(name, f"{value!r} is not a number of seconds above zero, such as 0.5")
    return float(value)


def _rate_limits(env, name):
    """`syncs_per_minute=6000,status_per_minute=6000`: each a count a minute of the relay's,
    named once, from 1 to 1,000,000."""
    value = env.get(name)
    if not value:
        return {}
    limits = {}
    for part in value.split(","):
        found = re.fullmatch(r"([a-z][a-z_]*_per_minute)=([0-9]{1,7})", part)
        if not found or not 1 <= int(found.group(2)) <= 1_000_000 or found.group(1) in limits:
            raise SettingError(name, f"{part!r} is not one count a minute of the relay's, such "
                                     "as syncs_per_minute=6000, named once, from 1 to 1000000")
        limits[found.group(1)] = int(found.group(2))
    return limits


#: The request types of the slow lines and their thresholds in seconds by default
#: (contracts/sentry-events.md, "Request types"), in the contract's order.
SENTRY_SLOW_S_DEFAULTS = {"page": 1.0, "entry": 2.0, "transfer": 10.0, "stream_first": 2.0,
                          "connector": 1.0, "connector_fetch": 30.0, "call": 2.0, "store": 10.0,
                          "onshape": 5.0}
#: The DSN's two forms: hosted (https, no port) and on loopback (http, a port), for a test's
#: receiver. The key is 32 lowercase hexadecimal digits, the project a number.
_DSN_HOSTED = re.compile(r"https://[0-9a-f]{32}@([A-Za-z0-9.-]+)/[0-9]{1,20}")
_DSN_LOOPBACK = re.compile(r"http://[0-9a-f]{32}@(127(?:\.[0-9]{1,3}){3}|localhost|\[::1\])"
                           r":([0-9]{1,5})/[0-9]{1,20}")


def dsn_form(value):
    """`hosted`, `loopback` or None: which of the DSN's forms `value` takes."""
    hosted = _DSN_HOSTED.fullmatch(value)
    if hosted:
        host = hosted.group(1).lower()
        loopback = host == "localhost" or host.endswith(".localhost") \
            or re.fullmatch(r"127(\.[0-9]{1,3}){3}", host)
        return None if loopback else "hosted"
    found = _DSN_LOOPBACK.fullmatch(value)
    if found and 1 <= int(found.group(2)) <= 65535:
        return "loopback"
    return None


def _sentry(env):
    """Sentry's settings, as Settings' fields. A DSN is a secret: never quoted."""
    required = env.get("PENGUIN_SENTRY_REQUIRED", "")
    if required not in ("", "0", "1"):
        raise SettingError("PENGUIN_SENTRY_REQUIRED", f"{required!r} is neither 1 (a DSN is "
                                                      "required) nor 0 or unset (not required)")
    dsn = env.get("PENGUIN_SENTRY_DSN") or None
    form = None if dsn is None else dsn_form(dsn)
    if required == "1" and form != "hosted":
        raise SettingError("PENGUIN_SENTRY_DSN",
                           "PENGUIN_SENTRY_REQUIRED is 1, and the DSN is "
                           + ("not given" if dsn is None else
                              f"a value of {len(dsn)} characters not of the form "
                              "https://<32 hexadecimal digits>@<host that is not loopback>/"
                              "<project number>"))
    return {"sentry_dsn": dsn if form else None,
            "sentry_dsn_refused": dsn is not None and form is None,
            "sentry_required": required == "1",
            "sentry_log_flush_s": _seconds_at_most(env, "PENGUIN_SENTRY_LOG_FLUSH_S", 5.0, 60),
            "sentry_slow_s": _slow_thresholds(env, "PENGUIN_SENTRY_SLOW_S"),
            "sentry_summary_s": _seconds_at_most(env, "PENGUIN_SENTRY_SUMMARY_S", 300.0, 3600)}


def _seconds_at_most(env, name, default, most):
    """`_seconds`, at most `most`."""
    value = _seconds(env, name, default)
    if value > most:
        raise SettingError(name, f"{env[name]!r} is more than {most} seconds")
    return value


def _slow_thresholds(env, name):
    """`page=1.5,onshape=8`: each request type named once with its seconds above zero; a type
    left out keeps its threshold by default."""
    thresholds = dict(SENTRY_SLOW_S_DEFAULTS)
    value = env.get(name)
    if not value:
        return thresholds
    named = set()
    for part in value.split(","):
        found = re.fullmatch(r"([a-z_]+)=([0-9]{1,6}(?:\.[0-9]{1,3})?)", part)
        if not found or found.group(1) not in thresholds or found.group(1) in named \
                or float(found.group(2)) <= 0:
            raise SettingError(name, f"{part!r} is not one request type with its seconds above "
                                     f"zero, such as page=1.5, named once; the types are "
                                     f"{', '.join(SENTRY_SLOW_S_DEFAULTS)}")
        named.add(found.group(1))
        thresholds[found.group(1)] = float(found.group(2))
    return thresholds


def _groups_in_full(env, *, hosted):
    """The Onshape groups whose record the log keeps in full, by id, separated by commas. Unset,
    none of them when hosted; on one machine, whose log is its user's own, None: every line
    whole."""
    value = env.get("PENGUIN_LOG_IN_FULL")
    if not value:
        return () if hosted or value == "" else None
    groups = tuple(one.strip() for one in value.split(","))
    for one in groups:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", one):
            raise SettingError("PENGUIN_LOG_IN_FULL", f"{one!r} is not the id of an Onshape group")
    return groups


def _seconds_or_never(env, name):
    value = env.get(name, "never") or "never"
    if value == "never":
        return None
    return _whole({name: value}, name, None, 1, None)
