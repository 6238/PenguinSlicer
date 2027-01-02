"""The real clients of Railway, Cloudflare and git, with the network and the processes replaced:
what they send, and how they read a refusal. Nothing here reaches outside the container."""

import io
import json
import subprocess
import time
import urllib.error

import pytest

from penguin_deploy import config, web
from penguin_deploy.cloudflare import Cloudflare, CloudflareError, lifecycle_rule
from penguin_deploy.git import Git
from penguin_deploy.railway import Railway, RailwayError, RateLimited


class Opener:
    """urllib's opener, answering each request with the next answer: a JSON value, an
    (status, text) refusal, or an exception."""

    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []

    def __call__(self, request, timeout):
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, tuple):
            raise urllib.error.HTTPError(request.full_url, answer[0], "refused", {},
                                         io.BytesIO(answer[1].encode()))
        return io.BytesIO(json.dumps(answer).encode())

    def body(self, n=-1):
        return json.loads(self.requests[n].data)


PROJECT = {"data": {"project": {"name": "Popcorn Penguins", "environments": {"edges": [
    {"node": {"id": "e-s", "name": "staging"}}, {"node": {"id": "e-p", "name": "production"}}]},
    "services": {"edges": [{"node": {"id": "s-web", "name": "website"}},
                           {"node": {"id": "s-cam", "name": "PenguinCAM"}},
                           {"node": {"id": "s-slice", "name": "penguinslicer-slice"}}]}}}}


def railway(*answers):
    opener = Opener(PROJECT, *answers)
    client = Railway("made-up-token", opener=opener)
    client.resolve(config.PROJECT_ID)
    return client, opener


def test_every_request_names_itself_and_carries_the_token():
    client, opener = railway()
    request = opener.requests[0]
    assert request.get_header("User-agent") == "penguinslicer-deploy/1"
    assert request.get_header("Authorization") == "Bearer made-up-token"


def test_only_penguinslicers_services_ids_are_held():
    client, _ = railway()
    assert client._ids == {"penguinslicer-slice": "s-slice"}
    assert client.service_id("penguinslicer-front") is None
    for name in ("website", "PenguinCAM"):
        with pytest.raises(config.Refused):
            client.service_id(name)
        with pytest.raises(config.Refused):
            client.variables(name, "production")


def test_another_project_is_refused_before_any_request():
    opener = Opener()
    with pytest.raises(config.Refused):
        Railway("t", opener=opener).resolve("aadd8700-ec7c-4f34-b3f3-d118585ec4e5")
    assert opener.requests == []


def test_a_variable_is_set_without_a_deploy():
    client, opener = railway({"data": {"variableUpsert": True}})
    client.set_variable("penguinslicer-slice", "production", "PORT", "8640")
    assert opener.body()["variables"]["input"] == {
        "projectId": config.PROJECT_ID, "environmentId": "e-p", "serviceId": "s-slice",
        "name": "PORT", "value": "8640", "skipDeploys": True}


def test_several_variables_are_set_in_one_change_without_a_deploy():
    client, opener = railway({"data": {"variableCollectionUpsert": True}})
    client.set_variables("penguinslicer-slice", "production", {"A": "1", "B": "2"})
    assert "variableCollectionUpsert" in opener.body()["query"]
    assert opener.body()["variables"]["input"] == {
        "projectId": config.PROJECT_ID, "environmentId": "e-p", "serviceId": "s-slice",
        "variables": {"A": "1", "B": "2"}, "skipDeploys": True}


def test_a_variable_is_removed_from_one_service_of_this_environment():
    client, opener = railway({"data": {"variableDelete": True}})
    client.delete_variable("penguinslicer-slice", "production", "PENGUIN_SENTRY_DSN")
    assert "variableDelete" in opener.body()["query"]
    assert opener.body()["variables"]["input"] == {
        "projectId": config.PROJECT_ID, "environmentId": "e-p", "serviceId": "s-slice",
        "name": "PENGUIN_SENTRY_DSN"}
    with pytest.raises(config.Refused):
        client.delete_variable("website", "production", "PENGUIN_SENTRY_DSN")


def test_a_service_is_created_in_one_environment():
    client, opener = railway({"data": {"serviceCreate": {"id": "s-front", "name": "x"}}})
    assert client.create_service("penguinslicer-front", "production") == "s-front"
    assert opener.body()["variables"]["input"]["environmentId"] == "e-p"
    with pytest.raises(RailwayError, match="exists already"):
        client.create_service("penguinslicer-front", "production")


def test_a_service_that_does_not_exist_is_said_plainly():
    client, _ = railway()
    with pytest.raises(RailwayError, match="run the setup command first"):
        client.variables("penguinslicer-front", "production")


def test_a_service_with_no_instance_here_reads_as_none_and_is_added_by_a_patch_of_its_own():
    client, opener = railway({"errors": [{"message": "ServiceInstance not found"}]},
                             {"data": {"environmentPatchCommit": "commitChanges/x"}})
    assert client.instance("penguinslicer-slice", "production") is None
    client.add_to_environment("penguinslicer-slice", "production")
    sent = opener.body()["variables"]
    assert sent["e"] == "e-p" and list(sent["p"]["services"]) == ["s-slice"]


def test_the_projects_other_environment_is_never_named():
    # The Railway project has a staging environment of its own (other people's services);
    # nothing of PenguinSlicer's is there.
    client, opener = railway()
    for call in (lambda: client.environment_id("staging"),
                 lambda: client.variables("penguinslicer-slice", "staging"),
                 lambda: client.create_service("penguinslicer-front", "staging")):
        with pytest.raises(config.Refused, match="not PenguinSlicer's"):
            call()
    assert len(opener.requests) == 1                 # the listing only


def test_the_requests_left_are_read_and_a_floor_kept():
    class Headed(Opener):
        def __call__(self, request, timeout):
            answer = super().__call__(request, timeout)
            answer.headers = {"x-ratelimit-remaining": self.left.pop(0)}
            return answer

    opener = Headed(PROJECT, {"data": {"variables": {}}})
    opener.left = ["542", "99"]
    client = Railway("t", opener=opener)
    client.resolve(config.PROJECT_ID)
    assert client.remaining == 542
    client.variables("penguinslicer-slice", "production")
    assert client.remaining == 99
    with pytest.raises(RateLimited, match="only 99 of the token's requests are left"):
        client.variables("penguinslicer-slice", "production")
    assert len(opener.requests) == 2


def test_an_environment_the_project_lacks_is_said():
    client, _ = railway()
    client._environments.pop("production")
    with pytest.raises(RailwayError, match="no environment"):
        client.environment_id("production")


@pytest.mark.parametrize("answer", [
    (429, "Too Many Requests"),
    {"errors": [{"message": "You are being ratelimited. Try again in about 42 minutes"}]},
    (400, '{"errors":[{"message":"Rate limit exceeded"}]}')])
def test_asking_too_often_is_rate_limited_with_a_plain_message(answer):
    client, _ = railway(answer)
    with pytest.raises(RateLimited, match="asking too often"):
        client.latest_deployment("penguinslicer-slice", "production")


def test_another_refusal_is_railways_error():
    client, _ = railway({"errors": [{"message": "Not Authorized"}]}, (500, "oops"),
                        urllib.error.URLError("no route"))
    for _ in range(3):
        with pytest.raises(RailwayError) as refused:
            client.instance("penguinslicer-slice", "production")
        assert not isinstance(refused.value, RateLimited)


def test_the_readings_of_a_service():
    client, opener = railway(
        {"data": {"serviceInstance": {"healthcheckPath": "/health"}}},
        {"data": {"variables": {"PORT": "8640"}}},
        {"data": {"deployments": {"edges": [{"node": {"id": "d", "status": "SUCCESS"}}]}}},
        {"data": {"deployments": {"edges": []}}},
        {"data": {"serviceInstanceUpdate": True}},
        {"data": {"customDomainCreate": {"id": "c"}}})
    assert client.instance("penguinslicer-slice", "production") == {"healthcheckPath": "/health"}
    assert client.variables("penguinslicer-slice", "production") == {"PORT": "8640"}
    assert client.latest_deployment("penguinslicer-slice", "production")["id"] == "d"
    assert client.latest_deployment("penguinslicer-slice", "production") is None
    client.update_instance("penguinslicer-slice", "production", {"healthcheckPath": "/health"})
    assert opener.body()["variables"]["input"] == {"healthcheckPath": "/health"}
    client.create_custom_domain("penguinslicer-slice", "production", "x.popcornpenguins.com", 8080)
    assert opener.body()["variables"]["input"]["targetPort"] == 8080


def test_the_upload_runs_railways_tool_on_the_commits_folder():
    ran = []

    def run(argv, **kwargs):
        ran.append(argv)
        return subprocess.CompletedProcess(argv, 0, "built", "")

    client = Railway("t", opener=Opener(PROJECT), run=run)
    client.resolve(config.PROJECT_ID)
    assert client.up("penguinslicer-slice", "production", "/tmp/r", "release abc") == "built"
    assert ran[0][1:] == ["up", "/tmp/r", "--path-as-root", "--ci", "--project",
                          config.PROJECT_ID, "--environment", "production", "--service",
                          "penguinslicer-slice", "--message", "release abc"]


def test_without_railways_tool_the_upload_says_so_plainly():
    def run(argv, **kwargs):
        raise FileNotFoundError(argv[0])

    client = Railway("t", opener=Opener(PROJECT), run=run)
    client.resolve(config.PROJECT_ID)
    with pytest.raises(RailwayError, match="command-line tool .* is not installed"):
        client.up("penguinslicer-slice", "production", "/tmp/r", "m")


def test_a_services_tcp_proxies_are_asked_of_this_environment():
    client, opener = railway({"data": {"tcpProxies": [{"domain": "x", "proxyPort": 1}]}},
                             {"data": {}})
    assert client.tcp_proxies("penguinslicer-slice", "production") == [
        {"domain": "x", "proxyPort": 1}]
    assert opener.body()["variables"] == {"env": "e-p", "svc": "s-slice"}
    assert "tcpProxies(environmentId" in opener.body()["query"]
    assert client.tcp_proxies("penguinslicer-slice", "production") is None


@pytest.mark.parametrize("output, error", [("Build failed", RailwayError),
                                           ("You are being ratelimited", RateLimited)])
def test_an_upload_that_fails_says_why(output, error):
    def run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 1, output, "")

    client = Railway("t", opener=Opener(PROJECT), run=run)
    client.resolve(config.PROJECT_ID)
    with pytest.raises(error):
        client.up("penguinslicer-slice", "production", "/tmp/r", "m")


# Cloudflare.

def cloudflare(*answers):
    opener = Opener(*answers)
    return Cloudflare("made-up", "acct", opener=opener), opener


def ok(result):
    return {"success": True, "result": result}


def test_the_buckets_listed_are_penguinslicers_only():
    client, opener = cloudflare(ok({"buckets": [{"name": "penguinslicer-log"},
                                                {"name": "other"}]}))
    assert client.buckets() == ["penguinslicer-log"]
    assert opener.requests[0].get_header("User-agent") == "penguinslicer-deploy/1"


def test_a_bucket_not_penguinslicers_is_never_asked_for():
    client, opener = cloudflare()
    for call in (client.create_bucket, client.lifecycle):
        with pytest.raises(config.Refused):
            call("penguinslicer-trial-1206")
    with pytest.raises(config.Refused):
        client.set_lifecycle("website", [])
    assert opener.requests == []


def test_a_bucket_and_its_rule():
    client, opener = cloudflare(ok({}), ok({"rules": [{"id": "r"}]}), ok(None), ok(None))
    client.create_bucket("penguinslicer-log")
    assert opener.body() == {"name": "penguinslicer-log"}
    assert client.lifecycle("penguinslicer-log") == [{"id": "r"}]
    rule = lifecycle_rule("log-delete-old", "", 7776000)
    client.set_lifecycle("penguinslicer-log", [rule])
    assert opener.requests[-1].get_method() == "PUT"
    assert opener.body()["rules"][0]["deleteObjectsTransition"] == {
        "condition": {"type": "Age", "maxAge": 7776000}}
    assert client.lifecycle("penguinslicer-log") == []


def test_dns_records_of_the_zone():
    name = "_railway-verify.penguinslicer.popcornpenguins.com"
    client, opener = cloudflare(ok([{"id": "z1"}]), ok([{"id": "r1", "type": "TXT"}]),
                                ok({}), ok({}))
    assert client.records("popcornpenguins.com", name) == [{"id": "r1", "type": "TXT"}]
    client.create_record("popcornpenguins.com", {"type": "TXT", "name": name})
    client.update_record("popcornpenguins.com", "r1", {"type": "TXT", "name": name})
    assert [r.get_method() for r in opener.requests] == ["GET", "GET", "POST", "PATCH"]
    assert opener.requests[-1].full_url.endswith("/zones/z1/dns_records/r1")


@pytest.mark.parametrize("call", [
    lambda c: c.records("popcornpenguins.com", "www.popcornpenguins.com"),
    lambda c: c.create_record("popcornpenguins.com", {"type": "CNAME",
                                                      "name": "www.popcornpenguins.com"}),
    lambda c: c.update_record("popcornpenguins.com", "r", {"type": "CNAME", "name": None}),
    lambda c: c.records("example.org", "penguinslicer.popcornpenguins.com"),
    lambda c: c.delete_bucket("penguinslicer-state"),
    lambda c: c.delete_bucket("penguinslicer-calibration-trial"),
])
def test_the_client_itself_refuses_any_record_zone_or_bucket_not_penguinslicers(call):
    client, opener = cloudflare()
    with pytest.raises(config.Refused):
        call(client)
    assert opener.requests == []


def test_a_calibration_bucket_is_deleted():
    client, opener = cloudflare(ok(None))
    client.delete_bucket("penguinslicer-calibration-0a1b2c3d")
    assert opener.requests[0].get_method() == "DELETE"
    assert opener.requests[0].full_url.endswith("/r2/buckets/penguinslicer-calibration-0a1b2c3d")


def test_the_tokens_id_is_read_from_cloudflares_check_of_it():
    client, opener = cloudflare(ok({"id": "tok-1", "status": "active"}))
    assert client.token() == "tok-1"
    assert opener.requests[0].full_url.endswith("/user/tokens/verify")
    # An account's token: the user's check refuses it, the account's answers.
    client, opener = cloudflare((401, "Invalid API Token"), ok({"id": "tok-2"}))
    assert client.token() == "tok-2"
    assert opener.requests[1].full_url.endswith("/accounts/acct/tokens/verify")
    client, _ = cloudflare(ok({"status": "active"}))
    with pytest.raises(CloudflareError, match="no id"):
        client.token()


def test_no_refusal_of_cloudflares_names_the_account():
    # The security review's F7.
    client = Cloudflare("made-up", "acct-0123456789", opener=Opener(
        {"success": False, "errors": [{"code": 10006}]}, (403, "denied"),
        urllib.error.URLError("no route")))
    for call in (client.buckets, lambda: client.lifecycle("penguinslicer-log"),
                 client.buckets):
        with pytest.raises(CloudflareError) as refused:
            call()
        assert "acct-0123456789" not in str(refused.value)
        assert "<account>" in str(refused.value) or "denied" in str(refused.value)


def test_a_zone_the_token_cannot_reach_is_said():
    client, _ = cloudflare(ok([]))
    with pytest.raises(CloudflareError, match="not reachable"):
        client.zone_id("popcornpenguins.com")


def test_cloudflares_refusals_are_its_error():
    client, _ = cloudflare({"success": False, "errors": [{"code": 10000}]}, (403, "error code: 1010"))
    for _ in range(2):
        with pytest.raises(CloudflareError):
            client.buckets()


def test_an_empty_answer_is_none():
    class Empty:
        def __call__(self, request, timeout):
            return io.BytesIO(b"")

    assert web.send("GET", "https://x.invalid/", opener=Empty()) is None


# git.

class Run:
    def __init__(self, *results):
        self.results, self.argv = list(results), []

    def __call__(self, argv, **kwargs):
        self.argv.append(argv)
        code, out = self.results.pop(0)
        if "stdout" in kwargs:
            kwargs["stdout"].write(out)
            out = b""
        return subprocess.CompletedProcess(argv, code, out, b"bad")


def test_a_commit_is_resolved_to_its_full_id():
    full = "a" * 40
    assert Git("/r", run=Run((0, (full + "\n").encode()))).resolve("main") == full
    for name, run in [("x y", Run()), ("main", Run((0, b"not an id\n"))), ("main", Run((1, b"")))]:
        with pytest.raises(config.Refused):
            Git("/r", run=run).resolve(name)


def test_whether_a_commit_is_on_main():
    assert Git("/r", run=Run((0, b""), (0, b""))).on_main("a" * 40) is True
    assert Git("/r", run=Run((0, b""), (1, b""))).on_main("a" * 40) is False


def test_the_paths_changed_between_two_commits():
    run = Run((0, b""), (0, b"front/a.py\0slice/b.py\0"))
    assert Git("/r", run=run).changed("a" * 40, "b" * 40) == ["front/a.py", "slice/b.py"]
    assert run.argv[1][-5:] == ["--name-only", "--no-renames", "-z", "a" * 40, "b" * 40]
    assert Git("/r", run=Run((1, b""))).changed("a" * 40, "b" * 40) is None
    assert Git("/r", run=Run()).changed("not-a-commit", "b" * 40) is None


def test_the_paths_changed_with_real_git_a_move_a_deletion_and_odd_names(tmp_path):
    # The deploys review's finding 3: a file moved out of an image's folder, a deleted one,
    # a name git quotes (not ASCII) and one with a space are each seen under its own path.
    repository = tmp_path / "repository"
    (repository / "front").mkdir(parents=True)
    (repository / "slice").mkdir()
    for name in ("front/helper.py", "slice/gone.py", "front/café.py", "front/a b.py"):
        (repository / name).write_text(f"# {name}\n" * 20)

    def git(*argv):
        return subprocess.run(["git", "-C", str(repository), "-c", "user.name=t",
                               "-c", "user.email=t@example.invalid", *argv],
                              check=True, capture_output=True).stdout.decode().strip()

    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "one")
    old = git("rev-parse", "HEAD")
    (repository / "docs").mkdir()
    git("mv", "front/helper.py", "docs/helper.py")
    git("rm", "-q", "slice/gone.py")
    (repository / "front" / "café.py").write_text("changed\n")
    (repository / "front" / "a b.py").write_text("changed\n")
    git("commit", "-qam", "two")
    new = git("rev-parse", "HEAD")
    changed = Git(repository).changed(old, new)
    assert sorted(changed) == ["docs/helper.py", "front/a b.py", "front/café.py",
                               "front/helper.py", "slice/gone.py"]
    settings = config.load()
    assert {s for path in changed for s in settings.service_of(path)} == {
        "penguinslicer-front", "penguinslicer-slice"}


def test_the_connector_versions_commit_is_the_merge_with_real_git(tmp_path):
    # GitHub builds the merge pushed to main, never the branch's own commit, and a later commit
    # that leaves the folder alone has the same code id and the same commit to look for.
    folder = tmp_path / "delivery" / "connector-rust"

    def git(*argv):
        return subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t",
                               "-c", "user.email=t@example.invalid", *argv],
                              check=True, capture_output=True).stdout.decode().strip()

    def commit(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        git("add", ".")
        git("commit", "-qm", text)
        return git("rev-parse", "HEAD")

    git("init", "-q", "-b", "main")
    before = commit(tmp_path / "README.md", "before")
    git("checkout", "-qb", "branch")
    own = commit(folder / "main.rs", "the connector")
    git("checkout", "-q", "main")
    commit(tmp_path / "README.md", "meanwhile")
    git("merge", "-q", "--no-ff", "-m", "merge", "branch")
    merge = git("rev-parse", "HEAD")
    after = commit(tmp_path / "README.md", "after")
    asked = Git(tmp_path)
    assert asked.connector_commit(after) == asked.connector_commit(merge) == merge != own
    # And the same build time, the merge's, as the build's own script gives it.
    at = int(git("show", "-s", "--format=%ct", merge))
    assert asked.connector_built(after) == time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at))
    code = git("rev-parse", f"{after}:delivery/connector-rust")[:12]
    assert asked.connector_code(after) == asked.connector_code(own) == code
    for unknown in (before, "f" * 40, "main", None):
        assert asked.connector_code(unknown) is None


def test_a_commit_is_exported_whole_with_real_git(tmp_path):
    repository = tmp_path / "repository"
    repository.mkdir()
    (repository / "slice").mkdir()
    (repository / "slice" / "a.py").write_text("x = 1\n")
    for argv in (["init", "-q"], ["add", "."],
                 ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "c"]):
        subprocess.run(["git", "-C", str(repository), *argv], check=True, capture_output=True)
    (repository / "slice" / "b.py").write_text("not committed\n")
    git = Git(repository)
    tree = git.export(git.resolve("HEAD"))
    try:
        assert (tree / "slice" / "a.py").read_text() == "x = 1\n"
        assert not (tree / "slice" / "b.py").exists() and not (tree / ".git").exists()
    finally:
        git.discard(tree)
    assert not tree.parent.exists()
    git.discard(tree.parent)                       # not a folder export made: left alone
