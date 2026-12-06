"""The settings file (`deploy/settings.toml`) read and checked, and what it asks of one
environment: the services' settings and variables, the buckets, the domain.

Every name the commands act on comes from here, and only these names pass `guard`: one
project, two environments, two services. A command given anything else stops before it
reaches Railway or Cloudflare."""

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

SETTINGS = Path(__file__).resolve().parents[1] / "settings.toml"
REPOSITORY = Path(__file__).resolve().parents[2]
#: The only names the commands touch (docs/specs/2026-12-05-phase-3-hosting-design.md,
#: "Where it runs"). A settings file naming another is refused.
SERVICES = ("penguinslicer-slice", "penguinslicer-front")
ENVIRONMENTS = ("staging", "production")
PROJECT_ID = "5efcca6a-ec51-449a-8bd2-e5d42569d74f"
BUCKET_PREFIX = "penguinslicer-"
#: Buckets the commands never touch whatever the file says (a trial is watching it).
UNTOUCHABLE_BUCKETS = ("penguinslicer-trial-1206",)
#: The variable each service carries: the full commit it runs (set by the deploy command,
#: read by its image's build for the version).
RELEASE_VARIABLE = "PENGUIN_RELEASE_COMMIT"
#: On the front service of the environment a commit must pass first: the last commit whose
#: deploy check passed there.
PASSED_VARIABLE = "PENGUIN_PASSED_COMMIT"


class Refused(Exception):
    """A name, setting or argument the commands will not act on; the message says which."""


class MissingSecret(Exception):
    """A secret the owner makes is absent from the environment: `names` lists each."""

    def __init__(self, names):
        self.names = list(names)
        super().__init__("missing: " + ", ".join(self.names))


def guard_service(name):
    if name not in SERVICES:
        raise Refused(f"the service {name!r} is not PenguinSlicer's: only "
                      f"{' and '.join(SERVICES)} are touched")
    return name


def guard_environment(name):
    if name not in ENVIRONMENTS:
        raise Refused(f"the environment {name!r} is not one of {', '.join(ENVIRONMENTS)}")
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


def guard_dns_name(name, zone, addresses):
    """Only the hosted addresses' names and their `_railway-verify.` names."""
    allowed = set()
    for address in addresses:
        host = address.split("://", 1)[1]
        allowed |= {host, f"_railway-verify.{host.removesuffix('.' + zone)}.{zone}"}
    if name not in allowed:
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
    made_keys: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Environment:
    name: str
    address: str
    state_bucket: str
    log_bucket: str
    secret_prefix: str
    passed_in: str | None

    @property
    def host(self):
        return self.address.split("://", 1)[1]


@dataclass(frozen=True)
class Settings:
    project_id: str
    project_name: str
    region: str
    restart_policy: str
    restart_retries: int
    zone: str
    r2_endpoint: str
    environments: dict
    services: dict
    buckets: dict
    check: dict

    def ordered_services(self):
        return sorted(self.services.values(), key=lambda s: s.order)

    def r2_endpoint_for(self, account):
        return self.r2_endpoint.format(account=account)

    def variables(self, service, environment, account):
        """The non-secret variables `service` holds in `environment`, every placeholder
        filled, Railway's own settings variable for the Dockerfile among them."""
        env = self.environments[environment]
        fill = {"address": env.address, "state_bucket": env.state_bucket,
                "log_bucket": env.log_bucket, "r2_endpoint": self.r2_endpoint_for(account)}
        values = {name: value.format(**fill)
                  for name, value in self.services[service].variables.items()}
        values["RAILWAY_DOCKERFILE_PATH"] = self.services[service].dockerfile
        return values

    def owner_secrets(self, service, environment):
        """{variable at Railway: variable the owner's secret arrives in}."""
        prefix = self.environments[environment].secret_prefix
        return {name: source.format(prefix=prefix)
                for name, source in self.services[service].owner_secrets.items()}

    def check_secrets(self, environment):
        prefix = self.environments[environment].secret_prefix
        return {key: value.format(prefix=prefix) for key, value in self.check.items()}

    def service_of(self, path):
        """The services whose image a changed file (a path from the repository's root)
        belongs to."""
        return [s.name for s in self.ordered_services()
                if any(path == f or (f.endswith("/") and path.startswith(f)) for f in s.folders)]


_NAME = re.compile(r"[A-Z][A-Z0-9_]*")
_BUCKET = re.compile(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]")


def load(path=SETTINGS):
    """The settings file, checked: every service and environment one of PenguinSlicer's,
    every bucket name allowed, every variable name of the plain form."""
    raw = tomllib.loads(Path(path).read_text())
    rail, cloud = raw["railway"], raw["cloudflare"]
    guard_project(rail["project_id"])
    environments = {}
    for name, env in raw["environments"].items():
        guard_environment(name)
        for bucket in (env["state_bucket"], env["log_bucket"]):
            guard_bucket(bucket)
            if not _BUCKET.fullmatch(bucket):
                raise Refused(f"the bucket name {bucket!r} is not of R2's form")
        if not env["address"].startswith("https://") or not env["address"].endswith(
                "." + cloud["zone"]):
            raise Refused(f"the address {env['address']!r} is not an https name in the zone")
        passed_in = env.get("passed_in")
        if passed_in is not None:
            guard_environment(passed_in)
        environments[name] = Environment(name, env["address"], env["state_bucket"],
                                         env["log_bucket"], env["secret_prefix"], passed_in)
    if set(environments) != set(ENVIRONMENTS):
        raise Refused("the settings file must name exactly the environments "
                      + " and ".join(ENVIRONMENTS))
    services = {}
    for name, svc in raw["services"].items():
        guard_service(name)
        for table in ("variables", "owner_secrets", "made_keys"):
            for variable in svc.get(table, {}):
                if not _NAME.fullmatch(variable) or variable.startswith("RAILWAY_"):
                    raise Refused(f"{name}: the variable name {variable!r} is refused")
        if svc["public"] and name != "penguinslicer-front":
            raise Refused(f"{name}: only the front service may have a public domain")
        services[name] = Service(
            name=name, order=svc["order"], dockerfile=svc["dockerfile"],
            folders=tuple(svc["folders"]), public=svc["public"],
            health_path=svc["health_path"], health_timeout_s=svc["health_timeout_s"],
            draining_s=svc["draining_s"], variables=dict(svc.get("variables", {})),
            owner_secrets=dict(svc.get("owner_secrets", {})),
            made_keys=dict(svc.get("made_keys", {})))
    if set(services) != set(SERVICES):
        raise Refused("the settings file must name exactly the services " + " and ".join(SERVICES))
    front = services["penguinslicer-front"]
    if front.variables.get("PENGUIN_BEHIND_RAILWAY_EDGE") != "1":
        # Without it every stranger counts as one address (the spec, "Cloudflare").
        raise Refused("penguinslicer-front: PENGUIN_BEHIND_RAILWAY_EDGE must be \"1\"")
    return Settings(project_id=rail["project_id"], project_name=rail["project_name"],
                    region=rail["region"], restart_policy=rail["restart_policy"],
                    restart_retries=rail["restart_retries"], zone=cloud["zone"],
                    r2_endpoint=cloud["r2_endpoint"], environments=environments,
                    services=services, buckets=dict(raw["buckets"]), check=dict(raw["check"]))
