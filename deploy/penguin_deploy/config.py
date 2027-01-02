"""The settings file (`deploy/settings.toml`) read and checked, and what it asks of the hosted
environment: the services' settings and variables, the buckets, the domain.

PenguinSlicer has one hosted environment, the Railway project's `production` (the owner's
decision of Sat 2026-12-05: no staging environment). Every name the commands act on comes
from here, and only these names pass the `guard_*` functions: one project, one environment,
two services, two buckets (and the R2 calibration run's own throwaway buckets), one zone and
two DNS records, the zone and the records constants of this module. A command given anything
else stops before it reaches Railway or Cloudflare."""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

SETTINGS = Path(__file__).resolve().parents[1] / "settings.toml"
REPOSITORY = Path(__file__).resolve().parents[2]
#: The only names the commands touch (docs/specs/2026-12-05-phase-3-hosting-design.md,
#: "Where it runs"). A settings file naming another is refused.
SERVICES = ("penguinslicer-slice", "penguinslicer-front")
ENVIRONMENT = "production"
PROJECT_ID = "5efcca6a-ec51-449a-8bd2-e5d42569d74f"
BUCKET_PREFIX = "penguinslicer-"
#: Buckets the commands never touch whatever the file says (a trial is watching it).
UNTOUCHABLE_BUCKETS = ("penguinslicer-trial-1206",)
#: The connector bucket: a constant here, which the settings file may only repeat. The front
#: server's command for it refuses any other (penguin_front/connector_bucket.py).
CONNECTOR_BUCKET = "penguinslicer-connector"
#: The DNS zone and the hosted address's name: constants here, never taken from the settings
#: file, which may only repeat them (the security review's F1: a name taken from the file it
#: guards let one mistaken line overwrite another site of the zone).
ZONE = "popcornpenguins.com"
HOST = "penguinslicer.popcornpenguins.com"
ADDRESS = f"https://{HOST}"
#: The only DNS records the setup command touches: the hosted address's CNAME and the TXT
#: that verifies it for Railway.
DNS_NAMES = (HOST, f"_railway-verify.{HOST}")
#: Variable names no service of PenguinSlicer's may be given from the settings file: the
#: development identity (never on when hosted), and the names that carry another product's
#: Onshape credentials in the owner's shells and the agents' containers (PenguinSlicer's are
#: PENGUIN_ONSHAPE_CLIENT_ID and PENGUIN_ONSHAPE_CLIENT_SECRET).
REFUSED_VARIABLES = ("PENGUIN_DEV_IDENTITY", "ONSHAPE_CLIENT_ID", "ONSHAPE_CLIENT_SECRET")
#: The variable each service carries for its build: the full commit being built (set by the
#: deploy command before the upload, read by its image's build for the version).
RELEASE_VARIABLE = "PENGUIN_RELEASE_COMMIT"
#: The record of the full commit each service runs: written by the deploy command only once
#: Railway reports that commit's deploy succeeded, so a deploy cut short, refused or failed
#: leaves the record at what still runs, and the next deploy deploys that service again (the
#: deploys review's finding 2).
DEPLOYED_VARIABLE = "PENGUIN_DEPLOYED_COMMIT"
#: The Sentry project's DSN on each service marked `sentry_dsn = true`: written by the setup
#: command from Sentry's interface, never from the settings file, never printed.
SENTRY_DSN_VARIABLE = "PENGUIN_SENTRY_DSN"
#: "1": the service refuses to start without a DSN of the hosted form; "0" in the off state.
SENTRY_REQUIRED_VARIABLE = "PENGUIN_SENTRY_REQUIRED"
#: Given as a private variable's value, it has the setup command remove the variable at the host, where
#: one not given is left as it is.
NOBODY = "none"
#: The one Sentry project of PenguinSlicer's, and the prefix of every slug the Sentry commands
#: may create, change or delete: the organisation also holds the statbotics mirror's projects.
SENTRY_PROJECT = "penguinslicer"
SENTRY_SLUG_PREFIX = "penguinslicer"
#: A DSN anywhere in the settings file is refused: the repository is public.
_DSN_SHAPE = re.compile(r"[a-z]+://[0-9a-f]{32}(:[0-9a-f]{32})?@", re.IGNORECASE)


class Refused(Exception):
    """A name, setting or argument the commands will not act on; the message says which."""


class MissingSecret(Exception):
    """A secret is absent from the environment the command runs in: `names` lists each."""

    def __init__(self, names):
        self.names = list(names)
        super().__init__("missing: " + ", ".join(self.names))


def guard_service(name):
    if name not in SERVICES:
        raise Refused(f"the service {name!r} is not PenguinSlicer's: only "
                      f"{' and '.join(SERVICES)} are touched")
    return name


def guard_environment(name):
    if name != ENVIRONMENT:
        raise Refused(f"the environment {name!r} is not PenguinSlicer's: everything of "
                      f"PenguinSlicer's at Railway is in {ENVIRONMENT!r}")
    return name


def guard_project(project_id):
    if project_id != PROJECT_ID:
        raise Refused(f"the project {project_id!r} is not the Railway project "
                      "\"Popcorn Penguins\"")
    return project_id


def guard_bucket(name):
    if not name.startswith(BUCKET_PREFIX) or name in UNTOUCHABLE_BUCKETS:
        raise Refused(f"the bucket {name!r} is not one the commands may touch")
    return name


#: The R2 calibration run's own throwaway buckets: the only buckets a command deletes.
CALIBRATION_BUCKET_PREFIX = "penguinslicer-calibration-"
_CALIBRATION_BUCKET = re.compile(re.escape(CALIBRATION_BUCKET_PREFIX) + r"[0-9a-f]{8}")


def guard_calibration_bucket(name):
    """Only a bucket the R2 calibration run makes for itself, `penguinslicer-calibration-`
    and eight hexadecimal digits: never the state bucket or the log bucket."""
    if not _CALIBRATION_BUCKET.fullmatch(name):
        raise Refused(f"the bucket {name!r} is not one of the R2 calibration run's own")
    return guard_bucket(name)


def guard_sentry_slug(slug):
    """Only a Sentry slug or name of PenguinSlicer's (`penguinslicer...`) is created, changed or
    deleted: the mirror's projects, workflow and monitors are read at most."""
    if not isinstance(slug, str) or not slug.startswith(SENTRY_SLUG_PREFIX):
        raise Refused(f"the Sentry item {slug!r} is not PenguinSlicer's: only slugs beginning "
                      f"{SENTRY_SLUG_PREFIX!r} are created, changed or deleted")
    return slug


def guard_zone(zone):
    if zone != ZONE:
        raise Refused(f"the DNS zone {zone!r} is not PenguinSlicer's: only {ZONE} is touched")
    return zone


def guard_dns_name(name):
    """Only the hosted address's name and its `_railway-verify.` name (`DNS_NAMES`)."""
    if name not in DNS_NAMES:
        raise Refused(f"the DNS record {name!r} is not one of PenguinSlicer's")
    return name


@dataclass(frozen=True)
class Service:
    name: str
    order: int
    dockerfile: str
    folders: tuple
    public: bool
    health_path: str
    health_timeout_s: int
    draining_s: int
    variables: dict
    owner_secrets: dict = field(default_factory=dict)
    private_variables: dict = field(default_factory=dict)
    made_keys: dict = field(default_factory=dict)
    sentry_dsn: bool = False


@dataclass(frozen=True)
class SentrySettings:
    """`[sentry]`: the organisation's slug and the interface's host, empty in the repository
    and filled where the commands run, and the project, always `penguinslicer`."""
    org: str
    host: str
    project: str

    def resolved(self, environ, ask=None):
        """These settings with an empty organisation or host found where the commands run,
        so that nothing identifying is committed: from `SENTRY_ORG` and `SENTRY_HOST` when
        set, else from what `SENTRY_AUTH_TOKEN` names (`token_names`), else, when `ask` is
        given and either is still missing, from `ask()`: `(slug, host)` of the one
        organisation Sentry lists for the token (`sentry.organisation_of`), which raises when
        there is not exactly one. A value of the wrong form is not taken, and stays missing."""
        named = token_names(environ.get(SENTRY_TOKEN_VARIABLE))
        org = self.org or _taken(environ.get(SENTRY_ORG_VARIABLE), _ORG) or \
            _taken(named.get("org"), _ORG)
        host = self.host or _taken(environ.get(SENTRY_HOST_VARIABLE), _HOST) or \
            _taken(named.get("host"), _HOST)
        if ask is not None and not (org and host):
            listed_org, listed_host = ask()
            org, host = org or listed_org, host or listed_host
        return SentrySettings(org or "", host or "", self.project)

    @staticmethod
    def takes(org, host):
        """Whether `org` is of an organisation's slug's form and `host` of the host's."""
        return bool(_taken(org, _ORG) and _taken(host, _HOST))

    def missing(self):
        return [f"{name} (empty under [sentry] in deploy/settings.toml, {variable} not set, "
                f"and not named by {SENTRY_TOKEN_VARIABLE})"
                for name, variable in (("org", SENTRY_ORG_VARIABLE),
                                       ("host", SENTRY_HOST_VARIABLE))
                if not getattr(self, name)]


SENTRY_TOKEN_VARIABLE = "SENTRY_AUTH_TOKEN"
SENTRY_ORG_VARIABLE = "SENTRY_ORG"
SENTRY_HOST_VARIABLE = "SENTRY_HOST"


def token_names(token):
    """What an organisation's token names: `{"org", "host"}`, each absent when not named.

    An organisation token's form is BELIEVED, never tried against a real one:
    `sntrys_<payload>_<secret>`, its payload base64 of JSON holding `org` (the organisation's
    slug), `url` and `region_url` (the interface's host, the region's preferred). A user's
    token (`sntryu_`) names nothing: SEEN on Wed 2026-12-16; the commands then ask Sentry
    which organisations it can see (`sentry.organisation_of`). Never raises, and never gives
    anything of the token's secret part."""
    import base64
    import json

    if not isinstance(token, str) or not token.startswith("sntrys_"):
        return {}
    payload = token[len("sntrys_"):].rsplit("_", 1)[0]
    try:
        data = json.loads(base64.b64decode(payload + "=" * (-len(payload) % 4)))
    except (ValueError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}
    named = {}
    if isinstance(data.get("org"), str):
        named["org"] = data["org"]
    for key in ("region_url", "url"):
        if isinstance(data.get(key), str) and data[key]:
            named["host"] = data[key].rstrip("/")
            break
    return named


def _taken(value, form):
    return value if isinstance(value, str) and form.fullmatch(value) else None


@dataclass(frozen=True)
class Environment:
    name: str
    address: str
    state_bucket: str
    log_bucket: str
    connector_bucket: str


@dataclass(frozen=True)
class Settings:
    project_id: str
    project_name: str
    region: str
    restart_policy: str
    restart_retries: int
    zone: str
    r2_endpoint: str
    environment: Environment
    services: dict
    buckets: dict
    sentry: SentrySettings = SentrySettings("", "", SENTRY_PROJECT)

    def ordered_services(self):
        return sorted(self.services.values(), key=lambda s: s.order)

    def r2_endpoint_for(self, account):
        return self.r2_endpoint.format(account=account)

    def variables(self, service, account):
        """The non-secret variables `service` holds, every placeholder filled, Railway's own
        variables for the Dockerfile and the draining time among them."""
        env = self.environment
        fill = {"address": env.address, "state_bucket": env.state_bucket,
                "log_bucket": env.log_bucket, "r2_endpoint": self.r2_endpoint_for(account)}
        values = {name: value.format(**fill)
                  for name, value in self.services[service].variables.items()}
        values["RAILWAY_DOCKERFILE_PATH"] = self.services[service].dockerfile
        values["RAILWAY_DEPLOYMENT_DRAINING_SECONDS"] = str(self.services[service].draining_s)
        return values

    def owner_secrets(self, service):
        """{variable at Railway: variable the owner's secret arrives in}."""
        return dict(self.services[service].owner_secrets)

    def private_variables(self, service):
        """{variable at Railway: variable its value arrives in}: no secrets, but values that
        identify people, so never in the settings file and never printed."""
        return dict(self.services[service].private_variables)

    def service_of(self, path):
        """The services whose image a changed file (a path from the repository's root)
        belongs to."""
        return [s.name for s in self.ordered_services()
                if any(path == f or (f.endswith("/") and path.startswith(f)) for f in s.folders)]


_NAME = re.compile(r"[A-Z][A-Z0-9_]*")
_BUCKET = re.compile(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]")


def load(path=SETTINGS):
    """The settings file, checked: the environment, every service and every bucket one of
    PenguinSlicer's, every variable name of the plain form."""
    text = Path(path).read_text()
    if _DSN_SHAPE.search(text):
        raise Refused("the settings file holds a value of a DSN's form: a DSN is written to "
                      "Railway by the setup command, never to the public repository")
    raw = tomllib.loads(text)
    rail, cloud, env = raw["railway"], raw["cloudflare"], raw["environment"]
    sentry = _sentry(raw.get("sentry"))
    guard_project(rail["project_id"])
    guard_environment(env["name"])
    for bucket in (env["state_bucket"], env["log_bucket"]):
        guard_bucket(bucket)
        if not _BUCKET.fullmatch(bucket):
            raise Refused(f"the bucket name {bucket!r} is not of R2's form")
    if env["state_bucket"] == env["log_bucket"]:
        raise Refused("the state bucket and the log bucket must differ")
    if env["connector_bucket"] != CONNECTOR_BUCKET:
        raise Refused(f"the connector bucket {env['connector_bucket']!r} is not PenguinSlicer's: "
                      f"the settings file may only name {CONNECTOR_BUCKET}")
    guard_zone(cloud["zone"])
    if env["address"] != ADDRESS:
        raise Refused(f"the address {env['address']!r} is not PenguinSlicer's: the settings "
                      f"file may only name {ADDRESS}")
    environment = Environment(env["name"], env["address"], env["state_bucket"],
                              env["log_bucket"], env["connector_bucket"])
    services = {}
    for name, svc in raw["services"].items():
        guard_service(name)
        for table in ("variables", "owner_secrets", "private_variables", "made_keys"):
            for variable in svc.get(table, {}):
                if not _NAME.fullmatch(variable) or variable.startswith("RAILWAY_"):
                    raise Refused(f"{name}: the variable name {variable!r} is refused")
                if variable in REFUSED_VARIABLES:
                    raise Refused(f"{name}: {variable} is never set from the settings file "
                                  "(the development identity is never on when hosted; "
                                  "ONSHAPE_CLIENT_* are another product's names)")
        if svc["public"] and name != "penguinslicer-front":
            raise Refused(f"{name}: only the front service may have a public domain")
        _sentry_of_service(name, svc)
        services[name] = Service(
            name=name, order=svc["order"], dockerfile=svc["dockerfile"],
            folders=tuple(svc["folders"]), public=svc["public"],
            health_path=svc["health_path"], health_timeout_s=svc["health_timeout_s"],
            draining_s=svc["draining_s"], variables=dict(svc.get("variables", {})),
            owner_secrets=dict(svc.get("owner_secrets", {})),
            private_variables=dict(svc.get("private_variables", {})),
            made_keys=dict(svc.get("made_keys", {})), sentry_dsn=svc["sentry_dsn"])
    if set(services) != set(SERVICES):
        raise Refused("the settings file must name exactly the services " + " and ".join(SERVICES))
    front = services["penguinslicer-front"]
    if front.variables.get("PENGUIN_BEHIND_RAILWAY_EDGE") != "1":
        # Without it every stranger counts as one address (the spec, "Cloudflare").
        raise Refused("penguinslicer-front: PENGUIN_BEHIND_RAILWAY_EDGE must be \"1\"")
    return Settings(project_id=rail["project_id"], project_name=rail["project_name"],
                    region=rail["region"], restart_policy=rail["restart_policy"],
                    restart_retries=rail["restart_retries"], zone=cloud["zone"],
                    r2_endpoint=cloud["r2_endpoint"], environment=environment,
                    services=services, buckets=dict(raw["buckets"]), sentry=sentry)


_ORG = re.compile(r"[a-z0-9][a-z0-9_-]{0,49}")
_HOST = re.compile(r"https://[a-z0-9]([a-z0-9.-]*[a-z0-9])?(:[0-9]{1,5})?")


def _sentry(table):
    """`[sentry]`: exactly `org`, `host` and `project`; the project `penguinslicer`; the
    organisation a slug and the host an `https` address with no path, or either empty."""
    if not isinstance(table, dict) or set(table) != {"org", "host", "project"}:
        raise Refused("the settings file's [sentry] must hold exactly org, host and project")
    if table["project"] != SENTRY_PROJECT:
        raise Refused(f"[sentry] project must be {SENTRY_PROJECT!r}: the Sentry commands act on "
                      "PenguinSlicer's one project")
    org, host = table["org"], table["host"]
    if not isinstance(org, str) or (org and not _ORG.fullmatch(org)):
        raise Refused("[sentry] org is not an organisation's slug")
    if not isinstance(host, str) or (host and not _HOST.fullmatch(host)):
        raise Refused("[sentry] host must be an https address with no path, such as Sentry's "
                      "own")
    return SentrySettings(org, host, table["project"])


def _sentry_of_service(name, svc):
    """`sentry_dsn` true or false; the requirement "0" or "1", and "1" only with a DSN; the
    DSN itself never in the file."""
    if not isinstance(svc.get("sentry_dsn"), bool):
        raise Refused(f"{name}: sentry_dsn must be true or false")
    variables = svc.get("variables", {})
    if SENTRY_DSN_VARIABLE in variables:
        raise Refused(f"{name}: {SENTRY_DSN_VARIABLE} is never in the settings file; the setup "
                      "command writes it from Sentry")
    required = variables.get(SENTRY_REQUIRED_VARIABLE, "0")
    if required not in ("0", "1"):
        raise Refused(f"{name}: {SENTRY_REQUIRED_VARIABLE} must be \"0\" or \"1\"")
    if required == "1" and not svc["sentry_dsn"]:
        raise Refused(f"{name}: sentry_dsn = false with {SENTRY_REQUIRED_VARIABLE} \"1\" would "
                      "refuse every start; the off state is \"0\"")
