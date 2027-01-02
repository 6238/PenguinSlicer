"""What the tests of PenguinSlicer's address for Claude share: a front server whose plate engine is a
stand-in in this process, and the fake Claude connected to it for a person."""

from claude_helpers import ANNA, browser, claude_front, context_of, new_code
from claude_standin import Claude, in_process
from front_fakes import FakeClock
from front_helpers import Lines
from penguin_front.claude_engine import Done
from penguin_front.claude_mcp import PATH

FILE = {"type": "object", "x-mcp-file": {"accept": ["model/stl"], "maxSize": 7_864_320},
        "properties": {"id": {"type": "string"}, "name": {"type": "string"},
                       "mimeType": {"type": "string"}, "size": {"type": "integer"},
                       "digest": {"type": "object"}},
        "required": ["id", "mimeType", "size", "digest"]}


def definition(name, properties=None, needs_plate=False, **marks):
    return {"name": name, "title": name.replace("_", " ").capitalize(), "description": f"{name}.",
            "readOnly": False, "destructive": False, "idempotent": False, "needsPlate": needs_plate,
            "inputSchema": {"type": "object", "additionalProperties": False,
                            "properties": properties or {}}, **marks}


TEXT = {"type": "string"}
TOOLS = [
    definition("see_printers", readOnly=True, idempotent=True),
    definition("make_plate", needs_plate="new"),
    definition("see_plate", {"plate": TEXT, "picture": TEXT}, True, readOnly=True),
    definition("make_upload_address", {"file_name": TEXT}),
    definition("add_parts", {"plate": TEXT, "upload": TEXT, "file": FILE}, True, destructive=True),
    definition("import_slicer_files", {"uploads": {"type": "array", "items": TEXT},
                                       "files": {"type": "array", "items": FILE}}),
    definition("slice_plate", {"plate": TEXT}, True),
    definition("see_slice", {"plate": TEXT, "wait": {"type": "boolean"},
                             "download": {"type": "boolean"}}, True),
    definition("take_camera_picture", {"printer": TEXT}, readOnly=True),
    definition("start_print", {"plate": TEXT}, True, destructive=True),
    definition("see_print", {"print": TEXT, "until": TEXT}, readOnly=True, idempotent=True),
    definition("add_printer_connector", {"pairing_code": TEXT}, destructive=True)]


class StandInEngine:
    """The plate engine's stand-in: `does[tool](**what)` runs a call, given the `input`, `user`,
    `plate`, `files`, `ask` and `part` of it, and gives a `Done` or a dict, its structured
    answer."""

    def __init__(self, tools=TOOLS, **does):
        self.definitions, self.does, self.calls = tools, does, []

    def tools(self, _wait_s=0):
        return self.definitions

    def call(self, tool, input, user, *, ask, part, plate=None, files=()):
        self.calls.append((tool, input))
        done = self.does.get(tool, lambda **_: {"lines": []})(
            input=input, user=user, plate=plate, files=list(files), ask=ask, part=part)
        return done if isinstance(done, Done) else Done(structured=done)


class Case:
    """A front server with people let in, and a fake Claude for each of them."""

    def __init__(self, tmp_path, *, engine=None, users="person-a,person-b", clock=None, **settings):
        self.clock, self.log = clock or FakeClock(), Lines()
        self.engine = engine or StandInEngine()
        self.app = claude_front(tmp_path, self.clock, self.log, users, claude_engine=self.engine,
                                **settings)
        self.ctx = context_of(self.app)
        self.base = self.ctx["settings"].base_url

    def claude(self, person=ANNA, **switches):
        """The fake Claude, not yet signed in, and a connection code of `person`'s."""
        return Claude(in_process(self.app), self.base + PATH, **switches), \
            new_code(browser(self.app, person))

    def connected(self, person=ANNA, **switches):
        claude, code = self.claude(person, **switches)
        assert claude.connect(code) is None
        return claude

    def close(self):
        self.ctx["claude_mcp"].stop()

    def last(self, event="claude_tool_call"):
        return self.log.events(event)[-1]


def document(plate="p1", **more):
    return {"stored": {"plate_id": plate, "parts": [], **more},
            "numbers": {"given": [], "next": 1}, "files": []}
