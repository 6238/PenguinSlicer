"""The release command: one pull request, from open to running and verified.

    make -C deploy release PR=<number> [ARGS=--dry-run]

What it does, in order, a line a step: everything it needs is looked at before anything changes
(`_ready`); the checks are waited for (checks.py); that head is merged; the checkout is moved to
main, and the command starts again from the code it then holds; the connector's programs are waited
for when their code changed; main's commit is deployed by the deploy command's own code; and what
runs is verified. The last line is `release: ok ...` (status 0) or `release: STOPPED at <step>: ...`
(status 1).

Nothing is written down between runs. Each run reads from GitHub, Railway and the hosted service
where the release is, so the same command run again goes on from there.
"""

import json
import os
import re
import subprocess
import sys
import time
import tomllib
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable

from . import checks, config, web
from .connector_version import NotHad
from .deploy import FRONT, SLICE, changed_services
from .git import CONNECTOR_FOLDER
from .railway import FINAL
from .sentry import moment, pacific

#: The longest wait for GitHub's build of the connector's programs, tries again among it.
PROGRAMS_WAIT_S = 90 * 60
#: GitHub works out whether a pull request can be merged when first asked, and says null meanwhile.
MERGEABLE_S = (2, 4, 8, 16)
#: How far back the log is read for who slices, sends or prints. The slice service says how many
#: slices it holds, and each printer its state, once a minute.
QUIET_S = 10 * 60
#: How old the slice service's newest line may be: the log runs a minute or two behind.
LOG_LATE_S = 5 * 60
#: A Bambu printer's states in which it prints nothing (`gcode_state`), and a Prusa's
#: (`printer.state` of PrusaLink's answer about its printer).
NOT_PRINTING = {"IDLE", "FINISH", "FAILED"}
PRUSA_NOT_PRINTING = {"IDLE", "READY", "BUSY", "FINISHED", "STOPPED", "ERROR"}
PRUSALINK_STATUS = "/api/v1/status"
#: Printer connectors heard this long before the front server's start should be heard after it.
HEARD_BEFORE_S = 10 * 60
HEARD_WAIT_S = 10 * 60
HEARD_POLL_S = 30
#: Once one is heard again, how long the others are waited for: each asks within a minute, and the
#: log runs a minute or two behind.
HEARD_OTHERS_S = 3 * 60
#: How long after a deploy Sentry is read: an error is readable about a minute after it is sent.
SENTRY_SETTLE_S = 120
ANSWER_S = (0, 5, 10, 20)
LOG_COMMAND_S = 300
SETTINGS_FILE = "deploy/settings.toml"
AGAIN = "run the same command again"


class Stop(Exception):
    """The release stops: `why`, and `do`, what to do."""

    def __init__(self, why, do=AGAIN):
        self.why, self.do = why, do
        super().__init__(why)


def start_again(argv):  # pragma: no cover - the process is replaced
    """The command from its beginning, from the code the checkout now holds."""
    sys.stdout.flush()
    os.execv(sys.executable, [sys.executable, "-m", "penguin_deploy", *argv])


@dataclass
class Outside:
    """What the release reaches beyond Railway and Sentry; each replaced in tests."""
    fetch: Callable = web.fetch
    run: Callable = subprocess.run
    again: Callable = start_again


def container_settings(text, name):
    """What of the settings file's `text` reaches the container of the service `name`."""
    held = tomllib.loads(text)
    return (held["services"].get(name), held["railway"], held["cloudflare"],
            [held["environment"].get(key) for key in ("address", "state_bucket", "log_bucket")])


def printer_state(line):
    """What the printer of a line `printer_message` or `printer_state` does, as a Bambu printer's
    state, or None when the line does not tell. A Prusa that prints nothing is `IDLE`: one whose
    PrusaLink answers without its printer, and one that asks something with no print, too."""
    if line.get("event") == "printer_state":                      # Of the reduced record.
        if "prusalink_status" not in line:
            return line.get("gcode_state")
        status, state, job = (line.get(f"prusalink_{name}") for name in ("status", "state", "job"))
    else:
        message = line.get("message")
        message = message if isinstance(message, dict) else {}
        said = message.get("prusalink")
        if not isinstance(said, dict):
            report = message.get("print")
            return report.get("gcode_state") if isinstance(report, dict) else None
        if said.get("path") != PRUSALINK_STATUS:
            return None
        body = said.get("body") if isinstance(said.get("body"), dict) else {}
        status, state, job = said.get("status"), (body.get("printer") or {}).get("state"), body.get("job")
    if status != 200 or state in PRUSA_NOT_PRINTING or (state == "ATTENTION" and not job):
        return "IDLE"
    return state


def busy(lines, now):
    """Who slices, sends or prints, by the log's newest lines: a list of reasons, empty when nobody
    does. What cannot be told is a reason too."""
    load, states, heard, deliveries, reasons = None, {}, set(), {}, []
    for line in lines:                                   # In the order they were written.
        event = line.get("event")
        if event == "slice_service_load":
            load = line
        elif event in ("printer_message", "printer_state"):    # Whole, or of the reduced record.
            printer = (line.get("connector"), line.get("printer"))
            heard.add(printer)
            state = printer_state(line)
            if state is not None:
                states[printer] = state
        elif event == "delivery_stage":
            deliveries[line.get("delivery")] = line.get("state")
        elif event == "delivery_ended":
            deliveries[line.get("delivery")] = "ended"
    if load is None or now - moment(load["time"]).timestamp() > LOG_LATE_S:
        reasons.append("the slice service has not said in the log whether it slices")
    elif load.get("running") != 0 or load.get("waiting") != 0:
        reasons.append(f"somebody is slicing ({load.get('running')} running, "
                       f"{load.get('waiting')} waiting)")
    sending = sum(state in ("queued", "running") for state in deliveries.values())
    if sending:
        reasons.append(f"{sending} sent to a printer and not ended")
    printing = sorted(str(state) for state in states.values() if state not in NOT_PRINTING)
    if printing:
        reasons.append(f"{len(printing)} printers are printing ({', '.join(printing)})")
    if heard - set(states):
        reasons.append(f"{len(heard - set(states))} printers have not said whether they print")
    return reasons


def heard(lines, since, until):
    """The paired printer connectors the front server answered between two moments."""
    return {line["connector"] for line in lines
            if line.get("event") == "connector_request" and line.get("verified") is True
            and isinstance(line.get("connector"), str)
            and since <= moment(line["time"]).timestamp() < until}


class Release:
    """`deploy(full, every_service, versions)` is the deploy command's own work: `(its status, the
    connector's `Shipping`)`. `versions(require)` makes the `ConnectorVersions` it is given, `reader()` a
    `sentry_read.Reader`, `setup()` runs the setup command."""

    def __init__(self, settings, environ, railway, git, github, *, outside, versions, deploy,
                 setup, reader, say, clock=time.monotonic, sleep=time.sleep, now=time.time):
        self.settings, self.environ, self.railway = settings, environ, railway
        self.git, self.github, self.outside = git, github, outside
        self.versions, self.deploy, self.setup, self.reader = versions, deploy, setup, reader
        self.say, self.clock, self.sleep, self.now = say, clock, sleep, now
        self.step = "start"
        #: Whether the pull request is merged (None: not known), what GitHub says of it, its head.
        self.merged = self.pull = self.head = self.main = None
        self.paths, self.wanted, self.checks_due = set(), (), False

    def run(self, number, argv, *, dry_run=False):
        """The command's status, its last line said."""
        try:
            said = self._release(number, argv, dry_run)
            if isinstance(said, int):
                return said                              # Of the command started again.
            self.say(f"release: ok {said}")
            return 0
        except KeyboardInterrupt:
            stop = Stop("interrupted")
        except Exception as exc:  # noqa: BLE001 - the last line is always said
            stop = self._stop_of(exc)
        self.say(f"release: STOPPED at {self.step}: {stop.why}; {self._standing()}; {stop.do}")
        return 1

    def _stop_of(self, exc):
        if isinstance(exc, Stop):
            return exc
        if isinstance(exc, checks.NotPassed):
            return Stop(str(exc), exc.do)
        first, *rest = str(exc).strip().splitlines() or [""]
        for line in rest:
            self.say(f"  {line}")
        known = type(exc).__module__.startswith(__package__)
        return Stop(first if known else f"an unexpected error ({type(exc).__name__}: {first})",
                    f"mend what it names, then {AGAIN}")

    def _release(self, number, argv, dry_run):
        self._ready(number, dry_run)
        if dry_run:
            return (f"(dry run, nothing was changed) pull request {number} at {self.head[:12]} "
                    f"is ready to {'deploy' if self.merged else 'merge and deploy'}")
        if self._forward():
            return self.outside.again(argv)
        if self.checks_due:
            self.step = "checks"
            self.say(f"checks: waited for at most until "
                     f"{pacific(self.now() + checks.WAIT_S)}")
            seen = checks.wait(self.github, self.head, self.wanted, say=self.say,
                               clock=self.clock, sleep=self.sleep)
            self.say(f"checks: {seen.words()}")
        if not self.merged:
            self._merge(number)
            self._forward()
            return self.outside.again(argv)
        main = self.main
        self._install()
        running = self._running()
        every = self._settings(running, main)
        versions, went_on = self._programs(running, main)
        try:
            shipping = self._deploy(main, every, versions)
        finally:
            versions.close()
        return self._verify(number, main, shipping, went_on)

    # Before anything changes.

    def _ready(self, number, dry_run):
        """Look at everything the release needs, say each, and stop at the first that is not as it
        must be, once all are said."""
        stops = []
        for step, look in (("pull request", lambda: self._pull(number)),
                           ("checks", lambda: self._checks(dry_run)),
                           ("checkout", self._checkout), ("services", self._services),
                           ("quiet", self._quiet), ("Sentry", self._sentry_answers)):
            self.step = step
            if step == "checks" and self.head is None:
                continue
            try:
                self.say(f"{step}: {look()}")
            except Exception as exc:  # noqa: BLE001 - each is said, then the release stops
                stop = self._stop_of(exc)
                self.say(f"{step}: NOT READY: {stop.why}")
                stops.append((step, stop))
        self.say(f"ships along: {self._ships_along(number)}")
        if stops:
            self.step, stop = stops[0]
            more = f" (and {', '.join(step for step, _ in stops[1:])}, above)" if stops[1:] else ""
            raise Stop(stop.why + more, stop.do)
        if dry_run:
            self.step = "plan"
            names, programs, mac = self._pending(self.main)
            if not self.merged:
                names = [s for s in (SLICE, FRONT) if s in names
                         or any(s in self.settings.service_of(path) for path in self.paths)]
            self.say("plan: would deploy " + (" and ".join(names) or "neither service")
                     + (", the connector's programs waited for" if programs else "")
                     + (f"; the Mac program served is of the earlier code {mac}, and GitHub would be "
                        "asked for the new one" if mac else ""))

    def _ships_along(self, number):
        """The other changes on main that this release deploys, by pull request: those neither
        service runs, and those one of them does not run and is built from. Never a stop."""
        try:
            running = self._running()
            lacks = {name: self.git.merged_since(commit, self.main)
                     for name, commit in running.items()}
            if None in lacks.values():
                return "not known, since a service runs a commit that git does not know"
            new = self._new_settings(running, self.main)
            others = {}
            for name, changes in lacks.items():
                elsewhere = {change for each, found in lacks.items() if each != name
                             for change in found}
                for change in changes:
                    commit, pull, title = change
                    if pull != number and (change in elsewhere or self._reaches(commit, name, new)):
                        others[commit] = f"#{pull} {title}" if pull else f"{commit[:12]} {title}"
        except Exception as exc:  # noqa: BLE001 - a line, never a stop
            return f"not known ({type(exc).__name__})"
        return "; ".join(others.values()) or "no other pull request"

    def _reaches(self, commit, name, new_settings):
        """Whether a commit of main changed what the service `name` is made of."""
        return any(name in self.settings.service_of(path)
                   or (name == FRONT and path.startswith(f"{CONNECTOR_FOLDER}/"))
                   or (path == SETTINGS_FILE and name in new_settings)
                   for path in self.git.changed_between(f"{commit}^", commit))

    def _pull(self, number):
        pull = self.github.pull(number)
        for wait in MERGEABLE_S:
            if pull["merged"] or pull.get("state") != "open" or pull.get("mergeable") is not None:
                break
            self.sleep(wait)
            pull = self.github.pull(number)
        self.merged, head = pull["merged"], pull["head"]["sha"]
        if pull["base"]["ref"] != "main":
            raise Stop(f"pull request {number} is not into main", "give a pull request into main")
        if self.merged:
            self.pull, self.head = pull, head
            self.paths = self.github.pull_paths(number)
            return f"{number} is merged already, its head {head[:12]}"
        if pull.get("state") != "open":
            raise Stop(f"pull request {number} is closed and not merged", "open it again first")
        # Its checks are still looked at, so that one run says all there is to mend.
        self.pull, self.head = pull, head
        self.paths = self.github.pull_paths(number)
        if pull.get("draft"):
            raise Stop(f"pull request {number} is a draft", "mark it ready for review")
        if pull.get("mergeable") is not True:
            raise Stop(f"GitHub does not say that pull request {number} can be merged "
                       f"({pull.get('mergeable_state')})",
                       "bring its branch up to main, mend any conflict and push")
        return f"{number} is open and can be merged, its head {head[:12]}"

    def _checks(self, dry_run):
        self.wanted = checks.expected(self.paths)
        seen = checks.look(self.github, self.head, self.wanted)
        why = seen.why()
        if why is None:
            return f"all {len(seen.passed)} passed on {self.head[:12]}"
        checks.refuse(seen)
        if self.merged and seen.lacks_only_macs():
            return f"{seen.words()}, on {self.head[:12]}"  # It is main's build that ships.
        if dry_run:
            raise Stop(why, "a release that is no dry run waits for them, and asks again for "
                            "those no computer took")
        self.checks_due = True
        return f"not all passed yet: {why}"

    def _checkout(self):
        self.main = self.git.main_tip()
        problem = self.git.checkout_problem(self.main)
        if problem:
            raise Stop(problem, "run it from a clean checkout of main")
        behind = self.git.resolve("HEAD") != self.main
        return f"clean, on main at {self.main[:12]}" + (
            " once moved forward, which a release does first" if behind else "")

    def _services(self):
        self.railway.resolve(self.settings.project_id)
        running = self._running()
        for name in config.SERVICES:
            latest = self.railway.latest_deployment(name, self.settings.environment.name)
            if latest and latest["status"] not in FINAL:
                raise Stop(f"a deploy of {name} is under way at Railway ({latest['status']})",
                           f"when it has ended, {AGAIN}")
        return "no deploy is under way; " + ", ".join(
            f"{name} runs {(commit or 'no recorded commit')[:12]}"
            for name, commit in running.items())

    def _log(self, since, until):
        """The log's lines between two moments, by the front server's own command."""
        def at(seconds):
            return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        python = config.REPOSITORY / "front" / ".venv" / "bin" / "python"
        done = self.outside.run(
            [str(python), "-m", "penguin_front", "log", "--json", "--since", at(since),
             "--until", at(until)], env=dict(self.environ), capture_output=True, text=True,
            timeout=LOG_COMMAND_S)
        if done.returncode != 0:
            raise Stop("the log could not be read: "
                       + ((done.stderr or "").strip().splitlines() or ["it said nothing"])[-1])
        return [json.loads(line) for line in done.stdout.splitlines()]

    def _quiet(self):
        reasons = busy(self._log(self.now() - QUIET_S, self.now()), self.now())
        if reasons:
            raise Stop("; ".join(reasons), f"when they are done, {AGAIN}")
        return "nobody slices, sends or prints"

    def _sentry_answers(self):
        self.reader().project_id()
        return "answers"

    # Where the release is.

    def _running(self):
        return {name: self.railway.variables(name, self.settings.environment.name).get(
            config.DEPLOYED_VARIABLE) for name in config.SERVICES}

    def _pending(self, main):
        """`(services, programs, mac)`: the services still to be deployed for `main`, whether the
        connector's programs still are, and the earlier code the Mac's is of, if it is."""
        running = self._running()
        _, _, changes, mac = self.versions(False).compared(main, running[FRONT])
        due = (*changed_services(self.settings, self.git, running, main),
               *self._new_settings(running, main))
        return [name for name in (SLICE, FRONT) if name in due], changes != [], mac

    def _new_settings(self, running, main):
        """The services whose container was made with other settings than main's file gives it."""
        def given(name, commit):
            text = self.git.file(commit, SETTINGS_FILE) if commit else None
            return container_settings(text, name) if text else None

        return [name for name, commit in running.items()
                if commit != main and given(name, commit) != given(name, main)]

    def _standing(self):
        """`merged or not, deployed or not`, as GitHub and Railway have it now."""
        if self.merged is None and self.step == "merge":
            try:
                self.merged = self.github.pull(self.pull["number"])["merged"]
            except (Exception, KeyboardInterrupt):  # noqa: BLE001 - the last line is always said
                pass
        if self.merged is None:
            return "whether it is merged is not known, not deployed"
        if not self.merged:
            return "not merged, not deployed"
        try:
            main = self.git.main_tip()
            names, programs, _ = self._pending(main)
            done = [name for name, commit in self._running().items()
                    if commit == main and name not in names]
        except (Exception, KeyboardInterrupt):  # noqa: BLE001 - the last line is always said
            return "merged, whether it is deployed is not known"
        if not names and not programs:
            return "merged, deployed"
        return f"merged, only {done[0]} deployed" if names and done else "merged, not deployed"

    # The changes.

    def _forward(self):
        """Move the checkout to main; whether it moved, so that other code is there to run."""
        self.step = "checkout"
        self.main = self.git.main_tip()
        if self.git.resolve("HEAD") == self.main:
            return False
        problem = self.git.checkout_problem(self.main)
        if problem:
            raise Stop(problem, f"mend it, then {AGAIN}")
        self.git.forward(self.main)
        self.say(f"checkout: moved forward to {self.main[:12]}; starting again from its code")
        return True

    def _merge(self, number):
        self.step = "merge"
        self.merged = None                               # Not known until GitHub says so again.
        try:
            status = self.github.merge(number, self.head)
        except Exception as exc:  # noqa: BLE001 - a lost answer says nothing of the merge
            status = exc
        pull = self.github.pull(number)
        self.pull, self.merged = pull, pull["merged"]
        if not self.merged:
            if pull["head"]["sha"] != self.head:
                raise Stop(f"its head is now {pull['head']['sha'][:12]}, and "
                           f"{self.head[:12]} is the one whose checks passed")
            raise Stop(f"GitHub did not merge it (it answered {status})",
                       f"read the pull request at GitHub, then {AGAIN}")
        if pull["head"]["sha"] != self.head:
            raise Stop(f"somebody merged it at another head, {pull['head']['sha'][:12]}")
        for wait in (0, *MERGEABLE_S):
            self.sleep(wait)
            if self.git.on_main(self._merge_commit(pull)):
                break
        else:
            raise Stop("GitHub's main does not hold the merge yet")
        self.say(f"merge: {number} merged at {self.head[:12]}")

    @staticmethod
    def _merge_commit(pull):
        commit = pull.get("merge_commit_sha")
        if not re.fullmatch(r"[0-9a-f]{40}", str(commit)):
            raise Stop("GitHub does not name the merge's commit")
        return commit

    def _install(self):
        """The front server's environment as main's code needs it: the deploy check runs there."""
        self.step = "environment"
        done = self.outside.run(["make", "-C", str(config.REPOSITORY / "front"), "install"],
                                capture_output=True, text=True)
        if done.returncode != 0:
            for line in (done.stdout + done.stderr).strip().splitlines()[-15:]:
                self.say(f"  {line}")
            raise Stop("make -C front install failed (above)", f"mend it, then {AGAIN}")
        self.say("environment: the front server's is up to date")

    def _settings(self, running, main):
        """Bring the hosting to the settings file when the pull request changed it, or a service
        runs with other settings; whether every service must then be deployed, since a container
        takes its settings only so."""
        self.step = "settings"
        due = self._new_settings(running, main)
        if due or SETTINGS_FILE in self.paths:
            self.setup()
            self.say(f"settings: the setup command brought the hosting to {SETTINGS_FILE}"
                     + (f"; {' and '.join(due)} to be given new settings, so both services are "
                        "deployed" if due else ""))
        return bool(due)

    def _programs(self, running, main):
        """`(versions, went_on)`: the `ConnectorVersions` to deploy with, which must ship the
        commit's own programs when they were waited for, and the words for the last line when they
        need not be the commit's own."""
        self.step = "connector programs"
        versions = self.versions(True)
        wanted, served, changes, mac = versions.compared(main, running[FRONT])
        if wanted == served and not mac:
            self.say(f"connector programs: {wanted or 'none'} served already")
            return self.versions(False), None
        if wanted != served and changes == []:
            self.say(f"connector programs: {wanted} differs from {served}, served now, in no "
                     "file of its code: not waited for")
            return self.versions(False), "no file of their code changed"
        what = f"{changes[0]} and {len(changes) - 1} more files" if changes else \
            "what is served is not known here"
        self.say((f"connector programs: the Mac's is of the earlier code {mac}, and that of {wanted} "
                  "is looked for" if wanted == served else
                  f"connector programs: the code of {wanted} is new ({what})")
                 + f"; waited for at most until {pacific(self.now() + PROGRAMS_WAIT_S)}")
        try:
            mac = versions.make_ready(main)
        except NotHad as exc:
            versions.close()
            raise Stop(f"the programs {wanted} cannot be had: {exc}",
                       f"read the run of Connector at GitHub, mend it or run it again, then "
                       f"{AGAIN}") from None
        self.say(f"connector programs: {wanted} is ready"
                 + (f" for Windows and Linux; the Mac's stays of the earlier code {mac}" if mac
                    else ""))
        return versions, None

    def _deploy(self, main, every, versions):
        # Asked again here: the waits before may have been long.
        self.step = "quiet"
        self._quiet()
        self.step = "deploy"
        status, shipping = self.deploy(main, every, versions)
        if status == 3:
            self.step = "walk"
            raise Stop("the slicer was busy, so the walk did not finish")
        return shipping

    # What runs.

    def _verify(self, number, main, shipping, went_on):
        self.step = "commit"
        running = self._running()
        joints = self._joints(running)
        self.say("commit: the hosted address answers with " + ", ".join(
            f"{name} {commit[:12]}" for name, commit in running.items()))
        self.step = "downloads"
        wanted = self.git.connector_code(main)
        if not shipping.known:
            raise Stop("which connector programs are served could not be read")
        # The deploy check fetched each and held it to its size and SHA-256.
        programs = f"connector programs {shipping.code or 'none'}"
        if shipping.code != wanted:
            programs += (f" and not {wanted}, gone on without: {went_on}"
                         + (f"; {shipping.short}" if shipping.short else ""))
        if shipping.mac:
            programs += (f" for Windows and Linux only, the Mac's being of the earlier code "
                         f"{shipping.mac} since GitHub had no Mac free (run the same command again "
                         "later to bring out the new one)")
        self.say(f"downloads: {programs}")
        self.step = "printer connectors"
        connectors = self._heard_again(joints) if running[FRONT] == main else \
            "the front server was not restarted"
        self.say(f"printer connectors: {connectors}")
        self.step = "Sentry"
        self._no_new_error(running, main)
        return (f"pull request {number} merged at {self.head[:12]}, main {main[:12]} released and "
                f"verified; {programs}; {connectors}")

    def _joints(self, running):
        """The front server's report of its joints, once both services answer as the commit each
        is recorded to run."""
        why = None
        for wait in ANSWER_S:
            self.sleep(wait)
            try:
                status, _, data = self.outside.fetch(
                    "GET", f"{self.settings.environment.address}/health/joints", limit=1 << 20)
                joints = json.loads(data)
                versions = {FRONT: joints["version"], SLICE: joints["slice_service"]["version"]}
                moment(joints["started_at"])
            except (web.WebError, ValueError, KeyError, TypeError, AttributeError) as exc:
                why = f"the hosted address does not say what runs ({type(exc).__name__})"
                continue
            other = [f"{name} answers as {version}, not {running[name][:7]}"
                     for name, version in versions.items()
                     if not (ends := str(version).rpartition("-")[2]) or len(ends) < 7
                     or not running[name].startswith(ends)]
            if not other:
                return joints
            why = "; ".join(other)
        raise Stop(why)

    def _heard_again(self, joints):
        started = moment(joints["started_at"]).timestamp()
        # The front server of before still answers while it stops.
        after = started + self.settings.services[FRONT].draining_s
        before = heard(self._log(started - HEARD_BEFORE_S, started), started - HEARD_BEFORE_S,
                       started)
        start = self.clock()
        if self.now() <= after:
            self.sleep(after - self.now() + 1)
        while True:
            # Near the start, and now: one heard at either is there again.
            since = after if self.now() - after < 2 * HEARD_WAIT_S else self.now() - HEARD_BEFORE_S
            missing = before and before - heard(self._log(since, self.now()), since, self.now())
            if not missing:
                return (f"{len(before)} of {len(before)} heard again" if before
                        else "none was heard before, so none is waited for")
            waited, names = self.clock() - start, ", ".join(sorted(missing))
            if missing != before and waited >= HEARD_OTHERS_S:
                # A computer that sleeps is no fault of the release: others are heard.
                self.say(f"WARNING: printer connectors not heard again: {names}")
                return (f"{len(before) - len(missing)} of {len(before)} heard again, "
                        f"not heard again: {names}")
            if waited >= HEARD_WAIT_S:
                raise Stop(f"none of {len(before)} heard in {HEARD_WAIT_S // 60} minutes since the "
                           f"front server started at {pacific(started)}: {names}",
                           "find out whether its computer was switched off or the release broke it "
                           "(make -C front log ARGS=\"--report connectors --since 1h\"), then "
                           + AGAIN)
            self.sleep(HEARD_POLL_S)

    def _no_new_error(self, running, main):
        """No issue of PenguinSlicer's at Sentry is new or came back since this release's first
        deploy, or since the merge when it deployed nothing."""
        latest = [self.railway.latest_deployment(name, self.settings.environment.name)
                  for name, commit in running.items() if commit == main]
        starts = [moment(each["createdAt"]).timestamp() for each in latest if each]
        since = min(starts) if starts else moment(self.pull["merged_at"]).timestamp()
        settled = max(starts, default=0) + SENTRY_SETTLE_S - self.now()
        if settled > 0:
            self.sleep(settled)
        found = self.reader().new_since(since, self.now())
        if found:
            raise Stop(f"{len(found)} new since {pacific(since)}: " + ", ".join(found),
                       "read each, mend it or mark it resolved (make -C deploy sentry-resolve "
                       f"ISSUE=<issue>) when it is not of this release, then {AGAIN}")
        self.say(f"Sentry: no new error since {pacific(since)}")
