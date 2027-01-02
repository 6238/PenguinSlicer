"""The fake Claude: Claude's side of PenguinSlicer's address, over its own interface
(docs/specs/2027-01-01-claude-prints-design-details.md, "The fake Claude").

It finds the metadata, opens the connecting page and types a connection code there, exchanges and
renews its tokens, lists the tools, calls them, sends a file by either route and follows a print.
`BEHAVIOURS` names what it does as Claude does, each marked SEEN (in the real Claude) or BELIEVED
(from the source beside it). No real Claude has been connected to PenguinSlicer: the first
conversation is the calibration run, read from the lines `claude_tool_call`, `claude_connection` and
`claude_file`, and corrects the marks and the behaviours here.

Each can be made to go wrong as the sources say it may, by the switches of `Claude`.

It imports nothing of the front server's, so that the joined suite plays it against the real one.
"""

import base64
import hashlib
import http.client
import json
import secrets
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlencode, urljoin, urlsplit

SEEN, BELIEVED = "seen", "believed"
AUTHENTICATION = "https://claude.com/docs/connectors/building/authentication.md"
FILES_PAGE = "https://claude.com/docs/connectors/building/files.md"
TASKS_PAGE = "https://code.claude.com/docs/en/mcp.md"
OLDER = "https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning"
CONVERSATION = "a 3D Builds conversation, Fri 2027-01-01"

BEHAVIOURS = {
    "asks without a token and is told by the 401 where to sign in": (BELIEVED, AUTHENTICATION),
    "is known by the address of its metadata document": (BELIEVED, AUTHENTICATION),
    "asks for the scopes print and offline_access, with S256 and the resource": (
        BELIEVED, AUTHENTICATION),
    "refuses an answer whose iss is not the issuer": (BELIEVED, AUTHENTICATION),
    "renews after a 401 and makes the call again": (BELIEVED, AUTHENTICATION),
    "may exchange a code, or renew, twice when an answer is lost": (BELIEVED, AUTHENTICATION),
    "speaks 2026-07-28 with what it can do in every request": (BELIEVED, FILES_PAGE),
    "speaks 2025-11-25, naming neither files nor tasks": (BELIEVED, OLDER),
    "sends the bytes of a design from its workspace to an address": (SEEN, CONVERSATION),
    "its workspace may not reach an address until the person allows the host": (SEEN, CONVERSATION),
    "sends a file named in a call from Anthropic's servers, each at most once": (
        BELIEVED, FILES_PAGE),
    "makes the same call again with requestState once every file was taken": (BELIEVED, FILES_PAGE),
    "makes no second call when a file was not taken": (BELIEVED, FILES_PAGE),
    "may make the first call twice": (BELIEVED, FILES_PAGE),
    "may never read an answer": (BELIEVED, FILES_PAGE),
    "asks after long work at the interval it is given": (BELIEVED, TASKS_PAGE),
}

CLIENT_ID = "https://claude.ai/oauth/mcp-oauth-client-metadata"
CALLBACK = "https://claude.ai/api/mcp/auth_callback"
VERSION, OLD_VERSION = "2026-07-28", "2025-11-25"
FILES, TASKS = "io.modelcontextprotocol/files", "io.modelcontextprotocol/tasks"
REFUSED_BY_WORKSPACE = (403, b"Host not in allowlist: no rule or network setting allows this host")


class RpcError(Exception):
    """The protocol's own error in an answer."""

    def __init__(self, status, error):
        super().__init__(f"{status} {error}")
        self.status, self.code = status, error.get("code")
        self.message, self.data = error.get("message"), error.get("data")


class SignInNeeded(Exception):
    """The connection is no longer good: the person is asked to connect again."""


def over_http(method, url, headers, body):
    """(status, {lower-case header: value}, body) of a request over a real connection."""
    at = urlsplit(url)
    connection = (http.client.HTTPSConnection if at.scheme == "https"
                  else http.client.HTTPConnection)(at.hostname, at.port)
    try:
        connection.request(method, at.path + (f"?{at.query}" if at.query else ""), body, headers)
        answer = connection.getresponse()
        return answer.status, {k.lower(): v for k, v in answer.getheaders()}, answer.read()
    finally:
        connection.close()


def in_process(app):
    """The same of a WSGI application in this process."""
    from werkzeug.test import Client

    def send(method, url, headers, body):
        at = urlsplit(url)
        answer = Client(app).open(at.path, query_string=at.query, method=method, data=body,
                                  headers=headers, base_url=f"{at.scheme}://{at.netloc}")
        try:
            return answer.status_code, {k.lower(): v for k, v in answer.headers}, answer.data
        finally:
            answer.close()

    return send


class _Form(HTMLParser):
    """The one form of a page: its method, where it goes and the names of its fields."""

    def __init__(self, page):
        super().__init__()
        self.forms, self.fields = [], []
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        if tag == "form":
            self.forms.append(dict(attrs))
        elif tag == "input":
            self.fields.append(dict(attrs).get("name"))


def _base64url(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def file_argument(name, data, mime_type="application/octet-stream", id="file-1"):
    """A file as Claude names it in a tool call."""
    return {"id": id, "name": name, "mimeType": mime_type, "size": len(data),
            "digest": {"algorithm": "sha-256", "value": _base64url(hashlib.sha256(data).digest())}}


class Claude:
    """`send` carries a request (`over_http`, or `in_process(app)`); `address` is what the person
    gives Claude, the address with `/mcp`."""

    def __init__(self, send, address, *, version=VERSION, extensions=None, workspace_reaches=True,
                 loses_uploads=False, first_call_twice=False, exchanges_twice=False,
                 renews_twice=False):
        self.send, self.address = send, address
        self.base = address.removesuffix("/mcp")
        self.version = version
        #: What it says it can do: by route 2 a file with a call, and work answered later.
        self.extensions = {FILES: {"upload": {}, "download": {}}, TASKS: {}} \
            if extensions is None else extensions
        self.workspace_reaches, self.loses_uploads = workspace_reaches, loses_uploads
        self.first_call_twice = first_call_twice
        self.exchanges_twice, self.renews_twice = exchanges_twice, renews_twice
        self.tokens = None
        self._server = None
        self._id = 0

    # Connecting.

    def _json(self, url):
        status, headers, body = self.send("GET", url, {"Accept": "application/json"}, None)
        assert status == 200 and headers["content-type"].startswith("application/json"), (url, status)
        return json.loads(body)

    def find(self):
        """Ask without a token, and follow the answer to the server that signs the person in."""
        status, headers, _body = self._post("server/discover", {}, token=None)
        assert status == 401, status
        told = headers["www-authenticate"]
        assert told.startswith("Bearer ")
        resource = self._json(told.split('resource_metadata="', 1)[1].split('"', 1)[0])
        assert resource["resource"] == self.address
        issuer = resource["authorization_servers"][0]
        self._server = self._json(issuer + "/.well-known/oauth-authorization-server")
        assert self._server["issuer"] == issuer
        assert "S256" in self._server["code_challenge_methods_supported"]
        assert self._server["client_id_metadata_document_supported"] is True

    def connect(self, code):
        """Connect as a person does: the connecting page, where they type `code`, then the
        exchange. Gives None, or the page's answer when it did not take the code."""
        self.find()
        verifier, state = _base64url(secrets.token_bytes(48)), secrets.token_urlsafe(16)
        page = self._server["authorization_endpoint"] + "?" + urlencode({
            "response_type": "code", "client_id": CLIENT_ID, "redirect_uri": CALLBACK,
            "code_challenge": _base64url(hashlib.sha256(verifier.encode()).digest()),
            "code_challenge_method": "S256", "state": state, "scope": "print offline_access",
            "resource": self.address})
        status, _headers, body = self.send("GET", page, {}, None)
        assert status == 200, body
        form = _Form(body.decode())
        assert len(form.forms) == 1 and "code" in form.fields, form.fields
        status, headers, body = self.send(
            "POST", urljoin(page, form.forms[0].get("action") or page),
            {"Content-Type": "application/x-www-form-urlencoded", "Origin": self.base},
            urlencode({"code": code}).encode())
        if status != 303:
            return body.decode()
        assert headers["location"].startswith(CALLBACK + "?")
        back = {k: v[0] for k, v in parse_qs(urlsplit(headers["location"]).query).items()}
        assert back["state"] == state and back["iss"] == self._server["issuer"], back.keys()
        form = {"grant_type": "authorization_code", "code": back["code"], "client_id": CLIENT_ID,
                "redirect_uri": CALLBACK, "code_verifier": verifier, "resource": self.address}
        for _ in range(2 if self.exchanges_twice else 1):
            self._tokens(form)
        return None

    def _tokens(self, form):
        status, _headers, body = self.send(
            "POST", self._server["token_endpoint"],
            {"Content-Type": "application/x-www-form-urlencoded"}, urlencode(form).encode())
        answer = json.loads(body)
        if status != 200:
            self.tokens = None
            raise SignInNeeded(answer["error"])
        assert answer["token_type"].lower() == "bearer"
        self.tokens = answer

    def renew(self):
        form = {"grant_type": "refresh_token", "refresh_token": self.tokens["refresh_token"],
                "client_id": CLIENT_ID, "resource": self.address}
        for _ in range(2 if self.renews_twice else 1):
            self._tokens(form)

    # The protocol.

    def _post(self, method, params, token):
        return self.send("POST", self.address, *self._request(method, params, token))

    def _request(self, method, params, token):
        """(the headers, the body) of a request of the protocol's."""
        self._id += 1
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream",
                   "MCP-Protocol-Version": self.version}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        if self.version >= VERSION:
            headers["Mcp-Method"] = method
            named = params.get("name") or params.get("taskId")
            if named:
                headers["Mcp-Name"] = named
            params = {**params, "_meta": {
                "io.modelcontextprotocol/protocolVersion": self.version,
                "io.modelcontextprotocol/clientInfo": {"name": "claude-standin", "version": "1"},
                "io.modelcontextprotocol/clientCapabilities": {"extensions": self.extensions}}}
        return headers, json.dumps({"jsonrpc": "2.0", "id": self._id, "method": method,
                                    "params": params}).encode()

    def leave(self, method, params, until):
        """Send a request over a real connection and close it after `until()`, its answer never
        read."""
        headers, body = self._request(method, params, self.tokens["access_token"])
        at = urlsplit(self.address)
        connection = http.client.HTTPConnection(at.hostname, at.port)
        try:
            connection.request("POST", at.path, body, headers)
            until()
        finally:
            connection.close()

    def ask(self, method, params=None):
        """The result of one request, made again with new tokens after a 401."""
        params = params or {}
        for last in (False, True):
            status, _headers, body = self._post(method, params, self.tokens["access_token"])
            if status != 401:
                break
            if last:
                raise SignInNeeded()
            self.renew()
        answer = json.loads(body)
        if status != 200 or "error" in answer:
            raise RpcError(status, answer.get("error", answer))
        assert answer["id"] == self._id, answer
        return answer["result"]

    def discover(self):
        if self.version < VERSION:
            return self.ask("initialize", {
                "protocolVersion": self.version, "capabilities": {},
                "clientInfo": {"name": "claude-standin", "version": "1"}})
        return self.ask("server/discover")

    def tools(self):
        return {tool["name"]: tool for tool in self.ask("tools/list")["tools"]}

    def call(self, name, arguments=None, files=None):
        """A tool's result. `files` holds the bytes of each file the arguments name, by its id:
        they are sent when the tool asks for them, and the same call is made again."""
        params = {"name": name, "arguments": arguments or {}}
        result = self.ask("tools/call", params)
        if result.get("resultType") != "input_required":
            return result
        if self.first_call_twice:
            result = self.ask("tools/call", params)
        for target in result["_meta"][FILES]["uploads"]:
            assert target["credentials"] == "omit"
            if self.loses_uploads:
                continue
            status, _headers, _body = self.send(
                target.get("method", "PUT"), target["url"], target.get("headers", {}),
                files[target["fileId"]])
            if not 200 <= status < 300:
                raise AssertionError(f"the file was not taken: {status}")
        return self.ask("tools/call", {**params, "requestState": result["requestState"]})

    def send_file(self, address, data):
        """Send a file from the workspace, as `curl -T` does: (status, body)."""
        if not self.workspace_reaches:
            return REFUSED_BY_WORKSPACE
        status, _headers, body = self.send("PUT", address, {}, data)
        return status, body

    def add_file(self, name, data):
        """Route 1: an address, the file sent there, and the upload's id."""
        made = self.call("make_upload_address", {"file_name": name})["structuredContent"]
        status, body = self.send_file(made["address"], data)
        assert status == 201, (status, body)
        assert json.loads(body)["sha256"] == hashlib.sha256(data).hexdigest()
        return made["upload"]

    def follow(self, task, pause):
        """Ask after a task until it is over: `pause(seconds)` is its waiting. Gives the last
        answer."""
        while task["status"] == "working":
            pause(task["pollIntervalMs"] / 1000)
            task = self.ask("tasks/get", {"taskId": task["taskId"]})
        return task
