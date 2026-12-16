"""Railway, through its GraphQL interface (https://backboard.railway.com/graphql/v2) and its
command-line tool for the upload (`railway up`).

What each call was seen to do is in docs/orchestration/phase-3/trials/railway.md and
records/slice-image.md; the stand-in in tests/fakes.py marks each behaviour SEEN or BELIEVED.

The client acts only on the project and the two services of `config`: every call that names
a service takes the service's name, which `config.guard_service` checks, and its id is the
one this project's listing gives for that name. Another service's id is never held, so no
call can name one. Variables are read only of PenguinSlicer's own services.

Railway allows 1,000 requests an hour on this plan, shared by every agent with the token;
polling deployment states once locked the token out for about forty minutes (SEEN,
trials/railway.md, "Notes on the tools"). So a wait for a deploy asks no more often than
every `POLL_S` seconds, and a refusal for asking too often stops the command with
`RateLimited` and a plain message.
"""

import os
import re
import subprocess

from . import config, web

API = "https://backboard.railway.com/graphql/v2"
#: The least time between two asks of a deploy's state.
POLL_S = 10
#: The longest a deploy is waited for: Railway's health check timeout and the build.
DEPLOY_WAIT_S = 1200
RAILWAY_CLI = os.environ.get("PENGUIN_RAILWAY_CLI", "railway")
#: The command stops, rather than ask, when fewer requests than this are left in the hour.
FLOOR = 100
#: Railway's states of a deployment that are final.
FINAL = {"SUCCESS", "FAILED", "CRASHED", "REMOVED", "SKIPPED"}


class RailwayError(Exception):
    """Railway refused or failed; the message is plain."""


class RateLimited(RailwayError):
    """Railway refused for asking too often."""


_LIMITED = re.compile(r"rate.?limit", re.IGNORECASE)


class Railway:
    def __init__(self, token, *, opener=None, run=subprocess.run):
        self._token = token
        self._opener = opener
        self._run = run
        self._ids = {}             # service name -> id, PenguinSlicer's only
        self._environments = {}    # environment name -> id
        #: The requests left this hour, as Railway's last answer said (`x-ratelimit-remaining`,
        #: SEEN Sat 2026-12-05); None until an answer says.
        self.remaining = None

    def _note_limit(self, headers):
        value = headers.get("x-ratelimit-remaining") if hasattr(headers, "get") else None
        if value is not None and str(value).strip().isdigit():
            self.remaining = int(str(value).strip())

    # The interface.

    def _ask(self, query, variables=None):
        if self.remaining is not None and self.remaining < FLOOR:
            raise RateLimited(f"only {self.remaining} of the token's requests are left this "
                              f"hour, under the floor of {FLOOR} kept for everyone sharing it")
        kwargs = {} if self._opener is None else {"opener": self._opener}
        try:
            answer = web.send("POST", API, headers={"Authorization": f"Bearer {self._token}"},
                              body={"query": query, "variables": variables or {}},
                              on_headers=self._note_limit, **kwargs)
        except web.WebError as exc:
            if exc.status == 429 or _LIMITED.search(exc.text):
                raise RateLimited(_limited_text(exc.text)) from None
            raise RailwayError(f"Railway's interface {exc}") from None
        errors = (answer or {}).get("errors")
        if errors:
            text = "; ".join(str(e.get("message")) for e in errors)
            if _LIMITED.search(text):
                raise RateLimited(_limited_text(text))
            raise RailwayError(f"Railway refused: {text}")
        return answer["data"]

    # The project, its environments and PenguinSlicer's services.

    def resolve(self, project_id):
        """Read the project's environments and the ids of PenguinSlicer's services (only
        their names are read of the others)."""
        config.guard_project(project_id)
        data = self._ask("query($id: String!) { project(id: $id) { name "
                         "environments { edges { node { id name } } } "
                         "services { edges { node { id name } } } } }", {"id": project_id})
        project = data["project"]
        self.project_id = project_id
        self._environments = {e["node"]["name"]: e["node"]["id"]
                              for e in project["environments"]["edges"]}
        self._ids = {s["node"]["name"]: s["node"]["id"] for s in project["services"]["edges"]
                     if s["node"]["name"] in config.SERVICES}
        return project["name"]

    def environment_id(self, name):
        config.guard_environment(name)
        if name not in self._environments:
            raise RailwayError(f"the Railway project has no environment {name!r}")
        return self._environments[name]

    def service_id(self, name):
        config.guard_service(name)
        return self._ids.get(name)

    def create_service(self, name, environment):
        """Create the service, in `environment` only."""
        config.guard_service(name)
        if name in self._ids:
            raise RailwayError(f"{name} exists already")
        data = self._ask("mutation($input: ServiceCreateInput!) { serviceCreate(input: $input) "
                         "{ id name } }", {"input": {"projectId": self.project_id, "name": name,
                                                      "environmentId": self.environment_id(environment)}})
        self._ids[name] = data["serviceCreate"]["id"]
        return self._ids[name]

    # A service in an environment.

    def add_to_environment(self, name, environment):
        """Give an existing service an instance in `environment`: a patch of that
        environment's configuration naming only this service (SEEN Sat 2026-12-05:
        `serviceInstanceUpdate` answers true and makes none; this does)."""
        service = self._known(name)
        self._ask("mutation($e: String!, $p: EnvironmentConfig!, $m: String!) { "
                  "environmentPatchCommit(environmentId: $e, patch: $p, commitMessage: $m, "
                  "skipDeploys: true) }",
                  {"e": self.environment_id(environment),
                   "p": {"services": {service: {"deploy": {"sleepApplication": False}}}},
                   "m": f"{name} added by PenguinSlicer's setup command"})

    def instance(self, name, environment):
        """The service's settings in `environment`, or None when it has none there."""
        service = self._known(name)
        try:
            return self._instance(service, environment)
        except RailwayError as exc:
            if "ServiceInstance not found" in str(exc):
                return None
            raise

    def _instance(self, service, environment):
        data = self._ask(
            "query($env: String!, $svc: String!) { serviceInstance(environmentId: $env, "
            "serviceId: $svc) { restartPolicyType restartPolicyMaxRetries "
            "healthcheckPath healthcheckTimeout sleepApplication "
            "latestDeployment { id status meta } "
            "domains { serviceDomains { id domain } customDomains { id domain "
            "status { verified certificateStatus verificationDnsHost verificationToken "
            "dnsRecords { fqdn hostlabel recordType requiredValue purpose } } } } } }",
            {"env": self.environment_id(environment), "svc": service})
        return data.get("serviceInstance")

    def tcp_proxies(self, name, environment):
        """The service's TCP proxies in `environment`, as Railway answers them (a list, each
        with `domain` and `proxyPort`; anything else is passed on for the caller to refuse).
        BELIEVED: the query's form, from Railway's public GraphQL schema, never called in a
        trial."""
        data = self._ask("query($env: String!, $svc: String!) { tcpProxies(environmentId: "
                         "$env, serviceId: $svc) { id domain proxyPort applicationPort } }",
                         {"env": self.environment_id(environment), "svc": self._known(name)})
        return (data or {}).get("tcpProxies")

    def update_instance(self, name, environment, fields):
        self._ask("mutation($svc: String!, $env: String!, $input: ServiceInstanceUpdateInput!) "
                  "{ serviceInstanceUpdate(serviceId: $svc, environmentId: $env, input: $input) }",
                  {"svc": self._known(name), "env": self.environment_id(environment),
                   "input": fields})

    def variables(self, name, environment):
        """The service's own variables in `environment` (values never printed)."""
        data = self._ask("query($p: String!, $e: String!, $s: String!) "
                         "{ variables(projectId: $p, environmentId: $e, serviceId: $s) }",
                         {"p": self.project_id, "e": self.environment_id(environment),
                          "s": self._known(name)})
        return dict(data["variables"] or {})

    def set_variable(self, name, environment, variable, value):
        """Set one variable without starting a deploy; the next deploy takes it."""
        self._ask("mutation($input: VariableUpsertInput!) { variableUpsert(input: $input) }",
                  {"input": {"projectId": self.project_id,
                             "environmentId": self.environment_id(environment),
                             "serviceId": self._known(name), "name": variable, "value": value,
                             "skipDeploys": True}})

    def set_variables(self, name, environment, values):
        """Set several variables in one change, without starting a deploy: either all are
        set or none is. BELIEVED: `variableCollectionUpsert`, from Railway's public GraphQL
        schema, never called in a trial."""
        self._ask("mutation($input: VariableCollectionUpsertInput!) { "
                  "variableCollectionUpsert(input: $input) }",
                  {"input": {"projectId": self.project_id,
                             "environmentId": self.environment_id(environment),
                             "serviceId": self._known(name), "variables": dict(values),
                             "skipDeploys": True}})

    def delete_variable(self, name, environment, variable):
        """Remove one variable of the service, without starting a deploy (the off state
        removes the Sentry DSN). BELIEVED: `variableDelete`, from Railway's public GraphQL
        schema, never called in a trial."""
        self._ask("mutation($input: VariableDeleteInput!) { variableDelete(input: $input) }",
                  {"input": {"projectId": self.project_id,
                             "environmentId": self.environment_id(environment),
                             "serviceId": self._known(name), "name": variable}})

    def create_custom_domain(self, name, environment, domain, port):
        self._ask("mutation($input: CustomDomainCreateInput!) { customDomainCreate(input: $input) "
                  "{ id } }", {"input": {"projectId": self.project_id, "domain": domain,
                                         "environmentId": self.environment_id(environment),
                                         "serviceId": self._known(name), "targetPort": port}})

    # Deploying.

    def latest_deployment(self, name, environment):
        data = self._ask("query($input: DeploymentListInput!) { deployments(first: 1, "
                         "input: $input) { edges { node { id status createdAt } } } }",
                         {"input": {"projectId": self.project_id,
                                    "environmentId": self.environment_id(environment),
                                    "serviceId": self._known(name)}})
        edges = data["deployments"]["edges"]
        return edges[0]["node"] if edges else None

    def up(self, name, environment, folder, message):
        """Upload `folder` (the commit's files), build and deploy it; with `--ci` the tool
        returns once the deploy has passed or failed its health check (SEEN Sat 2026-12-05:
        it ended "Deploy failed: Healthcheck failure", status 1), so the wait after it asks
        Railway once or twice. Railway's tool reads RAILWAY_API_TOKEN itself."""
        self._known(name)
        try:
            done = self._run([RAILWAY_CLI, "up", str(folder), "--path-as-root", "--ci",
                              "--project", self.project_id, "--environment", environment,
                              "--service", name, "--message", message],
                             capture_output=True, text=True)
        except FileNotFoundError:
            raise RailwayError(f"Railway's command-line tool ({RAILWAY_CLI}) is not installed "
                               "on this machine: see docs/guides/hosting.md, \"What you "
                               "need\"") from None
        if done.returncode != 0:
            tail = "\n".join((done.stdout + done.stderr).strip().splitlines()[-15:])
            if _LIMITED.search(tail):
                raise RateLimited(_limited_text(tail))
            raise RailwayError(f"railway up of {name} failed (status {done.returncode}):\n{tail}")
        return done.stdout

    def _known(self, name):
        service = self.service_id(name)
        if service is None:
            raise RailwayError(f"{name} does not exist in the Railway project; run the setup "
                               "command first")
        return service


def _limited_text(text):
    return ("Railway refused for asking too often (its limit is 1,000 requests an hour for "
            "the token, shared by everyone using it). Nothing more was asked; run the command "
            f"again later. Railway said: {text[:200]}")
