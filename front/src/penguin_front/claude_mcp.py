"""PenguinSlicer's address for Claude, `/mcp`: the Model Context Protocol
(docs/specs/2027-01-01-claude-prints-design-details.md, "The protocol, exactly").

The protocol itself is the official package's low-level server, run on an event loop of its own in a
thread of this process and reached through `a2wsgi`. It answers the version 2026-07-28 and the older
ones with plain JSON and keeps no session. What it does not have is here and in the files this one
calls: the sign-in's check, files that come with a tool call, and work that is answered later.

- `/mcp` is routed before the rules of a page's request (`routing`). Without a plate engine, or with
  nobody let in, it is not there.
- Each request carries an access token. One that is none of ours, or of a Claude sign-in that ended,
  is `401` with the header that tells Claude where to sign in. A Claude sign-in connected to nobody is
  given the introduction and the list of tools; `connect_to_penguinslicer` connects it
  (claude_connecting.py), and every other tool says that it is not connected, before the plate engine
  is asked. A person who is not let in, or has to open PenguinSlicer once, is told so by each tool.
- A tool call runs on a thread of its own (claude_calls.py); the loop only passes it on.
"""

import asyncio
import json
import socket
import threading
from contextlib import nullcontext

from a2wsgi import ASGIMiddleware
from mcp.server.lowlevel import Server
from mcp.server.transport_security import TransportSecuritySettings
from mcp.shared.exceptions import MCPError
from mcp.types import RequestParams
from penguin_delivery_relay.relay import CODE_LENGTH, normalize_code
from pydantic import ConfigDict

from . import claude_connecting, claude_users, sentry
from .claude_calls import Call, Calls, Refusal, client_error, result_of
from .claude_files import BadState
from .claude_signin import challenge
from .claude_users import Refused
from .connector_routes import own_headers
from .errors import FrontError
from .log import withholding

PATH = "/mcp"
FILES, TASKS = "io.modelcontextprotocol/files", "io.modelcontextprotocol/tasks"
CAPABILITIES = "io.modelcontextprotocol/clientCapabilities"
#: The protocol's own error codes.
INVALID_PARAMS, INTERNAL_ERROR, NOT_DECLARED = -32602, -32603, -32021
#: How long the list waits for an engine that is starting.
LIST_WAIT_S = 1.5
#: The keys of the environment that whose token a request carries stands under, or the `Refused`;
#: no request can set one.
FOUND, REFUSED = "penguin.claude_found", "penguin.claude_refused"

INSTRUCTIONS = (
    "PenguinSlicer slices parts for 3D printing and prints them on the person's own printers. "
    "connect_to_penguinslicer comes first, once: it takes the connection code that PenguinSlicer shows "
    "the person under Claude in its settings. "
    "A plate holds the parts of one print with their places and settings. Usual order: "
    "make_plate; make_upload_address, and send the design file (3MF or STL) to the address; "
    "add_parts; see_printers and see_filaments; choose_settings; arrange_plate if parts must move; "
    "slice_plate and see_slice; see_print_choices; start_print, which starts the real printer; "
    "see_print until it ends. Each result says in `lines` what PenguinSlicer found, and `fix` names "
    "the tool that changes it. Ids come from the results; a printer, filament or profile can also be "
    "given by its name.")

#: Why a token that is good is not let through to a tool; each other reason is a `401`.
_TOLD = frozenset({"not_connected", "not_let_in", "open_penguinslicer"})


class TaskParams(RequestParams):
    """The params of `tasks/get`, `tasks/update` and `tasks/cancel`."""
    model_config = ConfigDict(extra="allow", populate_by_name=True)
    taskId: str


def file_inputs(definition):
    """The inputs of a tool that take a file with the call."""
    return [name for name, schema in definition["inputSchema"].get("properties", {}).items()
            if "x-mcp-file" in schema or "x-mcp-file" in (schema.get("items") or {})]


def as_listed(definition, files):
    """A tool as the protocol lists it; without `files`, without the inputs that take one."""
    schema = definition["inputSchema"]
    if not files and file_inputs(definition):
        without = set(file_inputs(definition))
        schema = {**schema, "properties": {name: of for name, of in schema["properties"].items()
                                           if name not in without}}
        if "required" in schema:
            schema["required"] = [name for name in schema["required"] if name not in without]
    return {"name": definition["name"], "title": definition["title"],
            "description": definition["description"], "inputSchema": schema,
            **({"outputSchema": definition["outputSchema"]}
               if definition.get("outputSchema") else {}),
            "annotations": {"title": definition["title"],
                            "readOnlyHint": bool(definition["readOnly"]),
                            "destructiveHint": bool(definition["destructive"]),
                            "idempotentHint": bool(definition["idempotent"]),
                            "openWorldHint": False}}


def declared(params, extension):
    """What the call says Claude can do of `extension`, or None when it does not name it."""
    meta = dict(params.meta or {})
    found = ((meta.get(CAPABILITIES) or {}).get("extensions") or {}).get(extension)
    return found if isinstance(found, dict) and "revision" not in found else None


def announced(arguments, names):
    """The files a call names, `[{id, name, size, digest}]`, checked for what is used of them."""
    found = []
    for name in names:
        given = arguments.get(name)
        found += given if isinstance(given, list) else [] if given is None else [given]
    files = []
    for file in found:
        digest = file.get("digest") if isinstance(file, dict) else None
        if not isinstance(digest, dict) or digest.get("algorithm") != "sha-256" \
                or not isinstance(digest.get("value"), str) or "data" in file \
                or not isinstance(file.get("id"), str) or isinstance(file.get("size"), bool) \
                or not isinstance(file.get("size"), int) or file["size"] < 0:
            raise MCPError(INVALID_PARAMS, "A file is given by its id, mimeType, size and sha-256 "
                                           "digest, without its data.")
        name = file.get("name")
        files.append({"id": file["id"], "size": file["size"], "digest": digest["value"],
                      "name": name if isinstance(name, str) else file["id"]})
    if len({file["id"] for file in files}) < len(files):
        raise MCPError(INVALID_PARAMS, "Two files have the same id.")
    return files


def gone_of(environ):
    """What tells whether whoever asked has closed the connection. The web server itself tells it
    only when it reads ahead on every connection, which would change how every request is served; so
    its connection is looked at here, and nothing is taken from it."""
    told = environ.get("waitress.client_disconnected")
    if told is None:                         # another web server, as in the tests
        return lambda: False
    channel = told.__self__

    def gone():
        try:
            return told() or channel.socket.recv(1, socket.MSG_PEEK | socket.MSG_DONTWAIT) == b""
        except BlockingIOError:              # nothing sent, and not closed
            return False
        except OSError:
            return True

    return gone


class ClaudeMcp:
    """The address and everything that runs for it."""

    def __init__(self, app, ctx):
        self._app = app
        self._ctx = ctx
        self._settings = ctx["settings"]
        self.calls = Calls(app, ctx)
        self._lock = threading.Lock()
        self._loop = self._bridge = self._life = None

    # The server's start and end, on the loop.

    def _started(self):
        with self._lock:
            if self._bridge is None:
                self._loop = asyncio.new_event_loop()
                self._thread = threading.Thread(target=self._loop.run_forever, name="claude-mcp",
                                                daemon=True)
                self._thread.start()
                asgi = self._server().streamable_http_app(
                    json_response=True, stateless_http=True,
                    # The address is public, and its requests carry a token, never a cookie.
                    transport_security=TransportSecuritySettings(
                        enable_dns_rebinding_protection=False))
                self._on_loop(self._begin(asgi))
                self._bridge = ASGIMiddleware(asgi, loop=self._loop)
            return self._bridge

    def _on_loop(self, work):
        return asyncio.run_coroutine_threadsafe(work, self._loop).result()

    async def _begin(self, asgi):
        """Hold the server's lifespan open in one task, which also ends it: its task group must be
        left by the task that entered it."""
        began = asyncio.get_running_loop().create_future()
        self._leave = asyncio.Event()

        async def live():
            async with asgi.router.lifespan_context(asgi):
                began.set_result(None)
                await self._leave.wait()

        self._life = asyncio.create_task(live())
        await began

    async def _end(self):
        self._leave.set()
        await self._life

    def halt(self):
        """Hold no call any longer: what waits for a slice or a print is answered as it is."""
        self.calls.stopping.set()
        self._ctx["clock"].wake()

    def stop(self):
        """End the server, once its requests are answered."""
        self.halt()
        with self._lock:
            if self._bridge is not None:
                self._on_loop(self._end())
                self._loop.call_soon_threadsafe(self._loop.stop)
                self._thread.join()
                self._loop.close()
                self._bridge = None

    def _server(self):
        server = Server("PenguinSlicer", title="PenguinSlicer", version=self._ctx["version"],
                        website_url=self._settings.base_url, instructions=INSTRUCTIONS,
                        get_tool_input_schema=self._input_schema,
                        on_list_tools=self._list, on_call_tool=self._call)
        server.extensions[TASKS] = {}
        if self._settings.claude_files:
            server.extensions[FILES] = {"upload": {}}
        for method, handler in (("tasks/get", self._task_get), ("tasks/update", self._task_update),
                                ("tasks/cancel", self._task_cancel)):
            server.add_request_handler(method, TaskParams, handler)
        return server

    # The request, before the protocol.

    def routing(self, front_app):
        """The front server's WSGI application, with `/mcp` routed here."""
        def application(environ, start_response):
            return (self._wsgi if environ.get("PATH_INFO") == PATH else front_app)(
                environ, start_response)

        return application

    def _wsgi(self, environ, start_response):
        own = own_headers(self._ctx["version"], None)

        def answer(status, body, headers=()):
            body = json.dumps(body).encode()
            start_response(status, [("Content-Type", "application/json"),
                                    ("Content-Length", str(len(body))), *own, *headers])
            return [body]

        if environ["REQUEST_METHOD"] != "POST":
            return answer("405 Method Not Allowed", {"error": "method_not_allowed"},
                          [("Allow", "POST")])
        kind, _, token = environ.get("HTTP_AUTHORIZATION", "").partition(" ")
        environ = dict(environ)
        try:
            if kind.lower() != "bearer" or not token.strip():
                raise Refused("token")
            environ[FOUND] = claude_users.connection_of(self._ctx, token.strip())
        except Refused as exc:
            if exc.why not in _TOLD:
                error = {"error": "invalid_token"} if token else {"error": "no_token"}
                header = challenge(self._settings) + (', error="invalid_token"' if token else "")
                return answer("401 Unauthorized", error, [("WWW-Authenticate", header)])
            environ[REFUSED] = exc
        except FrontError as exc:
            self._ctx["log"].write("error", code=exc.report["code"], status=exc.status,
                                   method="POST", path=PATH, detail=exc.report.get("detail"))
            return answer(f"{exc.status} Service Unavailable", exc.report)

        def start(status, headers, exc_info=None):
            kept = [(name, value) for name, value in headers
                    if name.lower() not in {name.lower() for name, _value in own}]
            return start_response(status, kept + own, *([exc_info] if exc_info else ()))

        return self._started()(environ, start)

    # The protocol's requests, on the loop.

    async def _in_thread(self, work, *arguments):
        """`work` on a thread of its own, which the end of the front server waits for no more than it
        does for the request that asked."""
        loop = asyncio.get_running_loop()
        done = loop.create_future()

        def settle(settled, value):
            if not done.done():              # the server ended meanwhile: nobody waits
                settled(value)

        def run():
            try:
                outcome = done.set_result, work(*arguments)
            except Exception as exc:
                outcome = done.set_exception, exc
            try:
                loop.call_soon_threadsafe(settle, *outcome)
            except RuntimeError:
                pass                         # the loop is closed

        threading.Thread(target=run, name="claude-call", daemon=True).start()
        return await done

    def _definitions(self, wait_s=LIST_WAIT_S):
        tools = self._ctx["claude_engine"].tools(wait_s)
        if tools is None:
            raise MCPError(INTERNAL_ERROR, "PenguinSlicer is starting. Ask again in a moment.")
        return tools

    def _input_schema(self, name):
        tools = [claude_connecting.DEFINITION, *(self._ctx["claude_engine"].tools() or ())]
        return next((as_listed(tool, self._settings.claude_files)["inputSchema"]
                     for tool in tools if tool["name"] == name), None)

    async def _list(self, _request, _params):
        tools = await self._in_thread(self._definitions)
        return {"resultType": "complete", "ttlMs": 0, "cacheScope": "private",
                "tools": [as_listed(tool, self._settings.claude_files)
                          for tool in (claude_connecting.DEFINITION, *tools)]}

    async def _call(self, request, params):
        environ = request.request.scope["wsgi_environ"]
        return await self._in_thread(self._run, environ, params)

    def _call_of(self, environ, tool, arguments):
        refused, found = environ.get(REFUSED), environ.get(FOUND)
        return Call(sign_in=(refused or found).sign_in, tool=tool, arguments=arguments,
                    began=self._ctx["clock"].now(), found=found, gone=gone_of(environ))

    def _not_through(self, environ, tool):
        """The refusal of a Claude sign-in that may not use the tools now, or None."""
        refused = environ.get(REFUSED)
        if refused is None:
            return None
        report = claude_connecting.report_of(refused)
        self._ctx["log"].write("claude_tool_call", tool=tool, outcome="refused",
                               code=report["code"], connection=refused.sign_in.connection,
                               client=refused.sign_in.client)
        return result_of({"error": client_error(report)}, failed=True)

    def _connect(self, environ, params):
        """`connect_to_penguinslicer`, which the front server runs itself. What it was given is held
        while it runs: no line and nothing Sentry is sent carries any of it."""
        call = self._call_of(environ, params.name, dict(params.arguments or {}))
        told = call.arguments.get("code")
        told = told if isinstance(told, str) else ""
        code = normalize_code(told) or ""
        texts = (told.strip(), code, f"{code[:4]}-{code[4:]}",
                 *(value for value in call.arguments.values() if isinstance(value, str)))
        held = [text for text in texts if len(text) >= CODE_LENGTH]

        def work(call):
            try:
                call.found = claude_connecting.connect(self._ctx, call.sign_in, told)
            except Refused as exc:
                raise Refusal(claude_connecting.report_of(exc)) from None
            return result_of(claude_connecting.answer(self._app, call.found))

        with withholding(lambda: held), sentry.holding(lambda: held):
            return self.calls.take(call, work)

    def _run(self, environ, params):
        if params.name == claude_connecting.TOOL:
            return self._connect(environ, params)
        refused = self._not_through(environ, params.name)
        if refused is not None:
            return refused
        arguments = dict(params.arguments or {})
        call = self._call_of(environ, params.name, arguments)
        secret = arguments.get("pairing_code")
        hidden = withholding(lambda: [secret]) if isinstance(secret, str) else nullcontext()
        with hidden:
            return self.calls.take(call, lambda call: self._work(call, params))

    def _work(self, call, params):
        call.definition = next((tool for tool in self._definitions()
                                if tool["name"] == call.tool), None)
        if call.definition is None:
            raise MCPError(INVALID_PARAMS, f"PenguinSlicer has no tool {call.tool[:80]}.")
        named = [name for name in file_inputs(call.definition) if name in call.arguments]
        if named:
            asked = self._with_files(call, params, named)
            if asked is not None:
                return asked
        elif params.request_state is not None:
            raise MCPError(INVALID_PARAMS, "This call has no file, so it has no requestState.")
        if call.tool == "see_print" and declared(params, TASKS) is not None:
            call.line["as_task"] = True
        try:
            return self.calls.run(call)
        finally:
            call.line.pop("as_task", None)

    def _with_files(self, call, params, named):
        """Take the files of a call into it, or give the answer that asks for them."""
        if not self._settings.claude_files:
            raise MCPError(INVALID_PARAMS, f"{call.tool} takes no {named[0]} here. Ask "
                                           "make_upload_address for an address, and send the file "
                                           "there.")
        uploads = self._ctx["claude_files"]
        files = announced(call.arguments, named)
        if params.request_state is not None:
            try:
                call.files += uploads.finish(call.user, call.tool, call.arguments,
                                             params.request_state)
            except BadState:
                raise MCPError(INVALID_PARAMS, "This requestState is not good for this call. Make "
                                               "the call again without it.") from None
            return None
        if "upload" not in (declared(params, FILES) or {}):
            raise MCPError(NOT_DECLARED, "This app cannot send files with a call, so the tool did "
                                         "not run. Ask make_upload_address for an address, and send "
                                         "the file there.",
                           {"requiredCapabilities": {"extensions": {FILES: {"upload": {}}}}})
        if isinstance(call.arguments.get("plate"), str):
            self._ctx["claude_plates"].open(call.user, call.arguments["plate"])
        state, addresses = uploads.announce(call.user, call.tool, call.arguments, files)
        return {"resultType": "input_required", "requestState": state, "_meta": {FILES: {"uploads": [
            {"fileId": file, "url": address, "credentials": "omit",
             "headers": {"Content-Type": "application/octet-stream"}}
            for file, address in addresses]}}}

    # Work that is answered later.

    async def _task_get(self, request, params):
        environ = request.request.scope["wsgi_environ"]
        return await self._in_thread(self._task, environ, params.taskId)

    def _task_user(self, environ):
        refused = environ.get(REFUSED)
        if refused is not None:
            raise MCPError(INVALID_PARAMS, claude_connecting.report_of(refused)["message"])
        return environ[FOUND].user

    def _task(self, environ, following):
        self._task_user(environ)
        call = self._call_of(environ, "see_print", {})
        definitions = self._definitions()
        call.definition = next(tool for tool in definitions if tool["name"] == "see_print")
        result = self.calls.take(call, lambda call: self._task_result(call, following))
        if result["resultType"] == "complete" and "status" not in result:
            # Nothing of the print could be read now: Claude asks again at its own interval.
            raise MCPError(INTERNAL_ERROR, result["structuredContent"]["error"]["message"])
        return result

    def _task_result(self, call, following):
        result = self.calls.following(call, following)
        if result is None:
            raise MCPError(INVALID_PARAMS, "PenguinSlicer follows no print of that id for you.")
        return result

    async def _task_update(self, request, params):
        """Nothing is ever asked of Claude while a print is followed, so there is nothing to take."""
        environ = request.request.scope["wsgi_environ"]
        await self._in_thread(self._known, environ, params.taskId)
        return {"resultType": "complete"}

    def _known(self, environ, following):
        if self._ctx["claude_followings"].find(self._task_user(environ), following) is None:
            raise MCPError(INVALID_PARAMS, "PenguinSlicer follows no print of that id for you.")

    async def _task_cancel(self, request, params):
        environ = request.request.scope["wsgi_environ"]

        def cancel():
            self._known(environ, params.taskId)
            self._ctx["claude_followings"].cancel(environ[FOUND].user, params.taskId)

        await self._in_thread(cancel)
        return {"resultType": "complete"}

