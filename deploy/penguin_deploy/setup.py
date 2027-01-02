"""The setup command: the hosted environment brought to the settings file
(docs/specs/2026-12-05-phase-3-hosting-design.md, "Setting up, deploying, checking").

It creates what does not exist and corrects what differs, and can be run again at any time:
the two buckets and their rules; the two services, their settings and non-secret variables;
the owner's secrets and the private variables copied from the environment (a private variable
not given stays as it is at Railway); the custom domain and its two DNS records.
It makes the cookie key and the relay's secret key only when it creates the front service;
either absent from a front service that already exists stops it, since a new key signs every
user out or unpairs every printer. It fails when either service can be reached from outside
but through the front service's one address: a public domain or a TCP proxy, or an answer
about them it cannot read (fail closed). Before it gives Railway anything it tries the owner's
R2 credentials (`try_credentials`: the front server's `check-credentials`).

It prints what it changed, by name; never a value of a secret or of a private variable, nor
the Cloudflare account's id. It reports, and leaves, a variable at Railway the settings file does not name. It changes
no service, bucket or record but PenguinSlicer's (`config.guard_*`).
"""

import secrets as random_source

from . import config
from .cloudflare import lifecycle_rule

ACCOUNT_VARIABLE = "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"


class Unsafe(Exception):
    """Something at Railway the setup command will not correct by itself; the message says
    what and what to do."""


class CredentialsFailed(Exception):
    """The owner's R2 credentials did not pass their check; its report was printed."""


def owner_secrets_missing(settings, environ):
    """What the owner has still to give: a setting left empty in the settings file (named
    with the file), or a variable an owner's secret arrives in that is absent."""
    missing = [f"{name} (empty in deploy/settings.toml)"
               for service in settings.ordered_services()
               for name, value in sorted(service.variables.items()) if value == ""]
    sources = [source for service in settings.ordered_services()
               for source in settings.owner_secrets(service.name).values()]
    for source in sources:
        if not environ.get(source) and source not in missing:
            missing.append(source)
    return missing


#: What the front server lacks without each value the owner makes: it then runs its reduced
#: form (the owner's decision of Sat 2026-12-05), which it says at every start.
LACKS = {"PENGUIN_ONSHAPE_CLIENT_ID (empty in deploy/settings.toml)":
         "signing in with Onshape (nobody can sign in; a browser signed in goes on)",
         "PENGUINSLICER_ONSHAPE_CLIENT_SECRET":
         "signing in with Onshape (nobody can sign in; a browser signed in goes on)",
         "PENGUINSLICER_R2_ACCESS_KEY_ID": "the buckets at R2 (both kept on the container's "
                                           "own disk, lost at every deploy or restart)",
         "PENGUINSLICER_R2_SECRET_ACCESS_KEY": "the buckets at R2 (both kept on the "
                                               "container's own disk, lost at every deploy "
                                               "or restart)"}
R2_PAIR = ("PENGUINSLICER_R2_ACCESS_KEY_ID", "PENGUINSLICER_R2_SECRET_ACCESS_KEY")


def owner_values_complete(settings, environ):
    """Whether every value the owner makes is given: the front server will then run whole."""
    return not owner_secrets_missing(settings, environ)


class SentryDsnMissing(Exception):
    """Services marked `sentry_dsn = true` that hold no DSN after the setup command: each runs
    without Sentry, and was given no requirement. `names` lists them."""

    def __init__(self, names):
        self.names = list(names)
        super().__init__(
            f"no Sentry DSN for {', '.join(self.names)}: Sentry did not give one and none was "
            f"stored, so {config.SENTRY_REQUIRED_VARIABLE} was not written there and each runs "
            "without Sentry. Run make -C deploy sentry-setup, then the setup command again "
            "(docs/guides/hosting.md)")


def setup(settings, railway, cloudflare, environ, *, say, try_credentials, read_dsn,
          make_key=random_source.token_hex):
    """Bring the hosted environment to the settings file. `say(text)` reports each change.
    A value the owner makes that is absent is said, with what the front server will lack,
    and the rest goes on: the front server then runs its reduced form. One of the R2 pair
    without the other stops it (`config.MissingSecret`), since the front server would refuse
    to start. `try_credentials()` gives the status of the owner's credential's check, run
    when the R2 pair is given, once the buckets exist and before Railway is asked anything;
    not 0 raises `CredentialsFailed`.

    Sentry (the plan's decision 23 and "The off state"): `read_dsn()` gives the project's DSN
    or raises; it is asked once, only when a service is marked `sentry_dsn = true`. Such a
    service is given `PENGUIN_SENTRY_DSN` first, and `PENGUIN_SENTRY_REQUIRED` only once it
    holds a DSN (read now, or stored before), so no service ever holds the requirement without
    the DSN. When the DSN cannot be read, the one stored is left; a marked service holding
    none raises `SentryDsnMissing` after everything else is set. A service marked `false` is
    given its requirement ("0") first, then its DSN is removed."""
    env = settings.environment
    environment = config.guard_environment(env.name)
    config.guard_zone(settings.zone)
    if env.address != config.ADDRESS:
        raise config.Refused(f"the address {env.address!r} is not PenguinSlicer's")
    account = environ.get(ACCOUNT_VARIABLE)
    if not account:
        raise config.MissingSecret([ACCOUNT_VARIABLE])
    missing = owner_secrets_missing(settings, environ)
    half = [name for name in R2_PAIR if name in missing]
    if len(half) == 1:
        raise config.MissingSecret(half)
    for name in missing:
        say(f"not given: {name}; the front server will run without "
            f"{LACKS.get(name, 'it')}, and says so at every start")
    _buckets(settings, env, cloudflare, say)
    if half:
        say("the owner's R2 credential was not tried: it is not given")
    elif try_credentials() != 0:
        raise CredentialsFailed("the owner's R2 credential did not pass its check (its "
                                "report is above); nothing was given to Railway")
    railway.resolve(settings.project_id)
    dsn = _dsn(settings, read_dsn, say)
    without = []
    for service in settings.ordered_services():
        if not _service(settings, environment, service, railway, environ, say, make_key, dsn):
            without.append(service.name)
    _domain(settings, env, railway, cloudflare, say)
    if without:
        raise SentryDsnMissing(without)


def _dsn(settings, read_dsn, say):
    """The project's DSN, read once when a service takes it; None when it was not read."""
    if not any(s.sentry_dsn for s in settings.ordered_services()):
        return None
    try:
        return read_dsn()
    except Exception as exc:  # noqa: BLE001 - Sentry not answering leaves the stored DSN
        say(f"sentry: DSN not read, left as it was ({exc})")
        return None


def _sentry_variables(environment, service, railway, current, wanted, dsn, say):
    """The DSN and the requirement, in the order that never leaves the requirement without
    the DSN; True when the service ends as it should (a marked one holding a DSN)."""
    dsn_name, required = config.SENTRY_DSN_VARIABLE, config.SENTRY_REQUIRED_VARIABLE
    if not service.sentry_dsn:
        if wanted is not None and current.get(required) != wanted:
            railway.set_variable(service.name, environment, required, wanted)
            say(f"{service.name}: {required} set to {wanted}")
        if dsn_name in current:
            railway.delete_variable(service.name, environment, dsn_name)
            say(f"{service.name}: {dsn_name} removed (Sentry off)")
        return True
    if dsn and current.get(dsn_name) != dsn:
        railway.set_variable(service.name, environment, dsn_name, dsn)
        say(f"{service.name}: {dsn_name} set from Sentry (never shown)")
    if not (dsn or current.get(dsn_name)):
        return False
    if wanted is not None and current.get(required) != wanted:
        railway.set_variable(service.name, environment, required, wanted)
        say(f"{service.name}: {required} set to {wanted}")
    return True


def _buckets(settings, env, cloudflare, say):
    existing = cloudflare.buckets()
    for kind, name in (("state", env.state_bucket), ("log", env.log_bucket)):
        config.guard_bucket(name)
        if name not in existing:
            cloudflare.create_bucket(name)
            say(f"bucket {name}: created")
        rule = settings.buckets[kind]
        want = [lifecycle_rule(f"{kind}-delete-old", rule["delete_prefix"], rule["delete_after_s"])]
        if _rules(cloudflare.lifecycle(name)) != _rules(want):
            cloudflare.set_lifecycle(name, want)
            say(f"bucket {name}: rule set, files under {rule['delete_prefix'] or 'every name'} "
                f"deleted {rule['delete_after_s']} s after they were last stored")
    # The connector bucket has no such rule: the deploy command clears it up.
    if config.guard_bucket(env.connector_bucket) not in existing:
        cloudflare.create_bucket(env.connector_bucket)
        say(f"bucket {env.connector_bucket}: created")


def _rules(rules):
    """What a list of rules says, in a form two of them can be compared by."""
    return sorted((bool(r.get("enabled")), r.get("conditions", {}).get("prefix", ""),
                   (r.get("deleteObjectsTransition") or {}).get("condition", {}).get("maxAge"))
                  for r in rules)


def _service(settings, environment, service, railway, environ, say, make_key, dsn):
    # "Created" is of this environment: a Railway service is one object across the project's
    # environments, and one with no instance in this environment is new here.
    created = False
    if railway.service_id(service.name) is None:
        railway.create_service(service.name, environment)
        created = True
        say(f"{service.name}: created in {environment}")
    elif railway.instance(service.name, environment) is None:
        railway.add_to_environment(service.name, environment)
        created = True
        say(f"{service.name}: added to {environment}")
    current = railway.variables(service.name, environment)
    # The keys first, every one made before any is set and all set in one change, so that no
    # run cut short leaves a front service holding one key and not the other. A service with
    # none of them and never deployed has served nobody: its keys are made too, so a run cut
    # short between the creation and the keys is taken up by the next run (the deploys
    # review's note 7).
    absent = [v for v in service.made_keys if not current.get(v)]
    if absent:
        fresh = created or (len(absent) == len(service.made_keys)
                            and not (railway.instance(service.name, environment) or {}).get(
                                "latestDeployment"))
        if not fresh:
            raise Unsafe(f"{service.name} in {environment} exists without {absent[0]}. A new "
                         "key would sign every user out or unpair every printer, so the setup "
                         "command makes one only for a service that has never been deployed. "
                         "Follow docs/guides/hosting.md, \"Replacing a secret\", to set it by "
                         "hand.")
        made = {variable: make_key(service.made_keys[variable]) for variable in absent}
        railway.set_variables(service.name, environment, made)
        for variable in absent:
            say(f"{service.name}: {variable} made at random and set (never shown)")
    instance = railway.instance(service.name, environment)
    _reachable_only_as_designed(service, instance, railway, environment)
    _settings(settings, environment, service, instance, railway, say)
    account = environ[ACCOUNT_VARIABLE]
    want = settings.variables(service.name, account)
    required = want.pop(config.SENTRY_REQUIRED_VARIABLE, None)
    for variable, value in sorted(want.items()):
        if value != "" and current.get(variable) != value:
            railway.set_variable(service.name, environment, variable, value)
            if account in value:
                # The security review's F7: a run's output may be pasted where the public
                # repository's readers see it.
                say(f"{service.name}: {variable} set (it holds the Cloudflare account's id, "
                    "not shown)")
            else:
                say(f"{service.name}: {variable} set to {value}")
    given = {**settings.owner_secrets(service.name), **settings.private_variables(service.name)}
    for variable, source in sorted(given.items()):
        value = environ.get(source)
        if value == config.NOBODY and variable in settings.private_variables(service.name):
            if variable in current:
                railway.delete_variable(service.name, environment, variable)
                say(f"{service.name}: {variable} removed ({source} is {config.NOBODY})")
        elif value and current.get(variable) != value:
            railway.set_variable(service.name, environment, variable, value)
            say(f"{service.name}: {variable} set from {source} (never shown)")
    whole = _sentry_variables(environment, service, railway, current, required, dsn, say)
    named = set(want) | set(given) | set(service.made_keys) \
        | {config.RELEASE_VARIABLE, config.DEPLOYED_VARIABLE, config.SENTRY_DSN_VARIABLE,
           config.SENTRY_REQUIRED_VARIABLE}
    for variable in sorted(current):
        # Railway's own variables (RAILWAY_*) are Railway's, not a setting changed by hand.
        if variable not in named and not variable.startswith("RAILWAY_"):
            say(f"{service.name}: {variable} is set at Railway and not named in the settings "
                "file; left as it is")
    return whole


def _reachable_only_as_designed(service, instance, railway, environment):
    """Fail unless Railway's answers show the service reachable from outside only as the
    settings file says: the slice service by no domain at all, neither by any TCP proxy. An
    answer of a shape not expected cannot show it safe, so it fails too (the security
    review's F2)."""
    domains = (instance or {}).get("domains")
    if not isinstance(domains, dict) or not all(
            isinstance(domains.get(kind), list) for kind in ("serviceDomains", "customDomains")):
        raise Unsafe(f"Railway's answer about {service.name}'s domains could not be read, so "
                     "it is not shown to be unreachable from outside; run the setup command "
                     "again, and if it repeats, look at the service's Settings, Networking in "
                     "Railway's dashboard.")
    if not service.public and domains["serviceDomains"]:
        raise Unsafe(f"{service.name} has a public domain at Railway "
                     f"({', '.join(str(d.get('domain')) for d in domains['serviceDomains'])}). "
                     "Its HTTP interface has no sign-in and must be reachable only over the "
                     "private network: remove the domain in Railway's dashboard (the "
                     "service's Settings, Networking), then run the setup command again.")
    if not service.public and domains["customDomains"]:
        raise Unsafe(f"{service.name} has a custom domain at Railway; remove it.")
    proxies = railway.tcp_proxies(service.name, environment)
    if not isinstance(proxies, list) or not all(isinstance(p, dict) for p in proxies):
        raise Unsafe(f"Railway's answer about {service.name}'s TCP proxies could not be read, "
                     "so it is not shown to be unreachable from outside; run the setup "
                     "command again.")
    if proxies:
        where = ", ".join(f"{p.get('domain')}:{p.get('proxyPort')}" for p in proxies)
        raise Unsafe(f"{service.name} has a TCP proxy at Railway ({where}), a public way in "
                     "that the design has none of: remove it in Railway's dashboard (the "
                     "service's Settings, Networking), then run the setup command again.")


#: The settings sent on every run (Railway's interface takes the same value again without a
#: deploy); the first five are read back to say what differed.
def _wanted_settings(settings, service):
    return {"healthcheckPath": service.health_path,
            "healthcheckTimeout": service.health_timeout_s,
            "restartPolicyType": settings.restart_policy,
            "restartPolicyMaxRetries": settings.restart_retries,
            "sleepApplication": False,
            "multiRegionConfig": {settings.region: {"numReplicas": 1}}}


def _settings(settings, environment, service, instance, railway, say):
    want = _wanted_settings(settings, service)
    differ = [name for name in ("healthcheckPath", "healthcheckTimeout", "restartPolicyType",
                                "restartPolicyMaxRetries", "sleepApplication")
              if (instance or {}).get(name) != want[name]]
    railway.update_instance(service.name, environment, want)
    if differ:
        say(f"{service.name}: settings corrected: {', '.join(differ)}")


def _domain(settings, env, railway, cloudflare, say):
    front = next(s for s in settings.ordered_services() if s.public)
    # The name and the zone are the code's constants, never the settings file's (F1).
    host, zone = config.HOST, config.ZONE
    instance = railway.instance(front.name, env.name)
    customs = ((instance or {}).get("domains") or {}).get("customDomains") or []
    if not any(d["domain"] == host for d in customs):
        railway.create_custom_domain(front.name, env.name, host, int(front.variables["PORT"]))
        say(f"{front.name}: custom domain {host} added at Railway")
        customs = (railway.instance(front.name, env.name)["domains"]["customDomains"])
    [domain] = [d for d in customs if d["domain"] == host]
    records = dns_records(domain, zone)
    for record in records:          # every name checked before any record is written
        config.guard_dns_name(record["name"])
    for record in records:
        found = [r for r in cloudflare.records(zone, record["name"])
                 if r["type"] == record["type"]]
        if not found:
            cloudflare.create_record(zone, record)
            say(f"DNS {record['type']} {record['name']}: created")
        elif not _same(found[0], record):
            cloudflare.update_record(zone, found[0]["id"], record)
            say(f"DNS {record['type']} {record['name']}: corrected")


def dns_records(domain, zone):
    """The two records Railway asks for its custom domain: the CNAME to its target, proxied
    through Cloudflare, and the TXT that verifies it (SEEN, trials/railway.md, D)."""
    status = domain.get("status") or {}
    records = []
    for record in status.get("dnsRecords") or []:
        if record.get("recordType") in ("DNS_RECORD_TYPE_CNAME", "CNAME"):
            records.append({"type": "CNAME", "name": domain["domain"],
                            "content": record["requiredValue"], "proxied": True, "ttl": 1})
    host, token = status.get("verificationDnsHost"), status.get("verificationToken")
    if host and token:
        name = host if host.endswith("." + zone) else f"{host}.{zone}"
        content = token if token.startswith("railway-verify=") else f"railway-verify={token}"
        records.append({"type": "TXT", "name": name, "content": content, "proxied": False,
                        "ttl": 1})
    return records


def _same(found, record):
    """Whether a record Cloudflare holds says what `record` asks (a TXT's content may come
    back quoted; a TXT is never proxied)."""
    return (found.get("content", "").strip('"') == record["content"]
            and bool(found.get("proxied")) == record["proxied"])
