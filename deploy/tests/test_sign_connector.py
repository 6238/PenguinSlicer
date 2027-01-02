"""The signing script (sign-connector.sh) against stand-ins for minisign, gh, curl and macOS's date.

The stand-in for minisign has the one form the script uses. SEEN with the real minisign 2.0.1: it asks
for the password, reads it from standard input, and writes `<file>.minisig` beside the file."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "sign-connector.sh"
CODE, COMMIT = "0123456789ab", "a" * 40
STATEMENT = json.dumps({"format": 1, "code": CODE, "built": "2026-12-29T16:20:11Z",
                        "commit": COMMIT, "files": {}}, indent=1) + "\n"
WAITING = "https://penguinslicer.popcornpenguins.com/connector/waiting"

MINISIGN = """
import pathlib, sys
assert sys.argv[1:3] == ["-S", "-s"] and sys.argv[4:] == ["-m", "version.json"]
print("Password: ", end="", file=sys.stderr)
assert sys.stdin.readline().strip()
key = pathlib.Path(sys.argv[3]).read_text()
pathlib.Path("version.json.minisig").write_text(
    f"signed by {len(key)}: " + pathlib.Path("version.json").read_text())
"""
#: The server: the file `waiting` is what waits, and a signature is right when it is of that.
CURL = """
import pathlib, sys
here, given = pathlib.Path(__file__).parent, sys.argv[1:]
body = given[given.index("--data-binary") + 1] if "--data-binary" in given else None
with open(here / "asked", "a") as asked:
    print("POST" if body else "GET", given[-1], file=asked)
assert given[given.index("--max-filesize") + 1] == "65536"
waiting, out = here / "waiting", pathlib.Path(given[given.index("-o") + 1])
if body is None:
    status = (here / "status").read_text()
    out.write_text(waiting.read_text() if status == "200" else "")
else:
    sent = pathlib.Path(body.removeprefix("@")).read_text()
    (here / "sent").write_text(sent)
    right = sent.endswith(waiting.read_text()) and not (here / "refuses").exists()
    status = "200" if right else "400"
    out.write_text("PenguinSlicer now offers it." if right else "The \\x1b[2Jsignature\\x07 is not valid.")
print(status, end="")
"""
#: GitHub's certificate names the commit `certified`. SEEN with gh 2.101.0 on a file of cli/cli's (Sat
#: 2027-01-02): the field's name; the whole identity taken, and refused with `Trunk` for `trunk`.
GH = """
import pathlib, sys
here = pathlib.Path(__file__).parent
(here / "verified").write_text(" ".join(sys.argv[1:]))
if (here / "attested").read_text() != pathlib.Path(sys.argv[3]).read_text():
    sys.exit("gh: no attestation")
print((here / "certified").read_text())
"""
#: macOS's date in the three forms the script uses, in a place at UTC-8 (BELIEVED: its manual).
DATE = """
import calendar, sys, time
given = sys.argv[1:]
if given[:3] == ["-j", "-u", "-f"]:
    assert given[5] == "+%s"
    print(calendar.timegm(time.strptime(given[4], given[3])))
elif given == ["+%s"]:
    print(calendar.timegm((2026, 12, 30, 0, 0, 0)))
else:
    assert given[0] == "-r"
    print(time.strftime(given[2][1:], time.gmtime(int(given[1]) - 8 * 3600)))
"""


class Mac:
    """The owner's Mac, and PenguinSlicer and GitHub as its programs reach them."""

    def __init__(self, folder):
        self.folder, self.home = folder, folder / "home"
        self.keys = self.home / ".minisign"
        self.keys.mkdir(parents=True)
        (self.keys / "penguinslicer.key").write_text("made up")
        (folder / "temporary").mkdir()
        for name, text in {"minisign": MINISIGN, "curl": CURL, "gh": GH, "date": DATE}.items():
            file = folder / name
            file.write_text(f"#!{sys.executable}\n{text}")
            file.chmod(0o755)
        self.waits(STATEMENT)

    def waits(self, statement, *, status="200", attested=None, certified=None):
        (self.folder / "waiting").write_text(statement)
        (self.folder / "status").write_text(status)
        (self.folder / "attested").write_text(attested or statement)
        (self.folder / "certified").write_text(
            certified if certified is not None else json.loads(statement or "{}").get("commit", ""))

    def sign(self, typed="made up words"):
        done = subprocess.run(
            ["/bin/sh", SCRIPT], input=f"{typed}\n", text=True, capture_output=True,
            env={"PATH": f"{self.folder}:/usr/bin:/bin", "HOME": str(self.home),
                 "TMPDIR": str(self.folder / "temporary")})
        assert list((self.folder / "temporary").iterdir()) == []      # Nothing is left behind.
        return done

    def sent(self):
        return (self.folder / "sent").exists()


def test_what_waits_is_shown_signed_sent_and_offered(tmp_path):
    mac = Mac(tmp_path)
    done = mac.sign()
    assert done.returncode == 0, done.stderr
    assert f"Connector version {CODE}, built Tue 2026-12-29 08:20." in done.stdout
    assert f"https://github.com/6238/PenguinSlicer/commits/{COMMIT}\n" \
        in done.stdout
    assert done.stdout.endswith("PenguinSlicer now offers it.\n")
    assert (tmp_path / "asked").read_text() == f"GET {WAITING}\nPOST {WAITING}\n"
    assert (tmp_path / "sent").read_text() == f"signed by 7: {STATEMENT}"
    assert (tmp_path / "verified").read_text() == (
        "attestation verify version.json --repo 6238/PenguinSlicer --cert-identity "
        "https://github.com/6238/PenguinSlicer/.github/workflows/connector.yml@refs/heads/main "
        "--format json --jq "
        ".[0].verificationResult.signature.certificate.sourceRepositoryDigest")
    assert "made up words" not in done.stdout + done.stderr


def test_the_next_one_shows_the_changes_since_the_one_signed_last(tmp_path):
    mac = Mac(tmp_path)
    mac.sign()
    mac.waits(STATEMENT.replace(COMMIT, "b" * 40))
    assert f"https://github.com/6238/PenguinSlicer/compare/{COMMIT}...{'b' * 40}\n" \
        in mac.sign().stdout


def test_when_nothing_waits_it_says_so(tmp_path):
    mac = Mac(tmp_path)
    mac.waits("", status="204")
    done = mac.sign()
    assert (done.returncode, done.stdout) == (0, "No connector version waits for a signature.\n")


@pytest.mark.parametrize("given, said", [
    ({"attested": "what GitHub built"}, "GitHub does not confirm"),
    # Built by another commit's workflow than the one whose changes would be shown.
    ({"certified": "b" * 40}, "GitHub does not confirm"),
    ({"certified": ""}, "GitHub does not confirm"),
    ({"status": "502"}, "PenguinSlicer answered 502")])
def test_nothing_is_signed_that_github_did_not_build_or_the_server_did_not_give(
        tmp_path, given, said):
    mac = Mac(tmp_path)
    mac.waits(STATEMENT, **given)
    done = mac.sign()
    assert done.returncode == 1 and said in done.stderr and not mac.sent()


def test_a_build_time_still_to_come_is_not_signed(tmp_path):
    mac = Mac(tmp_path)
    mac.waits(STATEMENT.replace("2026-12-29T16", "2036-12-29T16"))
    done = mac.sign()
    assert done.returncode == 1 and "is still to come" in done.stderr and not mac.sent()


def test_a_password_that_is_not_taken_sends_nothing(tmp_path):
    mac = Mac(tmp_path)
    assert mac.sign(typed="").returncode != 0 and not mac.sent()


def test_a_refused_signature_is_said_in_plain_text_and_not_remembered_as_signed(tmp_path):
    mac = Mac(tmp_path)
    (tmp_path / "refuses").write_text("")
    done = mac.sign()
    assert done.returncode == 1 and done.stdout.endswith("The [2Jsignature is not valid.\n")
    assert not (mac.keys / "penguinslicer-last-signed").exists()
