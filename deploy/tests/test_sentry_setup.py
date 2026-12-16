"""`sentry-setup` and the key commands, against FakeSentry: what is created, what is only read,
and what is refused."""

import io

import pytest

from fakes import DSN_KEY, MIRROR, MIRROR_WORKFLOW, PROJECT_DSN, FakeRailway, FakeSentry, \
    filled_settings
from penguin_deploy import config, sentry, sentry_setup
from penguin_deploy.__main__ import main

SETTINGS = filled_settings()
TOKEN = "PLANTEDTOKEN7f3a"


def api(fake):
    return sentry.SentryApi(fake.host, TOKEN, opener=fake)


def run(fake, **kwargs):
    said = []
    refused = sentry_setup.SentrySetup(api(fake), SETTINGS.sentry, said.append).run(**kwargs)
    return refused, said


def writes(fake):
    return [c for c in fake.calls if c[0] != "GET"]


def test_from_nothing_it_makes_the_project_its_settings_and_the_mail_workflow():
    fake = FakeSentry()
    refused, said = run(fake)
    assert refused == []
    project = fake.projects["penguinslicer"]
    assert (project["platform"], project["scrubIPAddresses"]) == ("python", True)
    assert project["options"]["quotas:spike-protection-disabled"] is False
    assert said[:4] == ["project penguinslicer: created", "project penguinslicer: changed "
                        "(scrubIPAddresses)", "spike protection penguinslicer: found",
                        "key penguinslicer: found"]
    [workflow] = [w for w in fake.workflows if w["name"] == "penguinslicer: mail on a new issue"]
    assert sorted(c["type"] for c in workflow["triggers"]["conditions"]) == [
        "first_seen_event", "reappeared_event", "regression_event"]
    assert workflow["config"] == {"frequency": 0}
    [action] = workflow["actionFilters"][0]["actions"]
    assert action["config"] == {"targetType": "user", "targetIdentifier": "9002"}
    assert workflow["detectorIds"] == [f"s{project['id']}"]
    assert "workflow penguinslicer: mail on a new issue: created" in said
    # Nothing of the mirror's is written; no monitor or detector is created.
    for method, path in writes(fake):
        assert not any(slug in path for slug in MIRROR), path
        assert "monitors" not in path and "detectors" not in path and "/500/" not in path
    assert [w for w in fake.workflows if w["name"] == MIRROR_WORKFLOW][0]["detectorIds"] == []


def test_a_second_run_finds_each_item_and_writes_nothing():
    fake = FakeSentry()
    run(fake)
    fake.calls.clear()
    refused, said = run(fake)
    assert refused == [] and writes(fake) == []
    assert said == ["project penguinslicer: found", "spike protection penguinslicer: found",
                    "key penguinslicer: found", "workflow penguinslicer: mail on a new issue: found"]


def test_a_workflow_changed_by_hand_is_put_back():
    fake = FakeSentry()
    run(fake)
    [workflow] = [w for w in fake.workflows if w["name"].startswith("penguinslicer")]
    workflow["triggers"]["conditions"] = workflow["triggers"]["conditions"][:1]
    workflow["enabled"] = False
    refused, said = run(fake)
    assert "workflow penguinslicer: mail on a new issue: changed (triggers, enabled)" in said
    assert len(workflow["triggers"]["conditions"]) == 3


def test_spike_protection_found_off_is_turned_on_for_penguinslicer_alone():
    fake = FakeSentry(project=True)
    fake.projects["penguinslicer"]["options"]["quotas:spike-protection-disabled"] = True
    refused, said = run(fake)
    assert "spike protection penguinslicer: changed (on)" in said
    assert ("POST", "organizations/made-up-org/spike-protections/") in fake.calls


def test_more_than_one_member_refuses_to_go_on_before_anything_is_made():
    fake = FakeSentry(members=2)
    refused, said = run(fake)
    assert refused == ["organisation"]
    assert said == ["organisation: refused (it has 2 members, expected one: the mail goes to "
                    "the owner alone)"]
    assert writes(fake) == []


def test_a_refused_project_is_named_and_nothing_after_it_is_made():
    fake = FakeSentry()
    fake.refuse_project = 403
    refused, said = run(fake)
    assert refused == ["project penguinslicer"]
    assert said[0].startswith("project penguinslicer: refused (403: ")
    assert "not made (no project penguinslicer)" in said[-1]
    assert [w for w in fake.workflows if w["name"].startswith("penguinslicer")] == []


def test_an_organisation_that_cannot_be_read_is_refused():
    fake = FakeSentry()
    fake.refuse_all = 401
    refused, said = run(fake)
    assert refused == ["organisation"] and said[0].startswith("organisation: refused (401")


def test_a_project_with_no_issue_stream_gets_no_workflow():
    fake = FakeSentry(project=True)
    fake.detectors = [d for d in fake.detectors if d["projectId"] != "103"]
    refused, said = run(fake)
    assert refused == ["workflow penguinslicer: mail on a new issue"]
    assert "0 issue stream detectors for penguinslicer, expected one" in said[-1]


def test_a_refused_write_is_named():
    fake = FakeSentry(project=True)
    fake.projects["penguinslicer"]["scrubIPAddresses"] = False
    fake.refuse[("PUT", "projects/")] = 403
    refused, said = run(fake)
    assert refused == ["project penguinslicer"]


def test_a_project_without_an_active_key_is_given_one_and_new_key_makes_another():
    fake = FakeSentry(project=True)
    fake.keys["penguinslicer"][0]["isActive"] = False
    refused, said = run(fake)
    assert "key penguinslicer: created" in said
    assert len([k for k in fake.keys["penguinslicer"] if k["isActive"]]) == 1
    refused, said = run(fake, new_key=True)
    assert "key penguinslicer: created (a new key; setup writes it, then revoke the old)" in said
    active = [k for k in fake.keys["penguinslicer"] if k["isActive"]]
    assert len(active) == 2
    assert sentry.read_dsn(api(fake), SETTINGS.sentry) == active[-1]["dsn"]["public"]


def test_nothing_whose_slug_is_not_penguinslicers_is_created_changed_or_deleted():
    for slug in ("mirror-server", "statbotics", "", None):
        with pytest.raises(config.Refused):
            config.guard_sentry_slug(slug)
    assert config.guard_sentry_slug("penguinslicer: mail on a new issue")


def test_the_token_and_the_dsn_print_as_removed():
    fake = FakeSentry(project=True)
    fake.refuse[("PUT", "organizations/")] = 400
    fake.refusal_detail = f"token {TOKEN} and {PROJECT_DSN} and {DSN_KEY}"
    fake.workflows.append({"id": "601", "name": "penguinslicer: mail on a new issue",
                           "enabled": False, "detectorIds": [], "config": {"frequency": 0},
                           "triggers": {"conditions": []}, "actionFilters": []})
    out = io.StringIO()
    status = main(["sentry-setup"], environ={"SENTRY_AUTH_TOKEN": TOKEN}, out=out,
                  settings=SETTINGS, sentry_opener=fake)
    text = out.getvalue()
    assert status == 1 and "[removed]" in text
    assert TOKEN not in text and DSN_KEY not in text and PROJECT_DSN not in text
    assert text.rstrip().endswith("sentry-setup: refused: workflow penguinslicer: mail on a "
                                  "new issue")


def test_the_command_ends_ok_and_takes_new_key():
    fake = FakeSentry(project=True)
    out = io.StringIO()
    assert main(["sentry-setup", "--new-key"], environ={"SENTRY_AUTH_TOKEN": TOKEN}, out=out,
                settings=SETTINGS, sentry_opener=fake) == 0
    assert out.getvalue().rstrip().endswith("sentry-setup: ok")
    assert len(fake.keys["penguinslicer"]) == 2


def test_without_the_token_or_the_organisation_the_commands_stop_naming_them():
    fake = FakeSentry(project=True)
    out = io.StringIO()
    assert main(["sentry-setup"], environ={}, out=out, settings=SETTINGS,
                sentry_opener=fake) == 1
    assert "still to be given: SENTRY_AUTH_TOKEN" in out.getvalue() and fake.calls == []
    # Without the token Sentry cannot be asked for the organisation either.
    out = io.StringIO()
    assert main(["sentry-usage"], environ={}, out=out,
                settings=config.load(), sentry_opener=fake) == 1
    assert "still to be given: SENTRY_AUTH_TOKEN, org (empty under [sentry] in " \
           "deploy/settings.toml, SENTRY_ORG not set, and not named by SENTRY_AUTH_TOKEN), " \
           "host (empty" in out.getvalue()
    assert fake.calls == []


def test_the_organisation_and_host_the_token_names_are_used_with_an_empty_settings_file():
    import base64
    import json

    from fakes import SENTRY_HOST, SENTRY_ORG

    fake = FakeSentry(project=True)
    payload = base64.b64encode(json.dumps({"org": SENTRY_ORG, "url": SENTRY_HOST}).encode())
    token = f"sntrys_{payload.decode().rstrip('=')}_MADEUPSECRETPART"
    out = io.StringIO()
    assert main(["sentry-usage"], environ={"SENTRY_AUTH_TOKEN": token}, out=out,
                settings=config.load(), sentry_opener=fake, now=lambda: fake.now) == 0
    assert fake.calls and "MADEUPSECRETPART" not in out.getvalue()


USER_TOKEN = "sntryu_MADEUPUSERTOKEN7f3a"


def run_with_user_token(fake, argv=("sentry-usage",)):
    out = io.StringIO()
    status = main(list(argv), environ={"SENTRY_AUTH_TOKEN": USER_TOKEN}, out=out,
                  settings=config.load(), sentry_opener=fake, now=lambda: fake.now)
    return status, out.getvalue()


def test_a_token_that_names_nothing_takes_the_one_organisation_sentry_lists():
    fake = FakeSentry(project=True)
    status, text = run_with_user_token(fake)
    assert status == 0
    assert fake.calls[0] == ("GET", "organizations/") and len(fake.calls) > 1
    assert fake.calls.count(("GET", "organizations/")) == 1     # asked once
    assert fake.listed_at == [sentry.DEFAULT_HOST]
    assert USER_TOKEN not in text and fake.org_slug not in text


@pytest.mark.parametrize("plant, words", [
    (lambda fake: setattr(fake, "visible", []),
     "Sentry lists 0 organisations for SENTRY_AUTH_TOKEN"),
    (lambda fake: fake.visible.append({"slug": "second-made-up-org",
                                       "links": {"regionUrl": "https://de.example.test"}}),
     "Sentry lists 2 organisations for SENTRY_AUTH_TOKEN (made-up-org, second-made-up-org)"),
    (lambda fake: setattr(fake, "visible", [{"slug": "made-up-org", "links": {}}]),
     "Sentry lists 1 organisation for SENTRY_AUTH_TOKEN, without its slug or its host"),
    (lambda fake: setattr(fake, "visible", ["not an organisation"]),
     "Sentry lists 1 organisation for SENTRY_AUTH_TOKEN, without its slug or its host"),
    (lambda fake: fake.refuse.update({("GET", "organizations/"): 401}),
     "Sentry did not list the organisations SENTRY_AUTH_TOKEN can see (401: refused by "
     "the test)"),
    (lambda fake: setattr(fake, "down", True),
     "Sentry did not list the organisations SENTRY_AUTH_TOKEN can see (nothing answered"),
])
def test_no_single_organisation_listed_stops_before_anything_is_changed(plant, words):
    fake = FakeSentry(project=True)
    plant(fake)
    status, text = run_with_user_token(fake, ["sentry-setup"])
    assert status == 1
    assert text.startswith("stopped before anything was changed: " + words)
    assert "SENTRY_ORG and SENTRY_HOST settle it" in text
    assert fake.calls in ([], [("GET", "organizations/")])
    if "lists 2" not in words:
        assert "made-up-org" not in text


# The key commands.

def keys_of(fake):
    return fake.keys["penguinslicer"]


@pytest.mark.parametrize("argv, active", [(["sentry-key-disable"], False),
                                          (["sentry-key-enable"], True)])
def test_the_projects_keys_are_disabled_and_enabled(argv, active):
    fake = FakeSentry(project=True)
    for key in keys_of(fake):
        key["isActive"] = not active
    out = io.StringIO()
    assert main(argv, environ={"SENTRY_AUTH_TOKEN": TOKEN}, out=out, settings=SETTINGS,
                sentry_opener=fake) == 0
    assert [k["isActive"] for k in keys_of(fake)] == [active]
    assert all(k["isActive"] for k in fake.keys["mirror-server"])
    assert DSN_KEY not in out.getvalue()


def test_a_key_of_another_project_is_refused_by_disable():
    fake = FakeSentry(project=True)
    stray = dict(fake.keys["mirror-server"][0])
    keys_of(fake).append(stray)
    refused, said = [], []
    status = sentry_setup.set_keys_active(api(fake), SETTINGS.sentry, False, said.append)
    assert status == 1 and stray["isActive"] is True
    assert any("refused (not a key of penguinslicer)" in s for s in said)


def test_revoke_takes_one_key_not_the_one_stored_and_refuses_another_projects():
    fake = FakeSentry(project=True)
    sentry_setup.SentrySetup(api(fake), SETTINGS.sentry, lambda s: None).run(new_key=True)
    old, new = keys_of(fake)
    railway = FakeRailway()
    for name in config.SERVICES:
        railway.create_service(name, "production")
        railway.set_variable(name, "production", config.SENTRY_DSN_VARIABLE,
                             new["dsn"]["public"])

    def revoke(key):
        out = io.StringIO()
        status = main(["sentry-revoke-key", "--key", key],
                      environ={"SENTRY_AUTH_TOKEN": TOKEN, "RAILWAY_API_TOKEN": "r"}, out=out,
                      settings=SETTINGS, sentry_opener=fake, clients=(railway, None))
        return status, out.getvalue()

    status, text = revoke(new["id"])
    assert status == 2 and "stored at Railway" in text and len(keys_of(fake)) == 2
    status, text = revoke(fake.keys["mirror-server"][0]["id"])
    assert status == 2 and "not a key of penguinslicer" in text
    assert len(fake.keys["mirror-server"]) == 1
    status, text = revoke(old["id"])
    assert status == 0 and keys_of(fake) == [new]
    assert f"key {old['id']}: revoked" in text
    # A refused revocation of a key not stored is named.
    sentry_setup.SentrySetup(api(fake), SETTINGS.sentry, lambda s: None).run(new_key=True)
    fake.refuse[("DELETE", "projects/")] = 403
    newest = keys_of(fake)[-1]["id"]
    status, text = revoke(newest)
    assert status == 1 and f"key {newest}: refused (403" in text


# Each refusal along the way is named, and what follows it is not attempted.

@pytest.mark.parametrize("prefix, item", [
    ("organizations/made-up-org/members/", "organisation"),
    ("projects/made-up-org/penguinslicer/keys/", "key penguinslicer"),
    ("organizations/made-up-org/detectors/", "workflow penguinslicer: mail on a new issue"),
    ("organizations/made-up-org/workflows/", "workflow penguinslicer: mail on a new issue")])
def test_a_read_refused_is_named(prefix, item):
    fake = FakeSentry(project=True)
    fake.refuse[("GET", prefix)] = 500
    refused, said = run(fake)
    assert refused == [item] and any(s.startswith(f"{item}: refused (500") for s in said)


def test_an_organisation_of_several_teams_is_refused():
    fake = FakeSentry()
    fake.org["teams"].append({"id": "78", "slug": "another-team"})
    refused, said = run(fake)
    assert said == ["organisation: refused (it has 2 teams, expected one)"]
    assert writes(fake) == []


def test_a_project_that_cannot_be_read_is_refused():
    fake = FakeSentry()
    fake.refuse[("GET", "projects/made-up-org/penguinslicer/")] = 500
    refused, said = run(fake)
    assert refused == ["project penguinslicer"] and writes(fake) == []


def test_a_project_made_but_not_read_back_is_refused():
    class Unreadable(FakeSentry):
        def _post(self, parts, query, body):
            answer = super()._post(parts, query, body)
            self.refuse[("GET", "projects/made-up-org/penguinslicer/")] = 500
            return answer

    refused, said = run(Unreadable())
    assert said[:2] == ["project penguinslicer: created",
                        "project penguinslicer: refused (500: refused by the test)"]


def test_a_project_made_as_wanted_is_said_created_alone():
    class ScrubbedAtOnce(FakeSentry):
        def _add_project(self, slug, project_id, platform):
            super()._add_project(slug, project_id, platform)
            self.projects[slug]["scrubIPAddresses"] = True

    refused, said = run(ScrubbedAtOnce())
    assert said[:2] == ["project penguinslicer: created", "spike protection penguinslicer: found"]


@pytest.mark.parametrize("prefix", ["organizations/made-up-org/spike-protections/",
                                    "projects/made-up-org/penguinslicer/keys/",
                                    "organizations/made-up-org/workflows/"])
def test_a_write_refused_is_named(prefix):
    fake = FakeSentry(project=True)
    fake.projects["penguinslicer"]["options"]["quotas:spike-protection-disabled"] = True
    fake.keys["penguinslicer"][0]["isActive"] = False
    fake.refuse[("POST", prefix)] = 403
    refused, said = run(fake)
    assert len(refused) == 1
    assert any(s.startswith(f"{refused[0]}: refused (403") for s in said)


def test_a_workflow_mailing_another_or_not_at_once_or_on_another_stream_is_put_back():
    fake = FakeSentry(project=True)
    run(fake)
    [workflow] = [w for w in fake.workflows if w["name"].startswith("penguinslicer")]
    workflow.update(config={"frequency": 30}, detectorIds=["s101"])
    workflow["actionFilters"][0]["actions"][0]["config"]["targetIdentifier"] = "someone-else"
    refused, said = run(fake)
    assert said[-1] == ("workflow penguinslicer: mail on a new issue: changed (detectors, mail, "
                        "frequency)")
    assert workflow["detectorIds"] == ["s103"]


def test_the_key_commands_name_a_project_or_keys_they_cannot_read_and_a_refused_change():
    fake = FakeSentry()
    said = []
    assert sentry_setup.set_keys_active(api(fake), SETTINGS.sentry, False, said.append) == 1
    assert said[0].startswith("project penguinslicer: refused (404")
    fake = FakeSentry(project=True)
    fake.refuse[("GET", "projects/made-up-org/penguinslicer/keys/")] = 500
    said = []
    assert sentry_setup.revoke_key(api(fake), SETTINGS.sentry, "k1", [], said.append) == 1
    assert said[0].startswith("key penguinslicer: refused (500")
    fake = FakeSentry(project=True)
    said = []
    assert sentry_setup.set_keys_active(api(fake), SETTINGS.sentry, True, said.append) == 0
    assert said[0].endswith(": found active")
    fake.refuse[("PUT", "projects/")] = 403
    said = []
    assert sentry_setup.set_keys_active(api(fake), SETTINGS.sentry, False, said.append) == 1
    assert "refused (403" in said[0]
