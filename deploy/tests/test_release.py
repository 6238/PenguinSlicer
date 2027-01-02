"""The release command (penguin_deploy/release.py, checks.py), whole, against the stand-ins: one
pull request from open to running and verified, and every place it stops. Time is a clock the
stand-ins share."""

import io
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

from fakes import (FakeCloudflare, FakeConnectorBucket, FakeGit, FakeGitHub, FakeHosted,
                   FakeSentry, connector_files, settings_text, sized)
from penguin_deploy import checks, config
from penguin_deploy.__main__ import main
from penguin_deploy.connector_version import MAC_AGAIN, MAC_WAIT_S
from penguin_deploy.git import Git as RealGit
from penguin_deploy.github import GitHub, GitHubError
from penguin_deploy.release import HEARD_OTHERS_S, HEARD_WAIT_S, Outside, busy, printer_state
from penguin_deploy.web import WebError
from test_deploy import ENV, EVERYTHING, FRONT, SETTINGS, SLICE, ready

OLD, HEAD, NEW, PUSHED = "1" * 40, "a" * 40, "2" * 40, "b" * 40
FIRST, SECOND = "c" * 12, "d" * 12
ENVIRON = {**EVERYTHING, "GH_TOKEN": "made-up-github-token",
           "RAILWAY_API_TOKEN": "made-up-railway-token",
           "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "made-up-cloudflare-token"}
PAGE = "front/src/penguin_front/app.py"
RUST = "delivery/connector-rust/src/main.rs"
README = "delivery/connector-rust/README.md"
PACK = "delivery/connector-rust/scripts/pack.py"
GUARDIAN = "GitGuardian Security Checks"
JOBS = [name for _, name in checks.CONNECTOR]


def iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(
        timespec="milliseconds").replace("+00:00", "Z")


class Git(FakeGit):
    """Exports into a real folder, which the connector's programs are put in."""

    def export(self, full):
        self.folder = tempfile.TemporaryDirectory(prefix="penguin-release-test-")
        return self.folder.name

    def discard(self, tree):
        self.folder.cleanup()


class World:
    """Pull request 7, open and checked, OLD running; merged, main is NEW."""

    def __init__(self, *paths):
        paths = paths or (PAGE,)
        self.sentry = FakeSentry(project=True)
        self.railway, self.cloudflare = ready(OLD), FakeCloudflare()
        self.railway.now = lambda: iso(self.sentry.now)
        self.git = Git({OLD: set(), NEW: set(paths)}, main=[OLD])
        self.git.tip = self.git.head = OLD
        code = SECOND if any(path.startswith("delivery/connector-rust/") for path in paths) \
            else FIRST
        self.git.connector = {OLD: (FIRST, OLD), NEW: (code, NEW if code == SECOND else OLD)}
        self.github, self.bucket = FakeGitHub(ENVIRON["GH_TOKEN"]), FakeConnectorBucket()
        self.github.add_pull(7, HEAD, paths)
        self.github.add_check(HEAD, GUARDIAN, app="gitguardian")
        if code == SECOND:
            for name in JOBS:
                self.github.add_check(HEAD, name)
        self.github.on_merge = self.merged
        self.old, self.new = connector_files(FIRST, OLD), connector_files(SECOND, NEW)
        self.bucket.hold(FIRST, self.old)
        self.hosted = FakeHosted(self.old)
        self.ran, self.slept, self.starts = [], [], 0
        self.check_status, self.install_status, self.log_status, self.walked = 0, 0, 0, 0
        self.running = self.waiting = 0
        self.printer, self.delivery, self.back, self.answers_as = "FINISH", None, True, None
        self.other_printer, self.prusa = "FINISH", None
        self.front_started = self.sentry.now - 86400
        self.on_check = lambda: None

    def merged(self, pull):
        pull.update(merge_commit_sha=NEW, merged_at=iso(self.sentry.now))
        self.git.main.add(NEW)
        self.git.tip = NEW

    # What is outside.

    def fetch(self, method, url, **given):
        if not url.startswith(config.ADDRESS):
            return self.github(method, url, **given)
        if url.endswith("/health/joints"):
            if self.hosted.down:
                raise WebError(None, "timed out")
            commits = {name: self.answers_as or self.recorded(name) for name in (FRONT, SLICE)}
            return 200, {}, json.dumps({
                "version": f"20261229T061200Z-{commits[FRONT][:7]}",
                "started_at": iso(self.front_started),
                "slice_service": {"version": f"20261229T061100Z-{commits[SLICE][:7]}"}}).encode()
        return self.hosted(method, url, **given)

    def recorded(self, name):
        return self.railway.variables(name, ENV)[config.DEPLOYED_VARIABLE]

    def run(self, argv, **given):
        self.ran.append(argv)
        if "connector-bucket" in argv:
            return self.bucket(argv, **given)
        done = subprocess.CompletedProcess(argv, 0, "", "")
        if argv[0] == "make":
            done.returncode, done.stdout = self.install_status, "a line of make's\n"
        elif "check-deploy" in argv:
            self.on_check()
            done.returncode, done.stdout = self.check_status, "FAIL  health\n"
        elif "check-credentials" not in argv:
            assert argv[2:5] == ["penguin_front", "log", "--json"], argv
            done.returncode, done.stderr = self.log_status, "penguin_front log: no bucket\n"
            since, until = (datetime.fromisoformat(argv[argv.index(name) + 1]).timestamp()
                            for name in ("--since", "--until"))
            assert since <= until
            done.stdout = "".join(json.dumps({**line, "time": iso(at)}) + "\n"
                                  for at in range(int(since), int(until), 60)
                                  for line in self.lines(at))
        return done

    def lines(self, at):
        yield {"event": "slice_service_load", "running": self.running, "waiting": self.waiting}
        yield {"event": "printer_message", "connector": "k1", "printer": "p1",
               "message": {"print": {"gcode_state": self.printer}}}
        yield {"event": "printer_state", "connector": "k2", "printer": "p1", "reduced": True,
               "gcode_state": self.other_printer}
        if self.prusa:
            yield {"event": "printer_message", "connector": "k3", "printer": "p1", "message": {"prusalink": {
                "path": "/api/v1/status", "status": 200, "body": {"printer": {"state": self.prusa}}}}}
        if self.delivery:
            yield {"event": "delivery_stage", "delivery": "d1", "state": self.delivery}
        if self.back or at < self.front_started:
            yield {"event": "connector_request", "verified": True, "connector": "k1"}
        yield {"event": "connector_request", "verified": False, "connector": "somebody's"}

    def sleep(self, seconds):
        assert seconds >= 0
        self.slept.append(seconds)
        self.sentry.advance(seconds)

    def again(self, argv):
        self.starts += 1
        assert self.starts < 4
        return self.release(*argv[1:], out=self.out)

    def release(self, *argv, environ=ENVIRON, found=lambda tool: True, out=None):
        self.out = out or io.StringIO()
        real_up = type(self.railway).up

        def up(name, *given):
            if name == FRONT:
                self.front_started = self.sentry.now
            return real_up(self.railway, name, *given)

        if "up" not in vars(self.railway):
            self.railway.up = up
        return main(["release", *(argv or ("--pr", "7"))], environ=environ, out=self.out,
                    clients=(self.railway, self.cloudflare), git=self.git, found=found,
                    walk=lambda railway: self.walked, clock=lambda: self.sentry.now,
                    sleep=self.sleep, settings=SETTINGS, sentry_opener=self.sentry,
                    now=lambda: self.sentry.now,
                    outside=Outside(fetch=self.fetch, run=self.run, again=self.again))

    @property
    def text(self):
        return self.out.getvalue()

    @property
    def last(self):
        return self.text.splitlines()[-1]

    def deployed(self):
        return [up[0] for up in self.railway.ups]

    def is_merged(self):
        return self.github.pulls[7]["merged"]


def ok(world, *argv):
    status = world.release(*argv)
    assert status == 0 and world.last.startswith("release: ok "), world.text
    assert world.text.count("release: ") == 1
    return world.last


def stopped(world, step, why, standing, *argv, **given):
    status = world.release(*argv, **given)
    assert status == 1 and world.text.count("release: ") == 1, world.text
    form = re.fullmatch(r"release: STOPPED at (.+?): (.+); ([^;]+); (.+)", world.last)
    assert form and (form[1], form[3]) == (step, standing) and why in form[2], world.text
    return form[4]


# The whole of it.

def test_an_open_pull_request_is_merged_deployed_and_verified_in_a_line_a_step():
    world = World()
    last = ok(world)
    assert "pull request 7 merged at aaaaaaaaaaaa, main 222222222222 released" in last
    assert "1 of 1 heard again" in last and f"connector programs {FIRST}" in last
    assert world.deployed() == [FRONT] and world.is_merged()
    assert (world.git.head, world.starts) == (NEW, 1)
    assert not any(ENVIRON[name] in world.text for name in ENVIRON if "TOKEN" in name)
    assert len(world.text.splitlines()) < 40
    # The front server's whole form is asked for, and the programs served are held to their files.
    [checked] = [argv for argv in world.ran if "check-deploy" in argv]
    assert "--whole" in checked and checked[-2:] == ["--connector-version", FIRST]


def test_run_again_when_all_is_done_it_verifies_and_changes_nothing():
    world = World()
    ok(world)
    world.sleep(86400)
    ok(world)
    assert world.deployed() == [FRONT] and world.starts == 1
    assert [url for method, url in world.github.requests if method != "GET"] == [
        "https://api.github.com/repos/6238/PenguinSlicer/pulls/7/merge"]


def test_a_change_of_no_image_is_merged_and_verified_with_nothing_deployed():
    world = World("docs/architecture.md")
    assert "the front server was not restarted" in ok(world)
    assert world.is_merged() and world.deployed() == []


def test_a_checkout_behind_main_is_moved_forward_before_anything_else_is_done():
    world = World()
    world.git.head = "9" * 40
    ok(world)
    assert world.starts == 2 and world.git.head == NEW


# The four failures of Mon 2026-12-28.

@pytest.mark.parametrize("tool, name", [("railway", "Railway's command-line tool"),
                                        ("front", "front/.venv"), ("uv", "uv"), ("make", "make")])
def test_a_missing_tool_is_named_before_anything_is_asked(tool, name):
    world = World()
    assert world.release(found=lambda each: each != tool) == 1
    assert world.last.startswith("release: STOPPED at the start: ") and name in world.last
    assert world.github.requests == [] and world.railway.calls == []


@pytest.mark.parametrize("name", [
    "RAILWAY_API_TOKEN", "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN", "GH_TOKEN", "SENTRY_AUTH_TOKEN",
    "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID", "PENGUINSLICER_R2_ACCESS_KEY_ID"])
def test_a_missing_credential_is_named(name):
    world = World()
    assert world.release(environ={k: v for k, v in ENVIRON.items() if k != name}) == 1
    assert world.last.startswith("release: STOPPED at the start: ") and name in world.last


def test_the_end_of_the_wait_for_the_checks_is_a_stop_and_no_pass():
    world = World()
    world.github.add_check(HEAD, "slow", None)
    stopped(world, "checks", "not passed after 90 minutes of waiting (still running: slow)",
            "not merged, not deployed")
    assert not world.is_merged() and sum(world.slept) == checks.WAIT_S


def no_computer(world, runner):
    """GitHub finds no computer of a kind: its jobs cancelled, `pack` skipped for want of them."""
    for name in JOBS:
        lacks = runner in name
        world.github.add_check(HEAD, name, "cancelled" if lacks else
                               "skipped" if name == "pack" else "success", computer=not lacks)


def no_mac(world):
    no_computer(world, "macos")


def test_jobs_no_computer_took_are_asked_for_again_and_pass_once_they_ran():
    world = World(RUST)
    world.bucket.hold(SECOND, world.new)
    no_mac(world)

    def ran(run):
        for name in JOBS:
            world.github.add_check(HEAD, name)

    world.github.on_again = ran
    ok(world)
    assert world.github.again == [1] and "asked for again (1 of 2)" in world.text


def test_jobs_no_computer_takes_are_asked_for_three_times_and_never_merged():
    world = World(RUST)
    no_computer(world, "windows")
    world.github.on_again = lambda run: no_computer(world, "windows")
    stopped(world, "checks", "no computer free for build (windows, windows-2022), "
            "asked for again 3 times", "not merged, not deployed")
    assert world.github.again == [1, 1, 1] and not world.is_merged()


def test_a_run_is_asked_for_again_only_once_it_has_ended():
    world = World(RUST)
    no_mac(world)
    world.github.add_check(HEAD, JOBS[1], None)
    stopped(world, "checks", "not passed after 90 minutes", "not merged, not deployed")
    assert world.github.again == []


def test_a_job_asked_for_again_that_never_comes_is_not_asked_for_twice():
    world = World(RUST)
    no_computer(world, "windows")
    stopped(world, "checks", "no computer at GitHub took", "not merged, not deployed")
    assert world.github.again == [1]


def test_programs_with_no_change_of_code_are_not_waited_for_and_it_says_so():
    world = World(README)
    world.git.code_changes = {(FIRST, NEW): []}
    world.github.add_run(NEW, status="queued", conclusion=None)
    last = ok(world)
    assert f"connector programs {FIRST} and not {SECOND}, gone on without: no file of their code " \
           "changed; GitHub's build 100 of 222222222222 has not finished" in last
    assert "not waited for" in world.text


# The connector's programs when their code changed.

def test_programs_whose_code_changed_are_waited_for_their_build_asked_for_again_and_shipped():
    world = World(RUST)
    run = world.github.add_run_without_mac(NEW, world.new)

    def built(number):
        run.update(conclusion="success", run_attempt=2)
        world.github.keep(run, world.new)

    world.github.on_again = built
    assert f"connector programs {SECOND};" in ok(world)
    assert world.github.again == [run["id"]] and world.deployed() == [FRONT]


def test_a_build_no_computer_takes_stops_the_release_merged_and_not_deployed():
    world = World(RUST)
    run = world.github.add_run(NEW, conclusion="failure", run_attempt=1)
    world.github.add_job(run, "build (windows, windows-2022)", "cancelled", computer=False)
    world.github.on_again = lambda number: run.update(run_attempt=run["run_attempt"] + 1)
    stopped(world, "connector programs", "asked for again 3 times", "merged, not deployed")
    assert world.deployed() == [] and world.github.again == [run["id"]] * 3


def test_github_refusing_to_run_a_build_again_stops_the_release():
    world = World(RUST)
    world.github.add_run_without_mac(NEW, world.new)
    beyond = world.github._beyond_builds
    world.github._beyond_builds = lambda method, path, *given: (
        403, {}) if path.endswith("rerun-failed-jobs") else beyond(method, path, *given)
    stopped(world, "connector programs", "GitHub answered 403 when asked to run",
            "merged, not deployed")


def test_a_build_asked_for_again_that_never_starts_is_not_asked_for_twice():
    world = World(RUST)
    run = world.github.add_run(NEW, conclusion="failure", run_attempt=1)
    world.github.add_job(run, "build (windows, windows-2022)", "cancelled", computer=False)
    stopped(world, "connector programs", "finished in 90 minutes", "merged, not deployed")
    assert world.github.again == [run["id"]]


def test_a_build_with_a_job_that_failed_is_not_asked_for_again():
    world = World(RUST)
    run = world.github.add_run(NEW, conclusion="failure")
    world.github.add_job(run, "build (mac, macos-15)", "cancelled", computer=False)
    world.github.add_job(run, "harness (ubuntu-24.04)", "failure")
    stopped(world, "connector programs", "did not succeed (failure)", "merged, not deployed")
    assert world.github.again == []


# GitHub has no Mac free, and everything else passed: the release goes on without it.

def lacking(world):
    """GitHub has no Mac at the pull request and none at main, however often it is asked."""
    no_mac(world)
    world.run_of_main = world.github.add_run_without_mac(NEW, world.new)

    def again(number):
        if number == 1:
            no_mac(world)
        else:
            world.run_of_main["run_attempt"] += 1

    world.github.on_again = again
    # What is deployed is what the front server then serves.
    discard = world.git.discard

    def sent(tree):
        folder = Path(tree, "front", "connector-version")
        if folder.is_dir():
            world.hosted.files = {file.name: file.read_bytes() for file in folder.iterdir()}
        discard(tree)

    world.git.discard = sent
    return world


def served(world):
    """The code of the program each system is served."""
    report = json.loads(world.hosted.files["version.json"])
    assert all(report["files"][name] == sized(world.hosted.files[name])
               for name in report["files"])
    return report["code"], report.get("earlier", {}).get("mac", report)["code"]


def test_no_mac_at_the_pull_request_nor_at_main_releases_windows_and_linux():
    world = lacking(World(RUST))
    last = ok(world)
    main_run = world.run_of_main["id"]
    assert world.github.again == [1] * checks.MAC_AGAIN + [main_run] * MAC_AGAIN
    assert world.is_merged() and world.deployed() == [FRONT] and served(world) == (SECOND, FIRST)
    assert world.hosted.files["linux"] == world.new["linux"]
    assert world.hosted.files["mac.zip"] == world.old["mac.zip"]
    assert "GitHub had no Mac free for build (mac, macos-15), harness (macos-15): gone on" \
        in world.text
    assert f"connector programs {SECOND} for Windows and Linux only, the Mac's being of the " \
           f"earlier code {FIRST}" in last and "run the same command again" in last
    # The deploy check holds what is served to both codes, and only a whole one is ever stored.
    [checked] = [argv for argv in world.ran if "check-deploy" in argv]
    assert checked[-4:] == ["--connector-version", SECOND, "--connector-mac", FIRST]
    assert SECOND not in world.bucket.versions


def test_a_mac_there_later_is_brought_out_by_the_same_command():
    world = lacking(World(RUST))
    ok(world)
    world.sleep(3600)
    # Still none: the front server is not restarted for it.
    assert f"earlier code {FIRST}" in ok(world) and world.deployed() == [FRONT]
    assert "GitHub would be asked for the new one" in (
        ok(world, "--pr", "7", "--dry-run") and world.text)

    def built(number):
        world.run_of_main.update(conclusion="success", run_attempt=9)
        world.github.keep(world.run_of_main, world.new)

    world.github.on_again = built
    last = ok(world)
    assert f"connector programs {SECOND};" in last and "Mac" not in last
    assert world.deployed() == [FRONT, FRONT] and served(world) == (SECOND, SECOND)
    assert world.hosted.files == world.new == world.bucket.versions[SECOND]
    ok(world)
    assert world.deployed() == [FRONT, FRONT]


def test_a_mac_job_that_ran_and_failed_stops_the_release_at_the_pull_request_and_at_main():
    world = lacking(World(RUST))
    world.github.add_check(HEAD, "harness (macos-15)", "failure")
    stopped(world, "checks", "did not succeed: harness (macos-15) (failure)",
            "not merged, not deployed")
    assert world.github.again == []
    no_mac(world)

    def failed(number):
        if number == 1:
            return no_mac(world)
        world.github.jobs[number] = []
        world.github.add_job(world.run_of_main, "build (mac, macos-15)", "failure")
        world.run_of_main["run_attempt"] += 1

    world.github.on_again = failed
    stopped(world, "connector programs", "did not succeed (failure)", "merged, not deployed")
    assert world.deployed() == [] and served(world) == (FIRST, FIRST)


def test_no_mac_and_another_check_not_passed_is_no_release():
    world = lacking(World(RUST))
    world.github.add_check(HEAD, GUARDIAN, "failure", app="gitguardian")
    stopped(world, "checks", GUARDIAN, "not merged, not deployed")


def test_a_mac_job_asked_for_again_that_never_comes_holds_nothing_up_for_ever():
    world = lacking(World(RUST))
    world.github.on_again = lambda number: None
    ok(world)
    assert world.github.again == [1, world.run_of_main["id"]] and served(world) == (SECOND, FIRST)
    assert sum(world.slept) < checks.WAIT_S + MAC_WAIT_S + 1800


def test_the_end_of_the_wait_for_the_programs_is_a_stop():
    world = World(RUST)
    world.github.add_run(NEW, status="queued", conclusion=None)
    stopped(world, "connector programs", "finished in 90 minutes", "merged, not deployed")
    # Gone on with once the build is there, and nothing merged twice.
    world.github.runs.clear()
    world.github.add_run(NEW, files=world.new)
    ok(world)
    assert world.deployed() == [FRONT]


def test_programs_are_waited_for_when_what_is_served_cannot_be_compared():
    world = World(RUST)
    world.git.code_changes = {(FIRST, NEW): None}
    world.bucket.hold(SECOND, world.new)
    ok(world)
    assert "what is served is not known here" in world.text


# The checks.

@pytest.mark.parametrize("conclusion", [
    "failure", "cancelled", "timed_out", "action_required", "neutral", "stale", "skipped",
    "startup_failure", "a word of tomorrow"])
def test_nothing_but_success_is_a_pass(conclusion):
    world = World()
    world.github.add_check(HEAD, GUARDIAN, conclusion, app="gitguardian")
    stopped(world, "checks", GUARDIAN, "not merged, not deployed")
    assert not world.is_merged() and world.slept == []


def test_a_job_a_person_cancelled_is_not_asked_for_again():
    world = World(RUST)
    world.github.add_check(HEAD, JOBS[0], "cancelled")
    stopped(world, "checks", f"did not succeed: {JOBS[0]} (cancelled)", "not merged, not deployed")
    assert world.github.again == []


def test_checks_github_never_started_are_a_stop_and_soon():
    world = World(RUST)
    world.github.check_runs[HEAD] = world.github.check_runs[HEAD][:1]
    stopped(world, "checks", f"missing: {JOBS[0]}", "not merged, not deployed")
    assert sum(world.slept) == checks.MISSING_S


def test_another_application_cannot_stand_in_for_a_check():
    world = World()
    world.github.add_check(HEAD, GUARDIAN)
    stopped(world, "checks", f"missing: {GUARDIAN}", "not merged, not deployed")


def test_a_job_named_as_skipped_by_design_passes(monkeypatch):
    world = World()
    world.github.add_check(HEAD, "only on main", "skipped")
    monkeypatch.setattr(checks, "SKIPPED_BY_DESIGN", {("github-actions", "only on main")})
    ok(world)


def test_a_silence_of_githubs_during_the_wait_is_no_pass_and_no_stop():
    world = World()
    world.github.add_check(HEAD, "slow", None)

    def sleep(seconds):
        World.sleep(world, seconds)
        world.github.down = len(world.slept) == 1
        if len(world.slept) == 3:
            world.github.add_check(HEAD, "slow")

    world.sleep = sleep
    ok(world)
    assert "GitHub did not answer" in world.text


def test_a_pull_request_merged_by_hand_with_checks_that_never_ran_is_not_deployed():
    world = World(RUST)
    world.github.add_check(HEAD, JOBS[0], "failure")
    world.github.pulls[7].update(state="closed", merged=True)
    world.merged(world.github.pulls[7])
    stopped(world, "checks", JOBS[0], "merged, not deployed")
    assert world.deployed() == []


def test_the_checks_expected_are_those_of_the_workflow():
    text = (config.REPOSITORY / ".github/workflows/connector.yml").read_text()
    on_pull = text.partition("  pull_request:\n")[2].partition("  workflow_dispatch:")[0]
    assert tuple(re.findall(r'- "(.+)"', on_pull)) == checks.CONNECTOR_PATHS
    jobs = text.partition("\njobs:\n")[2]
    build = re.findall(r"- system: (\S+)\n\s+runner: (\S+)", jobs)
    [harness] = re.findall(r"runner: \[(.+)\]", jobs)
    assert [name for _, name in checks.CONNECTOR] == [
        *(f"build ({system}, {runner})" for system, runner in build),
        *(f"harness ({runner})" for runner in harness.split(", ")), "pack"]
    assert re.findall(r"^  (\w+):$", jobs, re.M) == ["build", "harness", "pack"]
    # No job has a condition yet. `attest`, which comes with the next change, runs for main alone.
    assert not re.search(r"^    if:", jobs, re.M)
    assert checks.SKIPPED_BY_DESIGN == {("github-actions", "attest")}


@pytest.mark.parametrize("path, wanted", [
    (RUST, True), ("delivery/uv.lock", True), ("delivery/uv.lock.md", False), (PAGE, False)])
def test_which_paths_should_have_the_connectors_checks(path, wanted):
    assert (len(checks.expected({path})) > 1) == wanted


# Before anything changes.

def under_way(world):
    world.railway.deployments[world.railway._key(SLICE, ENV)] = [
        {"id": "dep", "status": "BUILDING", "createdAt": iso(world.sentry.now)}]


@pytest.mark.parametrize("step, why, change", [
    ("pull request", "is a draft", lambda w: w.github.pulls[7].update(draft=True)),
    ("pull request", "is closed and not merged",
     lambda w: w.github.pulls[7].update(state="closed")),
    ("pull request", "is not into main",
     lambda w: w.github.pulls[7].update(base={"ref": "other"})),
    ("pull request", "can be merged (dirty)",
     lambda w: w.github.pulls[7].update(mergeable=False, mergeable_state="dirty")),
    ("pull request", "can be merged (unknown)",
     lambda w: w.github.pulls[7].update(mergeable=None, mergeable_state="unknown")),
    ("checkout", "not on main", lambda w: setattr(w.git, "problem", "it is not on main")),
    ("services", "a deploy of penguinslicer-slice is under way", under_way),
    ("quiet", "somebody is slicing (1 running, 0 waiting)", lambda w: setattr(w, "running", 1)),
    ("quiet", "somebody is slicing (0 running, 2 waiting)", lambda w: setattr(w, "waiting", 2)),
    ("quiet", "1 sent to a printer and not ended", lambda w: setattr(w, "delivery", "running")),
    ("quiet", "1 printers are printing (PAUSE)", lambda w: setattr(w, "printer", "PAUSE")),
    ("quiet", "1 printers are printing (RUNNING)", lambda w: setattr(w, "other_printer", "RUNNING")),
    ("quiet", "1 printers have not said", lambda w: setattr(w, "printer", None)),
    ("quiet", "1 printers are printing (PRINTING)", lambda w: setattr(w, "prusa", "PRINTING")),
    ("quiet", "the log could not be read: penguin_front log: no bucket",
     lambda w: setattr(w, "log_status", 1)),
    ("Sentry", "answered", lambda w: setattr(w.sentry, "refuse", {
        ("GET", "projects/"): 403}))])
def test_each_thing_not_ready_stops_the_release_with_nothing_changed(step, why, change):
    world = World()
    change(world)
    stopped(world, step, why, "not merged, not deployed")
    assert not world.is_merged() and world.deployed() == [] and world.starts == 0


@pytest.mark.parametrize("status, state, job, says", [
    (200, "IDLE", None, "IDLE"), (200, "FINISHED", None, "IDLE"), (200, "PRINTING", {"id": 1}, "PRINTING"),
    (200, "ATTENTION", {"id": 1}, "ATTENTION"), (200, "ATTENTION", None, "IDLE"),
    (503, None, None, "IDLE"), (200, None, None, None)])
def test_what_a_prusa_does_is_read_from_the_whole_record_and_from_the_reduced_one(status, state, job, says):
    body = {"printer": {"state": state}, "job": job} if status == 200 else {"title": "x"}
    whole = {"event": "printer_message", "message": {"prusalink": {
        "path": "/api/v1/status", "status": status, "body": body}}}
    reduced = {"event": "printer_state", "prusalink_status": status, "prusalink_state": state,
               "prusalink_job": job is not None}
    assert [printer_state(whole), printer_state(reduced)] == [says, says]


def test_every_thing_not_ready_is_said_and_the_last_line_names_the_first():
    world = World()
    world.running, world.git.problem = 1, "it is not on main"
    stopped(world, "checkout", "it is not on main (and quiet, above)", "not merged, not deployed")
    assert "quiet: NOT READY: somebody is slicing" in world.text


def test_a_pull_request_that_is_not_there():
    world = World()
    stopped(world, "pull request", "GitHub has no pull request 8",
            "whether it is merged is not known, not deployed", "--pr", "8")


def test_whether_it_can_be_merged_is_asked_again_while_github_works_it_out():
    world = World()
    world.github.pulls[7]["mergeable"] = None

    def sleep(seconds):
        World.sleep(world, seconds)
        if not world.is_merged():
            world.github.pulls[7]["mergeable"] = True

    world.sleep = sleep
    ok(world)


def test_a_slice_service_silent_in_the_log_is_not_taken_for_quiet():
    assert busy([], 0) == ["the slice service has not said in the log whether it slices"]
    late = [{"event": "slice_service_load", "running": 0, "waiting": 0, "time": iso(1000)}]
    assert busy(late, 1300) == [] and len(busy(late, 1301)) == 1


def test_a_delivery_that_ended_is_done_and_a_line_of_no_known_form_is_left():
    lines = [{"event": "slice_service_load", "running": 0, "waiting": 0, "time": iso(1000)},
             {"event": "delivery_stage", "delivery": "d", "state": "running"},
             {"event": "delivery_ended", "delivery": "d"}, {"event": "another"}]
    assert busy(lines, 1000) == []


@pytest.mark.parametrize("argv", [(), ("--pr", ""), ("--pr", "7", "--dryrun")])
def test_arguments_that_are_wrong_end_in_the_same_line(argv):
    out = io.StringIO()
    assert main(["release", *argv], environ={}, out=out) == 1
    assert out.getvalue().startswith("release: STOPPED at the start: ")


# The dry run.

def test_a_dry_run_looks_at_everything_and_changes_nothing():
    world = World()
    world.git.head = "9" * 40
    assert "(dry run, nothing was changed) pull request 7" in ok(world, "--pr", "7", "--dry-run")
    assert "plan: would deploy penguinslicer-front" in world.text
    assert "once moved forward" in world.text
    assert not world.is_merged() and world.railway.ups == [] and world.starts == 0
    assert not any(call[0].startswith("set_") for call in world.railway.calls)
    assert all(method == "GET" for method, _ in world.github.requests)
    assert not any(argv[0] == "make" for argv in world.ran)


def test_a_dry_run_waits_for_nothing_and_asks_for_no_job_again():
    world = World(RUST)
    no_mac(world)
    stopped(world, "checks", "no computer at GitHub took: build (mac, macos-15)",
            "not merged, not deployed", "--pr", "7", "--dry-run")
    assert world.github.again == [] and world.slept == []


def test_a_dry_run_of_a_merged_pull_request_says_what_is_still_to_be_deployed():
    world = World(RUST)
    world.github.pulls[7].update(state="closed", merged=True)
    world.merged(world.github.pulls[7])
    assert "is ready to deploy" in ok(world, "--pr", "7", "--dry-run")
    assert "plan: would deploy neither service, the connector's programs waited for" in world.text


# What ships along.

def test_each_other_pull_request_that_ships_is_named_and_stops_nothing():
    world = World("slice/Dockerfile")
    words, page, plate, rust, ours = ("e" * 40, "f" * 40, "3" * 40, "4" * 40, NEW)
    world.git.commits |= {words: {"docs/architecture.md"}, page: {PAGE},
                          plate: {"slice/Dockerfile"}, rust: {README}}
    changes = {commit: (commit, number, title) for commit, number, title in (
        (words, 3, "Words"), (page, 4, "The page"), (plate, None, "A plate by hand"),
        (rust, 5, "The connector"), (ours, 7, "Ours"))}
    # Neither service runs the words. The front server alone has the page and the slice service
    # does not need it; the slice service lacks its own change; the front server its connector's.
    world.railway.set_variable(FRONT, ENV, config.DEPLOYED_VARIABLE, page)
    world.git.merges = {OLD: [changes[c] for c in (words, page, plate, ours)],
                        page: [changes[c] for c in (words, rust, ours)]}
    ok(world, "--pr", "7", "--dry-run")
    [line] = [line for line in world.text.splitlines() if line.startswith("ships along: ")]
    assert set(line.removeprefix("ships along: ").split("; ")) == {
        "#3 Words", f"{plate[:12]} A plate by hand", "#5 The connector"}


def test_what_ships_along_when_it_cannot_be_told():
    world = World()
    ok(world, "--pr", "7", "--dry-run")
    assert "ships along: no other pull request" in world.text
    world.railway.delete_variable(FRONT, ENV, config.DEPLOYED_VARIABLE)
    ok(world, "--pr", "7", "--dry-run")
    assert "ships along: not known, since a service runs a commit" in world.text
    world.git.merged_since = None
    ok(world, "--pr", "7", "--dry-run")
    assert "ships along: not known (TypeError)" in world.text


# The merge.

def test_a_head_pushed_after_its_checks_is_not_merged():
    world = World()
    merge = world.github._beyond_builds

    def pushed(method, path, *given):
        if path.endswith("/merge"):
            world.github.pulls[7]["head"] = {"sha": PUSHED}
        return merge(method, path, *given)

    world.github._beyond_builds = pushed
    stopped(world, "merge", "its head is now bbbbbbbbbbbb", "not merged, not deployed")
    assert not world.is_merged()


def test_a_merge_github_refuses():
    world = World()
    world.github.merge_refused = 405
    stopped(world, "merge", "it answered 405", "not merged, not deployed")


def test_somebody_else_merging_another_head_meanwhile_stops_it():
    world = World()

    def merged(pull):
        world.merged(pull)
        pull["head"] = {"sha": PUSHED}

    world.github.on_merge = merged
    stopped(world, "merge", "merged it at another head", "merged, not deployed")
    assert world.deployed() == []


def test_a_merge_whose_answer_was_lost_is_read_from_github():
    world = World()

    def lost(pull):
        world.merged(pull)
        raise WebError(None, "timed out")

    world.github.on_merge = lost
    ok(world)


@pytest.mark.parametrize("merged", [True, False])
def test_an_interrupt_during_the_merge_says_whether_it_was_merged(merged):
    world = World()

    def cut(pull):
        world.merged(pull)
        pull["merged"] = merged
        raise KeyboardInterrupt

    world.github.on_merge = cut
    stopped(world, "merge", "interrupted",
            "merged, not deployed" if merged else "not merged, not deployed")


def test_an_interrupt_during_the_merge_with_github_silent_claims_nothing():
    world = World()

    def cut(pull):
        world.github.down = True
        raise KeyboardInterrupt

    world.github.on_merge = cut
    stopped(world, "merge", "interrupted", "whether it is merged is not known, not deployed")


def test_a_merge_not_yet_on_githubs_main_is_waited_for_then_stops():
    world = World()
    world.github.on_merge = lambda pull: pull.update(merge_commit_sha=NEW)
    stopped(world, "merge", "main does not hold the merge yet", "merged, deployed")
    world = World()
    world.github.on_merge = lambda pull: None
    stopped(world, "merge", "does not name the merge's commit", "merged, deployed")


def test_a_checkout_changed_after_the_merge_stops_it_and_run_again_it_goes_on():
    world = World()

    def merged(pull):
        world.merged(pull)
        world.git.problem = "it holds changes"

    world.github.on_merge = merged
    stopped(world, "checkout", "it holds changes", "merged, not deployed")
    world.git.problem = None
    ok(world)


# The deploy.

def test_the_front_servers_environment_that_cannot_be_made_stops_it_before_the_deploy():
    world = World()
    world.install_status = 2
    stopped(world, "environment", "make -C front install failed", "merged, not deployed")
    assert "a line of make's" in world.text


def test_somebody_who_starts_slicing_during_the_waits_holds_the_deploy():
    world = World(RUST)
    world.github.add_run(NEW, status="queued", conclusion=None)

    def sleep(seconds):
        World.sleep(world, seconds)
        if world.is_merged():
            world.github.runs.clear()
            world.github.add_run(NEW, files=world.new)
            world.running = 1

    world.sleep = sleep
    stopped(world, "quiet", "somebody is slicing", "merged, not deployed")
    assert world.deployed() == []


def test_a_deploy_railway_fails_says_what_is_deployed_and_goes_on_when_run_again():
    world = World(PAGE, "slice/Dockerfile")
    real = world.railway.latest_deployment
    world.railway.latest_deployment = lambda name, environment: (
        world.railway.__setattr__("deploy_outcome", "SUCCESS" if name == SLICE else "FAILED")
        or real(name, environment))
    stopped(world, "deploy", "penguinslicer-front: Railway marked the deploy",
            "merged, only penguinslicer-slice deployed")
    world.railway.latest_deployment, world.railway.deploy_outcome = real, "SUCCESS"
    ok(world)
    assert world.deployed() == [SLICE, FRONT, FRONT]


def test_a_failed_deploy_check_stops_it_with_the_checks_report():
    world = World()
    world.check_status = 1
    stopped(world, "deploy", "the deploy check failed", "merged, deployed")
    assert "  FAIL  health" in world.text


@pytest.mark.parametrize("walked, step, why", [(1, "deploy", "the walk failed"),
                                               (3, "walk", "the slicer was busy")])
def test_a_walk_that_failed_or_did_not_finish_stops_it(walked, step, why):
    world = World()
    world.walked = walked
    stopped(world, step, why, "merged, deployed")
    world.walked = 0
    ok(world)
    assert world.deployed() == [FRONT]


def test_a_changed_settings_file_runs_the_setup_command_and_deploys_both():
    world = World("deploy/settings.toml")
    world.git.files = {OLD: settings_text().replace('PENGUIN_SENTRY_REQUIRED = "1"',
                                                    'PENGUIN_SENTRY_REQUIRED = "0"')}
    world.check_status = 1
    stopped(world, "deploy", "the deploy check failed", "merged, deployed")
    assert "to be given new settings" in world.text and world.deployed() == [SLICE, FRONT]
    world.check_status = 0
    ok(world)
    assert world.deployed() == [SLICE, FRONT]


def test_settings_no_container_holds_are_set_up_and_deploy_nothing():
    world = World("deploy/settings.toml")
    world.git.files = {OLD: settings_text().replace("delete_after_s = 7776000",
                                                    "delete_after_s = 86400")}
    ok(world)
    assert "settings: the setup command brought" in world.text and world.deployed() == []


def test_railway_silent_at_the_end_leaves_the_deploy_unknown():
    world = World()

    def silent():
        world.railway.variables = None
        world.check_status = 1

    world.on_check = silent
    stopped(world, "deploy", "the deploy check failed",
            "merged, whether it is deployed is not known")


def test_several_lines_of_a_failure_are_said_above_the_last_line():
    world = World()

    def up(*given):
        raise config.Refused("railway up failed:\nthe tail of its output")

    world.railway.up = up
    stopped(world, "deploy", "railway up failed:", "merged, not deployed")
    assert "\n  the tail of its output\n" in world.text


def test_an_unexpected_error_still_ends_in_the_line():
    world = World()
    world.railway.up = None
    stopped(world, "deploy", "an unexpected error (TypeError", "merged, not deployed")


# What runs.

def test_a_hosted_address_that_answers_as_another_commit():
    world = World()
    world.answers_as = "7" * 40
    stopped(world, "commit", "penguinslicer-front answers as 20261229T061200Z-7777777, not 2222222",
            "merged, deployed")


def test_a_hosted_address_that_does_not_answer():
    world = World()
    world.on_check = lambda: setattr(world.hosted, "down", True)
    stopped(world, "commit", "does not say what runs (WebError)", "merged, deployed")


def test_programs_served_that_could_not_be_read_are_a_stop():
    world = World("docs/architecture.md")
    current = world.hosted

    def lost(method, url, **given):
        raise WebError(None, "timed out")

    world.hosted = lost
    lost.down = False
    stopped(world, "downloads", "could not be read", "merged, deployed")
    world.hosted = current
    ok(world)


def test_a_printer_connector_not_heard_again():
    world = World()
    world.back = False
    stopped(world, "printer connectors", "none of 1 heard in 10 minutes since the front server",
            "merged, deployed")
    assert sum(world.slept) >= HEARD_WAIT_S
    world.back = True
    ok(world)


def test_a_printer_connector_that_sleeps_is_named_and_stops_nothing_while_another_is_heard():
    world = World()

    def lines(at):
        yield from World.lines(world, at)
        if at < world.front_started:
            yield {"event": "connector_request", "verified": True, "connector": "a laptop"}

    world.lines = lines
    assert "1 of 2 heard again, not heard again: a laptop" in ok(world)
    assert "WARNING: printer connectors not heard again: a laptop" in world.text
    assert HEARD_OTHERS_S <= sum(world.slept) < HEARD_WAIT_S


def test_no_printer_connector_before_is_none_to_wait_for():
    world = World()
    world.lines = lambda at: [line for line in World.lines(world, at) if "verified" not in line]
    assert "none was heard before" in ok(world)


def test_a_new_sentry_error_stops_it_until_it_is_marked_resolved():
    world = World()
    world.sentry.plant_issue("An old fault", {}, first_ago=9e5, last_ago=9e4)
    world.on_check = lambda: world.sentry.plant_error("Page not made", {}, release=NEW)
    what_to_do = stopped(world, "Sentry", "1 new since", "merged, deployed")
    assert "Page not made" in world.last and "sentry-resolve" in what_to_do
    world.on_check = lambda: None
    [issue] = [each for each in world.sentry.issues.values() if each["title"] == "Page not made"]
    issue["status"] = "resolved"
    ok(world)


def test_a_fault_that_came_back_is_new_and_a_known_one_is_not():
    world = World()
    number = world.sentry.plant_issue("Known", {}, first_ago=9e5, last_ago=9e4)

    def seen():
        world.sentry.issues[number].update(lastSeen=iso(world.sentry.now),
                                           lastSeenAt=world.sentry.now)

    world.on_check = seen
    ok(world)
    world.sentry.issues[number]["substatus"] = "regressed"
    stopped(world, "Sentry", "Known", "merged, deployed")


def test_a_service_with_no_recorded_commit_is_deployed_whole():
    world = World()
    world.railway.delete_variable(FRONT, ENV, config.DEPLOYED_VARIABLE)
    ok(world)
    assert "no recorded " in world.text and world.deployed() == [SLICE, FRONT]


def test_a_front_server_deployed_a_moment_ago_is_given_time_to_stop_the_one_before():
    world = World()
    real = world.fetch

    def fetch(method, url, **given):
        if url.endswith("/health/joints"):
            world.front_started = world.sentry.now - 5
        return real(method, url, **given)

    world.fetch = fetch
    ok(world)
    assert SETTINGS.services[FRONT].draining_s - 5 + 1 in world.slept


# GitHub's answers and git's, as the release reads them.

def github_of(world):
    return GitHub(ENVIRON["GH_TOKEN"], fetch=world.github)


def test_a_list_of_more_than_a_page_is_read_whole_and_a_moved_file_counts_twice():
    world = World()
    world.github.add_pull(8, HEAD, [*(f"docs/{n}.md" for n in range(150)),
                                    {"filename": "new.py", "previous_filename": "slice/old.py"}])
    paths = github_of(world).pull_paths(8)
    assert len(paths) == 152 and {"new.py", "slice/old.py", "docs/149.md"} <= paths


def test_a_list_without_an_end_is_refused():
    world = World()
    world.github.add_pull(8, HEAD, [f"docs/{n}.md" for n in range(3000)])
    with pytest.raises(GitHubError, match="more than 3000"):
        github_of(world).pull_paths(8)


@pytest.mark.parametrize("ask", [
    lambda g: g.pull(7), lambda g: g.checks(HEAD), lambda g: g.pull_paths(7),
    lambda g: g.run_of(5), lambda g: g.no_computer(5), lambda g: g.without_a_computer(5)])
@pytest.mark.parametrize("status, body", [
    (500, b"{}"), (200, b"no json"), (200, b"{}"), (200, b"[7]"),
    (200, b'{"check_runs": [{"id": "x"}], "jobs": 7, "run_id": "x"}')])
def test_an_answer_of_github_not_of_its_form_is_no_answer(ask, status, body):
    with pytest.raises(GitHubError):
        ask(GitHub("t", fetch=lambda *given, **more: (status, {}, body)))


def test_the_newest_check_of_a_name_speaks():
    old, new = ({"id": n, "name": "x", "app": {"slug": "a"}} for n in (1, 2))
    for order in ([old, new], [new, old]):
        answer = json.dumps({"check_runs": order}).encode()
        found = GitHub("t", fetch=lambda *given, **more: (200, {}, answer)).checks(HEAD)
        assert found == {("a", "x"): new}


@pytest.fixture
def clone(tmp_path):
    """GitHub's repository and a clone of it, on main at its first commit."""
    def git(where, *argv):
        return subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c",
                               "user.email=t@example.test", *argv], check=True,
                              capture_output=True, text=True).stdout.strip()

    origin, here = tmp_path / "origin", tmp_path / "here"
    subprocess.run(["git", "init", "-q", "-b", "main", str(origin)], check=True)

    def commit(where, **files):
        for name, text in files.items():
            path = where / {"code": RUST, "readme": README, "pack": PACK, "identity":
                            "delivery/connector-rust/scripts/identity.py", "tests":
                            "delivery/connector-rust/tests/run.py"}.get(name, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        git(where, "add", "-A")
        git(where, "commit", "-q", "-m", "a change")
        return git(where, "rev-parse", "HEAD")

    first = commit(origin, code='#[test]\nfn one() { x(kind: "Lost") }', readme="1", pack=(
        config.REPOSITORY / PACK).read_text(), identity=(
        config.REPOSITORY / PACK).with_name("identity.py").read_text())
    subprocess.run(["git", "clone", "-q", str(origin), str(here)], check=True)
    return origin, here, first, commit, git


def test_a_clean_checkout_of_main_is_moved_forward(clone):
    origin, here, first, commit, git = clone
    second, checkout = commit(origin, code="2"), RealGit(here)
    assert checkout.main_tip() == second and checkout.checkout_problem(second) is None
    assert checkout.resolve("HEAD") == first
    checkout.forward(second)
    assert checkout.resolve("HEAD") == second and (here / RUST).read_text() == "2"


def test_a_checkout_that_cannot_be_moved_forward_says_why(clone):
    origin, here, first, commit, git = clone
    checkout = RealGit(here)
    (here / "left").write_text("")
    assert "not committed" in checkout.checkout_problem(first)
    commit(here, left="1")
    assert "commits that GitHub's main does not" in checkout.checkout_problem(first)
    git(here, "switch", "-q", "-c", "feature")
    assert checkout.checkout_problem(first) == "the checkout is on feature, not on main"


def test_the_pull_requests_merged_since_a_commit(clone):
    origin, here, first, commit, git = clone
    git(origin, "switch", "-q", "-c", "side")
    commit(origin, page="1")
    git(origin, "switch", "-q", "main")
    git(origin, "merge", "-q", "--no-ff", "-m", "Merge pull request #8 from a/side", "-m",
        "The page", "side")
    merge = git(origin, "rev-parse", "HEAD")
    commit(origin, other="1")
    git(origin, "commit", "-q", "--amend", "-m", "Squashed (#9)")
    squashed, by_hand = git(origin, "rev-parse", "HEAD"), commit(origin, other="2")
    checkout = RealGit(here)
    assert checkout.merged_since(first, checkout.main_tip()) == [
        (merge, 8, "The page"), (squashed, 9, "Squashed (#9)"), (by_hand, None, "a change")]
    assert checkout.merged_since(by_hand, by_hand) == []
    assert checkout.merged_since(None, by_hand) is None
    assert checkout.changed_between(f"{merge}^", merge) == ["page"]


def test_what_of_the_connectors_folder_is_code(clone):
    origin, here, first, commit, git = clone
    words = commit(origin, readme="2", tests="2")
    code, checkout = commit(origin, code="2", readme="3"), RealGit(here)
    checkout.main_tip()
    served = checkout.connector_code(first)
    assert served != checkout.connector_code(words)
    assert checkout.connector_code_changes(served, words) == []
    assert checkout.connector_code_changes(served, code) == ["src/main.rs"]
    assert checkout.connector_code_changes("0" * 12, code) is None
    assert checkout.file(first, README) == "1" and checkout.file(first, "none") is None


def test_the_names_and_abilities_of_the_connectors_source_are_those_its_own_pack_gives(clone):
    origin, here, first, commit, git = clone
    assert json.loads(RealGit(here).connector_names(first)) == {
        "functions": ["main:one"], "classes": ["Lost"]}
    told = commit(origin, **{"delivery/connector-rust/src/abilities.rs":
                             'pub const OURS: [&str; 2] = ["prusa_link", "print_stop"];'})
    before = commit(origin, pack="")
    broken = commit(origin, pack="raise SystemExit(1)")
    RealGit(here).main_tip()
    assert RealGit(here).connector_abilities(told) == ["print_stop", "prusa_link"]
    assert RealGit(here).connector_abilities(before) is None
    with pytest.raises(config.Refused, match="names of the connector's source"):
        RealGit(here).connector_names(broken)
