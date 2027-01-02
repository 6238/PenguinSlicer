"""What the deploy command's Sentry commands share: the client of Sentry's interface, the DSN,
the replacement of secrets and addresses in every printed or sent string, and Pacific times.

Sentry's interface is `<host>/api/0/` of the organisation `[sentry] org` (deploy/settings.toml),
reached with `SENTRY_AUTH_TOKEN`, which only the commands in `deploy/` read: never printed (each
line a command prints passes `Redactor`, which writes `[removed]` in its place and the DSN's),
never sent anywhere but Sentry. Every call has a timeout. Standard library only.

The forms of Sentry's answers are those the statbotics mirror's setup was seen to read (its
`sentry_setup.py`, Mon 2026-12-14 and Tue 2026-12-15); FakeSentry (tests/fakes.py) marks each
SEEN or BELIEVED.
"""

import ipaddress
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import NamedTuple
from zoneinfo import ZoneInfo

from . import config

USER_AGENT = "penguinslicer-deploy/1"
TIMEOUT_S = 30
TOKEN_VARIABLE = config.SENTRY_TOKEN_VARIABLE
PACIFIC = ZoneInfo("America/Los_Angeles")
#: The free plan's errors a month, shared by every project of the organisation, and its log
#: bytes (the design's details, "Fitting the free plan").
MONTHLY_ERRORS = 5000
MONTHLY_LOG_BYTES = 5 * 1000 ** 3
#: The month's use past which the deploy's last line warns.
MONTH_WARNING = 2500


class SentryApi:
    """Sentry's interface: `call` answers `(status, body)`, the body parsed when it is JSON; a
    status is never raised. Nothing answering gives `(None, reason)`. `opener` is
    `urllib.request.urlopen`, looked up at each call (the suite's guard replaces it), unless
    one is given (FakeSentry in the tests)."""

    def __init__(self, host, token, *, opener=None, timeout_s=TIMEOUT_S):
        self.host = host.rstrip("/")
        self.base = self.host + "/api/0/"
        self.token = token
        self._opener = opener
        self.timeout_s = timeout_s

    def call(self, method, path, body=None, query=None):
        url = self.base + path + ("?" + urllib.parse.urlencode(query, doseq=True) if query else "")
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}", "Accept": "application/json",
            "Content-Type": "application/json", "User-Agent": USER_AGENT})
        return answer_of(self._opener or urllib.request.urlopen, request, self.timeout_s)


def answer_of(opener, request, timeout_s):
    """`(status, body)` of one request; `(None, reason)` when nothing answered."""
    try:
        with opener(request, timeout=timeout_s) as answer:
            status, headers, raw = answer.status, answer.headers, answer.read()
    except urllib.error.HTTPError as exc:
        status, headers, raw = exc.code, exc.headers, exc.read()
    except (urllib.error.URLError, OSError, ValueError) as exc:
        return None, f"{type(exc).__name__}: {getattr(exc, 'reason', exc)}"
    kind = (headers.get("content-type") if headers else "") or ""
    if raw and "json" in kind:
        try:
            return status, json.loads(raw)
        except ValueError:
            pass
    return status, raw.decode("utf-8", "replace")[:300]


def detail(status, body):
    """Sentry's reason for a refusal, short: its `detail`, else its fields' errors."""
    if isinstance(body, dict) and "detail" in body:
        text = str(body["detail"])
    elif isinstance(body, dict):
        text = "; ".join(f"{k}: {v}" for k, v in body.items())
    else:
        text = str(body).strip() or "no reason given"
    return f"{status if status is not None else 'nothing answered'}: {text[:200]}"


class Dsn(NamedTuple):
    raw: str
    scheme: str
    key: str
    host: str
    project: str

    @property
    def envelope_url(self):
        return f"{self.scheme}://{self.host}/api/{self.project}/envelope/"


_DSN = re.compile(r"(https?)://([0-9a-f]{32})@([A-Za-z0-9.-]+(?::[0-9]{1,5})?)/([0-9]+)")


def parse_dsn(text):
    """The DSN's parts, or None when `text` is not of the form `scheme://<32 hex>@host/<digits>`."""
    match = _DSN.fullmatch(text or "")
    if not match:
        return None
    return Dsn(text, *match.groups())


def newest_active_key(keys):
    """The newest active client key of a project's keys, as the setup command writes it (after
    `sentry-setup --new-key`, the new one), or None."""
    active = [k for k in keys or [] if isinstance(k, dict) and k.get("isActive")]
    return max(active, key=lambda k: str(k.get("dateCreated") or "")) if active else None


def key_dsn(key):
    """A client key's DSN (SEEN at the mirror: `key["dsn"]["public"]`)."""
    return ((key or {}).get("dsn") or {}).get("public")


# The replacement.

# The address rule, the same in the three senders and held by the shared table
# contracts/examples/sentry-addresses.json: an IPv4 address is four dotted numbers up to 255
# that are not part of a longer dotted run of numbers (a letter or a full stop beside it does
# not save it); an IPv6 address is a valid one, its zone with it, standing apart from words.
ADDRESS = "[address]"
_IPV4 = re.compile(r"(?<![0-9])(?<![0-9]\.)(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9])(?!\.[0-9])")
_IPV6 = re.compile(r"(?<![\w:])[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?:\.[0-9]{1,3}){0,3}"
                   r"(?:%[0-9A-Za-z_-]+)?(?![\w:])")


def replace_addresses(text):
    """(`text` with every IPv6 and then every IPv4 address by [address], how many)."""
    count = 0

    def six(match):
        nonlocal count
        candidate = match.group(0)
        bare = candidate.split("%")[0]
        if not re.search(r"[0-9A-Fa-f]", bare):
            return candidate
        try:
            ipaddress.IPv6Address(bare)
        except ValueError:
            return candidate
        count += 1
        return ADDRESS

    def four(match):
        nonlocal count
        if any(int(part) > 255 for part in match.group(0).split(".")):
            return match.group(0)
        count += 1
        return ADDRESS

    if ":" in text:
        text = _IPV6.sub(six, text)
    return _IPV4.sub(four, text), count


SHORTEST = 8


class Redactor:
    """Replaces, in every string, each secret value it holds by `[removed]` (a DSN also by its
    key alone) and anything shaped like an IPv4 or IPv6 address by `[address]`. Counts each
    replacement in `replaced`."""

    def __init__(self, values=()):
        self.values = []
        self.replaced = 0
        for value in values:
            self.add(value)

    def add(self, value):
        # A value shorter than `SHORTEST` is no credential (every token, key and DSN is far
        # longer), and replacing it would blank ordinary words.
        if not value or not isinstance(value, str) or len(value) < SHORTEST:
            return
        dsn = parse_dsn(value)
        for each in (value, dsn.key if dsn else None):
            if each and each not in self.values:
                self.values.append(each)
        self.values.sort(key=len, reverse=True)

    def text(self, text):
        text = str(text)
        for value in self.values:
            if value in text:
                self.replaced += text.count(value)
                text = text.replace(value, "[removed]")
        text, found = replace_addresses(text)
        self.replaced += found
        return text

    def walk(self, value):
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, dict):
            return {self.text(k): self.walk(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [self.walk(v) for v in value]
        return value


def secrets_in(environ, settings):
    """The secrets the deploy command holds: the Sentry token, Railway's, Cloudflare's and
    GitHub's, the Cloudflare account's id, and each of the owner's values and of the private
    variables the settings file names, but the word for nobody, which is no secret."""
    names = [TOKEN_VARIABLE, "RAILWAY_API_TOKEN", "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN",
             "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID", "GH_TOKEN"]
    names += [source for service in settings.ordered_services()
              for source in [*settings.owner_secrets(service.name).values(),
                             *settings.private_variables(service.name).values()]]
    return [environ[name] for name in names if environ.get(name) not in (None, "", config.NOBODY)]


# Times.

def moment(value):
    """A Sentry time (ISO text, or seconds since the epoch) as an aware datetime in UTC."""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, timezone.utc)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(timezone.utc)


def pacific(value):
    """`Tue 12-16 14:05 PT`: the weekday and the date with every time, in Pacific time."""
    return moment(value).astimezone(PACIFIC).strftime("%a %m-%d %H:%M PT")


#: Where the organisations a token can see are asked when nothing else gives the organisation
#: and its host (`organisation_of`).
DEFAULT_HOST = "https://sentry.io"


class OrganisationUnknown(Exception):
    """Sentry did not list exactly one organisation for the token, or could not be asked; the
    message says how many, and that SENTRY_ORG and SENTRY_HOST settle it."""


def organisation_of(token, *, opener=None):
    """`(slug, host)` of the one organisation `token` can see, asked once at `DEFAULT_HOST`
    (SEEN for a user's token on Wed 2026-12-16: a list, each entry with `slug` and
    `links.regionUrl`). Raises `OrganisationUnknown` for none, several, an entry of another
    form, or a call that failed; only for several are the slugs named."""
    settle = (f"; {config.SENTRY_ORG_VARIABLE} and {config.SENTRY_HOST_VARIABLE} settle it "
              "(docs/guides/hosting.md)")
    status, body = SentryApi(DEFAULT_HOST, token, opener=opener).call("GET", "organizations/")
    if status != 200 or not isinstance(body, list):
        raise OrganisationUnknown(f"Sentry did not list the organisations {TOKEN_VARIABLE} "
                                  f"can see ({detail(status, body)}){settle}")
    if len(body) != 1:
        slugs = "" if len(body) < 2 else " (" + ", ".join(
            str(entry.get("slug")) if isinstance(entry, dict) else "?" for entry in body) + ")"
        raise OrganisationUnknown(f"Sentry lists {len(body)} organisations for "
                                  f"{TOKEN_VARIABLE}{slugs}{settle}")
    entry = body[0] if isinstance(body[0], dict) else {}
    links = entry.get("links") if isinstance(entry.get("links"), dict) else {}
    slug, host = entry.get("slug"), links.get("regionUrl")
    host = host.rstrip("/") if isinstance(host, str) else host
    if not config.SentrySettings.takes(slug, host):
        raise OrganisationUnknown(f"Sentry lists 1 organisation for {TOKEN_VARIABLE}, "
                                  f"without its slug or its host in the form expected{settle}")
    return slug, host


def project_of(api, sentry_settings):
    """PenguinSlicer's project as Sentry answers it, or None when it does not exist; raises
    `SentryRefused` for any other answer."""
    status, body = api.call("GET", f"projects/{sentry_settings.org}/{sentry_settings.project}/")
    if status == 404:
        return None
    if status != 200 or not isinstance(body, dict):
        raise SentryRefused(f"reading the project {sentry_settings.project} answered "
                            f"{detail(status, body)}")
    return body


def read_dsn(api, sentry_settings):
    """The DSN of PenguinSlicer's project (its newest active key's), or raises `SentryRefused`."""
    config.guard_sentry_slug(sentry_settings.project)
    if project_of(api, sentry_settings) is None:
        raise SentryRefused(f"the project {sentry_settings.project} does not exist (make -C "
                            "deploy sentry-setup makes it)")
    status, keys = api.call("GET", f"projects/{sentry_settings.org}/{sentry_settings.project}/keys/")
    if status != 200 or not isinstance(keys, list):
        raise SentryRefused(f"reading the project's keys answered {detail(status, keys)}")
    dsn = key_dsn(newest_active_key(keys))
    if not parse_dsn(dsn):
        raise SentryRefused("the project has no active client key with a DSN")
    return dsn


class SentryRefused(Exception):
    """Sentry refused, failed or answered in a form not expected; the message is plain and
    holds no secret."""
