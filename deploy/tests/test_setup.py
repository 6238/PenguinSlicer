"""The setup command, against the stand-ins for Railway and Cloudflare."""

import pytest

from fakes import ENVIRONMENTS, FakeCloudflare, FakeRailway
from penguin_deploy import config
from penguin_deploy.setup import Unsafe, dns_records, setup

SETTINGS = config.load()
OWNER = {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct",
         "PENGUINSLICER_ONSHAPE_CLIENT_ID": "made-up-id",
         "PENGUINSLICER_ONSHAPE_CLIENT_SECRET": "made-up-secret",
         "PENGUINSLICER_STAGING_R2_ACCESS_KEY_ID": "made-up-key-id",
         "PENGUINSLICER_STAGING_R2_SECRET_ACCESS_KEY": "made-up-key"}


def keys():
    made = iter(["a" * 64, "b" * 64, "c" * 64, "d" * 64])
    return lambda size: next(made)


def run(railway, cloudflare, environ=OWNER, environment="staging", **kwargs):
    said = []
    setup(SETTINGS, environment, railway, cloudflare, environ, say=said.append,
          make_key=kwargs.pop("make_key", keys()), **kwargs)
    return said


def front_vars(railway, environment="staging"):
    return railway.variables("penguinslicer-front", environment)


def test_from_nothing_it_makes_the_buckets_services_variables_domain_and_records():
    railway, cloudflare = FakeRailway(), FakeCloudflare(["penguinslicer-trial-1206"])
    said = run(railway, cloudflare)
    assert cloudflare.buckets() == ["penguinslicer-staging-log", "penguinslicer-staging-state",
                                    "penguinslicer-trial-1206"]
    assert cloudflare.bucket_rules["penguinslicer-staging-state"][0]["conditions"] == {
        "prefix": "sliced/"}
    assert cloudflare.bucket_rules["penguinslicer-staging-log"][0][
        "deleteObjectsTransition"]["condition"] == {"type": "Age", "maxAge": 7776000}
    assert cloudflare.bucket_rules["penguinslicer-trial-1206"] == []      # never touched
    front = front_vars(railway)
    assert front["PENGUIN_COOKIE_KEY"] == "a" * 64 and front["PENGUIN_RELAY_SECRET_KEY"] == "b" * 64
    assert front["ONSHAPE_CLIENT_ID"] == "made-up-id"
    assert front["PENGUIN_R2_ACCESS_KEY_ID"] == "made-up-key-id"
    assert front["RAILWAY_DEPLOYMENT_DRAINING_SECONDS"] == "45"
    assert front["PENGUIN_BEHIND_RAILWAY_EDGE"] == "1"
    sliced = railway.variables("penguinslicer-slice", "staging")
    assert (sliced["PORT"], sliced["RAILWAY_DEPLOYMENT_DRAINING_SECONDS"],
            sliced["RAILWAY_DOCKERFILE_PATH"]) == ("8640", "30", "slice/Dockerfile")
    assert not any(k.startswith(("ONSHAPE", "PENGUIN_R2", "PENGUIN_COOKIE")) for k in sliced)
    instance = railway.instance("penguinslicer-slice", "staging")
    assert (instance["healthcheckPath"], instance["region"]) == ("/health", "us-west2")
    assert {(r["type"], r["name"], r["proxied"]) for r in cloudflare.dns} == {
        ("CNAME", "penguinslicer-staging.popcornpenguins.com", True),
        ("TXT", "_railway-verify.penguinslicer-staging.popcornpenguins.com", False)}
    # Nothing in production, nothing of another service; no secret's value said.
    assert all(call[2] == "staging" for call in railway.calls if len(call) > 2)
    text = "\n".join(said)
    assert not any(v in text for v in ("made-up-secret", "made-up-key", "a" * 64))


def test_run_again_it_changes_nothing():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.calls.clear()
    cloudflare.calls.clear()
    said = run(railway, cloudflare)
    assert said == []
    assert cloudflare.calls == []
    assert [c for c in railway.calls if c[0] not in ("resolve", "update_instance")] == []


def test_a_setting_changed_by_hand_is_put_back():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.set_variable("penguinslicer-slice", "staging",
                         "RAILWAY_DEPLOYMENT_DRAINING_SECONDS", "300")
    railway.instances[("svc-penguinslicer-slice", ENVIRONMENTS["staging"])][
        "healthcheckPath"] = None
    cloudflare.bucket_rules["penguinslicer-staging-state"] = []
    cloudflare.dns[0]["proxied"] = False
    said = run(railway, cloudflare)
    assert "penguinslicer-slice: RAILWAY_DEPLOYMENT_DRAINING_SECONDS set to 30" in said
    assert "penguinslicer-slice: settings corrected: healthcheckPath" in said
    assert any(s.startswith("bucket penguinslicer-staging-state: rule set") for s in said)
    assert "DNS CNAME penguinslicer-staging.popcornpenguins.com: corrected" in said


def test_a_quoted_txt_record_is_the_same_record():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    txt = next(r for r in cloudflare.dns if r["type"] == "TXT")
    txt["content"] = f'"{txt["content"]}"'
    assert run(railway, cloudflare) == []


def test_an_owner_secret_absent_stops_it_before_anything_changes():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    environ = dict(OWNER)
    del environ["PENGUINSLICER_STAGING_R2_SECRET_ACCESS_KEY"]
    del environ["PENGUINSLICER_ONSHAPE_CLIENT_ID"]
    with pytest.raises(config.MissingSecret) as stopped:
        run(railway, cloudflare, environ)
    assert stopped.value.names == ["PENGUINSLICER_ONSHAPE_CLIENT_ID",
                                   "PENGUINSLICER_STAGING_R2_SECRET_ACCESS_KEY"]
    assert railway.calls == [] and cloudflare.calls == []


def test_without_the_account_it_stops_naming_it():
    environ = dict(OWNER)
    del environ["POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"]
    with pytest.raises(config.MissingSecret, match="POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"):
        run(FakeRailway(), FakeCloudflare(), environ)


def test_allowed_to_go_on_without_owner_secrets_it_does_the_rest_then_names_them():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    environ = {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct"}
    with pytest.raises(config.MissingSecret) as stopped:
        run(railway, cloudflare, environ, allow_missing_secrets=True)
    assert len(stopped.value.names) == 4
    front = front_vars(railway)
    assert "PENGUIN_COOKIE_KEY" in front and "ONSHAPE_CLIENT_ID" not in front
    assert len(cloudflare.dns) == 2


def test_a_front_service_that_exists_without_a_key_is_refused_never_given_a_new_one():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    key = ("svc-penguinslicer-front", ENVIRONMENTS["staging"])
    del railway.variables_of[key]["PENGUIN_RELAY_SECRET_KEY"]
    with pytest.raises(Unsafe, match="PENGUIN_RELAY_SECRET_KEY"):
        run(railway, cloudflare)
    assert "PENGUIN_RELAY_SECRET_KEY" not in railway.variables_of[key]


def test_keys_are_kept_when_present():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    run(railway, cloudflare, make_key=lambda size: "e" * 64)
    assert front_vars(railway)["PENGUIN_COOKIE_KEY"] == "a" * 64


def test_a_slice_service_with_a_public_domain_fails_the_setup():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.instances[("svc-penguinslicer-slice", ENVIRONMENTS["staging"])]["domains"][
        "serviceDomains"].append({"id": "d", "domain": "slice-staging.up.railway.app"})
    with pytest.raises(Unsafe, match="public domain"):
        run(railway, cloudflare)


def test_a_slice_service_with_a_custom_domain_fails_the_setup():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    run(railway, cloudflare)
    railway.instances[("svc-penguinslicer-slice", ENVIRONMENTS["staging"])]["domains"][
        "customDomains"].append({"id": "d", "domain": "slice.popcornpenguins.com"})
    with pytest.raises(Unsafe, match="custom domain"):
        run(railway, cloudflare)


def test_an_existing_slice_service_is_brought_to_the_file_not_created():
    railway, cloudflare = FakeRailway(), FakeCloudflare()
    railway.create_service("penguinslicer-slice", "staging")
    railway.set_variable("penguinslicer-slice", "staging", "RAILWAY_DEPLOYMENT_DRAINING_SECONDS",
                         "300")
    railway.calls.clear()
    said = run(railway, cloudflare)
    assert ("create_service", "penguinslicer-slice", "staging") not in railway.calls
    assert "penguinslicer-slice: RAILWAY_DEPLOYMENT_DRAINING_SECONDS set to 30" in said


def test_an_environment_not_one_of_the_two_is_refused():
    with pytest.raises(config.Refused):
        run(FakeRailway(), FakeCloudflare(), environment="qa")


def test_the_dns_records_railway_asks_for():
    domain = {"domain": "penguinslicer-staging.popcornpenguins.com", "status": {
        "verificationDnsHost": "_railway-verify.penguinslicer-staging",
        "verificationToken": "abc",
        "dnsRecords": [{"recordType": "DNS_RECORD_TYPE_CNAME", "requiredValue": "x.up.railway.app"},
                       {"recordType": "DNS_RECORD_TYPE_A", "requiredValue": "1.2.3.4"}]}}
    assert dns_records(domain, "popcornpenguins.com") == [
        {"type": "CNAME", "name": "penguinslicer-staging.popcornpenguins.com",
         "content": "x.up.railway.app", "proxied": True, "ttl": 1},
        {"type": "TXT", "name": "_railway-verify.penguinslicer-staging.popcornpenguins.com",
         "content": "railway-verify=abc", "proxied": False, "ttl": 1}]
    assert dns_records({"domain": "d", "status": None}, "popcornpenguins.com") == []
