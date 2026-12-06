"""The deploy command and the check command, against the stand-ins; time on a fake clock."""

import io
import subprocess

import pytest

from fakes import FakeCloudflare, FakeGit, FakeRailway, filled_settings
from penguin_deploy import config, railway as railway_module
from penguin_deploy.__main__ import _clients, main
from penguin_deploy.deploy import DeployFailed, changed_services, deploy, run_check, wait_for_deploy
from penguin_deploy.setup import setup

SETTINGS = filled_settings()
OLD, NEW, SLICE_ONLY, DOCS_ONLY, BRANCH = ("1" * 40, "2" * 40, "3" * 40, "4" * 40, "5" * 40)
GIT = {OLD: set(), NEW: {"front/src/penguin_front/app.py", "slice/src/penguin_slice/web.py"},
       SLICE_ONLY: {"slice/Dockerfile"}, DOCS_ONLY: {"docs/architecture.md"},
       BRANCH: {"front/Dockerfile"}}
MAIN = [OLD, NEW, SLICE_ONLY, DOCS_ONLY]
FRONT, SLICE = "penguinslicer-front", "penguinslicer-slice"
ENV = "production"


class Clock:
    def __init__(self):
        self.now, self.slept = 0.0, []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.now += seconds


def ready(running=None):
    """The hosting set up, each service recorded as running `running`."""
    railway = FakeRailway()
    with pytest.raises(config.MissingSecret):
        setup(SETTINGS, railway, FakeCloudflare(), {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "a"},
              say=lambda s: None, allow_missing_secrets=True)
    for name in (FRONT, SLICE):
        if running:
            railway.set_variable(name, ENV, config.RELEASE_VARIABLE, running)
    railway.calls.clear()
    return railway


def go(railway, commit, *, check_status=0, git=None, **kwargs):
    clock, said, checked = Clock(), [], []

    def check(commits, since=None):
        checked.append((dict(commits), since))
        return check_status

    commits = deploy(SETTINGS, commit, railway, git or FakeGit(GIT, main=MAIN), check,
                     say=said.append, clock=clock, sleep=clock.sleep, **kwargs)
    return commits, said, checked


def test_a_release_changing_both_deploys_the_slice_service_first_then_checks_both():
    railway = ready(OLD)
    commits, _, checked = go(railway, NEW, since="2026-12-06T04:00:00+00:00")
    assert [u[0] for u in railway.ups] == [SLICE, FRONT]
    assert all(u[3] == f"release {NEW}" and u[1] == ENV for u in railway.ups)
    assert commits == {FRONT: NEW, SLICE: NEW}
    assert checked == [(commits, "2026-12-06T04:00:00+00:00")]
    assert railway.variables(SLICE, ENV)[config.RELEASE_VARIABLE] == NEW


def test_a_release_changing_one_service_deploys_it_alone_and_checks_each_at_its_commit():
    railway = ready(OLD)
    _, _, checked = go(railway, SLICE_ONLY)
    assert [u[0] for u in railway.ups] == [SLICE]
    assert checked == [({FRONT: OLD, SLICE: SLICE_ONLY}, None)]


def test_a_release_changing_no_image_deploys_nothing_and_still_checks():
    railway = ready(OLD)
    _, said, checked = go(railway, DOCS_ONLY)
    assert railway.ups == [] and checked and said[0].startswith("nothing to deploy")


def test_a_service_with_no_recorded_commit_is_deployed():
    railway = ready(None)
    go(railway, OLD)
    assert [u[0] for u in railway.ups] == [SLICE, FRONT]


def test_every_service_deploys_both_whatever_changed():
    railway = ready(OLD)
    go(railway, DOCS_ONLY, every_service=True)
    assert [u[0] for u in railway.ups] == [SLICE, FRONT]


def test_a_failed_check_fails_the_command_and_rolls_nothing_back():
    railway = ready(OLD)
    with pytest.raises(DeployFailed, match="deploy check failed"):
        go(railway, NEW, check_status=1)
    assert railway.variables(FRONT, ENV)[config.RELEASE_VARIABLE] == NEW


def test_a_commit_not_on_main_is_refused_unless_allowed():
    railway = ready(OLD)
    git = FakeGit(GIT, main=[OLD])
    with pytest.raises(config.Refused, match="not a commit of main"):
        go(railway, BRANCH, git=git)
    assert railway.ups == []
    _, said, _ = go(railway, BRANCH, git=git, allow_unmerged=True)
    assert [u[0] for u in railway.ups] == [FRONT]
    assert said[0].endswith("deployed as asked (--allow-unmerged)")


def test_a_deploy_railway_marks_failed_stops_and_the_record_says_the_old_commit():
    railway = ready(OLD)
    railway.deploy_outcome = "FAILED"
    with pytest.raises(DeployFailed, match="penguinslicer-slice: Railway marked the deploy"):
        go(railway, NEW)
    assert [u[0] for u in railway.ups] == [SLICE]            # the front is not attempted
    assert railway.variables(SLICE, ENV)[config.RELEASE_VARIABLE] == OLD


def test_a_first_deploy_that_fails_leaves_no_commit_recorded():
    railway = ready(None)
    railway.deploy_outcome = "FAILED"
    with pytest.raises(DeployFailed):
        go(railway, NEW)
    assert railway.variables(SLICE, ENV)[config.RELEASE_VARIABLE] == ""
    railway.deploy_outcome = "SUCCESS"
    go(railway, NEW)                             # read as unknown: deployed again
    assert [u[0] for u in railway.ups] == [SLICE, SLICE, FRONT]


def test_an_upload_that_fails_puts_the_record_back_and_passes_the_failure_on():
    railway = ready(OLD)

    def broken(*args):
        raise railway_module.RailwayError("railway up failed")

    railway.up = broken
    with pytest.raises(railway_module.RailwayError):
        go(railway, NEW)
    assert railway.variables(SLICE, ENV)[config.RELEASE_VARIABLE] == OLD


def test_the_wait_for_a_deploy_asks_every_poll_interval_and_gives_up_at_its_bound():
    railway = ready(OLD)
    clock = Clock()
    states = iter([None, {"id": "old", "status": "SUCCESS"},
                   {"id": "new", "status": "BUILDING"}, {"id": "new", "status": "SUCCESS"}])
    railway.latest_deployment = lambda name, env: next(states)
    assert wait_for_deploy(railway, SLICE, ENV, {"id": "old"}, clock=clock,
                           sleep=clock.sleep) == "SUCCESS"
    assert clock.slept == [railway_module.POLL_S] * 3
    railway.latest_deployment = lambda name, env: {"id": "new", "status": "DEPLOYING"}
    clock = Clock()
    assert wait_for_deploy(railway, SLICE, ENV, None, clock=clock,
                           sleep=clock.sleep) == "NOT_FINISHED_IN_TIME"
    assert len(clock.slept) == railway_module.DEPLOY_WAIT_S // railway_module.POLL_S


def test_the_services_changed():
    git = FakeGit(GIT)
    assert changed_services(SETTINGS, git, {FRONT: OLD, SLICE: OLD}, NEW) == [SLICE, FRONT]
    assert changed_services(SETTINGS, git, {FRONT: NEW, SLICE: NEW}, NEW) == []
    assert changed_services(SETTINGS, git, {FRONT: "9" * 40, SLICE: OLD}, DOCS_ONLY) == [FRONT]


LOG_READER = {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct",
              "PENGUINSLICER_LOG_R2_ACCESS_KEY_ID": "made-up-id",
              "PENGUINSLICER_LOG_R2_SECRET_ACCESS_KEY": "made-up-secret",
              "PENGUIN_LOG_READER_BUCKET": "someone-elses"}


def test_the_check_is_given_the_log_buckets_read_only_credential_and_both_commits():
    seen = []

    def run(argv, env, **kwargs):
        seen.append((argv, env))
        return subprocess.CompletedProcess(argv, 0)

    assert run_check(SETTINGS, {FRONT: NEW, SLICE: OLD}, LOG_READER, "2026-12-06T04:00:00Z",
                     run=run) == 0
    assert run_check(SETTINGS, {FRONT: NEW, SLICE: OLD}, LOG_READER, run=run) == 0
    (argv, env), (plain, _) = seen
    assert argv[1:] == ["-m", "penguin_front", "check-deploy", "--url",
                        "https://penguinslicer.popcornpenguins.com", "--expect", NEW,
                        "--expect-slice", OLD, "--since", "2026-12-06T04:00:00Z"]
    assert "--since" not in plain
    assert env["PENGUIN_LOG_READER_BUCKET"] == "penguinslicer-log"
    assert env["PENGUIN_LOG_READER_ENDPOINT"] == "https://acct.r2.cloudflarestorage.com"
    assert env["PENGUIN_LOG_READER_ACCESS_KEY_ID"] == "made-up-id"


def test_the_check_without_its_credential_names_what_is_missing():
    with pytest.raises(config.MissingSecret) as stopped:
        run_check(SETTINGS, {FRONT: NEW, SLICE: NEW}, {}, run=None)
    assert stopped.value.names == ["PENGUINSLICER_LOG_R2_ACCESS_KEY_ID",
                                   "PENGUINSLICER_LOG_R2_SECRET_ACCESS_KEY",
                                   "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"]


# The command as a workflow would run it.

def command(argv, railway, *, check_status=0, environ=None):
    out = io.StringIO()
    clock = Clock()
    status = main(argv, environ=environ or {}, out=out, clients=(railway, FakeCloudflare()),
                  git=FakeGit(GIT, main=[OLD, NEW]),
                  check=lambda commits, since=None: check_status, clock=clock, sleep=clock.sleep,
                  walk=lambda railway: 0, settings=SETTINGS)
    return status, out.getvalue()


def test_the_command_deploys_and_says_so():
    status, text = command(["deploy", "--commit", NEW[:7]], ready(OLD))
    assert status == 0 and text.endswith("the deploy check passed\nthe walk passed\n")


@pytest.mark.parametrize("argv, status, words", [
    (["deploy", "--commit", "nope"], 2, "does not name a commit"),
    (["deploy", "staging", "--commit", NEW], 2, "refused: the command's arguments"),
    (["check"], 0, "passed"),
])
def test_the_commands_status_and_words(argv, status, words):
    got, text = command(argv, ready(OLD))
    assert got == status and words in text


def test_the_check_command_fails_when_the_check_fails_or_nothing_is_recorded():
    status, text = command(["check"], ready(OLD), check_status=1)
    assert status == 1 and "deploy check failed" in text
    status, text = command(["check"], ready(None))
    assert status == 1 and "no commit is recorded" in text


def test_the_command_stops_plainly_when_railway_says_it_was_asked_too_often():
    railway = ready(OLD)

    def limited(*args):
        raise railway_module.RateLimited("Railway refused for asking too often")

    railway.latest_deployment = limited
    status, text = command(["deploy", "--commit", NEW], railway)
    assert status == 1 and "\nstopped: Railway refused for asking too often" in text


def test_the_setup_command_names_each_missing_secret():
    status, text = command(["setup"], FakeRailway(),
                           environ={"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct"})
    assert status == 1
    assert "PENGUINSLICER_R2_ACCESS_KEY_ID" in text and "PENGUINSLICER_ONSHAPE" in text


def test_the_setup_command_says_when_done():
    environ = {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct",
               "PENGUINSLICER_ONSHAPE_CLIENT_SECRET": "s",
               "PENGUINSLICER_R2_ACCESS_KEY_ID": "k", "PENGUINSLICER_R2_SECRET_ACCESS_KEY": "v"}
    status, text = command(["setup"], FakeRailway(), environ=environ)
    assert status == 0 and text.endswith("the hosting is set up as the settings file says\n")


def test_the_setup_command_refuses_an_unsafe_state():
    railway = ready(OLD)
    railway.instances[("svc-penguinslicer-slice", "env-production")]["domains"][
        "serviceDomains"].append({"id": "d", "domain": "x.up.railway.app"})
    status, text = command(["setup", "--allow-missing-secrets"], railway,
                           environ={"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct"})
    assert status == 2 and "public domain" in text


def test_without_the_tokens_the_command_names_them():
    out = io.StringIO()
    assert main(["setup"], environ={}, out=out) == 1
    assert "RAILWAY_API_TOKEN, POPCORNPENGUINS_CLOUDFLARE_API_TOKEN" in out.getvalue()
    out = io.StringIO()
    assert main(["check"], environ={}, out=out) == 1
    assert "RAILWAY_API_TOKEN" in out.getvalue()


def test_with_the_tokens_the_real_clients_are_made():
    from penguin_deploy.cloudflare import Cloudflare
    from penguin_deploy.railway import Railway

    environ = {"RAILWAY_API_TOKEN": "t", "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "c",
               "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "a"}
    railway, cloudflare = _clients("setup", environ)
    assert isinstance(railway, Railway) and isinstance(cloudflare, Cloudflare)
    assert _clients("deploy", environ)[1] is None
