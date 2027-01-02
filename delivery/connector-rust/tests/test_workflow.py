"""The build workflow keeps to the design's "What the build may do"
(docs/specs/2026-12-22-rust-connector-design.md), with a planted fault for each rule.

Python's standard library reads no YAML, so `read` below takes only the plain forms the workflow
uses and refuses every other: a form it does not know can hide nothing."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FILE = ROOT / ".github" / "workflows" / "connector.yml"
SCRIPTS = ROOT / "delivery" / "connector-rust" / "scripts"

ACTIONS = {"actions/checkout", "actions/upload-artifact", "actions/download-artifact"}
#: The job that attests the statement the owner signs, whole but for its steps' pins: the only one that
#: may write anything, and never for a pull request or another branch.
ATTEST = {"needs": "pack", "if": "github.ref == 'refs/heads/main'", "runs-on": "ubuntu-24.04",
          "timeout-minutes": "10",
          "permissions": {"contents": "read", "id-token": "write", "attestations": "write"}}
ATTEST_STEPS = [
    "actions/checkout", "git merge-base --is-ancestor HEAD origin/main",
    ("actions/download-artifact", {"name": "connector-version", "path": "connector-version"}),
    ("actions/attest", {"subject-path": "connector-version/version.json"})]
RUNS = {
    'delivery/connector-rust/scripts/build.sh "$SYSTEM" --release',
    "delivery/connector-rust/scripts/harness.sh",
    "python3 delivery/connector-rust/scripts/pack.py --from systems --to connector-version",
}
COMMIT = "${{ inputs.commit || github.sha }}"
CHECKOUT = {"ref": COMMIT, "fetch-depth": "0", "persist-credentials": "false"}
PIN = re.compile("[0-9a-f]{40}")
#: Every expression the file may hold: none names a secret or a token.
EXPRESSIONS = {COMMIT, "${{ matrix.system }}", "${{ matrix.runner }}"}
KEY = re.compile(r"([A-Za-z][\w-]*):(?: (.*))?$")


class NotPlain(Exception):
    pass


def read(text):
    """The workflow as dicts, lists and texts."""
    lines = []
    for raw in text.splitlines():
        line = re.sub(r"(^|\s)#.*$", "", raw).rstrip()
        if line.strip():
            if "\t" in line:
                raise NotPlain(raw)
            lines.append((len(line) - len(line.lstrip()), line.strip()))
    value, rest = _block(lines, 0)
    if rest:
        raise NotPlain(rest[0][1])
    return value


def _block(lines, indent):
    if lines[0][1].startswith("- "):
        items = []
        while lines and lines[0][0] == indent and lines[0][1].startswith("- "):
            # An item's first line stands two further in, as its other lines do.
            item, lines = _block([(indent + 2, lines[0][1][2:]), *lines[1:]], indent + 2) \
                if KEY.match(lines[0][1][2:]) else (_scalar(lines[0][1][2:]), lines[1:])
            items.append(item)
        return items, lines
    found = {}
    while lines and lines[0][0] == indent:
        key = KEY.match(lines[0][1])
        if not key or key[1] in found:
            raise NotPlain(lines[0][1])
        lines = lines[1:]
        if key[2] is not None:
            found[key[1]] = _scalar(key[2])
        elif lines and lines[0][0] > indent:
            found[key[1]], lines = _block(lines, lines[0][0])
        else:
            found[key[1]] = None
    if lines and lines[0][0] > indent:
        raise NotPlain(lines[0][1])
    return found, lines


def _scalar(text):
    if re.fullmatch(r'"[^"\\]*"', text):
        return text[1:-1]
    if text.startswith("["):
        item = r'(?:"[^"\\]*"|[\w.-]+)'
        if not re.fullmatch(rf"\[{item}(?:, {item})*\]", text):
            raise NotPlain(text)
        return [part.strip().strip('"') for part in text[1:-1].split(",")]
    if text[0] in "&*!|>{}@`'\"%?" or ": " in text:
        raise NotPlain(text)
    return text


def faults(text):
    """What in the workflow breaks the rules, by rule."""
    found = set()
    try:
        file = read(text)
    except NotPlain:
        return {"form"}
    if set(file) - {"name", "run-name", "on", "permissions", "jobs"}:
        found.add("form")
    if file.get("permissions") != {"contents": "read"}:
        found.add("permissions")
    if set(re.findall(r"\$\{\{.*?\}\}", text)) - EXPRESSIONS or text.count("${{") != \
            len(re.findall(r"\$\{\{.*?\}\}", text)):
        found.add("credentials")
    on = file.get("on")
    if not isinstance(on, dict) or set(on) != {"push", "pull_request", "workflow_dispatch"} or \
            on["push"].get("branches") != ["main"]:
        found.add("triggers")
    jobs = dict(file["jobs"])
    found |= attest_faults(jobs.pop("attest", {}))
    for job in jobs.values():
        if set(job) - {"strategy", "needs", "runs-on", "timeout-minutes", "env", "defaults",
                       "steps"}:
            found.add("permissions" if "permissions" in job else "form")
        if "strategy" in job and job["strategy"].get("fail-fast") != "false":
            found.add("all systems")
        for step in job.get("steps", []):
            uses, runs = step.get("uses"), step.get("run")
            if uses:
                action, _, at = uses.partition("@")
                if action not in ACTIONS or not PIN.fullmatch(at):
                    found.add("actions")
                if action == "actions/checkout" and step.get("with") != CHECKOUT:
                    found.add("checkout")
            if (runs is None) == (uses is None) or set(step) - {"uses", "run", "with"}:
                found.add("form")
            if runs is not None and runs not in RUNS:
                found.add("script")
    if file["jobs"]["pack"].get("needs") != ["build", "harness"]:
        found.add("everything passed")
    return found


def attest_faults(job):
    """What in the job that attests is other than `ATTEST` and `ATTEST_STEPS`."""
    steps = job.get("steps", [])
    done = []
    for step in steps:
        action, _, at = step.get("uses", "").partition("@")
        with_ = step.get("with")
        plain = "run" in step or action == "actions/checkout" and with_ == CHECKOUT
        done.append(step.get("run") or (action if plain else (action, with_)))
        if action and not PIN.fullmatch(at) or set(step) - {"uses", "run", "with"}:
            return {"attested"}
    rest = {key: value for key, value in job.items() if key != "steps"}
    return set() if rest == ATTEST and done == ATTEST_STEPS else {"attested"}


#: A path in a Rust file that climbs out of its folder.
CLIMBS = re.compile(r'"(/?(?:\.\./)+[\w./-]+)"')
#: What the Python tests here and `harness.sh` take from outside the folder.
TAKEN = {"delivery/connector/tests/fixtures/printer-values.json", "delivery/tests/harness/wire.py",
         "delivery/simulator/printer.py", "delivery/simulator/prusalink.py",
         "delivery/relay/tests/fixtures/telemetry/events.json",
         "delivery/together/stand_in.py", "delivery/pyproject.toml", "delivery/uv.lock",
         "delivery/tests/ported_from_python.toml"}


def read_outside():
    """The files and folders outside the Rust connector's folder that its tests read."""
    found = set(TAKEN)
    folder = SCRIPTS.parent
    for source in folder.glob("src/**/*.rs"):
        for path in CLIMBS.findall(source.read_text(encoding="utf-8")):
            # `/../x` follows CARGO_MANIFEST_DIR; `../x` is of the file that includes it.
            place = (folder / path[1:] if path[0] == "/" else source.parent / path).resolve()
            if place.exists() and not place.is_relative_to(folder):
                found.add(place.relative_to(ROOT).as_posix())
    return found


def not_started_by(paths, files):
    """The files whose change starts no build."""
    return {file for file in files if not any(
        file == path or (path.endswith("/**") and f"{file}/".startswith(path[:-2])) for path in paths)}


def unlocked(script):
    """The cargo commands of a script that could change the lock file."""
    return [line.strip() for line in script.splitlines()
            if re.search(r"\bcargo (build|test|fetch|metadata|run|install|update)\b", line)
            and not line.lstrip().startswith("#") and "--locked" not in line]


class Workflow(unittest.TestCase):
    text = FILE.read_text(encoding="utf-8")

    def test_the_workflow_keeps_to_the_rules(self):
        self.assertEqual(faults(self.text), set())

    def test_each_rule_finds_its_planted_fault(self):
        pull = "  pull_request:\n"
        plants = [
            ("permissions", "contents: read", "contents: write"),
            ("permissions", "contents: read", "contents: read\n  actions: write"),
            ("permissions", "    needs: [build, harness]",
             "    permissions:\n      id-token: write\n    needs: [build, harness]"),
            ("everything passed", "needs: [build, harness]", "needs: build"),
            ("credentials", "SYSTEM: ${{ matrix.system }}", "SYSTEM: ${{ secrets.CLOUDFLARE }}"),
            ("credentials", "SYSTEM: ${{ matrix.system }}", "SYSTEM: ${{ github.token }}"),
            ("triggers", pull, "  pull_request_target:\n"),
            ("triggers", pull, "  workflow_run:\n    workflows: [x]\n" + pull),
            ("triggers", "branches: [main]", "branches: [main, work]"),
            ("all systems", "fail-fast: false", "fail-fast: true"),
            ("actions", "@3d3c42e5aac5ba805825da76410c181273ba90b1", "@v7"),
            ("actions", "actions/checkout@", "somebody/checkout@"),
            ("checkout", "persist-credentials: false", "persist-credentials: true"),
            ("checkout", "ref: " + COMMIT, "ref: ${{ matrix.system }}"),
            ("script", '"$SYSTEM" --release', '"$SYSTEM" --release && curl example.invalid'),
            ("script", "- run: python3", "- run: ls\n      - run: python3"),
            ("attested", "    if: github.ref == 'refs/heads/main'\n", ""),
            ("attested", "refs/heads/main'", "refs/heads/main' || github.event_name == 'pull_request'"),
            ("attested", "attestations: write", "attestations: write\n      packages: write"),
            ("attested", "subject-path: connector-version/version.json", "subject-path: connector-version/*"),
            ("attested", "      - run: git merge-base --is-ancestor HEAD origin/main\n", ""),
            ("attested", "actions/attest@1e69f48acb82d1966a394da916b4c1698aa569d6", "actions/attest@v4"),
            ("form", "- run: python3", "- run: |\n          python3"),
            ("form", "    needs: [build, harness]", "    container: x\n    needs: [build, harness]"),
        ]
        for rule, before, after in plants:
            with self.subTest(rule=rule, after=after):
                self.assertIn(before, self.text)
                self.assertIn(rule, faults(self.text.replace(before, after, 1)))

    def test_a_change_to_a_file_the_tests_read_starts_it(self):
        on, files = read(self.text)["on"], read_outside()
        # The climbing paths are found, the included and the read ones.
        self.assertIn("contracts/examples/connector-relay/picture-taken.json", files)
        self.assertIn("delivery/connector/penguin_delivery_connector/abilities.py", files)
        for event in ("push", "pull_request"):
            self.assertEqual(not_started_by(on[event]["paths"], files), set(), event)
        without = [path for path in on["push"]["paths"] if path != "delivery/connector/**"]
        self.assertIn("delivery/connector/tests/fixtures/printer-values.json",
                      not_started_by(without, files))

    def test_the_libraries_are_the_lock_files(self):
        for script in ("build.sh", "test.sh", "harness.sh"):
            text = (SCRIPTS / script).read_text(encoding="utf-8")
            self.assertEqual(unlocked(text), [])
            planted = text.replace("--locked ", "").replace(" --locked", "")
            self.assertNotEqual(unlocked(planted), [])


if __name__ == "__main__":
    unittest.main()
