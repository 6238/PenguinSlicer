"""The fake Claude beside the joined suite's front server: Claude's side as `front/tests/claude_standin.py`
plays it, each of its behaviours marked there as seen or believed, connected for the person whose
page the test holds."""

import importlib.util
import shutil

from .page import GROUP
from .paths import FRONT


def _standin():
    path = FRONT / "tests" / "claude_standin.py"
    spec = importlib.util.spec_from_file_location("claude_standin", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


standin = _standin()
#: The front server's address as it tells it to others. Its real port is the system's choice at its
#: start, so Claude's requests to this address are carried to that port.
ADDRESS = "http://127.0.0.1:8600"
#: The settings of a front server that lets the development identity in through Claude: its user's
#: id, and Node, which runs the plate engine.
SETTINGS = {"PENGUIN_CLAUDE_USERS": "dev-user", "PENGUIN_BASE_URL": ADDRESS,
            "PENGUIN_ENGINE": shutil.which("node") or "node"}


class ToolRefused(Exception):
    """A tool's refusal, as Claude reads it."""


class Claude(standin.Claude):
    def __init__(self, front, **switches):
        def send(method, url, headers, body):
            return standin.over_http(method, front.url + url.removeprefix(ADDRESS), headers, body)

        super().__init__(send, f"{ADDRESS}/mcp", **switches)

    def connected(self, page):
        """Connected by the person: a code from the Claude screen, typed on the connecting page."""
        answer = page.client.post("/api/claude/code", json={"time_zone": "America/Los_Angeles"},
                                  headers={"X-PenguinSlicer-Group": GROUP, "X-PenguinSlicer-Wizard": "1"})
        assert answer.status_code == 201, answer.text
        refused = self.connect(answer.json()["code"])
        assert refused is None, refused
        return self

    def use(self, tool, **arguments):
        """(what the tool answered, its pictures); a refusal fails the test with its words."""
        result = self.call(tool, arguments)
        said = result["structuredContent"]
        if result["isError"]:
            raise ToolRefused(f"{tool}: {said['error']}")
        return said, [part for part in result["content"] if part["type"] == "image"]
