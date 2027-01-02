"""The connector versions a deploy ships (penguin_deploy/connector_version.py): the deploy
command against the stand-ins for GitHub, the connector bucket and the download addresses."""

import io
import json
import subprocess
from pathlib import Path

import pytest

from fakes import (FakeCloudflare, FakeConnectorBucket, FakeGit, FakeGitHub, FakeHosted,
                   built_at, connector_files, version_name)
from penguin_deploy import connector_version, web
from penguin_deploy.__main__ import main
from penguin_deploy.cloudflare import CloudflareError
from penguin_deploy.config import DEPLOYED_VARIABLE
from penguin_deploy.connector_version import Bucket, ConnectorVersions
from penguin_deploy.deploy import DeployFailed, deploy
from penguin_deploy.github import GitHub
from test_deploy import ENV, FRONT, SETTINGS, SLICE, Clock, ready

#: The history: BEFORE has no printer connector; OLD brought it; NEW, a merge, changed it alone;
#: AFTER changed the front server after NEW; SLICED the slice service after OLD.
BEFORE, OLD, NEW, AFTER, SLICED, BRANCH = (digit * 40 for digit in "123456")
FIRST, SECOND, THIRD = "a" * 12, "b" * 12, "c" * 12
CHANGES = {BEFORE: set(), OLD: set(), NEW: {"delivery/connector-rust/src/main.rs"},
           AFTER: {"front/src/penguin_front/app.py"}, SLICED: {"slice/Dockerfile"},
           BRANCH: {"delivery/connector-rust/src/main.rs"}}
CONNECTOR = {OLD: (FIRST, OLD), SLICED: (FIRST, OLD), NEW: (SECOND, NEW), AFTER: (SECOND, NEW),
             BRANCH: (THIRD, BRANCH)}
#: The names of their connector versions in the bucket.
ONE, TWO = version_name(FIRST, OLD), version_name(SECOND, NEW)
#: Not of the made-up form, so that a line holding any of them is found.
SECRETS = {"POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "made-up-cloudflare-token",
           "GH_TOKEN": "made-up-github-token", "RAILWAY_API_TOKEN": "made-up-railway-token"}
ENVIRON = {**SECRETS, "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "made-up-account"}


class Git(FakeGit):
    """Exports into a real folder, and remembers what was in it when the deploy was done:
    `sent` the connector version to offer, `put_up` the one that waits for a signature, `went_too` the
    one that waited until then."""

    def __init__(self, tmp_path):
        super().__init__(CHANGES, main=[BEFORE, OLD, NEW, AFTER, SLICED])
        self.connector, self.tmp_path, self.tip = CONNECTOR, tmp_path, AFTER
        self.sent, self.put_up, self.went_too = [], [], []
        self.trees = 0

    def export(self, full):
        self.trees += 1
        tree = self.tmp_path / f"release-{self.trees}"
        tree.mkdir()
        return tree

    def discard(self, tree):
        folder = tree / "front" / "connector-version"
        for where, found in ((folder, self.sent), (folder / "waiting", self.put_up),
                             (folder / "waited", self.went_too)):
            found.append({file.name: file.read_bytes() for file in where.glob("*")
                          if file.is_file()})


class World:
    """Everything a deploy meets, OLD running with its connector version signed, offered and
    stored."""

    def __init__(self, tmp_path, running=OLD):
        self.old, self.new = connector_files(FIRST, OLD, signed=True), connector_files(SECOND, NEW)
        self.railway, self.git = ready(running), Git(tmp_path)
        self.github, self.bucket = FakeGitHub(), FakeConnectorBucket()
        self.hosted, self.cloudflare = FakeHosted(self.old), FakeCloudflare()
        self.bucket.hold(ONE, self.old)
        self.clock, self.said = Clock(), []
        self.railway.calls.clear()

    def versions(self, *, require=False, environ=ENVIRON):
        return ConnectorVersions(
            SETTINGS, self.git, Bucket(SETTINGS, environ, self.cloudflare, run=self.bucket),
            GitHub(environ.get("GH_TOKEN"), fetch=self.github), require=require,
            say=self.said.append, clock=self.clock, sleep=self.clock.sleep, fetch=self.hosted)

    def go(self, commit, *, require=False, environ=ENVIRON, **kwargs):
        versions = self.versions(require=require, environ=environ)
        self.checked = []
        try:
            deploy(SETTINGS, commit, self.railway, self.git,
                   lambda commits: self.checked.append(versions.shipping.expected) or 0,
                   say=self.said.append, clock=self.clock, sleep=self.clock.sleep,
                   connector=versions, **kwargs)
        finally:
            versions.close()
        return versions.shipping

    def deployed(self):
        return [up[0] for up in self.railway.ups]

    def untouched(self):
        return self.railway.ups == [] and not any(
            call[0].startswith("set_") for call in self.railway.calls)

    def silent(self):
        self.github.down, self.bucket.down = True, "timed out"


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


# The commit's own connector version is put up for a signature, and the signed one stays offered.

def test_a_new_one_waits_for_its_signature_while_the_signed_one_stays_offered(world):
    world.bucket.hold(TWO, world.new)
    shipping = world.go(NEW, require=True)
    assert (shipping.code, shipping.waiting, shipping.short) == (FIRST, SECOND, None)
    # A change to the connector alone deploys the front server, and it alone.
    assert world.deployed() == [FRONT] and world.checked == [FIRST]
    assert (world.git.sent, world.git.put_up) == ([world.old], [world.new])
    assert world.github.requests == []


@pytest.mark.parametrize("require", [False, True])
def test_one_built_and_accepted_is_stored_then_put_up(world, require):
    world.github.add_run(NEW, files=world.new)
    assert world.go(NEW, require=require).waiting == SECOND
    assert world.git.put_up == [world.new] and world.bucket.versions[TWO] == world.new


def test_while_it_waits_no_deploy_is_made_for_it_and_one_made_for_another_reason_keeps_it(world):
    world.bucket.hold(TWO, world.new)
    world.hosted.waiting = world.new
    shipping = world.go(NEW)
    assert (shipping.code, shipping.waiting, world.deployed()) == (FIRST, SECOND, [])
    assert world.bucket.commands == [] and world.github.requests == []
    assert world.go(AFTER).waiting == SECOND and world.git.put_up == [world.new]


def test_once_signed_at_the_front_server_it_is_offered_and_its_signature_stored(world):
    world.bucket.hold(TWO, world.new)
    signed = connector_files(SECOND, NEW, signed=True)
    world.hosted.files = signed
    shipping = world.go(AFTER)
    assert (shipping.code, shipping.waiting, world.checked) == (SECOND, None, [SECOND])
    assert world.git.sent == [signed] and world.git.put_up == [{}]
    assert world.bucket.versions[TWO] == signed


@pytest.mark.parametrize("of_before", [False, True])
def test_before_the_first_signature_the_one_served_goes_on_being_offered(world, of_before):
    world.hosted.of_before = of_before
    # As the bucket of before held it, under its code id alone: it comes from the addresses.
    world.old = world.hosted.files = connector_files(FIRST, OLD)
    world.bucket.versions.clear()
    world.bucket.hold(FIRST, world.old)
    world.bucket.hold(TWO, world.new)
    # Another under its name in the bucket is not what the addresses name.
    world.bucket.hold(ONE, connector_files(FIRST, OLD, inside=b" another"))
    shipping = world.go(NEW, require=True)
    assert (shipping.code, shipping.waiting) == (FIRST, SECOND)
    # The Windows program is asked for once, by its former name only where its own is not answered.
    assert [name for name in world.hosted.requests if name.startswith("windows")] == [
        "windows" if of_before else "windows.exe"]
    [sent] = world.git.sent
    assert {k: v for k, v in sent.items() if k != "version.json"} == \
        {k: v for k, v in world.old.items() if k != "version.json"}


def test_one_signed_before_and_lost_by_the_front_server_is_offered_again_by_the_next_deploy(world):
    signed = connector_files(SECOND, NEW, signed=True)
    world.bucket.hold(TWO, signed)
    shipping = world.go(AFTER)
    assert (shipping.code, shipping.waiting, world.checked) == (SECOND, None, [SECOND])
    assert world.git.sent == [signed] and world.git.put_up == [{}]


def test_the_one_that_waited_goes_too_since_it_may_be_signed_during_the_deploy(world):
    world.hosted.waiting = connector_files(THIRD, NEW)
    world.bucket.hold(version_name(THIRD, NEW), world.hosted.waiting)
    world.bucket.hold(TWO, world.new)
    shipping = world.go(AFTER)
    assert (shipping.code, shipping.waiting) == (FIRST, SECOND)
    assert shipping.may_be_signed == [SECOND, THIRD]
    assert world.git.put_up == [world.new] and world.git.went_too == [world.hosted.waiting]


def test_an_unsigned_one_gives_way_to_a_signed_one_of_the_bucket(world):
    world.hosted.files = connector_files(THIRD, OLD)
    assert world.go(SLICED, every_service=True).code == FIRST and world.git.sent[-1] == world.old


def test_undoing_a_connector_version_puts_the_earlier_code_up_again_as_a_later_one(tmp_path):
    # NEW's SECOND was signed; AFTER undoes it, which brings back the code of FIRST.
    world = World(tmp_path, running=NEW)
    world.hosted.files = connector_files(SECOND, NEW, signed=True)
    world.bucket.hold(TWO, world.hosted.files)
    world.git.connector = {**CONNECTOR, AFTER: (FIRST, AFTER)}
    undone = connector_files(FIRST, AFTER)
    world.github.add_run(AFTER, files=undone)
    shipping = world.go(AFTER, require=True)
    assert (shipping.code, shipping.waiting) == (SECOND, FIRST)
    assert world.git.put_up == [undone]
    assert world.bucket.versions[version_name(FIRST, AFTER)] == undone
    assert world.bucket.versions[ONE] == world.old


def test_undoing_one_that_still_waits_takes_it_away(tmp_path):
    world = World(tmp_path, running=NEW)
    world.hosted.waiting = world.new
    world.git.connector = {**CONNECTOR, AFTER: (FIRST, AFTER)}
    shipping = world.go(AFTER)
    assert (shipping.code, shipping.waiting) == (FIRST, None)
    assert world.deployed() == [FRONT] and world.git.put_up == [{}]


def test_one_that_differs_in_no_file_of_its_code_is_not_put_up(world):
    world.git.code_changes = {(FIRST, NEW): []}
    shipping = world.go(NEW, require=True)
    assert (shipping.code, shipping.waiting, shipping.short) == (FIRST, None, None)
    assert world.deployed() == []


def shipped_without(world, commit=AFTER, environ=ENVIRON):
    """The deploy went on with the connector version offered now alone, and said so."""
    shipping = world.go(commit, environ=environ)
    assert (shipping.code, shipping.waiting, world.checked) == (FIRST, None, [FIRST])
    assert shipping.short and any(shipping.short in line for line in world.said)
    assert world.deployed() == [FRONT] and world.git.sent == [world.old]
    return shipping.short


def stopped(world, commit=AFTER, environ=ENVIRON):
    with pytest.raises(DeployFailed, match="Neither service was touched") as why:
        world.go(commit, require=True, environ=environ)
    assert world.untouched()
    return str(why.value)


def test_one_still_building_is_not_waited_for(world):
    world.github.add_run(NEW, status="in_progress", conclusion=None)
    assert "has not finished" in shipped_without(world)
    assert world.clock.slept.count(connector_version.POLL_S) == 0


def test_one_still_building_is_waited_for_with_the_option(world):
    run = world.github.add_run(NEW, status="queued", conclusion=None)
    slept = world.clock.sleep

    def sleep(seconds):
        slept(seconds)
        if world.clock.now >= 300 and run["status"] != "completed":
            run.update(status="completed", conclusion="success")
            world.github.keep(run, world.new)
        world.github.down = world.clock.now == 60          # One silence stops no wait.

    world.clock.sleep = sleep
    assert world.go(NEW, require=True).waiting == SECOND
    assert world.github.asked == [] and world.git.put_up == [world.new]
    assert sum("waiting for GitHub's build" in line for line in world.said) == 1


def test_a_build_that_never_finishes_is_waited_for_30_minutes_at_most(world):
    world.github.add_run(NEW, status="in_progress", conclusion=None)
    assert "no build of it finished in 30 minutes" in stopped(world)
    assert world.clock.now == 1800


def test_a_failed_build_is_named_and_stops_the_deploy_with_the_option(world):
    run = world.github.add_run(NEW, conclusion="failure")
    assert f"build {run['id']} of {NEW[:12]} did not succeed" in stopped(world)
    assert f"build {run['id']} of {NEW[:12]} did not succeed" in shipped_without(world)


def test_a_failed_build_never_deploys_the_front_server_nor_do_the_deploys_after_it(world):
    world.github.add_run(NEW, conclusion="failure")
    for _ in range(2):
        shipping = world.go(NEW)
        assert world.deployed() == [] and shipping.short and world.checked == [FIRST]


def test_results_github_no_longer_keeps_are_built_again_with_the_option(world):
    run = world.github.add_run(NEW, files=world.new)
    world.github.artifacts[run["id"]][0]["expired"] = True
    # An older failure does not stand for the newest build.
    world.github.add_run(NEW, conclusion="failure", created_at="2026-12-01T00:00:00Z")
    assert "no longer keeps" in shipped_without(world)
    world.railway.set_variable(FRONT, ENV, DEPLOYED_VARIABLE, OLD)
    # The build asked for is of main's newest commit, which holds the same connector.
    again = connector_files(SECOND, AFTER, built=built_at(NEW), inside=b" built again")
    world.github.on_ask = lambda: world.github.add_run(
        AFTER, event="workflow_dispatch", files=again)
    assert world.go(AFTER, require=True).waiting == SECOND
    assert world.github.asked == ["main"] and world.git.put_up[-1] == again


def test_a_build_asked_for_that_fails_stops_the_deploy_and_none_is_asked_for_twice(world):
    world.github.on_ask = lambda: world.github.add_run(
        AFTER, event="workflow_dispatch", conclusion="failure")
    assert "did not succeed" in stopped(world)
    world.github.runs.clear()
    world.github.on_ask = lambda: None                     # Asked for, and never seen.
    stopped(world)
    assert world.github.asked == ["main", "main"]


def test_no_build_is_asked_for_once_main_holds_a_later_connector(world):
    world.git.tip = BRANCH
    assert "that holds a later one" in stopped(world) and world.github.asked == []


def test_a_request_for_a_build_that_github_does_not_take_stops_the_deploy(world):
    def lost():
        raise web.WebError(None, "timed out")

    world.github.on_ask = lost
    assert "GitHub did not answer" in stopped(world)


def test_a_hand_asked_build_whose_report_names_another_commit_than_its_own_is_refused(world):
    world.github.add_run(AFTER, event="workflow_dispatch", files=world.new)
    assert "was refused: the build's report names another commit" in stopped(world)


def test_a_fork_offering_results_under_the_right_name_is_never_looked_at(world):
    world.github.add_run(NEW, files=world.new,
                         head_repository={"full_name": "someone/PenguinSlicer"})
    assert "GitHub has no build of" in shipped_without(world)
    assert not any("artifacts" in url for _, url in world.github.requests)


def test_a_silent_github_and_a_silent_r2(world):
    world.github.down = True
    assert "GitHub did not answer" in stopped(world)
    assert "GitHub did not answer" in shipped_without(world)
    world.railway.set_variable(FRONT, ENV, DEPLOYED_VARIABLE, OLD)
    world.railway.calls.clear()
    world.railway.ups.clear()
    world.git.sent.clear()
    world.github.down, world.bucket.down = False, "timed out"
    world.github.add_run(NEW, files=world.new)
    assert "the connector bucket cannot be used: connector-bucket: timed out" in stopped(world)
    # The signed one then comes whole from the download addresses.
    assert world.go(AFTER).code == FIRST and world.git.sent == [world.old]


@pytest.mark.parametrize("missing", ["GH_TOKEN", "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN",
                                     "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"])
def test_a_missing_token_is_named(world, missing):
    environ = {k: v for k, v in ENVIRON.items() if k != missing}
    world.github.add_run(NEW, files=world.new)
    assert missing in stopped(world, environ=environ)
    assert missing in world.go(AFTER, environ=environ).short


def test_unmerged_work_that_changed_the_connector_ships_the_one_served_now(world):
    world.github.add_run(BRANCH, files=connector_files(THIRD, BRANCH))
    with pytest.raises(DeployFailed, match="is not on main"):
        world.go(BRANCH, require=True, allow_unmerged=True)
    assert world.untouched()
    shipping = world.go(BRANCH, allow_unmerged=True, every_service=True)
    assert shipping.code == FIRST and "is not on main" in shipping.short
    assert world.deployed() == [SLICE, FRONT] and world.github.requests == []


def test_a_build_that_cannot_be_stored_is_not_shipped(world):
    world.github.add_run(NEW, files=world.new)
    put = world.bucket.__call__

    def run(argv, **kwargs):
        if argv[4] == "put":
            world.bucket.down = "R2 answered 500"
        return put(argv, **kwargs)

    versions = world.versions()
    versions._bucket._run = run
    shipping = versions.decide(NEW, OLD, True)
    versions.close()
    assert shipping.code == FIRST and "could not be stored" in shipping.short


def test_a_build_without_its_mac_is_never_put_up_half_and_the_one_that_waits_goes_on_waiting(world):
    world.hosted.waiting = connector_files(THIRD, NEW)
    world.bucket.hold(version_name(THIRD, NEW), world.hosted.waiting)
    world.git.connector = {**CONNECTOR, AFTER: (SECOND, AFTER)}
    world.github.add_run_without_mac(AFTER, connector_files(SECOND, AFTER))
    shipping = world.go(AFTER)
    assert (shipping.code, shipping.waiting) == (FIRST, THIRD)
    assert "no computer free for build (mac, macos-15)" in shipping.short
    assert world.git.put_up == [world.hosted.waiting]
    # Lost from the bucket, it waits no longer, and the log says so.
    world.bucket.versions.pop(version_name(THIRD, NEW))
    assert world.go(AFTER, every_service=True).waiting is None
    assert any(f"{THIRD}, which waits for a signature, cannot be had" in line for line in world.said)


def test_a_build_without_its_mac_past_githubs_day_is_built_whole_again_not_half(world):
    run = world.github.add_run_without_mac(NEW, world.new)
    for kept in world.github.artifacts[run["id"]]:
        kept["expired"] = True
    world.github.on_ask = lambda: world.github.add_run(
        AFTER, event="workflow_dispatch", files=connector_files(SECOND, AFTER, built=built_at(NEW)))
    assert world.go(NEW, require=True).waiting == SECOND
    assert world.github.asked == ["main"] and world.github.again == []


# What is offered already.

def test_a_slice_only_deploy_asks_github_and_r2_nothing(world):
    world.silent()
    shipping = world.go(SLICED)
    assert world.deployed() == [SLICE] and shipping.short is None and world.checked == [FIRST]
    assert world.github.requests == [] and world.bucket.commands == []


def test_the_one_served_is_shipped_again_by_a_deploy_of_the_front_server(world):
    assert world.go(SLICED, every_service=True).short is None
    assert world.git.sent == [{}, world.old] and world.github.requests == []


@pytest.mark.parametrize("name, data", [
    ("linux", b"changed"), ("version.json.minisig", b"another signature")])
def test_what_does_not_match_its_signature_is_never_offered(world, name, data):
    # The bucket lost it, and the addresses do not give what was signed; an older signed one is there.
    del world.bucket.versions[ONE]
    older = connector_files(THIRD, "1" * 40, signed=True)
    world.bucket.hold(version_name(THIRD, "1" * 40), older)
    world.hosted = FakeHosted({**world.old, name: data})
    assert world.go(AFTER).code == THIRD and world.git.sent == [older]


@pytest.mark.parametrize("signed", [True, False])
def test_with_the_option_nothing_to_offer_stops_the_deploy(world, signed):
    world.bucket.versions = {TWO: world.new}
    world.hosted = FakeHosted({**connector_files(FIRST, OLD, signed=signed), "linux": b"changed"})
    with pytest.raises(DeployFailed, match="no connector version can be had to offer"):
        world.go(NEW, require=True)
    assert world.untouched()


def test_a_front_server_that_does_not_answer_is_taken_to_serve_its_commits_own(world):
    world.hosted.down = True
    assert world.go(SLICED).code == FIRST and world.checked == [None]
    world.railway.ups.clear()
    world.silent()
    # Nothing can be had at all: the front server ships with none, and the deploy goes on.
    shipping = world.go(SLICED, every_service=True)
    assert shipping.code is None and shipping.short and world.checked == ["none"]
    [warning] = [line for line in world.said if line.startswith("WARNING")]
    assert "NO connector version" in warning and "bucket cannot be used" in warning


def lost(world, times):
    """The first `times` questions for `/connector/current` are lost."""
    real, left = world.hosted, [times]

    def hosted(method, url, *, limit):
        if url.endswith("/current") and left[0]:
            left[0] -= 1
            raise web.WebError(None, "timed out")
        return real(method, url, limit=limit)

    world.hosted = hosted


def test_one_lost_answer_is_asked_for_again_and_the_one_offered_stays(world):
    del world.bucket.versions[ONE]                         # So that only the answer names it.
    lost(world, 1)
    shipping = world.go(AFTER)
    assert (shipping.code, world.checked) == (FIRST, [FIRST]) and world.git.sent == [world.old]
    assert world.clock.slept.count(connector_version.AGAIN_S[0]) == 1


def test_no_answer_at_all_ships_the_signed_one_of_the_bucket_built_last(world):
    world.bucket.hold(version_name(THIRD, "1" * 40), connector_files(THIRD, "1" * 40, signed=True),
                      at=5.0)
    world.bucket.hold(TWO, world.new, at=6.0)              # Not signed.
    lost(world, 99)
    shipping = world.go(AFTER)
    assert (shipping.code, shipping.waiting, world.checked) == (FIRST, SECOND, [FIRST])
    assert world.git.sent == [world.old]
    assert any("could not be read" in line for line in world.said)


def test_one_gone_from_the_bucket_between_two_questions_is_not_shipped(world):
    world.hosted.down = True
    versions = world.versions()
    listed = versions._bucket.list()
    versions._bucket.list = lambda: listed
    world.bucket.versions.clear()
    assert versions.decide(AFTER, OLD, True).code is None
    versions.close()
    assert any(f"{ONE} is no longer in the connector bucket" in line for line in world.said)


def test_not_found_from_anything_but_the_front_server_is_no_answer(world):
    world.hosted = lambda method, url, *, limit: (404, {}, b"<!doctype html>Not Found")
    assert world.go(AFTER).code == FIRST and world.git.sent == [world.old]


def test_no_connector_version_served_yet_and_none_to_be_had_ships_none(world):
    world.hosted.files = None
    world.bucket.versions.clear()
    assert world.go(NEW).code is None and world.deployed() == []
    shipping = world.go(AFTER)
    assert shipping.short and world.checked == ["none"] and world.git.sent == [{}]


@pytest.mark.parametrize("broken", ["status", "form", "size", "bytes"])
def test_download_addresses_that_do_not_agree_are_never_shipped(world, broken):
    real, (status, headers, current) = world.hosted, world.hosted("GET", _at("current"), limit=1)

    def hosted(method, url, *, limit):
        if url.endswith("/current"):
            return {"status": (500, headers, current), "form": (200, headers, b"[]"),
                    "size": (200, headers, current.replace(b'"size": ', b'"size": -'))}.get(
                        broken, (status, headers, current))
        status_, headers_, data = real(method, url, limit=limit)
        return status_, headers_, data + b"changed"

    world.hosted = hosted
    world.silent()
    assert world.go(AFTER).code is None and world.git.sent == [{}]


def _at(path):
    return f"{SETTINGS.environment.address}/connector/{path}"


# Putting an earlier release back.

def test_putting_an_earlier_release_back_leaves_the_signed_connector_version_offered(tmp_path):
    # No printer connector would take the earlier one.
    world = World(tmp_path, running=NEW)
    world.hosted.files = connector_files(SECOND, NEW, signed=True)
    world.bucket.hold(TWO, world.hosted.files)
    shipping = world.go(OLD, every_service=True)
    assert (shipping.code, shipping.waiting, shipping.short) == (SECOND, None, None)
    assert world.git.sent[-1] == world.hosted.files and world.github.requests == []


def test_a_commit_from_before_the_rust_connector_ships_none(world):
    shipping = world.go(BEFORE, require=True)
    assert (shipping.code, shipping.short) == (None, None)
    assert world.deployed() == [FRONT] and world.checked == ["none"] and world.git.sent == [{}]
    world.hosted.files = None
    world.go(BEFORE)
    assert world.deployed() == [FRONT] and world.checked == ["none"]     # Not a second time.
    assert world.bucket.commands == []


# The bucket.

def test_half_a_connector_version_counts_as_absent_and_is_completed(world):
    world.bucket.hold(TWO, {k: v for k, v in world.new.items() if k != "version.json"})
    world.github.add_run(NEW, files=world.new)
    assert world.go(NEW).waiting == SECOND and world.bucket.versions[TWO] == world.new


def test_clearing_up_keeps_the_newest_50_and_those_shipped_however_old(world):
    for number in range(55):
        world.bucket.hold(f"{number:012x}", {"version.json": b"{}"}, at=100.0 + number)
    world.bucket.hold(TWO, world.new, at=-5.0)
    world.go(NEW)
    kept = {f"{number:012x}" for number in range(5, 55)}
    assert set(world.bucket.versions) == kept | {ONE, TWO}


def test_a_failure_to_clear_up_is_said_and_stops_nothing(world):
    world.bucket.hold(TWO, world.new)
    versions = world.versions()
    versions.decide(NEW, OLD, False)
    world.bucket.down = subprocess.TimeoutExpired("connector-bucket", 1)
    versions.clear_up()
    versions.close()
    assert world.said[-1] == ("the connector bucket was not cleared up: the connector bucket did "
                              "not answer in time")


def test_the_buckets_command_is_given_its_keys_and_nothing_else(world):
    world.go(SLICED, every_service=True)
    environ = world.bucket.environs[0]
    assert environ["PENGUIN_CONNECTOR_BUCKET"] == "penguinslicer-connector"
    assert environ["PENGUIN_R2_ENDPOINT"] == "https://made-up-account.r2.cloudflarestorage.com"
    assert not set(environ) & set(ENVIRON)
    assert not set(SECRETS.values()) & set(environ.values())


def test_cloudflare_refusing_its_token_is_a_bucket_that_cannot_be_used(world):
    def refuse():
        raise CloudflareError("Cloudflare refused")

    world.cloudflare.token = refuse
    assert "Cloudflare refused" in stopped(world)
    assert world.bucket.commands == []


def test_no_folder_made_here_is_left(world, monkeypatch, tmp_path):
    monkeypatch.setattr(connector_version.tempfile, "tempdir", str(tmp_path / "scratch"))
    (tmp_path / "scratch").mkdir()
    world.go(SLICED, every_service=True)
    assert list(Path(tmp_path / "scratch").iterdir()) == []


# An error nobody expected: the deploy goes on, and says its kind alone.

@pytest.mark.parametrize("error, said", [
    (FileNotFoundError(2, "No such file"), "make -C front install"),
    (PermissionError("secret-words"), "an unexpected error (PermissionError)"),
    (ValueError("secret-words"), "an unexpected error (ValueError)")])
def test_a_bucket_step_that_breaks_blocks_no_deploy(world, error, said):
    world.github.add_run(NEW, files=world.new)
    world.bucket.down = error
    status, text = command(world)
    assert status == 4 and said in text and f"it offers {FIRST}" in text
    assert "secret-words" not in text and "Traceback" not in text


def test_a_cloudflare_that_answers_in_no_known_form_blocks_no_deploy(world):
    def broken():
        raise KeyError("secret-words")

    world.cloudflare.token = broken
    status, text = command(world)
    assert status == 4 and "(KeyError)" in text and "secret-words" not in text


def test_an_unexpected_error_outside_the_bucket_blocks_no_deploy_either(world, monkeypatch):
    def broken(*given):
        raise RuntimeError("secret-words")

    monkeypatch.setattr(connector_version, "refusal", broken)
    world.github.add_run(NEW, files=world.new)
    status, text = command(world)
    assert status == 4 and "(RuntimeError)" in text and "secret-words" not in text


def test_a_list_of_no_known_form_stops_no_clearing_up_deploy(world):
    world.bucket.hold(TWO, world.new)
    versions = world.versions()
    versions.decide(NEW, OLD, False)
    versions._bucket.list = lambda: [{}]
    versions.clear_up()
    versions.close()
    assert world.said[-1].endswith("not cleared up: an unexpected error (KeyError)")


# The command.

def command(world, *argv, walked=0):
    out = io.StringIO()
    versions = world.versions(require="--require-connector" in argv)
    versions._say = lambda text: print(text, file=out)
    status = main(["deploy", "--commit", AFTER, *argv], environ=ENVIRON, out=out,
                  clients=(world.railway, world.cloudflare), git=world.git,
                  check=lambda commits: 0, walk=lambda railway: walked,
                  found=lambda tool: True, clock=world.clock, sleep=world.clock.sleep,
                  settings=SETTINGS, connector=versions)
    text = out.getvalue()
    assert not any(secret in text for secret in SECRETS.values())
    return status, text


def test_a_deploy_without_its_own_connector_version_ends_with_a_status_of_its_own(world):
    world.github.down = True
    status, text = command(world)
    assert status == 4 and "the deploy passed, without the connector version of its own" in text


def test_a_failed_walk_a_busy_slicer_and_the_option_keep_their_own_statuses(world):
    world.github.down = True
    assert command(world, "--require-connector")[0] == 1 and world.untouched()
    assert command(world, walked=1)[0] == 1
    assert command(world, walked=3)[0] == 3


def test_the_command_makes_its_own_and_asks_the_check_for_what_it_ships(world, monkeypatch):
    given = []
    monkeypatch.setattr("penguin_deploy.deploy.run_check",
                        lambda *args, **kwargs: given.append(f"{kwargs['connector']} {kwargs['waiting']}") or 0)
    monkeypatch.setitem(ConnectorVersions.__init__.__kwdefaults__, "fetch", world.hosted)
    monkeypatch.setitem(Bucket.__init__.__kwdefaults__, "run", world.bucket)
    monkeypatch.setitem(GitHub.__init__.__kwdefaults__, "fetch", world.github)
    world.github.add_run(NEW, files=world.new)
    out = io.StringIO()
    assert main(["deploy", "--commit", AFTER, "--require-connector"], environ=ENVIRON, out=out,
                clients=(world.railway, world.cloudflare), git=world.git,
                walk=lambda railway: 0, found=lambda tool: True, clock=world.clock,
                sleep=world.clock.sleep, settings=SETTINGS) == 0
    assert given == [f"{FIRST} {[SECOND]}"]
    assert not any(secret in out.getvalue() for secret in SECRETS.values())
