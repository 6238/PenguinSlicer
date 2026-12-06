"""Stand-ins for Railway and Cloudflare, with the same methods as `penguin_deploy.railway.Railway`
and `penguin_deploy.cloudflare.Cloudflare`, holding their state in memory.

Each behaviour is marked SEEN (with where) or BELIEVED. The believed ones are the first
suspects when the real service disagrees; a calibration run is the setup command run against
staging, read beside these marks.
"""

import itertools
import re
import tempfile
from pathlib import Path

from penguin_deploy import config
from penguin_deploy.cloudflare import CloudflareError

#: A made-up Onshape client id, of the real one's form: it ends in `=`.
CLIENT_ID = "MADEUPCLIENTIDNOTAREALONE0000000000000A="


def filled_settings(client_id=CLIENT_ID):
    """The settings file as it is, with the Onshape app's client id made up (or empty)."""
    text, count = re.subn(r'(?m)^PENGUIN_ONSHAPE_CLIENT_ID = ".*"$',
                          f'PENGUIN_ONSHAPE_CLIENT_ID = "{client_id}"',
                          config.SETTINGS.read_text())
    assert count == 1
    path = Path(tempfile.mkdtemp(prefix="penguin-deploy-test-")) / "settings.toml"
    path.write_text(text)
    return config.load(path)
from penguin_deploy.railway import RailwayError

PROJECT = config.PROJECT_ID
ENVIRONMENTS = {"production": "env-production"}
#: Other people's services in the Railway project (SEEN: the project's listing, Sat
#: 2026-12-05). Their names are listed by Railway; nothing else of them may be read.
OTHERS = {"website": "svc-website", "staging-website": "svc-staging-website",
          "PenguinCAM": "svc-penguincam", "qualscharts": "svc-qualscharts",
          "VibeScout": "svc-vibescout"}


class FakeRailway:
    def __init__(self):
        self.services = dict(OTHERS)                 # name -> id, as the project lists them
        self.instances = {}                          # (service id, environment id) -> dict
        self.variables_of = {}                       # (service id, environment id) -> dict
        self.deployments = {}                        # (service id, environment id) -> list
        self.calls = []                              # every call, by name and its arguments
        self.ups = []
        self.deploy_outcome = "SUCCESS"
        self.custom_domain_records = {}
        self.proxies = {}                            # (service id, environment id) -> list
        self._ids = itertools.count(1)
        self.project_id = None

    # The lookups `Railway` has.

    def resolve(self, project_id):
        config.guard_project(project_id)
        self.project_id = project_id
        self.calls.append(("resolve",))
        return "Popcorn Penguins"

    def environment_id(self, name):
        config.guard_environment(name)
        return ENVIRONMENTS[name]

    def service_id(self, name):
        config.guard_service(name)
        return self.services.get(name)

    def _key(self, name, environment):
        service = self.service_id(name)
        if service is None:
            raise RailwayError(f"{name} does not exist")
        assert service not in OTHERS.values()
        return service, self.environment_id(environment)

    def create_service(self, name, environment):
        """SEEN (records/slice-image.md): a service created with one environment's id has
        an instance in that environment only."""
        config.guard_service(name)
        self.services[name] = f"svc-{name}"
        key = (self.services[name], self.environment_id(environment))
        self.instances[key] = {"domains": {"serviceDomains": [], "customDomains": []},
                               "restartPolicyType": "ON_FAILURE", "restartPolicyMaxRetries": 10,
                               "healthcheckPath": None, "healthcheckTimeout": None,
                               "sleepApplication": False, "latestDeployment": None}
        self.variables_of[key] = {}
        self.calls.append(("create_service", name, environment))
        return self.services[name]

    def add_to_environment(self, name, environment):
        """SEEN Sat 2026-12-05: an environment patch naming the service gives it an instance
        there, with no deployment."""
        self.instances[self._key(name, environment)] = {
            "domains": {"serviceDomains": [], "customDomains": []}, "latestDeployment": None}
        self.calls.append(("add_to_environment", name, environment))

    def instance(self, name, environment):
        """SEEN: `serviceInstance` answers the settings read here (Sat 2026-12-05), its
        `domains` an object of two lists. BELIEVED: any other shape (`null`, a list missing),
        which a test plants to see the setup command fail closed."""
        return self.instances.get(self._key(name, environment))

    def tcp_proxies(self, name, environment):
        """BELIEVED (Railway's public GraphQL schema as the builder knew it; in no research
        brief and never called in a trial): `tcpProxies(environmentId, serviceId)`
        lists the service's TCP proxies, each a public `domain:proxyPort` reaching
        `applicationPort`; a service with none answers an empty list. A test plants one, or
        an answer that is not a list."""
        return self.proxies.get(self._key(name, environment), [])

    def update_instance(self, name, environment, fields):
        """SEEN: `serviceInstanceUpdate` set the health check's path and timeout
        (trials/railway.md, "Notes on the tools"), and starts no deploy; the region by
        `multiRegionConfig` is in the next deployment's manifest (Sat 2026-12-05). SEEN: on
        a service with no instance in the environment it answers true and makes none."""
        key = self._key(name, environment)
        instance = self.instances.get(key)
        if instance is None:
            return
        instance.update({k: v for k, v in fields.items() if k != "multiRegionConfig"})
        instance["region"] = next(iter(fields.get("multiRegionConfig", {None: 0})))
        self.calls.append(("update_instance", name, environment))

    def variables(self, name, environment):
        """SEEN: a service's variables, by project, environment and service. BELIEVED: the
        values come back whole, the made keys' among them (the walk reads the cookie key so,
        walk.cookie_key): the setup command never seals a variable, and Railway's
        documentation says only a sealed variable's value is withheld. BELIEVED: a value set
        and not yet deployed is answered as set, not as the running container has it."""
        return dict(self.variables_of.get(self._key(name, environment), {}))

    def set_variable(self, name, environment, variable, value):
        """SEEN: `variableUpsert` with `skipDeploys` sets it without a deploy (the CLI's
        `--skip-deploys`, trials/railway.md, "Notes on the tools")."""
        self.variables_of.setdefault(self._key(name, environment), {})[variable] = value
        self.calls.append(("set_variable", name, environment, variable))

    def set_variables(self, name, environment, values):
        """BELIEVED (Railway's GraphQL schema, never called in a trial):
        `variableCollectionUpsert` sets several variables in one change, all or none. A test
        makes it fail (`refuse_collection`) to see that nothing is set."""
        if self.refuse_collection:
            raise RailwayError("Railway refused: made to fail by the test")
        self.variables_of.setdefault(self._key(name, environment), {}).update(values)
        self.calls.append(("set_variables", name, environment, tuple(sorted(values))))

    refuse_collection = False

    def create_custom_domain(self, name, environment, domain, port):
        """SEEN (trials/railway.md, D): Railway answers a CNAME target and a TXT record to
        verify; the target's form here is invented."""
        key = self._key(name, environment)
        target = f"t{next(self._ids)}.up.railway.app"
        self.instances[key]["domains"]["customDomains"].append({
            "id": f"dom-{domain}", "domain": domain, "status": {
                "verified": False, "verificationDnsHost": "_railway-verify."
                + domain.split(".")[0], "verificationToken": "railway-verify=tok123",
                "dnsRecords": [{"fqdn": domain, "hostlabel": domain.split(".")[0],
                                "recordType": "DNS_RECORD_TYPE_CNAME", "requiredValue": target,
                                "purpose": "DNS_RECORD_PURPOSE_TRAFFIC_ROUTE"}]}})
        self.calls.append(("create_custom_domain", name, environment, domain, port))

    def latest_deployment(self, name, environment):
        """SEEN: the deployments of a service, newest first, each with its state."""
        listed = self.deployments.get(self._key(name, environment), [])
        self.calls.append(("latest_deployment", name, environment))
        return dict(listed[-1]) if listed else None

    def up(self, name, environment, folder, message):
        """SEEN (records/slice-image.md): an upload builds and deploys; the deployment ends
        SUCCESS, or FAILED when the new container never answers its health check
        (trials/railway.md, A)."""
        key = self._key(name, environment)
        self.ups.append((name, environment, str(folder), message))
        self.deployments.setdefault(key, []).append(
            {"id": f"dep-{next(self._ids)}", "status": self.deploy_outcome})


class FakeCloudflare:
    def __init__(self, buckets=()):
        self.bucket_rules = {name: [] for name in buckets}
        self.dns = []
        self.calls = []
        #: The token's id, as Cloudflare's check of a token answers it.
        self.token_id = "made-up-token-id"

    def token(self):
        """SEEN (trials/r2.md: the keys of the trial were derived from the token's id):
        Cloudflare's check of the token answers its id."""
        self.calls.append(("token",))
        return self.token_id

    def delete_bucket(self, name):
        """BELIEVED (Cloudflare's documentation): an empty bucket is deleted; one holding
        files is refused, which a test plants by leaving a file (`held`)."""
        config.guard_calibration_bucket(name)
        if name in self.held:
            raise CloudflareError(f"Cloudflare refused DELETE of {name}: the bucket is not empty")
        del self.bucket_rules[name]
        self.calls.append(("delete_bucket", name))

    held = ()

    def buckets(self):
        """SEEN (trials/r2.md): the account's buckets by name."""
        return sorted(b for b in self.bucket_rules if b.startswith(config.BUCKET_PREFIX))

    def create_bucket(self, name):
        config.guard_bucket(name)
        self.bucket_rules[name] = []
        self.calls.append(("create_bucket", name))

    def lifecycle(self, name):
        """BELIEVED: a new bucket answers with no rule (Cloudflare's documentation says R2
        adds a default rule to abort unfinished uploads; it is compared away)."""
        config.guard_bucket(name)
        return list(self.bucket_rules[name])

    def set_lifecycle(self, name, rules):
        """SEEN (trials/r2.md): a rule of `conditions.prefix` and an Age condition in seconds
        is accepted, and replaces the bucket's rules."""
        config.guard_bucket(name)
        self.bucket_rules[name] = list(rules)
        self.calls.append(("set_lifecycle", name))

    # The guards are the real client's, kept here so a test that bypasses one is caught.

    def records(self, zone, name):
        config.guard_zone(zone)
        config.guard_dns_name(name)
        return [dict(r) for r in self.dns if r["name"] == name]

    def create_record(self, zone, record):
        """SEEN (trials/railway.md, D): a proxied CNAME and a TXT are created by the API."""
        config.guard_zone(zone)
        config.guard_dns_name(record["name"])
        self.dns.append(dict(record, id=f"rec-{len(self.dns)}"))
        self.calls.append(("create_record", record["type"], record["name"]))

    def update_record(self, zone, record_id, record):
        config.guard_zone(zone)
        config.guard_dns_name(record["name"])
        for found in self.dns:
            if found["id"] == record_id:
                found.update(record)
        self.calls.append(("update_record", record["type"], record["name"]))


class FakeGit:
    """The history: commits by name, each with the paths it changed since `base`."""

    def __init__(self, commits=None, main=()):
        self.commits = commits or {}                 # full id -> set of paths changed
        self.main = set(main)
        self.exported = []

    def resolve(self, commit):
        for full in self.commits:
            if full.startswith(commit):
                return full
        raise config.Refused(f"{commit!r} does not name a commit")

    def on_main(self, full):
        return full in self.main

    def changed(self, old, new):
        if old not in self.commits:
            return None
        return sorted(self.commits[old] | self.commits[new])

    def export(self, full):
        self.exported.append(full)
        return f"/nowhere/release-{full[:7]}"

    def discard(self, tree):
        self.exported.remove(next(f for f in self.exported if tree.endswith(f[:7])))
