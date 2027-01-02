"""The deploy command and the check command, against the stand-ins; time on a fake clock."""

import io
import json
import subprocess

import pytest

from fakes import PROJECT_DSN, FakeCloudflare, FakeGit, FakeRailway, FakeSentry, \
    filled_settings
from penguin_deploy import config, railway as railway_module
from penguin_deploy.__main__ import _clients, main
from penguin_deploy.deploy import (DeployFailed, changed_services, deploy, run_check,
                                   run_credentials_check, wait_for_deploy)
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
    setup(SETTINGS, railway, FakeCloudflare(), {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "a"},
          say=lambda s: None, try_credentials=lambda: 0, read_dsn=lambda: PROJECT_DSN)
    for name in (FRONT, SLICE):
        if running:
            railway.set_variable(name, ENV, config.DEPLOYED_VARIABLE, running)
    railway.calls.clear()
    return railway


def go(railway, commit, *, check_status=0, git=None, **kwargs):
    clock, said, checked = Clock(), [], []

    def check(commits):
        checked.append(dict(commits))
        return check_status

    commits = deploy(SETTINGS, commit, railway, git or FakeGit(GIT, main=MAIN), check,
                     say=said.append, clock=clock, sleep=clock.sleep, **kwargs)
    return commits, said, checked


def test_a_release_changing_both_deploys_the_slice_service_first_then_checks_both():
    railway = ready(OLD)
    commits, _, checked = go(railway, NEW)
    assert [u[0] for u in railway.ups] == [SLICE, FRONT]
    assert all(u[3] == f"release {NEW}" and u[1] == ENV for u in railway.ups)
    assert commits == {FRONT: NEW, SLICE: NEW}
    assert checked == [commits]
    assert railway.variables(SLICE, ENV)[config.RELEASE_VARIABLE] == NEW


def test_a_release_changing_one_service_deploys_it_alone_and_checks_each_at_its_commit():
    railway = ready(OLD)
    _, _, checked = go(railway, SLICE_ONLY)
    assert [u[0] for u in railway.ups] == [SLICE]
    assert checked == [{FRONT: OLD, SLICE: SLICE_ONLY}]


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
    assert railway.variables(FRONT, ENV)[config.DEPLOYED_VARIABLE] == NEW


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
    assert railway.variables(SLICE, ENV)[config.DEPLOYED_VARIABLE] == OLD
    # The build was given the new commit; the record of what runs was never moved.
    assert railway.variables(SLICE, ENV)[config.RELEASE_VARIABLE] == NEW


def test_a_first_deploy_that_fails_leaves_no_commit_recorded():
    railway = ready(None)
    railway.deploy_outcome = "FAILED"
    with pytest.raises(DeployFailed):
        go(railway, NEW)
    assert config.DEPLOYED_VARIABLE not in railway.variables(SLICE, ENV)
    railway.deploy_outcome = "SUCCESS"
    go(railway, NEW)                             # read as unknown: deployed again
    assert [u[0] for u in railway.ups] == [SLICE, SLICE, FRONT]


def test_an_upload_that_fails_leaves_the_record_and_passes_the_failure_on():
    railway = ready(OLD)

    def broken(*args):
        raise railway_module.RailwayError("railway up failed")

    railway.up = broken
    with pytest.raises(railway_module.RailwayError):
        go(railway, NEW)
    assert railway.variables(SLICE, ENV)[config.DEPLOYED_VARIABLE] == OLD


def test_an_interrupt_during_the_upload_leaves_the_record_and_both_are_deployed_again():
    # The deploys review's finding 2: Ctrl-C (not an Exception) during a 20-minute upload.
    railway = ready(OLD)
    real_up = railway.up

    def interrupted(*args):
        raise KeyboardInterrupt

    railway.up = interrupted
    with pytest.raises(KeyboardInterrupt):
        go(railway, NEW)
    assert railway.variables(SLICE, ENV)[config.DEPLOYED_VARIABLE] == OLD
    railway.up = real_up
    go(railway, NEW)
    assert [u[0] for u in railway.ups] == [SLICE, FRONT]       # the slice service first


def test_the_request_floor_met_during_the_wait_leaves_the_record():
    railway = ready(OLD)
    real = railway.latest_deployment
    asked = []

    def floor(name, env):
        asked.append(name)
        if len(asked) > 1:                       # the first ask is before the upload
            raise railway_module.RateLimited("only 99 of the token's requests are left")
        return real(name, env)

    railway.latest_deployment = floor
    with pytest.raises(railway_module.RateLimited):
        go(railway, NEW)
    assert railway.variables(SLICE, ENV)[config.DEPLOYED_VARIABLE] == OLD
    assert changed_services(SETTINGS, FakeGit(GIT), {
        n: railway.variables(n, ENV).get(config.DEPLOYED_VARIABLE) for n in (FRONT, SLICE)},
        NEW) == [SLICE, FRONT]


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


def test_the_check_is_given_both_commits_and_no_credential():
    # It asks the front server's report of its joints and reads no bucket: nothing secret,
    # nothing of Cloudflare's, Railway's or PenguinSlicer's reaches its process.
    seen = []

    def run(argv, env, **kwargs):
        seen.append((argv, env))
        return subprocess.CompletedProcess(argv, 0)

    environ = {"PATH": "/usr/bin", "RAILWAY_API_TOKEN": "t",
               "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "c",
               "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct",
               "PENGUINSLICER_R2_SECRET_ACCESS_KEY": "v", "PENGUIN_LOG_READER_BUCKET": "x"}
    assert run_check(SETTINGS, {FRONT: NEW, SLICE: OLD}, environ, run=run) == 0
    [(argv, env)] = seen
    assert argv[1:] == ["-m", "penguin_front", "check-deploy", "--url",
                        "https://penguinslicer.popcornpenguins.com", "--expect", NEW,
                        "--expect-slice", OLD]
    assert env == {"PATH": "/usr/bin"}


# The command as a workflow would run it.

#: Everything the commands need, made up.
EVERYTHING = {"RAILWAY_API_TOKEN": "t", "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "c",
              "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "acct",
              "PENGUINSLICER_ONSHAPE_CLIENT_SECRET": "s",
              "PENGUINSLICER_R2_ACCESS_KEY_ID": "k", "PENGUINSLICER_R2_SECRET_ACCESS_KEY": "v",
              "SENTRY_AUTH_TOKEN": "made-up-sentry-token"}


def command(argv, railway, *, check_status=0, environ=None, found=lambda tool: True,
            credentials_status=0, calibrate=None, sentry=None):
    out = io.StringIO()
    clock = Clock()
    sentry = sentry or FakeSentry(project=True)
    status = main(argv, environ=EVERYTHING if environ is None else environ, out=out,
                  clients=(railway, FakeCloudflare()), git=FakeGit(GIT, main=[OLD, NEW]),
                  check=lambda commits: check_status,
                  try_credentials=lambda: credentials_status, calibrate=calibrate,
                  found=found, walk=lambda railway: 0, clock=clock, sleep=clock.sleep,
                  settings=SETTINGS, sentry_opener=sentry, now=lambda: sentry.now)
    return status, out.getvalue()


def test_the_command_deploys_and_says_so():
    status, text = command(["deploy", "--commit", NEW[:7]], ready(OLD))
    assert status == 0 and text.endswith("the deploy check passed\nthe walk passed\n"
                                         "sentry: month's use: 1,500 errors of 5,000 "
                                         "(penguinslicer 0, the organisation's other projects "
                                         "1,500; Sentry counts late: errors sent recently may "
                                         "not be counted yet)\n")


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


def test_the_setup_command_names_each_missing_value_and_goes_on():
    # The owner's decision of Sat 2026-12-05: the front server then runs reduced.
    environ = {k: v for k, v in EVERYTHING.items() if not k.startswith("PENGUINSLICER_")}
    status, text = command(["setup"], FakeRailway(), environ=environ)
    assert status == 0 and text.endswith("the hosting is set up as the settings file says\n")
    assert "not given: PENGUINSLICER_R2_ACCESS_KEY_ID" in text
    assert "not given: PENGUINSLICER_ONSHAPE_CLIENT_SECRET" in text


@pytest.mark.parametrize("environ, whole", [
    (EVERYTHING, True),
    ({k: v for k, v in EVERYTHING.items() if k != "PENGUINSLICER_ONSHAPE_CLIENT_SECRET"},
     False),
    ({k: v for k, v in EVERYTHING.items() if "_R2_" not in k}, False)])
def test_the_deploy_command_makes_the_check_fail_a_reduced_front_server_once_it_holds_the_values(
        monkeypatch, environ, whole):
    # A release can never quietly fall back to the reduced form.
    from penguin_deploy import deploy as deploy_module

    seen = []
    monkeypatch.setattr(deploy_module, "run_check",
                        lambda settings, commits, environ, *, whole=False, connector=None, mac=None,
                        waiting=None:
                        seen.append(whole) or 0)
    out = io.StringIO()
    clock = Clock()
    assert main(["deploy", "--commit", NEW], environ=environ, out=out,
                clients=(ready(OLD), FakeCloudflare()), git=FakeGit(GIT, main=[OLD, NEW]),
                found=lambda tool: True, walk=lambda railway: 0, clock=clock,
                sleep=clock.sleep, settings=SETTINGS) == 0
    assert seen == [whole]


def test_the_check_is_given_the_connector_version_to_be_served_and_no_token_of_githubs():
    seen = []

    def run(argv, env, **kwargs):
        seen.append((argv[-2:], env))
        return subprocess.CompletedProcess(argv, 0)

    for connector in ("0123456789ab", "none", None):
        run_check(SETTINGS, {FRONT: NEW, SLICE: OLD}, {"GH_TOKEN": "t"}, connector=connector,
                  run=run)
    assert [words for words, _ in seen] == [["--connector-version", "0123456789ab"],
                                            ["--connector-version", "none"],
                                            ["--expect-slice", OLD]]
    assert all(env == {} for _, env in seen)


def test_the_check_is_given_whole_as_a_flag():
    seen = []

    def run(argv, env, **kwargs):
        seen.append(argv)
        return subprocess.CompletedProcess(argv, 0)

    run_check(SETTINGS, {FRONT: NEW, SLICE: OLD}, {}, whole=True, run=run)
    assert seen[0][-1] == "--whole"


def test_the_setup_command_says_when_done():
    status, text = command(["setup"], FakeRailway())
    assert status == 0 and text.endswith("the hosting is set up as the settings file says\n")


def test_the_setup_command_stops_when_the_credentials_fail_their_check():
    railway = FakeRailway()
    status, text = command(["setup"], railway, credentials_status=1)
    assert status == 1 and "failed: the owner's R2 credential did not pass" in text
    assert railway.calls == []


def test_the_setup_command_refuses_an_unsafe_state():
    railway = ready(OLD)
    railway.instances[("svc-penguinslicer-slice", "env-production")]["domains"][
        "serviceDomains"].append({"id": "d", "domain": "x.up.railway.app"})
    status, text = command(["setup"], railway)
    assert status == 2 and "public domain" in text


@pytest.mark.parametrize("argv, words", [
    (["setup"], "RAILWAY_API_TOKEN, POPCORNPENGUINS_CLOUDFLARE_API_TOKEN, "
                "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"),
    # Deploying and checking need Railway's token alone: the check holds no credential.
    (["check"], "still to be given: RAILWAY_API_TOKEN. "),
    (["deploy", "--commit", NEW], "still to be given: RAILWAY_API_TOKEN. "),
    (["check-credentials"], "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID, "
                            "PENGUINSLICER_R2_ACCESS_KEY_ID, PENGUINSLICER_R2_SECRET_ACCESS_KEY"),
    (["r2-calibration"], "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN, "
                         "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID")])
def test_without_what_it_needs_each_command_stops_naming_it_before_anything(argv, words):
    # The documents review's S5 and S8: everything is checked at the start, so a deploy is
    # never made and then found unable to be checked.
    railway = ready(OLD)
    railway.calls.clear()
    status, text = command(argv, railway, environ={})
    assert status == 1 and words in text and text.startswith("stopped before anything")
    assert railway.calls == [] and railway.ups == []


def test_without_railways_tool_the_deploy_stops_before_anything_naming_it():
    railway = ready(OLD)
    railway.calls.clear()
    status, text = command(["deploy", "--commit", NEW], railway,
                           found=lambda tool: tool != "railway")
    assert status == 1 and "railway (Railway's command-line tool, not found" in text
    assert railway.calls == [] and "Traceback" not in text
    status, text = command(["check"], railway, found=lambda tool: tool != "front")
    assert status == 1 and "make -C front install" in text


def test_the_tools_are_looked_for_where_the_commands_run_them(monkeypatch, tmp_path):
    from penguin_deploy import __main__ as cli

    monkeypatch.setattr(cli.shutil, "which", lambda name: None)
    assert cli._found("railway") is False
    monkeypatch.setattr(cli.shutil, "which", lambda name: f"/usr/bin/{name}")
    assert cli._found("railway") is True
    monkeypatch.setattr(cli.config, "REPOSITORY", tmp_path)
    assert cli._found("front") is False
    (tmp_path / "front" / ".venv" / "bin").mkdir(parents=True)
    (tmp_path / "front" / ".venv" / "bin" / "python").write_text("")
    assert cli._found("front") is True


@pytest.mark.parametrize("status, words", [(0, "the owner's R2 credential passed"),
                                           (1, "failed: the owner's R2 credential did not")])
def test_the_credentials_check_command(status, words):
    got, text = command(["check-credentials"], FakeRailway(), credentials_status=status)
    assert got == status and words in text


@pytest.mark.parametrize("status", [0, 1])
def test_the_r2_calibration_command(status):
    got, _ = command(["r2-calibration"], FakeRailway(),
                     calibrate=lambda settings, cloudflare, environ, say: status)
    assert got == status


def test_with_the_tokens_the_real_clients_are_made():
    from penguin_deploy.cloudflare import Cloudflare
    from penguin_deploy.railway import Railway

    environ = {"RAILWAY_API_TOKEN": "t", "POPCORNPENGUINS_CLOUDFLARE_API_TOKEN": "c",
               "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "a"}
    railway, cloudflare = _clients("setup", environ)
    assert isinstance(railway, Railway) and isinstance(cloudflare, Cloudflare)
    assert isinstance(_clients("deploy", environ)[1], Cloudflare)
    assert _clients("deploy", {"RAILWAY_API_TOKEN": "t"})[1] is None
    assert _clients("r2-calibration", environ)[0] is None
    assert _clients("check-credentials", environ) == (None, None)


def test_the_credentials_check_is_given_the_front_servers_pair_and_both_buckets():
    seen = []

    def run(argv, env, **kwargs):
        seen.append((argv, env))
        return subprocess.CompletedProcess(argv, 0)

    environ = dict(EVERYTHING, PENGUIN_DEV_IDENTITY="1")
    assert run_credentials_check(SETTINGS, environ, run=run) == 0
    [(argv, env)] = seen
    assert argv[1:] == ["-m", "penguin_front", "check-credentials"]
    assert (env["PENGUIN_STATE_BUCKET"], env["PENGUIN_LOG_BUCKET"]) == (
        "penguinslicer-state", "penguinslicer-log")
    assert (env["PENGUIN_R2_ACCESS_KEY_ID"], env["PENGUIN_R2_SECRET_ACCESS_KEY"]) == ("k", "v")
    assert env["PENGUIN_R2_ENDPOINT"] == "https://acct.r2.cloudflarestorage.com"
    assert "PENGUIN_DEV_IDENTITY" not in env
    assert not any(k.startswith("PENGUINSLICER_") for k in env)


def test_the_credentials_check_without_the_front_servers_pair_names_it():
    environ = {k: v for k, v in EVERYTHING.items()
               if not k.startswith("PENGUINSLICER_R2_") and "ACCOUNT" not in k}
    with pytest.raises(config.MissingSecret) as stopped:
        run_credentials_check(SETTINGS, environ, run=None)
    assert stopped.value.names == ["PENGUINSLICER_R2_ACCESS_KEY_ID",
                                   "PENGUINSLICER_R2_SECRET_ACCESS_KEY",
                                   "POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID"]


# Sentry in the deploy command (the plan, unit D): its run lines, the month's use, the off
# state across setup and deploy.

def run_lines(sentry):
    return [{k: v["value"] for k, v in line["attributes"].items()}
            for kind, data, _ in sentry.received if kind == "log" for line in data["items"]]


def test_a_deploy_sends_its_run_lines_with_each_step_and_the_months_use():
    sentry = FakeSentry(project=True)
    railway = ready(OLD)
    railway.deploy_outcome = "SUCCESS"
    status, text = command(["deploy", "--commit", NEW], railway, sentry=sentry)
    assert status == 0
    lines = run_lines(sentry)
    assert [line["event"] for line in lines] == ["start", "finish"]
    assert json.loads(lines[0]["services"]) == [SLICE, FRONT]
    assert json.loads(lines[0]["commits"]) == {SLICE: NEW, FRONT: NEW}
    finish = lines[-1]
    assert (finish["outcome"], finish["check"], finish["walk"]) == ("ok", "passed", "passed")
    assert finish["month_errors"] == 1500
    assert set(json.loads(finish["steps"])) == {f"deploy {SLICE}", f"deploy {FRONT}", "check",
                                                "walk"}
    assert all(line["release"] == NEW for line in lines)
    assert "made-up-sentry-token" not in text and PROJECT_DSN not in text


def test_a_long_wait_for_railway_sends_progress_lines():
    sentry = FakeSentry(project=True)
    railway = ready(OLD)
    real_latest = railway.latest_deployment
    asks = []

    def slow(name, environment):
        asks.append(1)
        latest = real_latest(name, environment)
        return dict(latest, status="BUILDING") if latest and len(asks) % 10 else latest

    railway.latest_deployment = slow
    command(["deploy", "--commit", NEW], railway, sentry=sentry)
    progress = [line for line in run_lines(sentry) if line["event"] == "progress"]
    assert progress and {line["step"] for line in progress} <= {f"deploy {SLICE}",
                                                                 f"deploy {FRONT}"}


def test_a_failed_check_sends_one_error_and_a_failed_finish():
    sentry = FakeSentry(project=True)
    status, text = command(["deploy", "--commit", NEW], ready(OLD), check_status=1,
                           sentry=sentry)
    assert status == 1
    [event] = [data for kind, data, _ in sentry.received if kind == "event"]
    assert event["fingerprint"] == ["deploy", "deploy_step_failed", "check"]
    finish = run_lines(sentry)[-1]
    assert (finish["outcome"], finish["check"], finish["walk"]) == ("failed", "failed",
                                                                   "not run")
    assert "sentry: month's use: " in text


def test_the_months_use_past_2500_is_warned_and_sentry_down_never_stops_a_deploy():
    sentry = FakeSentry(project=True)
    sentry.usage["101"] = 2600
    status, text = command(["deploy", "--commit", NEW], ready(OLD), sentry=sentry)
    assert status == 0 and "sentry: warning: the month's use has passed 2,500 of 5,000" in text
    class DownAfterTheDsn(FakeSentry):
        def __call__(self, request, timeout=None):
            self.down = "/envelope/" in request.full_url or "stats_v2" in request.full_url
            return super().__call__(request, timeout)

    railway = ready(OLD)
    status, text = command(["deploy", "--commit", NEW], railway,
                           sentry=DownAfterTheDsn(project=True))
    assert status == 0
    assert "sentry: month's use not read" in text and "sentry: not sent: URLError" in text
    assert [u[0] for u in railway.ups] == [SLICE, FRONT]


def test_without_the_sentry_token_the_deploy_says_so_and_goes_on():
    environ = {k: v for k, v in EVERYTHING.items() if k != "SENTRY_AUTH_TOKEN"}
    status, text = command(["deploy", "--commit", NEW], ready(OLD), environ=environ)
    assert status == 0
    assert text.startswith("sentry: not sent: no DSN\n")
    assert text.endswith("sentry: month's use not read\n")


def test_a_deploy_with_a_token_that_names_nothing_sends_to_the_one_organisation_listed():
    from penguin_deploy import config as deploy_config

    environ = dict(EVERYTHING, SENTRY_AUTH_TOKEN="sntryu_MADEUPUSERTOKEN")
    sentry, empty = FakeSentry(project=True), deploy_config.load()
    out, clock = io.StringIO(), Clock()
    assert main(["deploy", "--commit", NEW], environ=environ, out=out,
                clients=(ready(OLD), FakeCloudflare()), git=FakeGit(GIT, main=[OLD, NEW]),
                check=lambda commits: 0, walk=lambda r: 0, found=lambda tool: True,
                clock=clock, sleep=clock.sleep, settings=empty, sentry_opener=sentry,
                now=lambda: sentry.now) == 0
    assert sentry.calls[0] == ("GET", "organizations/") and run_lines(sentry)

    # None listed: the deploy goes on without its Sentry lines, as with no token.
    sentry, out = FakeSentry(project=True), io.StringIO()
    sentry.visible = []
    assert main(["deploy", "--commit", NEW], environ=environ, out=out,
                clients=(ready(OLD), FakeCloudflare()), git=FakeGit(GIT, main=[OLD, NEW]),
                check=lambda commits: 0, walk=lambda r: 0, found=lambda tool: True,
                clock=clock, sleep=clock.sleep, settings=empty, sentry_opener=sentry,
                now=lambda: sentry.now) == 0
    assert out.getvalue().startswith("sentry: not sent: no DSN\n")
    assert sentry.calls == [("GET", "organizations/")]


def test_a_project_sentry_will_not_give_the_dsn_of_sends_nothing():
    sentry = FakeSentry()                    # no project penguinslicer
    status, text = command(["deploy", "--commit", NEW], ready(OLD), sentry=sentry)
    assert status == 0 and "sentry: not sent: no DSN" in text and sentry.received == []


def test_the_deploy_writes_no_sentry_variable_so_the_off_state_holds_across_both():
    from fakes import off_settings

    railway = ready(OLD)
    off = off_settings()
    setup(off, railway, FakeCloudflare(), {"POPCORNPENGUINS_CLOUDFLARE_ACCOUNT_ID": "a"},
          say=lambda s: None, try_credentials=lambda: 0, read_dsn=lambda: PROJECT_DSN)
    railway.calls.clear()
    out, clock = io.StringIO(), Clock()
    assert main(["deploy", "--commit", NEW, "--every-service"], environ=EVERYTHING, out=out,
                clients=(railway, FakeCloudflare()), git=FakeGit(GIT, main=[OLD, NEW]),
                check=lambda commits: 0, walk=lambda r: 0, found=lambda tool: True,
                clock=clock, sleep=clock.sleep, settings=off,
                sentry_opener=FakeSentry(project=True)) == 0
    assert not [c for c in railway.calls if c[0] in ("set_variable", "set_variables",
                                                     "delete_variable")
                and c[3:4] and c[3].startswith("PENGUIN_SENTRY_")]
    for name in (FRONT, SLICE):
        values = railway.variables(name, ENV)
        assert values[config.SENTRY_REQUIRED_VARIABLE] == "0"
        assert config.SENTRY_DSN_VARIABLE not in values


def test_the_setup_command_without_a_dsn_names_each_service_and_fails():
    sentry = FakeSentry()
    sentry.refuse_all = 403
    status, text = command(["setup"], FakeRailway(), sentry=sentry)
    assert status == 1
    assert "sentry: DSN not read, left as it was" in text
    assert "failed: no Sentry DSN for penguinslicer-slice, penguinslicer-front" in text


def test_the_setup_command_reads_the_dsn_and_never_prints_it():
    railway = FakeRailway()
    status, text = command(["setup"], railway)
    assert status == 0 and PROJECT_DSN not in text and "0123456789abcdef" not in text
    assert railway.variables(FRONT, ENV)[config.SENTRY_DSN_VARIABLE] == PROJECT_DSN


@pytest.mark.parametrize("environ, why", [
    ({k: v for k, v in EVERYTHING.items() if k != "SENTRY_AUTH_TOKEN"},
     "SENTRY_AUTH_TOKEN not given")])
def test_the_setup_command_says_why_the_dsn_was_not_read(environ, why):
    status, text = command(["setup"], FakeRailway(), environ=environ)
    assert status == 1 and f"sentry: DSN not read, left as it was ({why})" in text


def test_a_deploy_interrupted_in_its_walk_sends_a_stopped_finish_and_passes_it_on():
    sentry = FakeSentry(project=True)
    out, clock = io.StringIO(), Clock()

    def interrupted(railway):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        main(["deploy", "--commit", NEW], environ=EVERYTHING, out=out,
             clients=(ready(OLD), FakeCloudflare()), git=FakeGit(GIT, main=[OLD, NEW]),
             check=lambda commits: 0, walk=interrupted, found=lambda tool: True, clock=clock,
             sleep=clock.sleep, settings=SETTINGS, sentry_opener=sentry, now=lambda: sentry.now)
    finish = run_lines(sentry)[-1]
    assert finish["outcome"] == "stopped" and json.loads(finish["steps"])["walk"] == {
        "outcome": "stopped", "seconds": 0.0}
