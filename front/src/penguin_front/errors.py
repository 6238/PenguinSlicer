"""The front server's own error reports (contracts/error-report.md; the codes and statuses
are those of contracts/wizard-front-server.md, "The front server's error reports").

Each code the front server produces has its status, whether it may be retried unchanged,
and its kind (contracts/error-report.md, "Two kinds of failure"):

- **A failure the user can act on** (`USER`) has its own `message` and `remedy`, which say
  "your CAD program", never "Onshape", since a sentence written on a server cannot know
  whether the page is inside Onshape, and nothing of the inside of the service.
- **A failure of the service** (`SERVICE`) shows every user the same two sentences,
  `SERVICE_MESSAGE` and `SERVICE_REMEDY`. Its own sentence, `own`, which says what went
  wrong, goes to the `detail` only, as its first line, before the evidence; so support reads
  the same words in the log as before, and the log alone tells the codes apart.

A code is added here in the commit that first produces it, with a test that produces it on
purpose (README-details.md, "Error reports").
"""

#: The service's words (contracts/error-report.md, "The service's words"), character for
#: character, for every failure of the service.
SERVICE_MESSAGE = "Something went wrong inside PenguinSlicer."
SERVICE_REMEDY = "Tell PenguinSlicer developers what you were doing when it happened."

USER = "user"
SERVICE = "service"

FRONT_REPORTS = {
    "front.bad_request": {
        "status": 400, "retryable": False, "kind": SERVICE,
        "own": "The server could not read this request.",
    },
    "front.no_such_request": {
        "status": 404, "retryable": False, "kind": SERVICE,
        "own": "The server does not offer this request.",
    },
    "front.unexpected": {
        "status": 500, "retryable": True, "kind": SERVICE,
        "own": "Something unexpected failed inside the front server.",
    },
    "front.not_signed_in": {
        "status": 401, "retryable": False, "kind": USER,
        "message": "You are not signed in to PenguinSlicer in this browser.",
        "remedy": "Sign in again; your parts, layout and settings are kept in this browser.",
    },
    "front.sign_in_refused": {
        # On the failed sign-in page, under "PenguinSlicer could not sign you in with
        # Onshape." (signing_in.py), as the wizard's guide gives it.
        "status": 401, "retryable": False, "kind": USER,
        "message": "You did not allow PenguinSlicer to read your account in your CAD "
                   "program. It reads your name, the companies and classrooms you belong "
                   "to, and your documents, and it never changes anything there.",
        "remedy": "Sign in again, and allow PenguinSlicer when you are asked.",
    },
    "front.sign_in_failed": {
        "status": 401, "retryable": False, "kind": USER,
        "message": "Your sign-in could not be finished.",
        "remedy": "Sign in again.",
    },
    "front.sign_in_limited": {
        # More failed sign-ins in a minute from the client's address, or the whole
        # service's, than the limit (signing_in.py): Onshape is not asked.
        "status": 429, "retryable": True, "kind": USER,
        "message": "Too many sign-ins failed in the last minute.",
        "remedy": "Wait a minute, then sign in again.",
    },
    "front.sign_in_unavailable": {
        # The reduced form: the Onshape app's identifier or secret not given to this front
        # server (signing_in.py); a failure of the service, Onshape never asked.
        "status": 503, "retryable": False, "kind": SERVICE,
        "own": "Signing in with Onshape is not set up on this front server.",
    },
    "front.onshape_unreachable": {
        "status": 503, "retryable": True, "kind": USER,
        "message": "Your CAD program did not answer when PenguinSlicer asked who you are.",
        "remedy": "Wait a moment, then sign in again.",
    },
    "front.not_from_wizard": {
        "status": 403, "retryable": False, "kind": SERVICE,
        "own": "A changing request came without the wizard's mark, or from another site.",
    },
    "front.group_not_allowed": {
        "status": 403, "retryable": False, "kind": USER,
        "message": "That configuration is not one of yours.",
        "remedy": "Reload the page, then try again.",
    },
    "front.configuration_changed": {
        "status": 409, "retryable": False, "kind": USER,
        "message": "The configuration changed before this change was saved, so it was not saved.",
        "remedy": "Reload the configuration and make the change again.",
    },
    "front.configuration_invalid": {
        # A failure of the service: every case a screen can cause is prevented there, so one
        # that still arrives is the service's; the rule and the path go to the detail and
        # `where.path` (configuration.py).
        "status": 422, "retryable": False, "kind": SERVICE,
        "own": "The configuration breaks a rule, so it was not saved.",
    },
    "front.configuration_file_invalid": {
        # A file chosen for Put back from a file: the message names the file
        # (configuration.file_message); this is its frame.
        "status": 422, "retryable": False, "kind": USER,
        "message": "The file is not a PenguinSlicer configuration, so nothing was put back.",
        "remedy": "Choose another file, or put back a save from the History.",
    },
    "front.slice_unreachable": {
        "status": 503, "retryable": True, "kind": SERVICE,
        "own": "The slice service is not answering.",
    },
    "front.state_bucket_unreachable": {
        "status": 503, "retryable": True, "kind": SERVICE,
        "own": "The server could not reach the store where it keeps configurations and "
               "sliced files.",
    },
    "front.sliced_file_too_large": {
        # Never an answer's status: it reaches a page as the `error` of a `failed` report.
        "status": None, "retryable": False, "kind": USER,
        # 50 MB: the limit, 52,428,800 bytes, by the rule for sizes a user reads
        # (contracts/README.md, "Sizes a user reads"), as the slice service's own sentence
        # gives it.
        "message": "This plate's sliced file would be larger than 50 MB.",
        # The slice service's remedy for the same limit, word for word.
        "remedy": "Remove some instances, print them later, and slice again.",
    },
    "front.slice_unknown": {
        "status": 404, "retryable": False, "kind": USER,
        "message": "PenguinSlicer has no record of this slice.",
        "remedy": "Slice the plate again.",
    },
    "front.configuration_save_unknown": {
        # A history entry with no kept document, for Put back or Download
        # (history_routes.py).
        "status": 404, "retryable": False, "kind": USER,
        "message": "That earlier configuration is no longer kept.",
        "remedy": "Choose a newer save from the History.",
    },
    "front.sliced_file_not_ready": {
        "status": 409, "retryable": False, "kind": SERVICE,
        "own": "This plate's sliced file is not ready yet.",
    },
    "front.sliced_file_expired": {
        "status": 410, "retryable": False, "kind": USER,
        # From phase 5 the sentence names both halves of the rule, as
        # contracts/examples/wizard-front/printer-send-expired.json holds it.
        "message": "This plate's slice has expired: a sliced file is kept for two hours "
                   "after its slice ends, or after its last print ends.",
        "remedy": "Slice the plate again.",
    },
    "front.delivery_unknown": {
        # As contracts/examples/wizard-front/printer-delivery-unknown.json holds it.
        "status": 404, "retryable": False, "kind": USER,
        "message": "PenguinSlicer has no record of this print.",
        "remedy": "Look at the printer's status at the top of the panel.",
    },
    "front.too_many_streams": {
        "status": 429, "retryable": True, "kind": USER,
        # From phase 5 a print's stream counts with the slices' toward the four.
        "message": "You are following more slices and prints at once than the server "
                   "allows: four.",
        "remedy": "Close another tab that is slicing or printing, or wait for one of them to "
                  "finish.",
    },
    "front.too_many_reports": {
        # The page drops the report; no user is shown it.
        "status": 429, "retryable": False, "kind": SERVICE,
        "own": "This page sent more reports about itself than the server takes in a minute.",
    },
    "front.too_many_requests": {
        "status": 429, "retryable": True, "kind": USER,
        "message": "This browser sent parts or plates faster than the server takes them.",
        "remedy": "Your work is kept; it is sent again by itself in a moment.",
    },
    "front.sign_in_renewing": {
        # Phase 4: Onshape refused the renewal token of the user's cookie, most often because
        # another answer has just renewed it (token_renewal.py); a quiet retry.
        "status": 503, "retryable": True, "kind": USER,
        "message": "Your sign-in is being renewed.",
        "remedy": "It is tried again by itself in a moment.",
    },
}

#: The Onshape integration's codes, which `POST /api/onshape/parts` answers
#: (contracts/onshape-front-server.md, "The refusals"). Their sentences are the only ones the
#: front server writes that name Onshape, since that request comes only from Onshape's panel.
#: A code with a part's name has `named`, its message with `{name}` in it, used when resolving
#: found a name; `message` is the sentence without one.
ONSHAPE_REPORTS = {
    "onshape.export_failed": {
        "status": 502, "retryable": False, "kind": USER,
        "named": "Onshape could not export {name}, so it was not added.",
        "message": "Onshape could not export the part you clicked, so it was not added.",
        "remedy": "Check in Onshape that it is one closed solid, not a surface and not several "
                  "bodies, and that its Part Studio rebuilds with no red features.",
    },
    "onshape.not_a_solid": {
        "status": 422, "retryable": False, "kind": USER,
        "named": "{name} is not a solid part, so it was not added.",
        "message": "What you clicked is not a solid part, so it was not added.",
        "remedy": "Only a solid part can be printed. Click a solid part in Onshape.",
    },
    "onshape.standard_content": {
        "status": 422, "retryable": False, "kind": USER,
        "named": "{name} is from Onshape's standard content, so it was not added.",
        # The contract gives no sentence without a name: an instance always has one, its id
        # at least; this one is used only were it to have none.
        "message": "What you clicked is from Onshape's standard content, so it was not added.",
        "remedy": "Parts from Onshape's standard content cannot be added. Click a part of your "
                  "own.",
    },
    "onshape.pick_unreadable": {
        "status": 422, "retryable": False, "kind": USER,
        "message": "PenguinSlicer could not tell which part was clicked in Onshape.",
        "remedy": "Click the part again.",
    },
    # Not a failure: the page sends the same pick again, quietly, and is never shown it.
    "onshape.still_reading": {
        "status": 503, "retryable": True, "kind": USER,
        "message": "PenguinSlicer is still reading the part you clicked from Onshape.",
        "remedy": "It is asked for again by itself.",
    },
    "onshape.path_not_followed": {
        "status": 422, "retryable": False, "kind": USER,
        "message": "PenguinSlicer cannot yet read this kind of part in an assembly.",
        "remedy": "Open the part's own Part Studio in Onshape and click the part there.",
    },
    "onshape.part_too_detailed": {
        "status": 413, "retryable": False, "kind": USER,
        "named": "{name} is too detailed to print here: it is larger than 7.5 MB, so it was "
                 "not added.",
        "message": "The part you clicked is too detailed to print here: it is larger than "
                   "7.5 MB, so it was not added.",
        "remedy": "Simplify the part in Onshape, then click it again.",
    },
    "onshape.unreachable": {
        "status": 503, "retryable": True, "kind": USER,
        "named": "Onshape did not answer while exporting {name}.",
        "message": "Onshape did not answer while PenguinSlicer looked up the part you "
                   "clicked.",
        "remedy": "Wait a moment, then click the part again.",
    },
    "onshape.asked_too_often": {
        "status": 429, "retryable": True, "kind": USER,
        "message": "Onshape asked PenguinSlicer to wait.",
        "remedy": "Wait a moment, then try again.",
    },
    "onshape.took_too_long": {
        "status": 504, "retryable": True, "kind": USER,
        "named": "Onshape took too long to export {name}, so it was not added.",
        "message": "Onshape took too long to answer about the part you clicked, so it was "
                   "not added.",
        "remedy": "Click the part again.",
    },
    "onshape.document_not_readable": {
        "status": 403, "retryable": False, "kind": USER,
        "message": "Onshape did not let PenguinSlicer read this document.",
        "remedy": "Check that the document is shared with you in Onshape, then click the part "
                  "again.",
    },
    "onshape.allowance_spent": {
        "status": 503, "retryable": False, "kind": SERVICE,
        "own": "Onshape answered 402: the year's allowance of calls is spent.",
    },
}


#: The codes of Claude's side (docs/specs/2027-01-01-claude-prints-design-details.md, "The
#: codes"): refusals inside a tool's result, which is an HTTP 200, so none has a status but
#: `claude.no_upload`, which the upload address answers too (claude_files.py gives its status).
#: Claude reads them and passes them on, so they are written for a person as every other is. An
#: entry's `cases` are its sentences for a case the code can tell apart, by the case's name.
CLAUDE_REPORTS = {
    "claude.not_found": {
        "status": None, "retryable": False, "kind": USER,
        "message": "PenguinSlicer has nothing of yours with that id.",
        "remedy": "Look at the list again and use an id from it. What was not used for some "
                  "days is no longer kept.",
    },
    "claude.not_connected": {
        "status": None, "retryable": False, "kind": USER,
        "message": "Claude is not connected to anyone's PenguinSlicer.",
        "remedy": "Ask the person to open PenguinSlicer, open Claude in its settings, press Show a "
                  "connection code and tell you the code. Then call connect_to_penguinslicer with it.",
    },
    "claude.bad_code": {
        "status": None, "retryable": False, "kind": USER,
        "message": "This connection code is not good: it was mistyped, used before, or is more than "
                   "15 minutes old.",
        "remedy": "Ask the person for the connection code that PenguinSlicer shows now. Show a "
                  "connection code gives a new one.",
    },
    "claude.too_many_codes": {
        "status": None, "retryable": True, "kind": USER,
        "message": "Too many wrong connection codes were tried.",
        "remedy": "Wait a few minutes, then try again with the connection code that PenguinSlicer "
                  "shows then.",
    },
    "claude.connected_to_another": {
        "status": None, "retryable": False, "kind": USER,
        "message": "Claude is already connected to another person's PenguinSlicer, so this connection "
                   "code was not used for it.",
        "remedy": "The person who is connected now opens Claude in PenguinSlicer's settings and "
                  "presses End. Then a new connection code can connect Claude to somebody else.",
    },
    "claude.not_let_in": {
        "status": None, "retryable": False, "kind": USER,
        "message": "This account cannot use PenguinSlicer through Claude yet.",
        "remedy": "Open PenguinSlicer itself to slice and print.",
    },
    "claude.open_penguinslicer": {
        "status": None, "retryable": False, "kind": USER,
        "message": "PenguinSlicer last checked which configurations are yours more than 30 "
                   "days ago.",
        "remedy": "Open PenguinSlicer once, and sign in if you are asked. Then ask Claude again.",
    },
    "claude.busy": {
        "status": None, "retryable": True, "kind": USER,
        "message": "PenguinSlicer is already doing as many things for Claude as it can at once.",
        "remedy": "Wait a few seconds, then try again.",
    },
    "claude.took_too_long": {
        "status": None, "retryable": True, "kind": USER,
        "message": "PenguinSlicer needed too long for this and gave up.",
        "remedy": "Look at what is there now, then try again if it was not done.",
    },
    "claude.engine_stopped": {
        "status": None, "retryable": True, "kind": USER,
        "message": "PenguinSlicer stopped partway through this. The parts and their layout are "
                   "as they were.",
        "remedy": "Try again in a moment.",
        "cases": {
            "start_print": {
                "message": "PenguinSlicer stopped while it was starting the print.",
                "remedy": "Look with see_printers whether the print started before you start "
                          "it again.",
            },
        },
    },
    "claude.unexpected": {
        "status": None, "retryable": True, "kind": SERVICE,
        "own": "Something unexpected failed while the front server answered Claude.",
    },
    "claude.plate_changed": {
        "status": None, "retryable": True, "kind": USER,
        "message": "The parts or their settings were changed in the meantime.",
        "remedy": "Look at them as they are now, then decide again.",
    },
    "claude.no_upload": {
        "status": None, "retryable": False, "kind": USER,
        "message": "The file did not arrive, or it was sent more than an hour ago.",
        "remedy": "Ask for a new upload address and send the file again.",
        "cases": {
            "already_sent": {
                "message": "A file was already sent to this address.",
                "remedy": "Use the file that was sent, or ask for a new upload address.",
            },
            "address_ended": {
                "message": "This upload address is no longer good.",
                "remedy": "Ask for a new upload address and send the file again.",
            },
            "too_large": {
                "message": "The file is larger than 7.5 MB, the most PenguinSlicer takes.",
                "remedy": "Make the file smaller, then ask for a new upload address.",
            },
            "not_as_announced": {
                "message": "The file that arrived is not the one Claude announced.",
                "remedy": "Send the file again.",
            },
        },
    },
}


def _entry(code):
    for table in (FRONT_REPORTS, CLAUDE_REPORTS):
        if code in table:
            return table[code]
    return ONSHAPE_REPORTS[code]


def sentences(code):
    """The `message` and `remedy` a user reads for `code`: the service's words for a failure
    of the service, the code's own otherwise."""
    entry = _entry(code)
    if entry["kind"] == SERVICE:
        return SERVICE_MESSAGE, SERVICE_REMEDY
    return entry["message"], entry["remedy"]


def claude_report(code, detail, case=None):
    """The error report for a code of Claude's side, in the words of its `case` when given."""
    report = error_report(code, detail)
    if case is not None:
        report.update(_entry(code)["cases"][case])
    return report


def error_report(code, detail, where=None, action=None, message=None, name=None):
    """The error report for `code`, with `detail` for the server log; `message`, when given,
    in place of the code's own sentence, for a report that says what in particular went
    wrong (a failure the user can act on only). A failure of the service carries the
    service's words, and its `detail` begins with the code's own sentence. `name`, for an
    Onshape integration's code: the part's name, put in its named sentence and in
    `where.part`."""
    entry = _entry(code)
    shown, remedy = sentences(code)
    if entry["kind"] == SERVICE:
        if message is not None:
            raise ValueError(f"{code} is a failure of the service: its message is the "
                             "service's words")
        detail = f"{entry['own']}\n{detail}" if detail else entry["own"]
    if name and "named" in entry:
        shown = entry["named"].format(name=name)
        where = {**(where or {}), "part": name}
    report = {"code": code, "message": message or shown}
    if where:
        report["where"] = where
    report["remedy"] = remedy
    if action:
        report["action"] = action
    report["retryable"] = entry["retryable"]
    report["detail"] = detail
    return report


#: The most frames `frames_of` keeps: the innermost, where the failure happened.
FRAMES_KEPT = 50


def frames_of(exc):
    """An exception's fields for a log line (contracts/sentry-events.md): its class's name,
    its message, and its traceback's frames, oldest first, each `{"file", "line",
    "function"}`, at most the innermost `FRAMES_KEPT`. A file is named from its package's
    folder on (`penguin_front/errors.py`), or by its name alone, never by the machine's path
    to it."""
    import traceback

    frames = traceback.extract_tb(exc.__traceback__)[-FRAMES_KEPT:]
    return {"exception_class": type(exc).__name__, "exception_message": str(exc),
            "frames": [{"file": _short_file(frame.filename), "line": frame.lineno or 0,
                        "function": frame.name} for frame in frames]}


def _short_file(path):
    """`path` from the folder after the last `site-packages` or `src` on, or its name."""
    parts = path.replace("\\", "/").split("/")
    for marker in ("site-packages", "src"):
        if marker in parts[:-1]:
            at = len(parts) - 1 - parts[::-1].index(marker)
            return "/".join(parts[at + 1:])
    return parts[-1]


class FrontError(Exception):
    """A failure the front server answers with its own error report. Raised anywhere a
    request is being answered; the application turns it into the answer."""

    def __init__(self, code, detail, where=None, action=None, message=None, headers=None,
                 name=None):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = _entry(code)["status"]
        self.report = error_report(code, detail, where, action, message, name)
        #: Headers the answer carries beside the report, such as `Retry-After`.
        self.headers = dict(headers or {})


class PassedReport(Exception):
    """Another component's error report (`report`, read from `body`), answered byte for byte
    as that component gave it, with its status."""

    def __init__(self, status, body, report, headers=None):
        super().__init__(report["code"])
        self.status = status
        self.body = body
        self.report = report
        #: Headers the answer carries beside the report, such as the relay's `Retry-After`.
        self.headers = dict(headers or {})
