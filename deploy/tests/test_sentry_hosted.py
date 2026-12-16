"""`sentry-hosted-test` and `sentry-workfolder-check`, with a stand-in for the `railway`
program: what each `railway ssh` names, what is printed, and the bound on the asks."""

import io
import subprocess

import pytest

from fakes import filled_settings
from penguin_deploy import config, sentry_hosted
from penguin_deploy.__main__ import main

SETTINGS = filled_settings()
MARK = "0a1b2c3d4e5f"
ENVIRON = {"RAILWAY_API_TOKEN": "PLANTEDRAILWAYTOKEN7f3a", "SSH_AUTH_SOCK": "/tmp/agent.sock",
           "PENGUINSLICER_R2_SECRET_ACCESS_KEY": "PLANTEDKEY7f3a"}


class Railway:
    """The `railway` program: each `ssh` answered by `answer(service, command)`, a
    `(status, stdout)`; every command and its environment kept."""

    def __init__(self, answer):
        self.answer, self.ran = answer, []

    def __call__(self, argv, *, env, capture_output, text, timeout):
        assert capture_output and text and timeout == sentry_hosted.SSH_TIMEOUT_S
        self.ran.append((argv, env))
        assert argv[:2] == ["railway", "ssh"]
        assert argv[2:8] == ["--project", config.PROJECT_ID, "--environment", "production",
                             "--service", argv[7]]
        assert argv[7] in config.SERVICES and argv[8] == "--"
        status, out = self.answer(argv[7], argv[9:])
        return subprocess.CompletedProcess(argv, status, out, "")


def command(argv, railway, environ=ENVIRON):
    out, slept = io.StringIO(), []
    status = main(argv, environ=environ, out=out, settings=SETTINGS, ssh_run=railway,
                  found=lambda tool: True, sleep=slept.append)
    text = out.getvalue()
    for value in environ.values():
        assert value not in text                # the environment is never printed
    return status, text, slept


def test_the_hosted_test_runs_each_services_own_test_in_its_container():
    railway = Railway(lambda service, cmd: (0, f"sent with key PLANTEDKEY7f3a mark {cmd[-1]}"))
    status, text, _ = command(["sentry-hosted-test", "--mark", MARK], railway)
    assert status == 0
    assert [argv[9:] for argv, _ in railway.ran] == [
        ["/app/slice/container/as-the-service.sh", "/app/slice/.venv/bin/python", "-m",
         "penguin_slice", "sentry-test", "--mark", MARK],
        ["/app/front/.venv/bin/python", "-m", "penguin_front", "sentry-test", "--mark", MARK]]
    assert [argv[7] for argv, _ in railway.ran] == ["penguinslicer-slice",
                                                    "penguinslicer-front"]
    assert "penguinslicer-slice: sent with key [removed] mark 0a1b2c3d4e5f" in text
    assert railway.ran[0][1]["RAILWAY_API_TOKEN"] == ENVIRON["RAILWAY_API_TOKEN"]


def test_the_hosted_test_names_each_service_whose_command_failed():
    railway = Railway(lambda service, cmd: (1 if service.endswith("front") else 0, ""))
    status, text, _ = command(["sentry-hosted-test", "--mark", MARK], railway)
    assert status == 1 and "sentry-hosted-test: failed in penguinslicer-front" in text


@pytest.mark.parametrize("argv", [["sentry-hosted-test", "--mark", MARK],
                                  ["sentry-workfolder-check"]])
def test_without_an_ssh_agent_each_refuses_and_runs_nothing(argv):
    railway = Railway(lambda service, cmd: (0, ""))
    environ = {k: v for k, v in ENVIRON.items() if k != "SSH_AUTH_SOCK"}
    status, text, _ = command(argv, railway, environ)
    assert status == 2 and "SSH_AUTH_SOCK" in text and railway.ran == []


def test_a_mark_not_of_its_form_is_refused():
    railway = Railway(lambda service, cmd: (0, ""))
    assert command(["sentry-hosted-test", "--mark", "x; rm"], railway)[0] == 2
    assert railway.ran == []


def test_without_railways_tool_it_says_so():
    def missing(*args, **kwargs):
        raise FileNotFoundError("railway")
    status, text, _ = command(["sentry-hosted-test", "--mark", MARK], missing)
    assert status == 1 and "Railway's command-line tool" in text


def test_a_hung_ssh_meets_its_guard_and_fails_that_service():
    def hung(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
    status, text, _ = command(["sentry-hosted-test", "--mark", MARK], hung)
    assert status == 1 and "railway ssh did not end within 300 s" in text


class Slice:
    """The slice container across a SIGKILL: `jobs` listed, the marker kept or not, and how
    many asks pass before it serves again (`None`: never)."""

    def __init__(self, jobs="0", survives=True, serves_after=3):
        self.jobs, self.survives, self.serves_after = jobs, survives, serves_after
        self.files, self.killed, self.asks = set(), False, 0

    def __call__(self, service, cmd):
        assert service == "penguinslicer-slice"
        if cmd[-1] == sentry_hosted.COUNT_JOBS:
            return 0, f"{self.jobs}\n"
        if cmd[0] == "touch":
            self.files.add(cmd[1])
            return 0, ""
        if cmd == ["sh", "-c", sentry_hosted.KILL]:
            self.killed = True
            if not self.survives:
                self.files.clear()
            return 255, ""
        self.asks += 1
        if self.serves_after is None or self.asks < self.serves_after:
            return 1, ""
        there = any(path in cmd[-1] for path in self.files)
        return 0, "serving present\n" if there else "serving absent\n"


@pytest.mark.parametrize("survives, words", [(True, "survived the restart"),
                                             (False, "did not survive the restart")])
def test_the_workfolder_check_writes_a_marker_kills_and_waits_for_the_service(survives, words):
    container = Slice(survives=survives)
    railway = Railway(container)
    status, text, slept = command(["sentry-workfolder-check"], railway)
    assert status == 0 and container.killed and words in text
    assert "(ask 3)" in text
    assert slept == [sentry_hosted.STATE_ASK_S] * 3
    [marker] = [argv[10] for argv, _ in railway.ran if argv[9] == "touch"]
    assert marker.startswith("/work/sentry-workfolder-check-")


def test_the_workfolder_check_refuses_while_the_slice_service_lists_a_slice_job():
    container = Slice(jobs="2")
    status, text, _ = command(["sentry-workfolder-check"], Railway(container))
    assert status == 2 and "lists 2 slice jobs" in text and not container.killed


def test_a_slice_service_that_never_serves_again_meets_the_bound_on_the_asks():
    container = Slice(serves_after=None)
    status, text, slept = command(["sentry-workfolder-check"], Railway(container))
    assert status == 1 and container.asks == sentry_hosted.STATE_ASKS
    assert len(slept) == sentry_hosted.STATE_ASKS
    assert "did not serve again within 60 asks" in text


def test_a_listing_that_cannot_be_read_or_a_marker_not_written_stops_before_the_kill():
    container = Slice(jobs="not a number")
    status, text, _ = command(["sentry-workfolder-check"], Railway(container))
    assert status == 1 and "could not be counted" in text and not container.killed

    def no_marker(service, cmd):
        return (1, "") if cmd[0] == "touch" else Slice()(service, cmd)
    status, text, _ = command(["sentry-workfolder-check"], Railway(no_marker))
    assert status == 1 and "the marker could not be written" in text


def test_the_probe_reads_health_and_the_marker_and_removes_it():
    code = sentry_hosted._probe("/work/sentry-workfolder-check-0a1b2c3d4e5f")
    compile(code, "probe", "exec")
    assert "/health" in code and "os.remove" in code
    compile(sentry_hosted.COUNT_JOBS, "count", "exec")
