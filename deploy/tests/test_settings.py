"""The settings file and the names the commands act on."""

import re
import subprocess
import tempfile

import pytest

from fakes import filled_settings, off_settings
from penguin_deploy import config

SETTINGS = config.load()


def test_the_settings_file_names_the_two_services_in_the_one_environment():
    assert [s.name for s in SETTINGS.ordered_services()] == ["penguinslicer-slice",
                                                            "penguinslicer-front"]
    assert SETTINGS.environment.name == "production"
    assert SETTINGS.environment.address == "https://penguinslicer.popcornpenguins.com"


@pytest.mark.parametrize("name", ["website", "staging-website", "PenguinCAM", "qualscharts",
                                  "VibeScout", "penguinslicer", "penguinslicer-front2", ""])
def test_a_service_not_penguinslicers_is_refused(name):
    with pytest.raises(config.Refused, match="not PenguinSlicer's"):
        config.guard_service(name)


@pytest.mark.parametrize("name", ["staging", "prod", "Production", "pr-12", ""])
def test_an_environment_but_production_is_refused(name):
    with pytest.raises(config.Refused):
        config.guard_environment(name)


def test_another_project_is_refused():
    with pytest.raises(config.Refused, match="Popcorn Penguins"):
        config.guard_project("aadd8700-ec7c-4f34-b3f3-d118585ec4e5")


@pytest.mark.parametrize("name", ["penguinslicer-trial-1206", "website-assets", "penguincam"])
def test_a_bucket_not_penguinslicers_or_the_trials_is_refused(name):
    with pytest.raises(config.Refused):
        config.guard_bucket(name)


@pytest.mark.parametrize("name, allowed", [
    ("penguinslicer.popcornpenguins.com", True),
    ("_railway-verify.penguinslicer.popcornpenguins.com", True),
    ("penguinslicer-staging.popcornpenguins.com", False),
    ("penguincam.popcornpenguins.com", False),
    ("_railway-verify.penguincam.popcornpenguins.com", False),
    ("www.popcornpenguins.com", False),
    ("popcornpenguins.com", False)])
def test_only_the_hosted_addresss_dns_names_pass(name, allowed):
    if allowed:
        assert config.guard_dns_name(name) == name
    else:
        with pytest.raises(config.Refused):
            config.guard_dns_name(name)


def test_the_dns_names_and_the_zone_are_constants_of_the_code_not_of_the_file():
    # The security review's F1: names taken from the file they guard let a mistaken line
    # overwrite another site's record.
    assert (config.ZONE, config.HOST) == ("popcornpenguins.com",
                                          "penguinslicer.popcornpenguins.com")
    assert config.DNS_NAMES == ("penguinslicer.popcornpenguins.com",
                                "_railway-verify.penguinslicer.popcornpenguins.com")
    with pytest.raises(config.Refused, match="zone"):
        config.guard_zone("example.org")
    assert config.guard_zone("popcornpenguins.com") == "popcornpenguins.com"


@pytest.mark.parametrize("address", [
    "https://www.popcornpenguins.com", "https://cam.popcornpenguins.com",
    "https://evil.com/.popcornpenguins.com", "https://penguinslicer.popcornpenguins.com/",
    "https://penguinslicer.popcornpenguins.com/x", "https://penguinslicer.popcornpenguins.com:8443",
    "https://user@penguinslicer.popcornpenguins.com", "https://PENGUINSLICER.popcornpenguins.com"])
def test_a_settings_file_whose_address_is_not_penguinslicers_is_refused(tmp_path, address):
    path = edited(tmp_path, 'address = "https://penguinslicer.popcornpenguins.com"',
                  f'address = "{address}"')
    with pytest.raises(config.Refused, match="https://penguinslicer.popcornpenguins.com"):
        config.load(path)


def test_a_settings_file_naming_another_zone_is_refused(tmp_path):
    path = edited(tmp_path, 'zone = "popcornpenguins.com"', 'zone = "example.org"')
    with pytest.raises(config.Refused, match="zone"):
        config.load(path)


@pytest.mark.parametrize("table", ["penguinslicer-front.variables", "penguinslicer-slice.variables",
                                   "penguinslicer-front.owner_secrets"])
def test_the_development_identity_is_refused_in_the_settings_file(tmp_path, table):
    # The security review's F3: the hosted service never signs in the made-up user.
    text = config.SETTINGS.read_text()
    header = f"[services.{table}]\n"
    assert header in text
    path = tmp_path / "settings.toml"
    path.write_text(text.replace(header, header + 'PENGUIN_DEV_IDENTITY = "1"\n', 1))
    with pytest.raises(config.Refused, match="PENGUIN_DEV_IDENTITY"):
        config.load(path)


@pytest.mark.parametrize("name", ["ONSHAPE_CLIENT_ID", "ONSHAPE_CLIENT_SECRET"])
def test_another_products_onshape_names_are_refused_in_the_settings_file(tmp_path, name):
    # Those two names carry PenguinCAM's credentials in the owner's shells and the agents'
    # containers; PenguinSlicer's are PENGUIN_ONSHAPE_CLIENT_ID and _SECRET.
    header = "[services.penguinslicer-front.variables]\n"
    path = tmp_path / "settings.toml"
    path.write_text(config.SETTINGS.read_text().replace(header, header + f'{name} = "x"\n', 1))
    with pytest.raises(config.Refused, match=name):
        config.load(path)


def edited(tmp_path, old, new):
    text = config.SETTINGS.read_text()
    assert old in text
    path = tmp_path / "settings.toml"
    path.write_text(text.replace(old, new, 1))
    return path


@pytest.mark.parametrize("old, new, why", [
    ("[services.penguinslicer-slice]", "[services.PenguinCAM]", "not PenguinSlicer's"),
    ('project_id = "5efcca6a', 'project_id = "aadd8700', "Popcorn Penguins"),
    ('state_bucket = "penguinslicer-state"', 'state_bucket = "penguinslicer-trial-1206"',
     "may touch"),
    ('state_bucket = "penguinslicer-state"', 'state_bucket = "penguinslicer-log"', "differ"),
    ('PENGUIN_BEHIND_RAILWAY_EDGE = "1"', 'PENGUIN_BEHIND_RAILWAY_EDGE = "0"',
     "PENGUIN_BEHIND_RAILWAY_EDGE"),
    ('PENGUIN_FRONT_STOP_S = "30"', 'RAILWAY_DOCKERFILE_PATH = "x"', "refused"),
    ('name = "production"', 'name = "staging"', "not PenguinSlicer's"),
    ('address = "https://penguinslicer', 'address = "http://penguinslicer',
     "penguinslicer.popcornpenguins.com"),
])
def test_a_settings_file_naming_anything_else_is_refused(tmp_path, old, new, why):
    with pytest.raises(config.Refused, match=why):
        config.load(edited(tmp_path, old, new))


def test_a_settings_file_giving_the_slice_service_a_public_domain_is_refused(tmp_path):
    path = edited(tmp_path, "public = false", "public = true")
    with pytest.raises(config.Refused, match="only the front service"):
        config.load(path)


def test_a_settings_file_with_a_service_missing_is_refused(tmp_path):
    text = config.SETTINGS.read_text()
    start = text.index("[services.penguinslicer-slice]")
    end = text.index("[services.penguinslicer-front]")
    path = tmp_path / "settings.toml"
    path.write_text(text[:start] + text[end:])
    with pytest.raises(config.Refused, match="exactly the services"):
        config.load(path)


def test_another_connector_bucket_is_refused(tmp_path):
    path = edited(tmp_path, 'connector_bucket = "penguinslicer-connector"',
                  'connector_bucket = "penguinslicer-state"')
    with pytest.raises(config.Refused, match="only name penguinslicer-connector"):
        config.load(path)


def test_a_bucket_name_not_of_r2s_form_is_refused(tmp_path):
    path = edited(tmp_path, 'log_bucket = "penguinslicer-log"', 'log_bucket = "penguinslicer-Log"')
    with pytest.raises(config.Refused, match="R2's form"):
        config.load(path)


def test_the_front_services_variables_are_filled():
    front = SETTINGS.variables("penguinslicer-front", "acct")
    assert front["PENGUIN_BASE_URL"] == "https://penguinslicer.popcornpenguins.com"
    assert front["PENGUIN_R2_ENDPOINT"] == "https://acct.r2.cloudflarestorage.com"
    assert (front["PENGUIN_STATE_BUCKET"], front["PENGUIN_LOG_BUCKET"]) == (
        "penguinslicer-state", "penguinslicer-log")
    assert front["RAILWAY_DOCKERFILE_PATH"] == "front/Dockerfile"
    assert front["RAILWAY_DEPLOYMENT_DRAINING_SECONDS"] == "45"
    assert all("{" not in v for v in front.values())


def test_the_onshape_apps_client_identifier_is_read_whole_its_closing_equals_sign_kept():
    # Registered by the owner on Sat 2026-12-05; not a secret.
    front = SETTINGS.variables("penguinslicer-front", "acct")
    assert front["PENGUIN_ONSHAPE_CLIENT_ID"] == "DGRQIKS4MU7OR7WQKI2OJAFE33FCK3M25FK3KYA="


def test_the_owner_secrets_names():
    assert SETTINGS.owner_secrets("penguinslicer-front") == {
        "PENGUIN_ONSHAPE_CLIENT_SECRET": "PENGUINSLICER_ONSHAPE_CLIENT_SECRET",
        "PENGUIN_R2_ACCESS_KEY_ID": "PENGUINSLICER_R2_ACCESS_KEY_ID",
        "PENGUIN_R2_SECRET_ACCESS_KEY": "PENGUINSLICER_R2_SECRET_ACCESS_KEY"}
    assert SETTINGS.owner_secrets("penguinslicer-slice") == {}
    # No credential for the log bucket: the deploy check reads no bucket, and the agents read
    # the log with their Cloudflare token (the owner's decision of Sat 2026-12-05).
    assert "LOG_R2" not in config.SETTINGS.read_text()


def test_the_draining_times_and_stop_bounds_fit_together():
    # The front service's draining time is its stop bound plus 15 s; the slice service's
    # stop bound is inside its draining time (the spec, "What a deploy does").
    front, slice_ = SETTINGS.services["penguinslicer-front"], SETTINGS.services["penguinslicer-slice"]
    assert front.draining_s == int(front.variables["PENGUIN_FRONT_STOP_S"]) + 15 == 45
    assert slice_.draining_s == 30 and int(slice_.variables["PENGUIN_SLICE_STOP_S"]) < 30


@pytest.mark.parametrize("path, services", [
    ("slice/src/penguin_slice/web.py", ["penguinslicer-slice"]),
    ("front/src/penguin_front/app.py", ["penguinslicer-front"]),
    ("delivery/relay/penguin_delivery_relay/service.py", ["penguinslicer-front"]),
    ("wizard/src/main.js", ["penguinslicer-front"]),
    ("wizard/build.py", ["penguinslicer-front"]),
    ("wizard/tests/x.test.js", []),
    ("docs/architecture.md", []),
    ("contracts/slice-http-interface.md", []),
    ("delivery/simulator/x.py", [])])
def test_a_changed_file_belongs_to_the_image_built_from_its_folder(path, services):
    assert SETTINGS.service_of(path) == services


# Folders to images: written once, in the settings file; each Dockerfile held to it.

def copied_sources(dockerfile):
    """The repository paths a Dockerfile copies from the build's context."""
    sources = []
    for line in (config.REPOSITORY / dockerfile).read_text().splitlines():
        parts = line.split()
        if not parts or parts[0] != "COPY" or any(p.startswith("--from") for p in parts):
            continue
        sources += [p for p in parts[1:-1] if not p.startswith("--")]
    return sources


@pytest.mark.parametrize("service", sorted(SETTINGS.services))
def test_each_dockerfile_copies_only_from_its_folders_in_the_settings_file(service):
    svc = SETTINGS.services[service]
    sources = copied_sources(svc.dockerfile)
    assert sources
    for source in sources:
        assert SETTINGS.service_of(source) == [service] or \
            SETTINGS.service_of(source.rstrip("/") + "/") == [service], source
    # And each folder named is copied by it: a folder listed and never copied would make a
    # release of a service whose image did not change.
    for folder in svc.folders:
        assert any(re.match(re.escape(folder.rstrip("/")), s) for s in sources), folder


def test_no_document_names_a_sessions_scratch_folder():
    # Such a path means nothing to a reader. The build records of docs/orchestration are kept
    # as they were written.
    found = subprocess.run(["git", "-C", str(config.REPOSITORY), "grep", "-lE", "/tmp/claude-[0-9]",
                            "--", "*.md", ":!docs/orchestration"], capture_output=True, text=True)
    assert (found.returncode, found.stdout, found.stderr) == (1, "", "")


# Sentry's settings (docs/plans/2026-12-16-sentry-plan.md, unit D).

def test_sentry_is_one_project_of_penguinslicers_and_both_services_take_the_dsn():
    assert SETTINGS.sentry.project == "penguinslicer"
    for service in SETTINGS.ordered_services():
        assert service.sentry_dsn is True
        assert service.variables[config.SENTRY_REQUIRED_VARIABLE] == "1"


def test_no_value_of_a_dsns_form_and_no_dsn_variable_is_in_the_settings_file():
    text = config.SETTINGS.read_text()
    assert not re.search(r"https?://[0-9a-f]{32}@", text)
    assert config.SENTRY_DSN_VARIABLE not in {v for s in SETTINGS.ordered_services()
                                              for v in s.variables}


@pytest.mark.parametrize("old, new, why", [
    ('project = "penguinslicer"', 'project = "statbotics-server"', "penguinslicer"),
    ('[sentry]', '[sentry-not]', "\\[sentry\\]"),
    ('host = ""', 'host = "http://sentry.example.test"', "host"),
    ('host = ""', 'host = "https://sentry.example.test/api"', "host"),
    ('org = ""', 'org = "Not An Org"', "org"),
    ('project = "penguinslicer"', 'project = "penguinslicer"\nmore = 1', "\\[sentry\\]"),
    ("sentry_dsn = true", 'sentry_dsn = "yes"', "sentry_dsn"),
    ('PENGUIN_SENTRY_REQUIRED = "1"', 'PENGUIN_SENTRY_REQUIRED = "2"', "PENGUIN_SENTRY_REQUIRED"),
    ('PENGUIN_SENTRY_REQUIRED = "1"',
     'PENGUIN_SENTRY_REQUIRED = "1"\nPENGUIN_SENTRY_DSN = "x"', "PENGUIN_SENTRY_DSN"),
    ('PENGUIN_SLICE_STOP_S = "20"',
     'PENGUIN_SLICE_STOP_S = "https://0123456789abcdef0123456789abcdef@o1.example.test/1"',
     "DSN"),
])
def test_a_malformed_sentry_setting_is_refused(tmp_path, old, new, why):
    with pytest.raises(config.Refused, match=why):
        config.load(edited(tmp_path, old, new))


def test_a_service_off_sentry_must_not_require_it(tmp_path):
    # The off state is sentry_dsn false with the requirement "0" (the plan, "The off state"):
    # false with "1" would refuse every start.
    path = edited(tmp_path, "sentry_dsn = true", "sentry_dsn = false")
    with pytest.raises(config.Refused, match="sentry_dsn = false"):
        config.load(path)


def test_the_off_state_is_read():
    settings = off_state()
    assert [s.sentry_dsn for s in settings.ordered_services()] == [False, False]
    assert all(s.variables[config.SENTRY_REQUIRED_VARIABLE] == "0"
               for s in settings.ordered_services())


def test_the_organisation_and_host_are_filled_where_the_commands_run(tmp_path):
    path = edited(tmp_path, 'org = ""', 'org = "made-up-org"')
    settings = config.load(path)
    assert settings.sentry.org == "made-up-org" and settings.sentry.host == ""
    assert settings.sentry.missing() == [
        "host (empty under [sentry] in deploy/settings.toml, SENTRY_HOST not set, and not "
        "named by SENTRY_AUTH_TOKEN)"]


def _org_token(payload):
    import base64
    import json
    text = base64.b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"sntrys_{text}_MADEUPSECRETPART"


def test_an_empty_organisation_and_host_are_found_in_the_environment_first():
    empty = config.load().sentry
    assert (empty.org, empty.host) == ("", "")         # nothing identifying is committed
    found = empty.resolved({"SENTRY_ORG": "made-up-org",
                            "SENTRY_HOST": "https://sentry.example.test",
                            "SENTRY_AUTH_TOKEN": _org_token({"org": "other-org"})})
    assert (found.org, found.host) == ("made-up-org", "https://sentry.example.test")
    assert found.missing() == []


def test_else_in_what_an_organisations_token_names():
    token = _org_token({"iat": 1, "url": "https://sentry.example.test",
                        "region_url": "https://us.sentry.example.test/", "org": "made-up-org"})
    found = config.load().sentry.resolved({"SENTRY_AUTH_TOKEN": token})
    assert (found.org, found.host) == ("made-up-org", "https://us.sentry.example.test")
    assert config.token_names(token) == {"org": "made-up-org",
                                         "host": "https://us.sentry.example.test"}
    assert config.token_names(_org_token({"org": "made-up-org", "url": ""})) == {
        "org": "made-up-org"}
    assert config.token_names(_org_token({"org": 7, "url": "https://h.example.test"})) == {
        "host": "https://h.example.test"}


@pytest.mark.parametrize("token", [None, "", "sntryu_MADEUPUSERTOKEN", "sntrys_%%%_x",
                                   "sntrys_bm90IGpzb24_x", "sntrys_WzFd_x"])
def test_a_token_that_names_nothing_leaves_both_missing(token):
    found = config.load().sentry.resolved({"SENTRY_AUTH_TOKEN": token})
    assert [m.split(" ")[0] for m in found.missing()] == ["org", "host"]


def test_a_value_of_the_wrong_form_is_not_taken():
    found = config.load().sentry.resolved({"SENTRY_ORG": "Not A Slug",
                                           "SENTRY_HOST": "http://sentry.example.test/path"})
    assert [m.split(" ")[0] for m in found.missing()] == ["org", "host"]
    filled = config.SentrySettings("made-up-org", "https://h.example.test", "penguinslicer")
    assert filled.resolved({"SENTRY_ORG": "other"}) == filled    # the file's value first


def off_state():
    from fakes import off_settings

    return off_settings()


def test_the_suites_settings_leave_nothing_in_the_temporary_folder(tmp_path, monkeypatch):
    """The stand-in settings are written to a file for `config.load` and removed at once, so
    a run of the suite leaves no folder behind."""
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    assert filled_settings().environment.name == "production"
    assert off_settings().environment.name == "production"
    assert list(tmp_path.iterdir()) == []
