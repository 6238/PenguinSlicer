"""The checks GitHub ran on one commit, and whether they passed.

A check passes on GitHub's conclusion `success` and on nothing else: cancelled, timed out, failed,
missing, still running and unknown are never a pass. A job GitHub gave up on because no computer
took it is asked for again, at most `AGAIN` times. Every check the commit has must pass, and those
it should have (`expected`) must be there.

The one exception (the owner's decision, Mon 2026-12-28): when the Mac jobs of the workflow Connector
alone had no computer, asked for again `MAC_AGAIN` times, the wait ends without them
(`Look.lacks_only_macs`). A Mac job that ran and failed is refused as any other."""

from dataclasses import dataclass, field

from .github import GitHubError

#: On every pull request.
ALWAYS = (("gitguardian", "GitGuardian Security Checks"),)
#: The jobs of the workflow Connector, by the names GitHub gives their checks, on a pull request
#: that changes one of `CONNECTOR_PATHS`. The suite holds both to .github/workflows/connector.yml.
CONNECTOR = tuple(("github-actions", name) for name in (
    "build (mac, macos-15)", "build (windows, windows-2022)", "build (linux, ubuntu-24.04)",
    "harness (macos-15)", "harness (ubuntu-24.04)", "pack", "attest"))
#: Those of them that need a Mac, and the one that is skipped when any other did not succeed.
MAC_JOBS = frozenset(name for _, name in CONNECTOR if "macos" in name)
PACK = "pack"
CONNECTOR_PATHS = (
    "delivery/connector-rust/**", ".github/workflows/connector.yml",
    "delivery/relay/**", "delivery/simulator/**", "delivery/tests/**", "delivery/together/**",
    "delivery/pyproject.toml", "delivery/uv.lock", "contracts/connector-relay.md",
    "contracts/examples/connector-relay/**", "test_support/**")
#: The one place for jobs that are skipped by design, as (application, name): `attest` runs for builds
#: of main alone. `pack` is skipped only when a job it needs did not succeed, which is no pass.
SKIPPED_BY_DESIGN = frozenset({("github-actions", "attest")})
#: How often GitHub is asked again for jobs no computer took. It gives a job up after 15 minutes
#: (SEEN Tue 2026-12-29).
AGAIN = 3
#: How often when only Macs were missing: three quarters of an hour with the first try.
MAC_AGAIN = 2
#: The longest wait for the checks: the first try and three more of 15 minutes, and the work.
WAIT_S = 90 * 60
POLL_S = 30
#: How long a check that should be there may be missing while nothing else runs.
MISSING_S = 5 * 60


class NotPassed(Exception):
    """The checks did not pass: the message says why, `do` what to do."""

    def __init__(self, why, do):
        self.do = do
        super().__init__(why)


@dataclass
class Look:
    """The checks of a commit at one moment, by name: every one not in `passed` is no pass."""
    passed: list = field(default_factory=list)
    running: list = field(default_factory=list)
    refused: list = field(default_factory=list)        # with the conclusion
    skipped: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    no_computer: dict = field(default_factory=dict)    # the check's id -> its name

    def why(self):
        """Why these are no pass, or None."""
        said = [f"{words}: {', '.join(names)}" for words, names in (
            ("did not succeed", self.refused),
            ("no computer at GitHub took", list(self.no_computer.values())),
            ("still running", self.running), ("skipped", self.skipped),
            ("missing", self.missing)) if names]
        return "; ".join(said) or None

    def lacks_only_macs(self):
        """Whether all passed but the Mac jobs, which no computer took, and `pack` for want of them."""
        return bool(self.no_computer) and MAC_JOBS.issuperset(self.no_computer.values()) \
            and set(self.skipped) <= {PACK} \
            and not (self.refused or self.running or self.missing)

    def words(self):
        """What passed, for a release that goes on with it."""
        if not self.no_computer:
            return f"all {len(self.passed)} passed"
        return (f"{len(self.passed)} passed, and GitHub had no Mac free for "
                f"{', '.join(self.no_computer.values())}: gone on without")


def expected(paths):
    """The checks a pull request that changes `paths` should have."""
    wanted = any(path == each or (each.endswith("/**") and path.startswith(each[:-2]))
                 for path in paths for each in CONNECTOR_PATHS)
    return ALWAYS + (CONNECTOR if wanted else ())


def look(github, commit, wanted):
    found, seen = github.checks(commit), Look()
    for key, check in sorted(found.items(), key=lambda item: str(item[0])):
        name, conclusion = key[1], check.get("conclusion")
        if check.get("status") != "completed":
            seen.running.append(name)
        elif conclusion == "success" or (conclusion == "skipped" and key in SKIPPED_BY_DESIGN):
            seen.passed.append(name)
        elif conclusion == "skipped":
            seen.skipped.append(name)
        elif conclusion == "cancelled" and key[0] == "github-actions" \
                and github.no_computer(check["id"]):
            seen.no_computer[check["id"]] = name
        else:
            seen.refused.append(f"{name} ({conclusion or 'no conclusion'})")
    seen.missing = [key[1] for key in wanted if key not in found]
    return seen


def refuse(seen):
    """`NotPassed` when no wait can make these a pass."""
    # A job is skipped when one it needs did not succeed: while that one may come again, so may it.
    if seen.refused or (seen.skipped and not seen.running and not seen.no_computer):
        raise NotPassed(seen.why(), "read them at GitHub, mend the cause or run them again there, "
                                    "then run the same command again")


def wait(github, commit, wanted, *, say, clock, sleep):
    """Return once every check passed, or all but Mac jobs that GitHub has no Mac for; `NotPassed`
    otherwise, the wait's end among the reasons."""
    end, asked, asked_for, missing_since = clock() + WAIT_S, 0, set(), None
    why, seen = "GitHub did not answer", Look()
    while True:
        try:
            seen = look(github, commit, wanted)
        except GitHubError as exc:
            say(f"checks: {exc}; asked again")
        else:
            why = seen.why()
            if why is None:
                return seen
            refuse(seen)
            fresh = [each for each in seen.no_computer if each not in asked_for]
            # GitHub takes the request only once the whole run has ended.
            if fresh and not seen.running:
                most = MAC_AGAIN if seen.lacks_only_macs() else AGAIN
                if asked >= most and seen.lacks_only_macs():
                    return seen
                if asked >= most:
                    raise NotPassed(f"GitHub had no computer free for "
                                    f"{', '.join(seen.no_computer.values())}, asked for again "
                                    f"{AGAIN} times", "run the same command again later")
                asked += 1
                for run in sorted({github.run_of(each) for each in fresh}):
                    github.run_again(run)
                asked_for |= set(fresh)
                say(f"checks: GitHub had no computer free for "
                    f"{', '.join(seen.no_computer[each] for each in fresh)}; asked for again "
                    f"({asked} of {most})")
            if seen.missing and not seen.running and not seen.no_computer:
                missing_since = clock() if missing_since is None else missing_since
                if clock() - missing_since >= MISSING_S:
                    raise NotPassed(why, "GitHub never started them for this commit: bring the "
                                         "branch up to main and push, then run the same command "
                                         "again")
            else:
                missing_since = None
        if clock() >= end:
            if seen.lacks_only_macs():
                return seen
            raise NotPassed(f"not passed after {WAIT_S // 60} minutes of waiting ({why})",
                            "run the same command again once they have ended")
        sleep(POLL_S)
