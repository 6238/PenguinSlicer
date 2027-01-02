"""Stand-ins for Railway, Cloudflare and Sentry, with the same methods as
`penguin_deploy.railway.Railway` and `penguin_deploy.cloudflare.Cloudflare`, and for Sentry an
opener answering `penguin_deploy.sentry.SentryApi` and the senders, holding their state in
memory.

Each behaviour is marked SEEN (with where) or BELIEVED. The believed ones are the first
suspects when the real service disagrees; a calibration run is the setup command run against
staging, read beside these marks.
"""

import email.message
import hashlib
import io
import itertools
import json
import re
import subprocess
import tempfile
import urllib.error
import urllib.parse
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl

from penguin_deploy import config, sentry
from penguin_deploy.cloudflare import CloudflareError
from penguin_deploy.web import WebError

#: A made-up Onshape client id, of the real one's form: it ends in `=`.
CLIENT_ID = "MADEUPCLIENTIDNOTAREALONE0000000000000A="


#: A made-up Sentry organisation and interface host, filled into `[sentry]` as the checkout
#: the Sentry commands run from fills them (the repository leaves them empty).
SENTRY_ORG = "made-up-org"
SENTRY_HOST = "https://sentry.example.test"


def settings_text(client_id=CLIENT_ID):
    """The settings file's text, the Onshape app's client id made up (or empty) and `[sentry]`
    filled with the made-up organisation and host."""
    text, count = re.subn(r'(?m)^PENGUIN_ONSHAPE_CLIENT_ID = ".*"$',
                          f'PENGUIN_ONSHAPE_CLIENT_ID = "{client_id}"',
                          config.SETTINGS.read_text())
    assert count == 1
    text = text.replace('org = ""', f'org = "{SENTRY_ORG}"', 1).replace(
        'host = ""', f'host = "{SENTRY_HOST}"', 1)
    return text


def load_settings(text):
    """`config.load` of a settings file holding `text`; the file is read once and removed, so
    a run leaves nothing in the temporary folder."""
    with tempfile.TemporaryDirectory(prefix="penguin-deploy-test-") as folder:
        path = Path(folder) / "settings.toml"
        path.write_text(text)
        return config.load(path)


def filled_settings(client_id=CLIENT_ID):
    """The settings file as it is, with the Onshape app's client id made up (or empty) and
    `[sentry]` filled."""
    return load_settings(settings_text(client_id))


def off_settings():
    """The settings file in the off state (the plan, "The off state")."""
    text = settings_text().replace("sentry_dsn = true", "sentry_dsn = false").replace(
        'PENGUIN_SENTRY_REQUIRED = "1"', 'PENGUIN_SENTRY_REQUIRED = "0"')
    return load_settings(text)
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

    def delete_variable(self, name, environment, variable):
        """BELIEVED (Railway's public GraphQL schema, never called in a trial):
        `variableDelete` removes one variable of the service in the environment, without a
        deploy; removing one that is absent is not asked."""
        del self.variables_of[self._key(name, environment)][variable]
        self.calls.append(("delete_variable", name, environment, variable))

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
            {"id": f"dep-{next(self._ids)}", "status": self.deploy_outcome,
             "createdAt": self.now()})

    #: The moment a deployment is made, as Railway gives it (SEEN: `createdAt`, RFC 3339 UTC).
    now = staticmethod(lambda: "2026-12-05T20:00:00.000Z")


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
        #: full id -> (the code id, the commit that last changed the printer connector's folder);
        #: a commit not named holds no such folder.
        self.connector = {}
        #: The checkout the commands run from: its commit, and why it cannot be moved forward.
        self.head = self.problem = None
        #: (code id, full id) -> the files of the printer connector's code that differ.
        self.code_changes = {}

    def resolve(self, commit):
        if commit == "HEAD":
            return self.head
        for full in self.commits:
            if full.startswith(commit):
                return full
        raise config.Refused(f"{commit!r} does not name a commit")

    def on_main(self, full):
        return full in self.main

    #: full id -> the settings file's text there, when it is not the one of today.
    files = {}

    def file(self, full, path):
        assert path == "deploy/settings.toml"
        return self.files.get(full, settings_text())

    #: GitHub's `main`, a commit's name.
    tip = None

    def main_tip(self):
        return self.tip

    #: old commit -> what `merged_since` gives of it, `(commit, number, title)` each.
    merges = {}

    def merged_since(self, old, new):
        return self.merges.get(old, []) if old in self.commits else None

    def changed_between(self, old, new):
        assert old == f"{new}^"
        return sorted(self.commits[new])

    def checkout_problem(self, main):
        return self.problem

    def forward(self, main):
        self.head = main

    def connector_code_changes(self, code, full):
        return self.code_changes.get((code, full), ["src/main.rs", "src/job.rs"])

    def changed(self, old, new):
        if old not in self.commits:
            return None
        return sorted(self.commits[old] | self.commits[new])

    def connector_code(self, full):
        return self.connector.get(full, (None, None))[0]

    def connector_commit(self, full):
        return self.connector[full][1]

    def connector_built(self, full):
        return built_at(self.connector[full][1])

    def export(self, full):
        self.exported.append(full)
        return f"/nowhere/release-{full[:7]}"

    def discard(self, tree):
        self.exported.remove(next(f for f in self.exported if tree.endswith(f[:7])))


# The printer connector's builds at GitHub, the connector bucket and the hosted download addresses.

def built_at(commit):
    """The made-up build time of a commit `1111…`, `2222…`: a later digit, a later day."""
    return f"2026-12-2{int(commit[0], 16) % 10}T16:00:00Z"


def version_name(code, commit):
    return f"{code}-{built_at(commit).replace('-', '').replace(':', '')}"


def signature_of(statement):
    """A stand-in for the owner's signature: the front server's own tests check real ones."""
    return f"made-up signature of {hashlib.sha256(statement).hexdigest()}"


def connector_files(code, commit, *, inside=b"", signed=False, **report):
    """One connector version as the build packs it (delivery/connector-rust/scripts/pack.py)."""
    def program(start):
        return start + inside + (f" penguinslicer-connector code {code} built "
                                 f"{built_at(commit)} ").encode()

    files = {"mac": program(b"mac"), "windows.exe": program(b"MZ"), "linux": program(b"ELF"),
             "names.json": b'{"functions": ["main:main"], "classes": ["RunLock"]}'}
    files["mac.zip"] = zipped({"penguinslicer-connector": files["mac"]})
    files["version.json"] = json.dumps({
        "format": 1, "code": code, "built": built_at(commit), "commit": commit,
        "files": {name: sized(data) for name, data in files.items()}, **report}).encode()
    if signed:
        files["version.json.minisig"] = signature_of(files["version.json"]).encode()
    return files


def sized(data):
    return {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def zipped(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as held:
        for name, data in files.items():
            held.writestr(name, data)
    return out.getvalue()


class FakeGitHub:
    """GitHub's interface to a workflow's runs, as `web.fetch` meets it.

    SEEN (read-only calls on public repositories, Wed 2026-12-23): a run's keys, its `path`, its
    `display_title` the workflow's `run-name`, a fork's run naming the fork as `head_repository`
    and the repository asked as `repository`; an artifact's `digest`, `expired` and `created_at`;
    the zip's address answering 302 to another host with a signed query; and, with a real run of
    this repository's that day, the packed results downloaded whole and equal to their digest,
    the `head_sha` filter giving that commit's run alone, and a pull request's run absent from a
    list asked by `event` and `branch`. BELIEVED (GitHub's
    documentation): 204 to a request for a build,
    410 for results no longer kept.

    SEEN too, with this repository's own pull requests on Tue 2026-12-29: a pull request's `state`,
    `merged`, `mergeable` (null when first asked), `head`, `base` and `merge_commit_sha`; its files;
    a commit's `check-runs`, each with `status`, `conclusion` and `app`, a check's id being its
    job's, and only the newest try's listed after a run was asked for again; a job no computer took
    ending `cancelled` after 15 minutes with GitHub's words in its annotations, `pack` then
    `skipped` and the run's conclusion `failure`; a job's `run_id`. BELIEVED (GitHub's
    documentation): 201 to a request to run an ended run's jobs again and 403 while it runs; a merge
    answering 200, 405 when it cannot be merged and 409 when the head is another.

    A new run is listed at once here; at GitHub it may take
    some seconds (BELIEVED)."""

    REPOSITORY = "6238/PenguinSlicer"
    BLOBS = "https://blobs.example.test/"
    SIGNATURE = "made-up-signature"

    def __init__(self, token="made-up-github-token"):
        self.token = token
        self.runs, self.artifacts, self.zips = [], {}, {}
        self.requests, self.asked = [], []
        self.down = False
        #: Called at each build asked for, to play what GitHub then does.
        self.on_ask = lambda: None
        self.pulls, self.paths, self.check_runs, self.jobs = {}, {}, {}, {}
        self.annotations, self.run_of = {}, {}
        #: The runs asked for again, and what GitHub then does.
        self.again, self.on_again = [], lambda run: None
        #: What GitHub does once a pull request is merged; what it answers to a merge it refuses.
        self.on_merge, self.merge_refused = lambda pull: None, None
        self._checks = itertools.count(5000)

    NO_COMPUTER = "The job was not acquired by Runner of type hosted even after multiple attempts"

    def add_pull(self, number, head, paths=(), **fields):
        self.pulls[number] = {"number": number, "state": "open", "merged": False, "draft": False,
                              "mergeable": True, "mergeable_state": "clean", "merged_at": None,
                              "merge_commit_sha": None, "head": {"sha": head},
                              "base": {"ref": "main"}, **fields}
        self.paths[number] = [path if isinstance(path, dict) else {"filename": path}
                              for path in paths]
        return self.pulls[number]

    def add_check(self, commit, name, conclusion="success", *, app="github-actions", run=1,
                  computer=True):
        """A check, in place of an earlier one of its name; `conclusion` None while it runs."""
        number = next(self._checks)
        checks = self.check_runs.setdefault(commit, [])
        checks[:] = [each for each in checks if each["name"] != name]
        checks.append({"id": number, "name": name, "app": {"slug": app}, "conclusion": conclusion,
                       "status": "completed" if conclusion else "queued"})
        self.run_of[number] = run
        self.annotations[number] = [] if computer else [{"message": self.NO_COMPUTER}]
        return number

    def add_job(self, run, name, conclusion, *, computer=True):
        number = next(self._checks)
        self.jobs.setdefault(run["id"], []).append(
            {"id": number, "name": name, "conclusion": conclusion, "run_id": run["id"]})
        self.annotations[number] = [] if computer else [{"message": self.NO_COMPUTER}]

    def _beyond_builds(self, method, path, query, body):
        """What the release command asks of GitHub; None when it is another call."""
        def page(entries, key=None):
            start = (int(query["page"]) - 1) * int(query["per_page"])
            entries = entries[start:start + int(query["per_page"])]
            return 200, {key: entries} if key else entries

        match path.split("/"):
            case ["pulls", number]:
                pull = self.pulls.get(int(number))
                return (200, pull) if pull else (404, {"message": "Not Found"})
            case ["pulls", number, "files"]:
                return page(self.paths[int(number)])
            case ["pulls", number, "merge"]:
                pull = self.pulls[int(number)]
                assert method == "PUT" and body["merge_method"] == "merge"
                if self.merge_refused:
                    return self.merge_refused, {"message": "refused by the test"}
                if body["sha"] != pull["head"]["sha"]:
                    return 409, {"message": "Head branch was modified. Review and try again."}
                pull.update(state="closed", merged=True, mergeable=None)
                self.on_merge(pull)
                return 200, {"merged": True}
            case ["commits", commit, "check-runs"]:
                return page(self.check_runs.get(commit, []), "check_runs")
            case ["check-runs", number, "annotations"]:
                return page(self.annotations[int(number)])
            case ["actions", "jobs", number]:
                return 200, {"id": int(number), "run_id": self.run_of[int(number)]}
            case ["actions", "runs", run, "jobs"]:
                return page(self.jobs.get(int(run), []), "jobs")
            case ["actions", "runs", run, "rerun-failed-jobs"]:
                assert method == "POST"
                self.again.append(int(run))
                self.on_again(int(run))
                return 201, {}
        return None

    def add_run(self, commit, *, event="push", status="completed", conclusion="success",
                files=None, **fields):
        number = 100 + len(self.runs)
        run = {"id": number, "path": ".github/workflows/connector.yml", "event": event,
               "display_title": f"Connector {commit}", "status": status, "conclusion": conclusion,
               "head_sha": commit, "head_branch": "main",
               "created_at": f"2026-12-23T16:{number - 100:02d}:00Z",
               "repository": {"full_name": self.REPOSITORY},
               "head_repository": {"full_name": self.REPOSITORY}, **fields}
        self.runs.append(run)
        if files is not None:
            self.keep(run, files)
        return run

    def add_run_without_mac(self, commit, files, **fields):
        """A build whose Mac jobs no computer took. SEEN Tue 2026-12-29, on the run of `main` at
        31bd5d2e: the programs for Windows and Linux are kept, each alone in results of its own
        that GitHub keeps for a day."""
        run = self.add_run(commit, conclusion="failure", run_attempt=1, **fields)
        self.no_mac(run)
        self.add_job(run, "build (linux, ubuntu-24.04)", "success")
        self.add_job(run, "pack", "skipped")
        self.keep(run, {"windows.exe": files["windows.exe"]}, name="system-windows")
        self.keep(run, {"linux": files["linux"]}, name="system-linux")
        return run

    def no_mac(self, run):
        for name in ("build (mac, macos-15)", "harness (macos-15)"):
            self.add_job(run, name, "cancelled", computer=False)

    def keep(self, run, files, name="connector-version", **fields):
        data = files if isinstance(files, bytes) else zipped(files)
        number = 1000 + len(self.zips)
        self.zips[number] = data
        self.artifacts.setdefault(run["id"], []).append({
            "id": number, "name": name, "expired": False,
            "created_at": run["created_at"],
            "digest": f"sha256:{hashlib.sha256(data).hexdigest()}", **fields})

    def __call__(self, method, url, *, limit, headers=None, body=None):
        self.requests.append((method, url))
        if self.down:
            raise WebError(None, f"{method} {url.split('?')[0]}: timed out")
        if url.startswith(self.BLOBS):
            # Another host: the token must never reach it.
            assert not headers and url.endswith(f"?sig={self.SIGNATURE}")
            return 200, {}, self.zips[int(url[len(self.BLOBS):].split("?")[0])]
        if (headers or {}).get("Authorization") != f"Bearer {self.token}":
            return 401, {}, b'{"message": "Bad credentials"}'
        path, _, query = url.partition(f"/repos/{self.REPOSITORY}/")[2].partition("?")
        query = dict(parse_qsl(query))
        answered = self._beyond_builds(method, path, query, body)
        if answered:
            return answered[0], {}, json.dumps(answered[1]).encode()
        path = path.removeprefix("actions/")
        if method == "POST":
            assert path == "workflows/connector.yml/dispatches" and body["ref"] == "main"
            assert set(body) == {"ref"}                    # The workflow takes no input.
            self.asked.append(body["ref"])
            self.on_ask()
            return 204, {}, b""
        if path == "workflows/connector.yml/runs":
            runs = [run for run in self.runs if run["event"] == query["event"]
                    and run["head_sha"] == query.get("head_sha", run["head_sha"])]
            return 200, {}, json.dumps({"workflow_runs": runs}).encode()
        kind, number, _ = path.split("/")
        if kind == "runs":
            return 200, {}, json.dumps({"artifacts": self.artifacts.get(int(number), [])}).encode()
        return 302, {"Location": f"{self.BLOBS}{number}?sig={self.SIGNATURE}"}, b""


class FakeHosted:
    """The front server's own download addresses, as `web.fetch` meets them
    (contracts/wizard-front-server.md, "The printer connector as one executable")."""

    def __init__(self, files=None):
        self.files, self.down, self.requests = files, False, []
        #: Whether it is a front server of before, which answers the former name of `windows.exe` alone.
        self.of_before = False
        #: The files of the connector version that waits for a signature, if any does.
        self.waiting = None
        #: On every answer, "not found" among them (SEEN at the hosted address, Wed 2026-12-23).
        self.headers = {"X-PenguinSlicer-Version": "20261223T081205Z-2daf477"}

    def __call__(self, method, url, *, limit):
        path = url.removeprefix(f"{config.ADDRESS}/connector/")
        self.requests.append(path)
        if self.down:
            raise WebError(None, f"{method} {url}: timed out")
        if path == "waiting":
            return (200, self.headers, self.waiting["version.json"]) if self.waiting else \
                (204, self.headers, b"")
        if self.files is None:
            return 404, self.headers, b"{}"
        report = json.loads(self.files["version.json"])
        names = {name: name for name in report["files"]} | {"windows": "windows.exe"}
        if self.of_before:
            del names["windows.exe"]
        if path == "current":
            files = {at: report["files"][name] for at, name in names.items()}
            # A Mac program of an earlier code is named apart, with its own code.
            earlier = {"earlier": {"mac": {**report["earlier"]["mac"], "files": {
                at: files.pop(at) for at in ("mac", "mac.zip")}}}} if "earlier" in report else {}
            signed = {"signed": {
                "statement": self.files["version.json"].decode(),
                "signature": self.files["version.json.minisig"].decode()}} \
                if "version.json.minisig" in self.files else {}
            return 200, self.headers, json.dumps({
                "code": report["code"], "built": report["built"], "files": files, **earlier, **signed,
                **{key: report[key] for key in ("abilities",) if key in report}}).encode()
        if path not in names:
            return 404, self.headers, b"{}"
        return 200, self.headers, self.files[names[path]]


class FakeConnectorBucket:
    """The front server's command `connector-bucket`, as `subprocess.run` meets it, over files in
    memory: statuses and output as front/tests/test_connector_bucket.py holds the real one to."""

    def __init__(self):
        self.versions, self.at = {}, {}
        self.commands, self.environs = [], []
        self.down = None

    def hold(self, name, files, at=0.0):
        self.versions[name], self.at[name] = dict(files), at

    @staticmethod
    def _checked(files):
        """What the real one says of a folder that is not as it must be, or None."""
        report = json.loads(files["version.json"])
        for name, file in report["files"].items():
            if sized(files[name]) != file:
                return f"{name} is not the file version.json names"
        signature = files.get("version.json.minisig")
        if signature is not None and signature.decode() != signature_of(files["version.json"]):
            return "the signature is not valid"
        return None

    def __call__(self, argv, *, env, capture_output, text, timeout):
        assert argv[1:4] == ["-m", "penguin_front", "connector-bucket"]
        command, *given = argv[4:]
        if command == "check":                            # It asks the bucket nothing.
            why = self._checked({f.name: f.read_bytes() for f in Path(given[1]).iterdir()})
            return subprocess.CompletedProcess(argv, 1 if why else 0, "", f"{why}\n" if why else "")
        self.commands.append((command, *given[:1]))
        self.environs.append(env)
        done = subprocess.CompletedProcess(argv, 0, "", "")
        if self.down is not None:
            if isinstance(self.down, Exception):
                raise self.down
            done.returncode, done.stderr = 1, f"a warning\nconnector-bucket: {self.down}\n"
        elif command == "list":
            done.stdout = "".join(json.dumps({"version": name, "stored_at": self.at[name],
                                              "whole": "version.json" in files,
                                              "signed": "version.json.minisig" in files}) + "\n"
                                  for name, files in self.versions.items())
        elif command == "get":
            held = self.versions.get(given[0], {})
            if "version.json" not in held:
                done.returncode = 3
            elif why := self._checked(held):
                done.returncode, done.stderr = 1, f"connector-bucket: {why}\n"
            else:
                for name, data in self.versions[given[0]].items():
                    (Path(given[1]) / name).write_bytes(data)
        elif command == "put":
            files = {f.name: f.read_bytes() for f in Path(given[1]).iterdir()}
            if "version.json" not in self.versions.get(given[0], {}):
                self.hold(given[0], files, at=1e9)
            elif "version.json.minisig" in files:
                self.versions[given[0]]["version.json.minisig"] = files["version.json.minisig"]
        else:
            del self.versions[given[0]]
        return done


# Sentry.
#
# Every value below is invented. The marks start from the statbotics mirror's, seen against
# the real Sentry on Mon 2026-12-14 and Tue 2026-12-15 (the plan, "The fakes that stand for
# Sentry"); the calibration run corrects them.

#: The DSN's key of PenguinSlicer's project once FakeSentry makes it, and its secret part.
DSN_KEY = "0123456789abcdef0123456789abcdef"
KEY_SECRET = "fedcba9876543210fedcba9876543210"
INGEST_HOST = "o1.ingest.example.test"
#: PenguinSlicer's project's DSN as FakeSentry makes it (the project's id is 103).
PROJECT_DSN = f"https://{DSN_KEY}@{INGEST_HOST}/103"
#: The mirror's projects, as the organisation holds them (names and ids invented).
MIRROR = {"mirror-server": "101", "mirror-pages": "102"}
#: The organisation's one member.
MEMBER = {"id": "9001", "email": "owner@example.test", "name": "Made Up Owner",
          "user": {"id": "9002", "email": "owner@example.test", "name": "Made Up Owner",
                   "username": "made-up-owner"}}
#: The mirror's workflow and monitor: read at most, never changed.
MIRROR_WORKFLOW = "mirror: mail on a new issue or a monitor"
START = datetime(2026, 12, 16, 20, 0, tzinfo=timezone.utc).timestamp()
#: How long an accepted error waits before Sentry's usage reading counts it. That the reading
#: lags is SEEN (Wed 2026-12-16: three errors raised it by one within minutes); the figure is
#: BELIEVED, and no command or test depends on it.
USAGE_LAG_S = 3600


class _Answer:
    def __init__(self, status, body):
        self.status = status
        self.headers = {"content-type": "application/json"}
        self._raw = b"" if body is None else json.dumps(body).encode()

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _period_s(text):
    """`60m`, `24h`, `7d` in seconds (BELIEVED: the interface's `statsPeriod`)."""
    number, unit = int(text[:-1]), text[-1]
    return number * {"m": 60, "h": 3600, "d": 86400}[unit]


class FakeSentry:
    """Sentry's interface (`<host>/api/0/...`) and its ingest (`/api/<project id>/envelope/`),
    as an opener: `FakeSentry()(request, timeout)` answers as `urllib.request.urlopen` does,
    raising `HTTPError` for a status of 400 or more. `now` is its clock, in seconds since the
    epoch, which a test moves (`advance`). `calls` lists every call to the interface by
    method and path, `received` every item the ingest took.

    The organisation holds the mirror's two projects, its workflow, its error detectors and
    issue streams, and one member. `refuse_all` makes every call to the interface answer that
    status; `refuse` maps `(method, path prefix)` to a status; `down` makes nothing answer;
    `ingest_status` is what the ingest answers.

    BELIEVED and not modelled, so a test plants the answer it needs: Sentry answering 429 past
    the month's 5,000 errors (`ingest_status`), a log attribute keeping 8,192 characters, and
    spike protection bounding a flood. The forms of `tags[name,number]` and of the issues'
    list are BELIEVED too; the search's `message:*text*` and `key:value` terms, one event read
    whole and the usage reading's lag were SEEN at the calibration run of Wed 2026-12-16, as
    marked below (docs/orchestration/sentry/records/2026-12-16-calibration.md)."""

    host = SENTRY_HOST
    org_slug = SENTRY_ORG

    def __init__(self, *, members=1, project=False):
        self.now = START
        self.token_seen = []
        self.calls = []
        self.queries = []
        self.refuse_all = None
        self.refuse = {}
        self.refusal_detail = "refused by the test"
        self.down = False
        self.ingest_status = 200
        self.received = []
        self.dropped = []
        self.org = {"id": "4242", "slug": self.org_slug, "name": "Made Up Organisation",
                    "teams": [{"id": "77", "slug": "made-up-team"}]}
        # The organisations the token can see, asked at Sentry's default host
        # (`GET <sentry.DEFAULT_HOST>/api/0/organizations/`). SEEN for a user's token
        # (`sntryu_`) on Wed 2026-12-16: a list, each entry with `slug` and
        # `links.regionUrl`, the host the organisation's interface lives at. `listed_at`
        # records the host each such call reached.
        self.visible = [{"id": "4242", "slug": self.org_slug, "name": "Made Up Organisation",
                         "links": {"organizationUrl": "https://made-up-org.example.test",
                                   "regionUrl": self.host}}]
        self.listed_at = []
        self.members = [dict(MEMBER, id=str(9001 + 10 * n),
                             user=dict(MEMBER["user"], id=str(9002 + 10 * n)))
                        for n in range(members)]
        self.projects = {}
        self.keys = {}
        self.detectors = []
        self.workflows = [{"id": "500", "name": MIRROR_WORKFLOW, "enabled": True,
                           "detectorIds": [], "config": {"frequency": 0},
                           "triggers": {"conditions": []}, "actionFilters": []}]
        self.monitors = [{"slug": "mirror-monitor", "project": {"slug": "mirror-server"}}]
        self.issues = {}
        self.errors = []
        self.logs = []
        self.usage = {"101": 1200, "102": 300}
        # Errors accepted and not yet in the usage reading: `(counted at, project id)`.
        self.uncounted = []
        self.usage_lag_s = USAGE_LAG_S
        self.log_bytes = {"101": 10 ** 9}
        self.billing_start = "2026-12-14"
        self.refuse_project = None
        self._ids = itertools.count(103)
        self._key_ids = itertools.count(1)
        for slug, project_id in MIRROR.items():
            self._add_project(slug, project_id, "python")
        if project:
            self._add_project(config.SENTRY_PROJECT, str(next(self._ids)), "python")
            self.projects[config.SENTRY_PROJECT]["scrubIPAddresses"] = True

    def advance(self, seconds):
        self.now += seconds

    @property
    def dsn(self):
        project = self.projects[config.SENTRY_PROJECT]
        return f"https://{DSN_KEY}@{INGEST_HOST}/{project['id']}"

    def _add_project(self, slug, project_id, platform):
        """SEEN (the mirror's setup): a project made with `default_rules` false gets one key
        named Default, `scrubIPAddresses` false until set, spike protection on, an error
        detector and an issue stream detector."""
        self.projects[slug] = {"id": project_id, "slug": slug, "name": slug,
                               "platform": platform, "scrubIPAddresses": False,
                               "options": {"quotas:spike-protection-disabled": False}}
        key = DSN_KEY if slug == config.SENTRY_PROJECT else f"{int(project_id):032x}"
        self.keys[slug] = [self._key(slug, key, "Default")]
        self.detectors += [{"id": f"e{project_id}", "type": "error", "projectId": project_id},
                           {"id": f"s{project_id}", "type": "issue_stream",
                            "projectId": project_id}]
        if not any(d["projectId"] is None for d in self.detectors):
            self.detectors.append({"id": "s0", "type": "issue_stream", "projectId": None})

    def _key(self, slug, public, name):
        project_id = self.projects[slug]["id"]
        number = next(self._key_ids)
        return {"id": f"k{number}", "name": name, "public": public,
                "secret": KEY_SECRET if public == DSN_KEY else f"{number:032x}",
                "isActive": True, "projectId": int(project_id),
                "dateCreated": _iso(self.now + number),
                "dsn": {"public": f"https://{public}@{INGEST_HOST}/{project_id}"}}

    # The opener.

    def __call__(self, request, timeout=None):
        assert timeout, "every call to Sentry has a timeout"
        if self.down:
            raise urllib.error.URLError("nothing answered (made down by the test)")
        url = urllib.parse.urlsplit(request.full_url)
        body = json.loads(request.data) if request.data and request.full_url.startswith(
            self.host + "/api/0/") else request.data
        listing = url.path == "/api/0/organizations/"
        if listing:
            self.listed_at.append(f"{url.scheme}://{url.netloc}")
        if url.path.startswith("/api/0/"):
            assert request.full_url.startswith(self.host + "/api/0/") or (
                listing and request.full_url.startswith(sentry.DEFAULT_HOST + "/api/0/")), \
                request.full_url
            self.token_seen.append(request.get_header("Authorization"))
            status, answer = self._interface(request.get_method(), url.path[len("/api/0/"):],
                                             urllib.parse.parse_qs(url.query), body)
        elif re.fullmatch(r"/api/[0-9]+/envelope/", url.path):
            status, answer = self._ingest(url.path.split("/")[2], request, body)
        else:
            status, answer = 404, {"detail": "not found"}
        if status >= 400:
            headers = email.message.Message()
            headers["content-type"] = "application/json"
            raise urllib.error.HTTPError(request.full_url, status, "refused", headers,
                                         io.BytesIO(json.dumps(answer).encode()))
        return _Answer(status, answer)

    def _interface(self, method, path, query, body):
        self.calls.append((method, path))
        self.queries.append(query)
        if self.refuse_all:
            return self.refuse_all, {"detail": self.refusal_detail}
        for (how, prefix), status in self.refuse.items():
            if how == method and path.startswith(prefix):
                return status, {"detail": self.refusal_detail}
        parts = path.strip("/").split("/")
        org = self.org_slug
        if len(parts) > 1 and parts[1] != org and parts[0] != "projects":
            return 404, {"detail": "organisation not found"}
        route = getattr(self, "_" + method.lower(), None)
        return route(parts, query, body)

    def _get(self, parts, query, body):
        org = self.org_slug
        match parts:
            case ["organizations"]:
                return 200, list(self.visible)
            case ["organizations", _]:
                return 200, self.org
            case ["organizations", _, "members"]:
                return 200, self.members
            case ["organizations", _, "projects"]:
                return 200, [dict(p) for p in self.projects.values()]
            case ["projects", o, slug] if o == org:
                return (200, dict(self.projects[slug])) if slug in self.projects else (
                    404, {"detail": "The requested resource does not exist"})
            case ["projects", o, slug, "keys"] if o == org and slug in self.keys:
                return 200, [dict(k) for k in self.keys[slug]]
            case ["projects", o, slug, "events", event_id] if o == org:
                for row in self.errors:
                    if row["id"] == event_id and row["project"] == slug:
                        return 200, self._event_read(row)
            case ["organizations", _, "detectors"]:
                return 200, [dict(d) for d in self.detectors]
            case ["organizations", _, "workflows"]:
                return 200, [dict(w) for w in self.workflows]
            case ["organizations", _, "workflows", _, "group-history"]:
                # BELIEVED: the alert's fire history, a list of the issues it fired for. Not in
                # Sentry's public interface documentation (read Wed 2026-12-16) and never read
                # from the real Sentry: only `sentry-calibration` asks it, for its shape.
                return 200, []
            case ["organizations", _, "monitors"]:
                return 200, list(self.monitors)
            case ["customers", _]:
                # SEEN: the billing month starts on the 14th.
                return 200, {"billingPeriodStart": self.billing_start,
                             "billingPeriodEnd": "2027-01-13"}
            case ["organizations", _, "stats_v2"]:
                return self._stats(query)
            case ["organizations", _, "events"]:
                return self._events(query)
            case ["organizations", _, "issues"]:
                return self._issue_list(query)
            case ["organizations", _, "issues", issue] if issue in self.issues:
                return 200, dict(self.issues[issue])
        return 404, {"detail": "The requested resource does not exist"}

    def _post(self, parts, query, body):
        match parts:
            case ["teams", _, team, "projects"] if team == self.org["teams"][0]["slug"]:
                if self.refuse_project:
                    # BELIEVED: a free organisation takes a third project; a refusal is
                    # planted by the test.
                    return self.refuse_project, {"detail": "project limit reached"}
                if body["slug"] in self.projects:
                    return 409, {"detail": "A project with this slug already exists."}
                self._add_project(body["slug"], str(next(self._ids)), body["platform"])
                assert body.get("default_rules") is False
                return 201, dict(self.projects[body["slug"]])
            case ["organizations", _, "spike-protections"]:
                for slug in body["projects"]:
                    self.projects[slug]["options"]["quotas:spike-protection-disabled"] = False
                return 201, {}
            case ["projects", _, slug, "keys"] if slug in self.keys:
                key = self._key(slug, f"{next(self._key_ids) + 7:032x}", body.get("name"))
                self.keys[slug].append(key)
                return 201, dict(key)
            case ["organizations", _, "workflows"]:
                workflow = dict(body, id=str(600 + len(self.workflows)))
                self.workflows.append(workflow)
                return 201, dict(workflow)
        return 404, {"detail": "not found"}

    def _put(self, parts, query, body):
        match parts:
            case ["projects", _, slug] if slug in self.projects:
                self.projects[slug].update(body)
                return 200, dict(self.projects[slug])
            case ["projects", _, slug, "keys", key_id]:
                for key in self.keys.get(slug, []):
                    if key["id"] == key_id:
                        # BELIEVED: a client key is disabled and enabled by `isActive`.
                        key.update(body)
                        return 200, dict(key)
            case ["organizations", _, "workflows", workflow_id]:
                for workflow in self.workflows:
                    if workflow["id"] == workflow_id:
                        workflow.update(body)
                        return 200, dict(workflow)
            case ["organizations", _, "issues", issue] if issue in self.issues:
                # BELIEVED: an issue is resolved through the interface with the token.
                self.issues[issue].update(body)
                return 200, dict(self.issues[issue])
        return 404, {"detail": "not found"}

    def _delete(self, parts, query, body):
        match parts:
            case ["projects", _, slug, "keys", key_id]:
                # BELIEVED: a client key is revoked (deleted) through the interface.
                before = len(self.keys.get(slug, []))
                self.keys[slug] = [k for k in self.keys.get(slug, []) if k["id"] != key_id]
                if len(self.keys[slug]) < before:
                    return 204, None
        return 404, {"detail": "not found"}

    # Reading.

    def _slug_of(self, project_id):
        return next((p["slug"] for p in self.projects.values() if p["id"] == str(project_id)),
                    None)

    def _event_read(self, row):
        """SEEN Wed 2026-12-16 (three senders' test errors read back): one error event read
        whole is not the event as sent. It carries `fingerprints` (the sent `fingerprint`),
        `tags` as a list of `{"key", "value"}` (the sent tags with `level`, `release` and
        `environment` among them), the sent `extra` under `context`, `title`, `message`,
        `release` and `groupID`, the issue it joined."""
        event = row["event"]
        tags = dict(event.get("tags") or {})
        for name in ("level", "release", "environment"):
            if event.get(name) is not None:
                tags.setdefault(name, event[name])
        return {"eventID": row["id"], "id": row["id"], "groupID": row["issue"],
                "title": row["title"], "message": row["title"], "release": event.get("release"),
                "fingerprints": list(event.get("fingerprint") or [row["title"]]),
                "tags": [{"key": k, "value": v} for k, v in sorted(tags.items())],
                "context": dict(event.get("extra") or {}),
                "dateCreated": _iso(row["timestamp"])}

    def _stats(self, query):
        """SEEN: usage answers 400 while there is no project; the accepted errors by project
        and outcome. SEEN Wed 2026-12-16: the reading lags the ingest (three errors accepted
        raised it by one within minutes), so an accepted error is counted only `usage_lag_s`
        after it was taken; that figure is BELIEVED, as is whether the count is late or counts
        otherwise. BELIEVED: the log bytes under the category `log_byte`, and a third
        project's use shown."""
        if not self.projects:
            return 400, {"detail": "no projects"}
        counted = [p for p in self.uncounted if p[0] <= self.now]
        self.uncounted = [p for p in self.uncounted if p[0] > self.now]
        for _, project_id in counted:
            self.usage[project_id] = self.usage.get(project_id, 0) + 1
        counts = self.log_bytes if query["category"] == ["log_byte"] else self.usage
        return 200, {"groups": [{"by": {"project": int(project), "outcome": "accepted"},
                                 "totals": {"sum(quantity)": n}}
                                for project, n in counts.items()]
                     + [{"by": {"project": 101, "outcome": "filtered"},
                         "totals": {"sum(quantity)": 999}}]}

    def _events(self, query):
        dataset = query["dataset"][0]
        span = _period_s(query["statsPeriod"][0])
        wanted = query.get("project", ["-1"])[0]
        terms = query.get("query", [""])[0].split()
        fields = query["field"]
        if dataset == "logs":
            # SEEN: a line is readable about 61 s after it was accepted, and only the most
            # accurate search finds a rare line among many.
            rows = [r for r in self.logs if r["readable_at"] <= self.now
                    and r["timestamp"] >= self.now - span]
            if query.get("sampling") != ["HIGHEST_ACCURACY"]:
                rows = sorted(rows, key=lambda r: r["timestamp"])[:100]
        else:
            # SEEN: the errors dataset answers empty when nothing was seen.
            rows = [r for r in self.errors if r["timestamp"] >= self.now - span]
        rows = [r for r in rows if wanted in ("-1", r["project_id"])
                and all(self._matches(r, term) for term in terms)]
        sort = query.get("sort", ["-timestamp"])[0]
        key = sort.lstrip("-")
        rows.sort(key=lambda r: (self._value(r, key) is None, self._value(r, key) or 0),
                  reverse=sort.startswith("-"))
        rows = rows[:int(query.get("per_page", ["100"])[0])]
        return 200, {"data": [{f: self._field(r, f) for f in fields} for r in rows]}

    @staticmethod
    def _value(row, name):
        number = re.fullmatch(r"tags\[(.+),number\]", name)
        if number:
            value = row["attributes"].get(number.group(1))
            return float(value) if isinstance(value, (int, float)) else None
        if name == "timestamp":
            return row["timestamp"]
        return row["attributes"].get(name)

    def _field(self, row, name):
        if name == "timestamp":
            return _iso(row["timestamp"])
        if name in ("message", "title", "project", "severity", "release", "id"):
            return row[name]
        value = self._value(row, name)
        if re.fullmatch(r"tags\[.+,number\]", name):
            return value
        return None if value is None else (value if isinstance(value, str)
                                           else json.dumps(value))

    @staticmethod
    def _matches(row, term):
        """SEEN Wed 2026-12-16 (the read-back of `sentry-test`): the search's `message:*text*`
        and `key:value` terms (`component:`, `kind:`, `release:`) on errors and on log lines.
        BELIEVED: `has:` and `!has:` on a log line's attributes (an error's tags)."""
        attributes = row["attributes"]
        if term.startswith("!has:"):
            return term[5:] not in attributes
        if term.startswith("has:"):
            return term[4:] in attributes
        name, _, value = term.partition(":")
        if name == "message":
            return value.strip("*") in (row["message"] or "")
        if name == "severity":
            return row["severity"] == value
        return str(attributes.get(name, "")).lower() == value.lower() or (
            name == "release" and row.get("release") == value)

    def _issue_list(self, query):
        project = query.get("project", [None])[0]
        span = _period_s(query["statsPeriod"][0]) if "statsPeriod" in query else None
        terms = [t for t in query.get("query", [""])[0].split()]
        found = []
        for issue in self.issues.values():
            if project and issue["project"]["id"] != project:
                continue
            if span and issue["lastSeenAt"] < self.now - span:
                continue
            if "is:unresolved" in terms and issue["status"] != "unresolved":
                continue
            # SEEN Tue 2026-12-29: `!key:value` leaves out the issues with that tag.
            if not all((issue["tags"].get(k.lstrip("!")) == v) != k.startswith("!") for k, _, v in
                       (t.partition(":") for t in terms if not t.startswith("is:"))):
                continue
            found.append({k: v for k, v in issue.items() if k not in ("tags", "lastSeenAt")})
        return 200, sorted(found, key=lambda i: i["lastSeen"], reverse=True)

    # The ingest.

    def _ingest(self, project_id, request, raw):
        slug = self._slug_of(project_id)
        auth = request.get_header("X-sentry-auth") or ""
        keys = [k["public"] for k in self.keys.get(slug, []) if k["isActive"]]
        if not slug or not any(f"sentry_key={k}" in auth for k in keys):
            return 401, {"detail": "unknown or disabled key"}
        if self.ingest_status != 200:
            return self.ingest_status, {"detail": "refused by the test"}
        lines = raw.decode().strip("\n").split("\n")
        header = json.loads(lines[0])
        for item_header, payload in zip(lines[1::2], lines[2::2]):
            kind = json.loads(item_header)["type"]
            data = json.loads(payload)
            self.received.append((kind, data, header))
            if kind == "event":
                self._take_event(slug, project_id, data)
            elif kind == "log":
                for line in data["items"]:
                    self._take_line(slug, project_id, line)
        return 200, {"id": header.get("event_id")}

    def _take_event(self, slug, project_id, event):
        """SEEN (the mirror's sender): an event with no exception is titled by its message's
        first line and grouped by its fingerprint. SEEN Wed 2026-12-16: an error on a resolved
        issue reopens it (`regressed`); the issue's title follows its newest error (the cause
        not established). BELIEVED: the reopening mails. The usage reading counts the error
        late (`_stats`)."""
        title = (event.get("logentry") or {}).get("formatted") or event.get("message") or ""
        title = title.splitlines()[0] if title else "<untitled>"
        tags = dict(event.get("tags") or {})
        row = {"id": event["event_id"], "title": title, "project": slug,
               "project_id": project_id, "release": event.get("release"), "message": title,
               "timestamp": self.now, "attributes": tags, "event": event}
        self.errors.append(row)
        self.uncounted.append((self.now + self.usage_lag_s, project_id))
        fingerprint = tuple(event.get("fingerprint") or [title])
        for issue in self.issues.values():
            if issue["project"]["id"] == project_id and issue["fingerprint"] == fingerprint:
                issue.update(count=str(int(issue["count"]) + 1), lastSeen=_iso(self.now),
                             lastSeenAt=self.now, title=title)
                if issue["status"] == "resolved":
                    issue.update(status="unresolved", substatus="regressed")
                row["issue"] = issue["id"]
                return
        number = str(len(self.issues) + 7000)
        row["issue"] = number
        self.issues[number] = {
            "id": number, "shortId": f"{slug.upper()}-{len(self.issues) + 1}", "title": title,
            "firstSeen": _iso(self.now), "lastSeen": _iso(self.now), "lastSeenAt": self.now,
            "count": "1", "status": "unresolved", "substatus": "new",
            "project": {"id": project_id, "slug": slug}, "fingerprint": fingerprint,
            "tags": tags}

    def _take_line(self, slug, project_id, line):
        """SEEN (the mirror): a line without `trace_id` is accepted with 200 and then
        dropped. SEEN Wed 2026-12-16 (each of the three senders' test lines accepted and read
        back): the seven keys and the `sentry.*` attributes are all a line needs."""
        if not line.get("trace_id"):
            self.dropped.append(line)
            return
        attributes = {k: v["value"] for k, v in line["attributes"].items()}
        self.logs.append({"timestamp": line["timestamp"], "readable_at": self.now + 61,
                          "project": slug, "project_id": project_id, "id": None,
                          "title": None, "release": attributes.get("sentry.release"),
                          "severity": line["level"], "message": line["body"],
                          "attributes": attributes})

    # Planting what a test reads back.

    def plant_error(self, title, tags, *, release, extra=None, fingerprint=None,
                    slug=config.SENTRY_PROJECT):
        """An error as a service's sender would have sent it, taken by the ingest now."""
        self._take_event(slug, self.projects[slug]["id"], {
            "event_id": f"{len(self.errors) + 1:032x}", "logentry": {"formatted": title},
            "fingerprint": fingerprint or [tags.get("component", "x"), title],
            "tags": dict(tags), "release": release, "level": "error",
            "extra": dict(extra or {})})

    def plant_line(self, body, attributes, *, slug=config.SENTRY_PROJECT, ago=120,
                   level="info", kind=None):
        """A log line as a service's sender would have sent it; `kind` its `kind` attribute,
        which every sender's log line carries (a service's test line carries none)."""
        project_id = self.projects[slug]["id"]
        if kind is not None:
            attributes = {**attributes, "kind": kind}
        self.logs.append({"timestamp": self.now - ago, "readable_at": self.now - ago + 61,
                          "project": slug, "project_id": project_id, "id": None,
                          "title": None, "release": attributes.get("release"),
                          "severity": level, "message": body, "attributes": dict(attributes)})

    def plant_issue(self, title, tags, *, first_ago, last_ago, status="unresolved",
                    substatus="ongoing", slug=config.SENTRY_PROJECT):
        project_id = self.projects[slug]["id"]
        number = str(len(self.issues) + 7000)
        self.issues[number] = {
            "id": number, "shortId": f"{slug.upper()}-{len(self.issues) + 1}", "title": title,
            "firstSeen": _iso(self.now - first_ago), "lastSeen": _iso(self.now - last_ago),
            "lastSeenAt": self.now - last_ago, "count": "3", "status": status,
            "substatus": substatus, "project": {"id": project_id, "slug": slug},
            "fingerprint": (title,), "tags": dict(tags)}
        return number
