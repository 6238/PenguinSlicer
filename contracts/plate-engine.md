# The front server and the plate engine

The **plate engine** is the program that runs the wizard's own code for Claude, with no browser
([the design](../docs/specs/2027-01-01-claude-prints-design.md)). The front server starts it beside
itself, in the same container, as `node wizard/engine/main.js`, and the two exchange messages over
the program's standard input and output. This contract fixes those messages. What Claude itself
sends and is answered is in [Claude and the front server](claude.md).

The engine has no network, no environment and no state of its own: whatever a tool call needs
comes with the call or is asked for with a message, and whatever it changed goes back in its answer.

## The form of a message

Each message, in both directions, is:

1. a length of 4 bytes, the most significant first: how many bytes the head has;
2. the **head**, a JSON object in UTF-8, always with `kind`;
3. the **bodies**, one after another with nothing between: the bytes whose lengths the head's
   `bytes` lists, in that order. `bytes` is left out when there are none.

A message may arrive in pieces split anywhere. Spaces and the order of fields in a head mean nothing.

[examples/plate-engine/messages.json](examples/plate-engine/messages.json) holds one message of each
kind and case: `from` is who sends it, `head` the head without its `bytes`, and `bodies` the bodies in
base64. [examples/plate-engine/wire.json](examples/plate-engine/wire.json) holds one message as its
bytes, in base64, beside what it says.

## The messages

| From | `kind` | Fields of the head | Bodies |
|---|---|---|---|
| Engine | `ready` | `tools`, `code` | none |
| Front server | `call` | `call`, `tool`, `input`, `user`, `plate`?, `files`? | one for each of `files` |
| Engine | `request` | `call`, `request`, `method`, `path`, `headers` | the request's body, when it has one |
| Engine | `part` | `call`, `request`, `sha256`, `units` | none |
| Front server | `answer` | `call`, `request`, `status`, `headers` | the answer's body, when it has one |
| Engine | `done` | `call`, `structured`, `pictures`, `plate`?, `wait`?, `error`? | each picture, then each new part |
| Front server | `end` | `call` | none |

A field marked `?` may be left out. Fields a reader does not know are passed over.

### `ready`

The first message, once, when the engine can take calls. `code` names the code that runs: 12
hexadecimal digits over every file of the engine and of the wizard. `tools` lists the tools in the
order Claude is shown them, each:

| Field | What it holds |
|---|---|
| `name`, `title`, `description` | As Claude reads them |
| `readOnly`, `destructive`, `idempotent` | Booleans, which the front server hands on as the protocol's hints |
| `inputSchema`, `outputSchema` | JSON Schema objects. An input that takes a file carries `x-mcp-file` |
| `needsPlate` | `true`: the call works on the plate its input `plate` names. `"new"`: the call makes a plate. `false`: no plate |

### `call`

| Field | What it holds |
|---|---|
| `call` | The front server's number of this call. Every other message of the call repeats it |
| `tool`, `input` | The tool's name, and its input as Claude sent it. The engine checks the input against `inputSchema` |
| `user` | `{id, name, time_zone, configurations}`. `time_zone` is a name such as `America/Los_Angeles`; `configurations` is `[{id, name}]`, those the user's Claude connection reaches now |
| `plate` | The [plate's document](#the-plates-document), for a tool that works on one. Left out for a tool whose call names no plate |
| `files` | `[{name, sha256}]`, the files Claude sent for this call |

Several calls may be in hand at once, of several users. They share nothing but the threads on which geometry runs, of
which one user's calls, known by the `id` of `user`, hold two at most.

### `request` and `part`

While it works on a call the engine asks the front server for what it needs. `request` is a number of
the engine's own, unique within the call; the `answer` repeats it.

- `request` is one request of the wizard's, as [The wizard and the front server](wizard-front-server.md)
  gives it: `path` begins with `/api/` and holds the query, `headers` is an object. The front server
  answers it as it answers the page's, for the user of the call and for nobody else. It makes one
  call's requests one after another. A request that is not among those a tool may make (what reads, and what
  slicing and printing need) is answered as an unknown address is.
- `part` asks for the bytes of a part of the call's plate, by the SHA-256 of its bytes and its units
  (`mm` or `in`). The answer is `200` with the bytes, or an error report with its status.

The engine never asks for a progress stream (a path ending in `/events`). It asks for the latest
progress report instead.

### `done`

The one answer to a call. Nothing more is said of the call after it.

| Field | What it holds |
|---|---|
| `structured` | The result, which fits the tool's `outputSchema`; `null` with `error` |
| `pictures` | One object for each picture, whose bytes are in the bodies: `{mime_type}`, or `{format}` for a printer's own camera picture (`h264` or `jpeg`, [A camera picture](wizard-front-server.md#a-camera-picture)), which the front server makes into an ordinary picture |
| `plate` | `{document, new_parts}`, only when the call changed the plate. `new_parts` is `[{sha256, units}]`, the parts whose bytes the front server does not have yet |
| `wait` | `{for, id, seen}`: the state may move on by itself. `for` is `slice` or `print`, `id` the slice's or the print's id, `seen` its state as this answer has it. The front server waits until the slice has ended or the print has news, then asks for the answer: of a slice with `see_slice`, also where `slice_plate` began it, so that one that failed meanwhile is told and not submitted again; of a print with the same tool |
| `error` | `{code, message, remedy, retryable, fix?, found?}`: the tool refused, and the plate is as it was. An [error report](error-report.md) without its `detail`. `fix` is `{tool, arguments}`, the call that puts it right; `found` is what there is to choose from |

A fault of the engine's own is the `error` `{code: "claude.unexpected", detail}`. The front server
writes `detail` to the log and gives Claude its own words and the incident id.

### `end`

The front server gives a call up: it took longer than 50 seconds, or nobody waits for it. The engine
stops working on it and sends nothing more of it. A `done` already on its way is passed over.

## The plate's document

`{stored, numbers, files}`. The front server keeps it as it came and looks only at
`stored.plate_id`, the plate's id, and, for the list of a user's plates, at the names in
`stored.parts`.

| Field | What it holds |
|---|---|
| `stored` | The plate in the form in which the wizard keeps one in the browser, with its format number (`wizard/src/storage.js`) |
| `numbers` | `{given, next}`: the number of each instance, in the order of `stored.instances`, and the next number to give. A number is never given twice on a plate |
| `files` | `[{sha256, parts, asks_for}]`: the design files added to the plate, the parts each brought, and what each asks for |

## The start and the end

- The engine ends when its standard input ends.
- When it ends by itself, every call it held is answered `claude.engine_stopped`. The front server
  starts it again at once, and after that with the waits of the one retry policy.
- Each line the engine writes to its standard error is a line of the log: a JSON object with `event`,
  or text.

## Who holds this contract

`wizard/engine/messages.js` and `front/src/penguin_front/claude_engine.py` are the two sides.
`wizard/tests/engine/messages.test.js` and `front/tests/test_claude_engine_process.py` hold them to
it, and the joined test `together/tests/test_claude_prints.py` shows that the two programs agree.
