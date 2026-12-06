"""The settings file and the names the commands act on."""

import re

import pytest

from penguin_deploy import config

SETTINGS = config.load()


def test_the_settings_file_names_the_two_services_and_two_environments():
    assert [s.name for s in SETTINGS.ordered_services()] == ["penguinslicer-slice",
                                                            "penguinslicer-front"]
    assert set(SETTINGS.environments) == {"staging", "production"}
    assert SETTINGS.environments["production"].passed_in == "staging"


@pytest.mark.parametrize("name", ["website", "staging-website", "PenguinCAM", "qualscharts",
                                  "VibeScout", "penguinslicer", "penguinslicer-front2", ""])
def test_a_service_not_penguinslicers_is_refused(name):
    with pytest.raises(config.Refused, match="not PenguinSlicer's"):
        config.guard_service(name)


@pytest.mark.parametrize("name", ["prod", "Staging", "pr-12", ""])
def test_an_environment_not_one_of_the_two_is_refused(name):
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
    ("penguinslicer-staging.popcornpenguins.com", True),
    ("_railway-verify.penguinslicer-staging.popcornpenguins.com", True),
    ("penguinslicer.popcornpenguins.com", True),
    ("_railway-verify.penguinslicer.popcornpenguins.com", True),
    ("penguincam.popcornpenguins.com", False),
    ("www.popcornpenguins.com", False),
    ("popcornpenguins.com", False)])
def test_only_the_hosted_addresses_dns_names_pass(name, allowed):
    addresses = [e.address for e in SETTINGS.environments.values()]
    if allowed:
        assert config.guard_dns_name(name, "popcornpenguins.com", addresses) == name
    else:
        with pytest.raises(config.Refused):
            config.guard_dns_name(name, "popcornpenguins.com", addresses)


def edited(tmp_path, old, new):
    text = config.SETTINGS.read_text()
    assert old in text
    path = tmp_path / "settings.toml"
    path.write_text(text.replace(old, new, 1))
    return path


@pytest.mark.parametrize("old, new, why", [
    ("[services.penguinslicer-slice]", "[services.PenguinCAM]", "not PenguinSlicer's"),
    ('project_id = "5efcca6a', 'project_id = "aadd8700', "Popcorn Penguins"),
    ('state_bucket = "penguinslicer-staging-state"', 'state_bucket = "penguinslicer-trial-1206"',
     "may touch"),
    ('PENGUIN_BEHIND_RAILWAY_EDGE = "1"', 'PENGUIN_BEHIND_RAILWAY_EDGE = "0"',
     "PENGUIN_BEHIND_RAILWAY_EDGE"),
    ('PENGUIN_FRONT_STOP_S = "30"', 'RAILWAY_DOCKERFILE_PATH = "x"', "refused"),
    ("[environments.production]", "[environments.prod]", "not one of"),
    ('passed_in = "staging"', 'passed_in = "qa"', "not one of"),
    ('address = "https://penguinslicer-staging', 'address = "http://penguinslicer-staging',
     "https name"),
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


def test_a_settings_file_with_an_environment_missing_is_refused(tmp_path):
    text = config.SETTINGS.read_text()
    start = text.index("[environments.production]")
    end = text.index("[buckets.state]")
    path = tmp_path / "settings.toml"
    path.write_text(text[:start] + text[end:])
    with pytest.raises(config.Refused, match="exactly the environments"):
        config.load(path)


def test_a_bucket_name_not_of_r2s_form_is_refused(tmp_path):
    path = edited(tmp_path, 'log_bucket = "penguinslicer-log"', 'log_bucket = "penguinslicer-Log"')
    with pytest.raises(config.Refused, match="R2's form"):
        config.load(path)


def test_the_front_services_variables_are_filled_for_each_environment():
    staging = SETTINGS.variables("penguinslicer-front", "staging", "acct")
    assert staging["PENGUIN_BASE_URL"] == "https://penguinslicer-staging.popcornpenguins.com"
    assert staging["PENGUIN_R2_ENDPOINT"] == "https://acct.r2.cloudflarestorage.com"
    assert (staging["PENGUIN_STATE_BUCKET"], staging["PENGUIN_LOG_BUCKET"]) == (
        "penguinslicer-staging-state", "penguinslicer-staging-log")
    assert staging["RAILWAY_DOCKERFILE_PATH"] == "front/Dockerfile"
    production = SETTINGS.variables("penguinslicer-front", "production", "acct")
    assert production["PENGUIN_BASE_URL"] == "https://penguinslicer.popcornpenguins.com"
    assert production["PENGUIN_STATE_BUCKET"] == "penguinslicer-state"
    assert all("{" not in v for v in staging.values())


def test_the_owner_secrets_names_follow_the_environment():
    assert SETTINGS.owner_secrets("penguinslicer-front", "staging") == {
        "ONSHAPE_CLIENT_ID": "PENGUINSLICER_ONSHAPE_CLIENT_ID",
        "ONSHAPE_CLIENT_SECRET": "PENGUINSLICER_ONSHAPE_CLIENT_SECRET",
        "PENGUIN_R2_ACCESS_KEY_ID": "PENGUINSLICER_STAGING_R2_ACCESS_KEY_ID",
        "PENGUIN_R2_SECRET_ACCESS_KEY": "PENGUINSLICER_STAGING_R2_SECRET_ACCESS_KEY"}
    assert SETTINGS.owner_secrets("penguinslicer-front", "production")[
        "PENGUIN_R2_ACCESS_KEY_ID"] == "PENGUINSLICER_R2_ACCESS_KEY_ID"
    assert SETTINGS.owner_secrets("penguinslicer-slice", "staging") == {}
    assert SETTINGS.check_secrets("staging")["log_access_key_id"] == \
        "PENGUINSLICER_STAGING_LOG_R2_ACCESS_KEY_ID"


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
