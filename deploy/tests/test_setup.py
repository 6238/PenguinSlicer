"""The setup command, against the stand-ins for Railway and Cloudflare."""

import pytest

from fakes import (CLIENT_ID, ENVIRONMENTS, PROJECT_DSN, FakeCloudflare, FakeRailway,
                   filled_settings, off_settings)
from penguin_deploy import config
from penguin_deploy.railway import RailwayError
from penguin_deploy.sentry import SentryRefused
from penguin_deploy.setup import (CredentialsFailed, SentryDsnMissing, Unsafe, dns_records,
                                  setup)

SETTINGS = filled_settings()
PROD = ENVIRONMENTS["production"]
HOST = "penguinslicer.popcornpenguins.com"
OWNER = {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct-0123456789abcdef",
         "PENGUINSLICER_ONSHAPE_CLIENT_SECRET": "made-up-secret",
         "PENGUINSLICER_R2_ACCESS_KEY_ID": "made-up-key-id",
         "PENGUINSLICER_R2_SECRET_ACCESS_KEY": "made-up-key"}


def keys():
    made = iter(["a" * 64, "b" * 64, "c" * 64, "d" * 64])
    return lambda size: next(made)


class Tried:
    """The owner's credentials' check, as the setup command runs it: its status, and when."""

    def __init__(self, status=0, railway=None):
        self.status, self.railway, self.calls = status, railway, []

    def __call__(self):
        self.calls.append(len(self.railway.calls) if self.railway else None)
        return self.status


def run(railway, cloudflare, environ=OWNER, settings=SETTINGS, **kwargs):
    said = []
    setup(settings, railway, cloudflare, environ, say=said.append,
          make_key=kwargs.pop("make_key", keys()),
          try_credentials=kwargs.pop("try_credentials", Tried()),
          read_dsn=kwargs.pop("read_dsn", lambda: PROJECT_DSN), **kwargs)
    return said


def front_vars(railway):
    return railway.variables("penguinslicer-front", "production")


def instance_of(railway, name):
    return railway.instances[(f"svc-{name}", PROD)]


def test_from_nothing_it_makes_the_buckets_services_variables_domain_and_records():
    railway, cloudflare = FakeRailway(), FakeCloudflare(["penguinslicer-trial-1206"])
    said = run(railway, cloudflare)
    assert cloudflare.bucket_rules["penguinslicer-connector"] == []       # cleared by a deploy
    assert cloudflare.buckets() == ["penguinslicer-connector", "penguinslicer-log", "penguinslicer-state",
                                    "penguinslicer-trial-1206"]
    assert cloudflare.bucket_rules["penguinslicer-state"][0]["conditions"] == {"prefix": "sliced/"}
    assert cloudflare.bucket_rules["penguinslicer-log"][0][
        "deleteObjectsTransition"]["condition"] == {"type": "Age", "maxAge": 7776000}
    assert cloudflare.bucket_rules["penguinslicer-trial-1206"] == []      # never touched
    front = front_vars(railway)
    assert front["PENGUIN_COOKIE_KEY"] == "a" * 64 and front["PENGUIN_RELAY_SECRET_KEY"] == "b" * 64
    assert front["PENGUIN_ONSHAPE_CLIENT_ID"] == CLIENT_ID
    assert front["PENGUIN_ONSHAPE_CLIENT_SECRET"] == "made-up-secret"
    assert not {"ONSHAPE_CLIENT_ID", "ONSHAPE_CLIENT_SECRET"} & set(front)
    assert front["PENGUIN_R2_ACCESS_KEY_ID"] == "made-up-key-id"
    assert front["RAILWAY_DEPLOYMENT_DRAINING_SECONDS"] == "45"
    assert front["PENGUIN_BEHIND_RAILWAY_EDGE"] == "1"
    sliced = railway.variables("penguinslicer-slice", "production")
    assert (sliced["PORT"], sliced["RAILWAY_DEPLOYMENT_DRAINING_SECONDS"],
            sliced["RAILWAY_DOCKERFILE_PATH"]) == ("8640", "30", "slice/Dockerfile")
    assert not any(k.startswith(("PENGUIN_ONSHAPE", "PENGUIN_R2", "PENGUIN_COOKIE"))
                   for k in sliced)
    instance = instance_of(railway, "penguinslicer-slice")
    assert (instance["healthcheckPath"], instance["region"]) == ("/health", "us-west2")
    assert {(r["type"], r["name"], r["proxied"]) for r in cloudflare.dns} == {
        ("CNAME", HOST, True), ("TXT", f"_railway-verify.{HOST}", False)}
    # Nothing of another service; no secret's value said.
    assert all(call[1] in config.SERVICES for call in railway.calls if len(call) > 1)
    text = "\n".join(said)
    assert not any(v in text for v in ("made-up-secret", "made-up-key", "a" * 64))
    # The security review's F7: the Cloudflare account's id is never printed.
    assert front["PENGUIN_R2_ENDPOINT"] == "https://acct-0123456789abcdef.r2.cloudflarestorage.com"
    assert "acct-0123456789abcdef" not in text
    assert "penguinslicer-front: PENGUIN_R2_ENDPOINT set (it holds the Cloudflare account's " \
           "id, not shown)" in said


def test_a_service_with_an_instance_elsewhere_only_is_added_here_with_new_keys():
    # Seen in the Railway project (Sat 2026-12-05): a service is one object across the
    # project's environments; one made in another environment has no instance here.
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    railway.services["penguinslicer-front"] = "svc-penguinslicer-front"
    said = run(railway, cloudflare)
    assert "penguinslicer-front: added to production" in said
    assert front_vars(railway)["PENGUIN_COOKIE_KEY"] == "a" * 64


def test_run_again_it_changes_nothing():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.calls.clear()
    cloudflare.calls.clear()
    assert run(railway, cloudflare) == []
    assert cloudflare.calls == []
    assert [c for c in railway.calls if c[0] not in ("resolve", "update_instance")] == []


def test_a_setting_changed_by_hand_is_put_back():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.set_variable("penguinslicer-slice", "production",
                         "RAILWAY_DEPLOYMENT_DRAINING_SECONDS", "300")
    instance_of(railway, "penguinslicer-slice")["healthcheckPath"] = None
    cloudflare.bucket_rules["penguinslicer-state"] = []
    cloudflare.dns[0]["proxied"] = False
    said = run(railway, cloudflare)
    assert "penguinslicer-slice: RAILWAY_DEPLOYMENT_DRAINING_SECONDS set to 30" in said
    assert "penguinslicer-slice: settings corrected: healthcheckPath" in said
    assert any(s.startswith("bucket penguinslicer-state: rule set") for s in said)
    assert f"DNS CNAME {HOST}: corrected" in said


def test_a_quoted_txt_record_is_the_same_record():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    txt = next(r for r in cloudflare.dns if r["type"] == "TXT")
    txt["content"] = f'"{txt["content"]}"'
    assert run(railway, cloudflare) == []


def test_one_of_the_r2_pair_without_the_other_stops_it_before_anything_changes():
    # The front server would refuse to start with half a credential.
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    environ = dict(OWNER)
    del environ["PENGUINSLICER_R2_SECRET_ACCESS_KEY"]
    with pytest.raises(config.MissingSecret) as stopped:
        run(railway, cloudflare, environ)
    assert stopped.value.names == ["PENGUINSLICER_R2_SECRET_ACCESS_KEY"]
    assert railway.calls == [] and cloudflare.calls == []


def test_the_client_id_left_empty_is_said_with_what_the_service_lacks_and_it_goes_on():
    # The owner's decision of Sat 2026-12-05: the front server then runs reduced.
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    said = []
    setup(filled_settings(""), railway, cloudflare, OWNER, say=said.append,
          make_key=keys(), try_credentials=Tried(), read_dsn=lambda: PROJECT_DSN)
    assert said[0] == ("not given: PENGUIN_ONSHAPE_CLIENT_ID (empty in deploy/settings.toml); "
                       "the front server will run without signing in with Onshape (nobody "
                       "can sign in; a browser signed in goes on), and says so at every start")
    assert "PENGUIN_ONSHAPE_CLIENT_ID" not in front_vars(railway)          # never set empty


def test_the_owners_credentials_are_tried_before_railway_is_touched():
    # The owner's steps promise it: the front server's pair writes and deletes in each
    # bucket, the read-only pair lists the log bucket and cannot write there.
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    tried = Tried(railway=railway)
    run(railway, cloudflare, try_credentials=tried)
    assert tried.calls == [0]
    # The buckets exist by then: the credentials are tried on them.
    assert ("create_bucket", "penguinslicer-state") in cloudflare.calls


def test_credentials_that_fail_their_check_stop_it_before_railway_is_touched():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    with pytest.raises(CredentialsFailed, match="nothing was given to Railway"):
        run(railway, cloudflare, try_credentials=Tried(1))
    assert railway.calls == []


def test_without_the_r2_pair_the_credential_is_not_tried():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    tried = Tried()
    said = run(railway, cloudflare, {k: v for k, v in OWNER.items() if "_R2_" not in k},
               try_credentials=tried)
    assert tried.calls == []
    assert "the owner's R2 credential was not tried: it is not given" in said
    assert any(s.startswith("not given: PENGUINSLICER_R2_ACCESS_KEY_ID; the front server "
                            "will run without the buckets at R2") for s in said)


def test_without_the_account_it_stops_naming_it():
    environ = dict(OWNER)
    del environ["POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"]
    with pytest.raises(config.MissingSecret, match="POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"):
        run(FakeRailway(), FakeCloudflare(), environ)


def test_without_any_owners_value_it_names_each_and_does_the_rest():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    said = run(railway, cloudflare, {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct"})
    assert sum(s.startswith("not given: ") for s in said) == 3
    front = front_vars(railway)
    assert "PENGUIN_COOKIE_KEY" in front and "PENGUIN_ONSHAPE_CLIENT_SECRET" not in front
    assert len(cloudflare.dns) == 2


def test_a_front_service_that_exists_without_a_key_is_refused_never_given_a_new_one():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    key = ("svc-penguinslicer-front", PROD)
    del railway.variables_of[key]["PENGUIN_RELAY_SECRET_KEY"]
    with pytest.raises(Unsafe, match="PENGUIN_RELAY_SECRET_KEY"):
        run(railway, cloudflare)
    assert "PENGUIN_RELAY_SECRET_KEY" not in railway.variables_of[key]


def test_a_run_cut_short_before_the_keys_is_taken_up_by_the_next():
    # The deploys review's note 7: both keys are set in one change, and a front service with
    # neither, never deployed, is given both by the next run.
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    railway.refuse_collection = True
    with pytest.raises(RailwayError):
        run(railway, cloudflare)
    key = ("svc-penguinslicer-front", PROD)
    assert not {"PENGUIN_COOKIE_KEY", "PENGUIN_RELAY_SECRET_KEY"} & set(
        railway.variables_of.get(key, {}))
    railway.refuse_collection = False
    said = run(railway, cloudflare)
    assert front_vars(railway)["PENGUIN_COOKIE_KEY"] == "a" * 64
    assert "penguinslicer-front: PENGUIN_RELAY_SECRET_KEY made at random and set (never " \
           "shown)" in said


def test_a_deployed_front_service_without_either_key_is_refused():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    key = ("svc-penguinslicer-front", PROD)
    for variable in ("PENGUIN_COOKIE_KEY", "PENGUIN_RELAY_SECRET_KEY"):
        del railway.variables_of[key][variable]
    instance_of(railway, "penguinslicer-front")["latestDeployment"] = {"id": "d1"}
    with pytest.raises(Unsafe, match="never been deployed"):
        run(railway, cloudflare)
    assert "PENGUIN_COOKIE_KEY" not in railway.variables_of[key]


def test_keys_are_kept_when_present():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    run(railway, cloudflare, make_key=lambda size: "e" * 64)
    assert front_vars(railway)["PENGUIN_COOKIE_KEY"] == "a" * 64


@pytest.mark.parametrize("kind, words", [("serviceDomains", "public domain"),
                                         ("customDomains", "custom domain")])
def test_a_slice_service_reachable_from_outside_fails_the_setup(kind, words):
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    instance_of(railway, "penguinslicer-slice")["domains"][kind].append(
        {"id": "d", "domain": "slice.up.railway.app"})
    with pytest.raises(Unsafe, match=words):
        run(railway, cloudflare)


def test_a_slice_service_with_a_tcp_proxy_fails_the_setup():
    # The security review's F2: a TCP proxy is a public host:port for any service.
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.proxies[("svc-penguinslicer-slice", PROD)] = [
        {"domain": "shortline.proxy.rlwy.net", "proxyPort": 31234, "applicationPort": 8640}]
    with pytest.raises(Unsafe, match="TCP proxy.*shortline.proxy.rlwy.net:31234"):
        run(railway, cloudflare)


@pytest.mark.parametrize("domains", [None, {}, {"serviceDomains": None, "customDomains": None},
                                     {"serviceDomains": []}, {"customDomains": []},
                                     {"serviceDomains": "x", "customDomains": []}, []])
def test_an_answer_about_the_slice_services_domains_that_cannot_be_read_fails_closed(domains):
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    instance_of(railway, "penguinslicer-slice")["domains"] = domains
    with pytest.raises(Unsafe, match="could not be read"):
        run(railway, cloudflare)


@pytest.mark.parametrize("proxies", [None, {}, "x", [None]])
def test_an_answer_about_tcp_proxies_that_cannot_be_read_fails_closed(proxies):
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.proxies[("svc-penguinslicer-slice", PROD)] = proxies
    with pytest.raises(Unsafe, match="could not be read"):
        run(railway, cloudflare)


def test_a_front_service_with_a_tcp_proxy_is_refused_too():
    # Nothing of PenguinSlicer's is reached but through its one address.
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.proxies[("svc-penguinslicer-front", PROD)] = [
        {"domain": "x.proxy.rlwy.net", "proxyPort": 1, "applicationPort": 8080}]
    with pytest.raises(Unsafe, match="penguinslicer-front has a TCP proxy"):
        run(railway, cloudflare)


def test_variables_the_settings_file_does_not_name_are_reported_and_left():
    # The security review's F6.
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    for name, value in (("PENGUIN_ONSHAPE_TOKEN_URL", "http://evil.example/t"),
                        ("PENGUIN_COOKIE_KEY_PREVIOUS", "f" * 64),
                        ("RAILWAY_RUN_UID", "0")):
        railway.set_variable("penguinslicer-front", "production", name, value)
    railway.set_variable("penguinslicer-slice", "production", "EXTRA", "1")
    said = run(railway, cloudflare)
    assert [s for s in said if "not named" in s] == [
        "penguinslicer-slice: EXTRA is set at Railway and not named in the settings file; "
        "left as it is",
        "penguinslicer-front: PENGUIN_COOKIE_KEY_PREVIOUS is set at Railway and not named in "
        "the settings file; left as it is",
        "penguinslicer-front: PENGUIN_ONSHAPE_TOKEN_URL is set at Railway and not named in "
        "the settings file; left as it is"]
    assert "http://evil.example/t" not in "\n".join(said) and "f" * 64 not in "\n".join(said)
    assert front_vars(railway)["PENGUIN_ONSHAPE_TOKEN_URL"] == "http://evil.example/t"


def test_an_existing_slice_service_is_brought_to_the_file_not_created():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    railway.create_service("penguinslicer-slice", "production")
    railway.set_variable("penguinslicer-slice", "production",
                         "RAILWAY_DEPLOYMENT_DRAINING_SECONDS", "300")
    railway.calls.clear()
    said = run(railway, cloudflare)
    assert ("create_service", "penguinslicer-slice", "production") not in railway.calls
    assert "penguinslicer-slice: RAILWAY_DEPLOYMENT_DRAINING_SECONDS set to 30" in said


def test_settings_naming_another_site_reach_neither_railway_nor_cloudflare():
    # The security review's F1, past the loader: settings made by hand with another address
    # or zone are refused before anything is asked.
    from dataclasses import replace

    for settings in (replace(SETTINGS, environment=replace(
            SETTINGS.environment, address="https://www.popcornpenguins.com")),
            replace(SETTINGS, zone="example.org")):
        railway, cloudflare = FakeRailway(), FakeCloudflare()
        with pytest.raises(config.Refused):
            setup(settings, railway, cloudflare, OWNER, say=lambda s: None,
                  try_credentials=Tried(), read_dsn=lambda: PROJECT_DSN)
        assert railway.calls == [] and cloudflare.calls == []


def test_a_record_railway_asks_for_under_another_name_is_refused():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    domain = instance_of(railway, "penguinslicer-front")["domains"]["customDomains"][0]
    domain["status"]["verificationDnsHost"] = "_railway-verify.www"
    with pytest.raises(config.Refused, match="_railway-verify.www.popcornpenguins.com"):
        run(railway, cloudflare)


def test_the_dns_records_railway_asks_for():
    domain = {"domain": HOST, "status": {
        "verificationDnsHost": "_railway-verify.penguinslicer", "verificationToken": "abc",
        "dnsRecords": [{"recordType": "DNS_RECORD_TYPE_CNAME", "requiredValue": "x.up.railway.app"},
                       {"recordType": "DNS_RECORD_TYPE_A", "requiredValue": "1.2.3.4"}]}}
    assert dns_records(domain, "popcornpenguins.com") == [
        {"type": "CNAME", "name": HOST, "content": "x.up.railway.app", "proxied": True, "ttl": 1},
        {"type": "TXT", "name": f"_railway-verify.{HOST}", "content": "railway-verify=abc",
         "proxied": False, "ttl": 1}]
    assert dns_records({"domain": "d", "status": None}, "popcornpenguins.com") == []


# Sentry's DSN and requirement (the plan, decision 23 and "The off state").

SERVICES = ("penguinslicer-slice", "penguinslicer-front")
DSN, REQUIRED = config.SENTRY_DSN_VARIABLE, config.SENTRY_REQUIRED_VARIABLE


def refusing():
    raise SentryRefused("reading the project penguinslicer answered 403: refused")


def sentry_calls(railway, name):
    return [c[3] for c in railway.calls
            if c[0] in ("set_variable", "delete_variable") and c[1] == name
            and c[3] in (DSN, REQUIRED)]


def test_each_service_is_given_the_dsn_first_then_the_requirement_and_the_dsn_is_never_said():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    said = run(railway, cloudflare)
    for name in SERVICES:
        assert sentry_calls(railway, name) == [DSN, REQUIRED]
        values = railway.variables(name, "production")
        assert (values[DSN], values[REQUIRED]) == (PROJECT_DSN, "1")
        assert f"{name}: {DSN} set from Sentry (never shown)" in said
    text = "\n".join(said)
    assert PROJECT_DSN not in text and PROJECT_DSN.split("@")[0][8:] not in text
    assert not [s for s in said if DSN in s and "not named" in s]


def test_the_dsn_is_read_once_and_a_second_run_changes_nothing():
    railway, cloudflare, reads = FakeRailway(), FakeCloudflare(), []

    def read():
        reads.append(1)
        return PROJECT_DSN

    run(railway, cloudflare, read_dsn=read)
    railway.calls.clear()
    assert run(railway, cloudflare, read_dsn=read) == []
    assert len(reads) == 2
    assert [c for c in railway.calls if c[0] in ("set_variable", "delete_variable")] == []


def test_a_new_dsn_after_a_new_key_is_written_over_the_old():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    newer = PROJECT_DSN.replace("0123456789abcdef", "abcdef0123456789")
    said = run(railway, cloudflare, read_dsn=lambda: newer)
    assert all(railway.variables(n, "production")[DSN] == newer for n in SERVICES)
    assert newer not in "\n".join(said)


def test_a_first_run_sentry_refuses_writes_neither_and_names_each_service_after_the_rest():
    railway, cloudflare, said = FakeRailway(), FakeCloudflare(), []
    with pytest.raises(SentryDsnMissing) as stopped:
        setup(SETTINGS, railway, cloudflare, OWNER, say=said.append, make_key=keys(),
              try_credentials=Tried(), read_dsn=refusing)
    assert stopped.value.names == list(SERVICES)
    assert "sentry: DSN not read, left as it was" in said[0] or any(
        s.startswith("sentry: DSN not read, left as it was") for s in said)
    for name in SERVICES:
        assert not {DSN, REQUIRED} & set(railway.variables(name, "production"))
    # Everything else was set: the domain's records are the last of the run.
    assert {r["type"] for r in cloudflare.dns} == {"CNAME", "TXT"}
    assert railway.variables("penguinslicer-front", "production")["PORT"] == "8080"


def test_a_later_run_sentry_refuses_leaves_the_stored_dsn_and_goes_on():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.calls.clear()
    said = run(railway, cloudflare, read_dsn=refusing)
    assert any(s.startswith("sentry: DSN not read, left as it was") for s in said)
    assert all(railway.variables(n, "production")[DSN] == PROJECT_DSN for n in SERVICES)
    assert [c for c in railway.calls if c[0] in ("set_variable", "delete_variable")] == []


def test_a_dsn_stored_without_the_requirement_is_given_it_though_sentry_refuses():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    for name in SERVICES:
        railway.delete_variable(name, "production", REQUIRED)
    run(railway, cloudflare, read_dsn=refusing)
    assert all(railway.variables(n, "production")[REQUIRED] == "1" for n in SERVICES)


def test_the_off_state_writes_the_requirement_0_first_then_removes_the_dsn():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.calls.clear()
    reads = []
    said = run(railway, cloudflare, settings=off_settings(), read_dsn=lambda: reads.append(1))
    assert reads == []                       # no service takes the DSN: Sentry is not asked
    for name in SERVICES:
        assert sentry_calls(railway, name) == [REQUIRED, DSN]
        assert [c[0] for c in railway.calls if c[1:2] == (name,) and c[-1] in (DSN, REQUIRED)] \
            == ["set_variable", "delete_variable"]
        values = railway.variables(name, "production")
        assert values[REQUIRED] == "0" and DSN not in values
        assert f"{name}: {DSN} removed (Sentry off)" in said
    railway.calls.clear()
    assert run(railway, cloudflare, settings=off_settings()) == []
    assert [c for c in railway.calls if c[0] in ("set_variable", "delete_variable")] == []


def test_the_off_state_from_nothing_sets_the_requirement_0_and_removes_nothing():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare, settings=off_settings())
    for name in SERVICES:
        assert railway.variables(name, "production")[REQUIRED] == "0"
        assert sentry_calls(railway, name) == [REQUIRED]
