"""Which build of the printer connector is accepted (penguin_deploy/github.py): one refusal for each
condition of the design's rule, on the stand-in for GitHub."""

import io
import json
import urllib.error
import urllib.request

import pytest

from fakes import FakeGitHub, built_at, connector_files, sized, zipped
from penguin_deploy import config, github, web
from penguin_deploy.github import (FILES, GitHub, GitHubError, Gone, NotAccepted, accepted_files,
                                   refusal)

COMMIT, OTHER, LATER = "a" * 40, "b" * 40, "c" * 40
CODE, OTHER_CODE = "0123456789ab", "ba9876543210"
MAIN = {COMMIT, LATER}


def run_of(**fields):
    return FakeGitHub().add_run(COMMIT, **fields)


def refused(run):
    return refusal(run, COMMIT, MAIN.__contains__)


def test_a_push_to_main_and_a_build_asked_for_by_hand_are_builds_of_the_commit():
    assert refused(run_of()) is None
    # A build asked for is of main's newest commit, which holds the same connector.
    assert refused(run_of(event="workflow_dispatch", head_sha=LATER,
                          display_title=f"Connector {LATER}")) is None


FORK = {"full_name": "someone/PenguinSlicer"}


@pytest.mark.parametrize("fields, why", [
    # A fork's branch may be called main as well.
    ({"head_repository": FORK}, "its code came from another repository"),
    ({"head_repository": None}, "its code came from another repository"),
    ({"repository": FORK}, "its code came from another repository"),
    ({"event": "pull_request"}, "started by pull_request"),
    ({"event": "pull_request_target"}, "started by pull_request_target"),
    ({"path": ".github/workflows/other.yml"}, "a run of another workflow"),
    ({"head_branch": "feature"}, "its code came from another branch"),
    ({"head_sha": LATER}, "a run of another commit"),
    # One of before, given another commit to build than the one whose workflow ran.
    ({"event": "workflow_dispatch", "head_sha": LATER},
     "asked to build another commit than its own"),
    ({"event": "workflow_dispatch", "head_sha": OTHER, "display_title": f"Connector {OTHER}"},
     "its commit is not on main with this connector"),
    ({"head_sha": None}, "a run of another commit"),
    ({"id": "../7"}, "not of a run's form")])
def test_a_run_missing_one_condition_is_refused(fields, why):
    assert refused(run_of(**fields)) == why


def test_a_commit_not_on_main_is_refused_whatever_its_run_says():
    assert refusal(run_of(), COMMIT, lambda commit: False) == \
        "its commit is not on main with this connector"


def test_the_whole_connector_version_is_accepted():
    files = connector_files(CODE, COMMIT)
    assert accepted_files(zipped(files), CODE, built_at(COMMIT), COMMIT) == files
    # Its files have the contract's names.
    example = config.REPOSITORY / "contracts/examples/connector-relay/connector-version.json"
    assert set(json.loads(example.read_bytes())["files"]) == set(FILES)


def changed(name, data, *, report=True):
    """A connector version with one file changed, the report following it or not."""
    files = connector_files(CODE, COMMIT)
    files[name] = data
    if report:
        said = json.loads(files["version.json"])
        said["files"][name] = sized(data)
        files["version.json"] = json.dumps(said).encode()
    return files


MARKED = f"penguinslicer-connector code {CODE}".encode()
OTHER_MARK = f"penguinslicer-connector code {OTHER_CODE}".encode()


@pytest.mark.parametrize("files, why", [
    (connector_files(CODE, OTHER), "names another commit"),
    (connector_files(OTHER_CODE, COMMIT), "names another code id"),
    (connector_files(CODE, COMMIT, built="2026-12-01T16:00:00Z"), "names another build time"),
    (changed("linux", OTHER_MARK), "linux does not carry the code id"),
    (changed("linux", MARKED + OTHER_MARK), "linux does not carry the code id"),
    (changed("windows.exe", b"no mark"), "windows.exe does not carry the code id"),
    (changed("linux", MARKED, report=False), "linux is not the file the build's report names"),
    (changed("mac.zip", zipped({"penguinslicer-connector": b"other"})), "does not hold the file"),
    (changed("mac.zip", zipped({"other": b"other"})), "exactly the files expected"),
    (changed("mac.zip", b"no zip"), "a zip cannot be read"),
    (connector_files(CODE, COMMIT, format=2), "not of its form"),
    (connector_files(CODE, COMMIT, files={}), "not of its form"),
    (connector_files(CODE, COMMIT, built="now"), "not of its form"),
    ({**connector_files(CODE, COMMIT), "version.json": b"{"}, "not of its form"),
    ({**connector_files(CODE, COMMIT), "../front/app.py": b"x"}, "exactly the files expected"),
    ({k: v for k, v in connector_files(CODE, COMMIT).items() if k != "mac"},
     "exactly the files expected")])
def test_results_that_are_not_the_connector_version_asked_for_are_refused(files, why):
    with pytest.raises(NotAccepted, match=why):
        accepted_files(zipped(files), CODE, built_at(COMMIT), COMMIT)


def test_a_file_that_unpacks_past_the_limit_is_refused(monkeypatch):
    monkeypatch.setattr(github, "MAX_FILE", 1000)
    with pytest.raises(NotAccepted, match="linux is larger than 1000 bytes"):
        accepted_files(zipped(changed("linux", b"\0" * 1001)), CODE, built_at(COMMIT), COMMIT)


def test_results_are_taken_from_the_run_alone_and_held_to_githubs_digest():
    fake = FakeGitHub()
    run, other = fake.add_run(COMMIT, files={"a": b"1"}), fake.add_run(OTHER, files={"a": b"2"})
    client = GitHub(fake.token, fetch=fake)
    assert client.results(run) == zipped({"a": b"1"})
    for digest in ("sha256:" + "0" * 64, None):
        fake.artifacts[other["id"]][0]["digest"] = digest
        with pytest.raises(NotAccepted, match="differ from the digest"):
            client.results(other)


def test_results_of_another_name_or_expired_are_gone():
    fake = FakeGitHub()
    run = fake.add_run(COMMIT, files={"a": b"1"})
    client = GitHub(fake.token, fetch=fake)
    fake.artifacts[run["id"]][0]["expired"] = True
    with pytest.raises(Gone):
        client.results(run)
    fake.artifacts[run["id"]][0].update(expired=False, name="system-mac")
    with pytest.raises(Gone):
        client.results(run)


def answering(*answers):
    """A `fetch` giving each answer in turn, an exception raised."""
    left = list(answers)

    def fetch(method, url, *, limit, headers=None, body=None):
        answer = left.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer
    return fetch


KEPT = (200, {}, json.dumps({"artifacts": [
    {"id": 1, "name": "connector-version", "expired": False, "digest": "sha256:0"}]}).encode())
SIGNED = "https://blobs.example.test/1?sig=made-up-signature"


@pytest.mark.parametrize("answers, raised, why", [
    ([KEPT, (410, {}, b"")], Gone, None),
    ([KEPT, (500, {}, b"")], GitHubError, "answered 500"),
    ([KEPT, (302, {"Location": "http://blobs.example.test/1"}, b"")], GitHubError, "302"),
    ([KEPT, (302, {"Location": SIGNED}, b""), (403, {}, b"")], GitHubError, "answered 403"),
    ([KEPT, (302, {"Location": SIGNED}, b""), web.WebError(None, f"GET {SIGNED}")], GitHubError,
     "could not be downloaded"),
    ([(200, {}, b"[]")], GitHubError, "answered 200 when asked for artifacts"),
    ([(200, {}, b'{"artifacts": [1]}')], GitHubError, "answered 200"),
    ([(403, {}, b"{}")], GitHubError, "answered 403")])
def test_an_answer_of_another_kind_is_said_with_no_signed_address(answers, raised, why):
    with pytest.raises(raised, match=why) as said:
        GitHub("made-up-token", fetch=answering(*answers)).results({"id": 1})
    assert "made-up" not in str(said.value)


def test_a_refused_request_for_a_build_and_a_missing_token_are_said():
    with pytest.raises(GitHubError, match="answered 422 when asked to build"):
        GitHub("t", fetch=answering((422, {}, b""))).ask_for_build()
    with pytest.raises(GitHubError, match="GH_TOKEN is not given"):
        GitHub(None, fetch=None).runs(COMMIT)


# `web.fetch`, which every call above goes through.

class Handler(urllib.request.HTTPSHandler):
    """Answers `https` in place of the network: of this class, so that urllib leaves its own out."""

    def __init__(self, *answers):
        super().__init__()
        self.answers, self.requests = list(answers), []

    def https_open(self, request):
        self.requests.append(request)
        status, headers, data = self.answers.pop(0)
        answer = urllib.response.addinfourl(io.BytesIO(data), headers, request.full_url, status)
        answer.msg = "said"
        return answer


def through(handler):
    return urllib.request.build_opener(web._NoRedirect, handler).open


def test_a_redirect_is_an_answer_and_never_followed():
    from email.message import Message

    headers = Message()
    headers["Location"] = SIGNED
    handler = Handler((302, headers, b""))
    status, said, _ = web.fetch("GET", "https://api.example.test/x", limit=10,
                                headers={"Authorization": "Bearer made-up"},
                                opener=through(handler))
    assert (status, said["Location"], len(handler.requests)) == (302, SIGNED, 1)


def test_an_answer_too_large_too_slow_or_none_is_a_failure():
    def fetch(data=b"x" * 11, **kwargs):
        return web.fetch("GET", "https://api.example.test/x?sig=made-up", limit=10,
                         opener=through(Handler((200, {}, data))), **kwargs)

    assert fetch(b"x" * 10)[2] == b"x" * 10
    with pytest.raises(web.WebError, match="larger than 10 bytes"):
        fetch()
    times = iter([0, web.FETCH_WHOLE_S + 1])
    with pytest.raises(web.WebError, match="too long"):
        fetch(b"x", clock=lambda: next(times))
    with pytest.raises(web.WebError, match="GET https://api.example.test/x: ") as said:
        web.fetch("GET", "https://api.example.test/x?sig=made-up", limit=10)
    assert said.value.status is None
