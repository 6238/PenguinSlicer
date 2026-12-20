"""The browser tests' fake front server answers stage 3 before other Onshape groups as the Node fake
does (unit 3A): the same steps, tests/fakes/stage3-scenario.json, which
tests/fake-front-server-stage3.test.js plays on the Node fake, with the same answers; and its merge
held to the contract's examples. No browser: the fake's own server on a port the system chooses,
read with urllib."""
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from tests_browser.fake_configuration import merged
from tests_browser.fake_front_server import FakeFrontServer, built_in_default_answer, example

SCENARIO = json.loads((Path(__file__).resolve().parents[1] / "fakes" / "stage3-scenario.json").read_text(encoding="utf-8"))
VERSION_META = '<meta name="penguinslicer-version" content="__PENGUINSLICER_VERSION__">'
ME = example("wizard-front/me.json")
HEADERS = {"X-PenguinSlicer-Wizard": "1", "X-PenguinSlicer-Group": ME["groups"][0]["id"], "Content-Type": "application/json"}
# the Node fake's names of its settings, as this fake names them
SETTINGS = {"filamentValuesFail": "filament_values_fail"}


@pytest.fixture
def dist(tmp_path):
    (tmp_path / "index.html").write_text(f"<html>{VERSION_META}</html>")
    return tmp_path


def ask(server, request):
    method, path, *body = request
    data = json.dumps(body[0]).encode() if body else None
    req = urllib.request.Request(server.url.rstrip("/") + path, method=method, data=data, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=10) as answer:
            status, headers, raw = answer.status, answer.headers, answer.read()
    except urllib.error.HTTPError as error:
        status, headers, raw = error.code, error.headers, error.read()
    return status, headers.get("Content-Disposition"), json.loads(raw)


def held(answer, expect):
    """What an answer holds of what a step names (the scenario's `about` says each name)."""
    status, disposition, b = answer
    got = {"status": status}
    for key in expect:
        if key == "status":
            continue
        if key == "filaments":
            got[key] = b["filaments"] if isinstance(b.get("filaments"), list) else [f["name"] for f in b["configuration"]["filaments"]]
        elif key == "entries":
            got[key] = [e["entry"] for e in b["entries"]]
        elif key == "first_line":
            got[key] = b["entries"][0]["lines"][0]["what"]
        elif key == "first_line_whole":
            got[key] = b["entries"][0]["lines"][0]
        elif key == "filename":
            found = re.search(r'filename="([^"]+)"', disposition or "")
            got[key] = found.group(1) if found else None
        elif key == "saved_by":
            got[key] = b["differences"]["saved"]["by"]["name"]
        elif key == "removed":
            got[key] = b["differences"]["filaments"]["removed"]
        else:
            got[key] = b.get(key)
    return got


def play(server, steps):
    for n, step in enumerate(steps):
        if "keep" in step:
            server.keep_configuration(step["keep"])
        elif "saveFirst" in step:
            server.save_first(**step["saveFirst"])
        elif "refuse" in step:
            server.refuse_configuration(*step["refuse"])
        elif "set" in step:
            setattr(server, SETTINGS[step["set"][0]], step["set"][1])
        else:
            assert held(ask(server, step["request"]), step["expect"]) == step["expect"], f"step {n}: {step['request'][:2]}"


def test_the_routes_of_stage_3_answer_the_examples_and_refuse_on_demand(dist):
    with FakeFrontServer(dist) as server:
        play(server, SCENARIO["examples"])


def test_the_configuration_kept_as_the_node_fake_keeps_it(dist):
    with FakeFrontServer(dist) as server:
        play(server, SCENARIO["kept"])


def test_the_merge_gives_the_contracts_merged_example_and_the_built_in_default():
    assert merged(example("configuration-default-2.json"), example("configuration-differences.json")) == \
        example("wizard-front/configuration-new.json")["configuration"]
    assert merged(example("configuration-default-2.json"), None) == built_in_default_answer()["configuration"]


def test_a_front_server_of_before_knows_none_of_the_routes(dist):
    with FakeFrontServer(dist, before=True, keeps_configuration=True) as server:
        for request in (["GET", "/api/configuration/history"], ["POST", "/api/configuration/file-preview", {}],
                        ["GET", "/api/filament-values"]):
            assert ask(server, request)[0] == 404, request[1]
