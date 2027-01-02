# Claude and the front server

What passes between Claude and PenguinSlicer's front server: how Claude signs in, the **tools** it can
call, the files it sends and how it follows a print. The protocol is the Model Context Protocol, in
its version 2026-07-28 and the older ones; this contract fixes what is PenguinSlicer's own in it.
Why it is as it is stands in
[the design](../docs/specs/2027-01-01-claude-prints-design.md). How the front server has a tool run is in
[The front server and the plate engine](plate-engine.md), and the page's requests for a user's Claude
connections are in [The wizard and the front server](wizard-front-server.md#claude-connections).

A **Claude sign-in** is what Claude holds after the user presses Connect in Claude: two tokens that reach
nobody. It becomes a **Claude connection**, the link between one user's Claude account and PenguinSlicer,
once Claude gives a tool the user's **connection code**. A user can have several. None of this is offered while `PENGUIN_CLAUDE_USERS` or `PENGUIN_ENGINE` has no value.

## The paths

| Path | What it is |
|---|---|
| `/mcp` | The address for Claude: `POST`. Any other method is `405` |
| `/.well-known/oauth-protected-resource/mcp`, and the same without `/mcp` | [Resource metadata](examples/claude/resource-metadata.json) |
| `/.well-known/oauth-authorization-server` | [Server metadata](examples/claude/server-metadata.json) |
| `/claude/connect` | `GET`: where Claude opens the sign-in. It asks the user nothing |
| `/claude/token` | `POST`: the exchange and the renewal |
| `/claude/files/<secret>` | `PUT` takes one file; `GET` gives a sliced file |

These paths take no cookie and need no wizard's mark. A token is good at `/mcp` and nowhere else.

## Signing in

OAuth 2.1 with PKCE (`S256`), and no client secret.

1. `POST /mcp` with no token, or with one that is not good, is `401` with the header
   `WWW-Authenticate: Bearer resource_metadata="…", scope="print"`.
2. Claude opens `/claude/connect` with `response_type` `code`, `client_id`, `redirect_uri`,
   `code_challenge`, `code_challenge_method` `S256`, `state` and `resource`. Two clients are known,
   each by the address of its published document: `https://claude.ai/oauth/mcp-oauth-client-metadata`
   (Claude) and `https://claude.ai/oauth/claude-code-client-metadata` (Claude Code). The redirect address
   is one that document lists. For Claude Code any port is taken. Another client or address is
   refused on a page of PenguinSlicer's, and the answer goes nowhere.
3. The browser is sent back to the redirect address at once, with `code`, `state` and `iss`. A request
   that the browser marks as anything but a page of its own (a picture, a frame) is refused.
4. `POST /claude/token` with `grant_type` `authorization_code`, `code`, `client_id`, `redirect_uri`,
   `code_verifier` and, when sent, `resource` gives [the two tokens](examples/claude/tokens.json). The
   code is good for 60 seconds. The same exchange repeated within them gives tokens again.
5. `POST /claude/token` with `grant_type` `refresh_token` and `refresh_token` gives the next two.

The sign-in reaches nobody yet. `tools/list` and the introduction are served to it; every tool but
`connect_to_penguinslicer`, and every `tasks/` request, answers `claude.not_connected`.

| | How long it is good |
|---|---|
| Access token | One hour |
| Renewal token | Until it is used; while the sign-in is connected to nobody, for 7 days at most. Used again within 5 minutes, it gives the same step's tokens once more. Used later than that, it ends the sign-in and its Claude connection. So does one that was copied before the sign-in was connected and is used more than an hour after |

A refused exchange or renewal is `400` `{"error"}` with the protocol's word, `invalid_grant` for a code or
token that is not good. When the state bucket does not answer, it is `503`
`{"error": "temporarily_unavailable"}`, and the same token is still good.

## Connecting by a code

`connect_to_penguinslicer` takes `code`, the eight symbols that the wizard shows, in capitals or not, with or
without the hyphen. A code is good for 15 minutes and for one use. The front server runs this tool itself: the
plate engine is never asked, and no line holds what the tool was given.

| What is given | What happens |
|---|---|
| A good code, in a sign-in connected to nobody | Connected to the user who was shown the code |
| The same call again, its answer lost | The same answer, and one Claude connection |
| Another good code of the same user's | The same answer, and the code is used up |
| A good code of another user's | `claude.connected_to_another`; the code is used up, and the first user stays connected |
| Anything else | `claude.bad_code` |

After five wrong codes within ten minutes a sign-in may try none: `claude.too_many_codes` says how many minutes to
wait. Wrong codes are also counted for each address, thirty a minute, and for everybody, sixty a minute. Past either
a wrong code is answered `claude.too_many_codes`, and a right one still connects.

**Only the user it is connected to ends a Claude connection,** in PenguinSlicer
([Claude connections](wizard-front-server.md#claude-connections)); no tool does. The sign-in is then connected
to nobody, and a new connection code connects it again.

## Who a call is for

The user comes from the sign-in of the access token alone. A call reaches the configurations the user's sign-in last
listed, and no other. Three things refuse a call without ending the sign-in, as an ordinary result
with `isError`: the sign-in is connected to nobody (`claude.not_connected`), the user is not let in (`claude.not_let_in`), or Onshape was last asked about the user's
groups 30 days ago or more (`claude.open_penguinslicer`).

An id of a plate, an upload, a slice, a print or a following that is not the user's is answered exactly as
one that does not exist.

## The tools

Their definitions are written in one place, `wizard/engine/tools/`, and `tools/list` gives them as the
engine does, after the front server's own `connect_to_penguinslicer`: title, description, inputs, outputs and
hints. `openWorldHint` is always false. The names are fixed:

| Work | Tools that look (`readOnlyHint` true) | Tools that change |
|---|---|---|
| Connecting | | `connect_to_penguinslicer` |
| A plate | `see_printers`, `see_filaments`, `search_settings`, `see_plate`, `see_faces`, `see_slice` | `make_plate`, `make_upload_address`, `add_parts`, `change_parts`, `arrange_plate`, `choose_settings`, `slice_plate` |
| A print | `see_print_choices`, `take_camera_picture`, `see_print` | `start_print`, `answer_printer_warning`, `stop_print`, `stop_following_print` |
| A configuration | `search_filament_catalog`, `see_configuration_history` | |

**No tool changes a configuration, a printer or a printer connector.** The user does that in the wizard. The
front server refuses such a request made for Claude, whatever asks for it: `acting.ALLOWED` lists the requests
that are let through, each by its method.

`destructiveHint` is true for every tool of the last column that reaches a printer,
and for `add_parts`, which saves a file. It is false for the other tools that change a plate.

### A result

[tool-result.json](examples/claude/tool-result.json): `structuredContent`, the same JSON as text in
`content`, then any pictures as `image` blocks. Common to every tool:

| Field | What it holds |
|---|---|
| `lines` | `[{kind, text, fix?}]`, what the wizard would show. `kind` is `ok`, `note`, `caution` or `problem`; `text` is the wizard's own sentence; `fix` is `{tool, arguments}`, the call that does what the wizard's button does. Where that button changes a configuration or a printer, `text` says where in the wizard the user does it, and there is no `fix` |
| times | ISO 8601 with the offset of the user's time zone |
| a value that is `null` | Not known to PenguinSlicer |

A `fix` holds only ids and values the code knows, never text that people wrote.

### A refusal

[tool-refusal.json](examples/claude/tool-refusal.json): `isError` true and `structuredContent.error`, the
[error report](error-report.md) of whichever component refused, without its `detail`. It may also have
`fix`, as a line has; `found`, the list to choose from; and, for `claude.unexpected`, `incident`, the id
that finds the failure in the log. A refusal leaves the plate as it was. A slice that failed is not a
refusal: `see_slice` answers with the `state` `failed`.

| Code | When |
|---|---|
| `claude.not_found` | An id the user does not have |
| `claude.not_connected` | The sign-in is connected to nobody |
| `claude.bad_code`, `claude.too_many_codes`, `claude.connected_to_another` | [Connecting by a code](#connecting-by-a-code) |
| `claude.not_let_in`, `claude.open_penguinslicer` | [Above](#who-a-call-is-for) |
| `claude.busy` | 30 calls are in hand, or 6 of this user's |
| `claude.took_too_long` | A call was ended after 50 seconds |
| `claude.engine_stopped` | The plate engine ended while it held the call |
| `claude.plate_changed` | Another call changed the plate while this one worked on it. The plate as it is now is beside the error |
| `claude.no_upload` | No file arrived at the upload address, or its hour is over |
| `claude.part_too_heavy` | The work on one part was ended after its time |
| `claude.bad_input` | An input does not fit the tool's `inputSchema` |
| `claude.ambiguous_name`, `claude.no_such_name` | Several things have the name, model or material given, or none has |
| `claude.choose_source` | `start_print` with no filament source named and none preselected |
| `claude.design_unreadable`, `claude.design_too_large`, `claude.design_empty`, `claude.units_needed` | A design file that gives no part |
| `claude.slice_not_current` | `start_print` with a slice that is not of the plate as it is now |
| `claude.cannot_print_now` | The printer cannot take a print: what the page's Send step says while Send is off |
| `claude.print_not_there` | The print named is not the one on the printer now |
| `claude.person_answers_warning` | `answer_printer_warning` with `ignore`, or for a warning that offers no `try_again` |
| `claude.print_not_followed` | The print was not sent from PenguinSlicer |
| `claude.unexpected` | Anything unexpected |

The sentences are in `front/src/penguin_front/errors.py` and `wizard/src/sentences/tool-sentences.js`.
Every other code is the one the page would be answered with.

## Files

**An upload address** is how Claude sends a file. `make_upload_address` gives `upload`, the upload's id,
and `address`. `PUT` the file's bytes there as the body, without a token. The address takes one file, of
at most 7,864,320 bytes, for 30 minutes. A tool then takes the upload by its id, for an hour after the
address was made.

| Status of the `PUT` | When |
|---|---|
| `201` | Stored: [`{stored, bytes, sha256}`](examples/claude/upload-stored.json) |
| `404` | No such address |
| `409` | A file was sent there before |
| `410` | The address is no longer good |
| `413` | The file is too large |

The refusals carry an error report with the code `claude.no_upload`. Nothing in the file is looked at
before a tool takes it.

**A file with the call** is the protocol's extension `io.modelcontextprotocol/files`, offered while
`PENGUIN_CLAUDE_FILES` is `on`. `add_parts` takes one, in an input with `x-mcp-file`. The first call is
answered `input_required` with an address for the file and a `requestState`; the file is sent as above,
and the same call comes again with the state. The file's size and SHA-256 must be those announced.
Claude that does not state the extension is answered with the protocol's error `-32021`.

**A sliced file** is fetched with `GET` from the `download_address` of `see_slice`, for 20 minutes.

## Following a print

`see_print` with `until` `news` answers when the print has ended, when the printer begins to need a
person or needs one for another warning, or when such a need is over.

- To Claude that states `io.modelcontextprotocol/tasks` it answers with [a
  task](examples/claude/task-working.json), whose id is that of the **following**. `tasks/get` asks about it,
  every 30 seconds, for up to seven days. Once there is news the task is `completed`, with the result of
  `see_print`, and stays so. `tasks/cancel` ends the following and never the print.
- To any other the call is held for up to 45 seconds, then answered with the state as it is.

### A printer's warning

Only a person passes over a printer's warning. `answer_printer_warning` takes `try_again` alone. `ignore`, and a
warning that offers no `try_again`, are refused as `claude.person_answers_warning` before any request is made,
and the front server answers `404 front.no_such_request` to an `ignore` asked for Claude. In `see_print`
each of a warning's `answers` has `by`, `claude` or `person`. While a warning waits, `see_print` and
`see_printers` carry `tell_person`, the line that asks Claude to tell the person now and send them to the
printer.

## Who holds this contract

The front server's tests `test_claude_signin.py`, `test_claude_codes.py`, `test_claude_tokens.py`, `test_acting_for.py`, `test_claude_protocol.py`,
`test_claude_files.py` and `test_claude_following.py`, and the fake Claude
`front/tests/claude_standin.py`, which marks each thing it does as seen from the real Claude or only
believed.
