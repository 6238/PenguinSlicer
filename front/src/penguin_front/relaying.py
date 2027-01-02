"""Making the relay, from phase 5 (README-details.md, "Running the relay, from phase 5";
contracts/relay-caller.md, "Making the relay" and "What the front server supplies").

The relay is printer delivery's, and runs inside the front server's process. The front
server is handed its package (`relay_package`: an object offering the names the contract's
import lists) and never imports one itself here, so that it is built and tested against a
stand-in until printer delivery's `penguin_delivery_relay` joins it (item 10 of the details'
phase 5 list). Without a package no relay is made, and no path under `/printer/` is served.

`make_relay` makes the one relay of an application with what the front server supplies: the
store over the state bucket (`RelayStore`), the sliced files, the front server's clock, a
`log` function, the relay's secret keys and `RelaySettings(printer_messages=...)`, from the
setting `PENGUIN_PRINTER_MESSAGES`, with `program_abilities` when a connector version is
served, and with `held_wait_s` and `stale_after_s`
(`relay_intervals`) and the counts a minute (`relay_rate_limits`) only when the settings
give them, and no other field set. With the development identity on and no key
given, the current key is made here, 32 random bytes kept in memory only: a restart then
makes every connector's token fail, which on one machine is accepted. The running server starts
the relay before it serves and stops it first when asked to stop (`server.py`).
"""

import re
import base64
import secrets
import traceback

from . import sliced
from .buckets import BadName, BucketUnavailable, NotFound
from .keeping import Use
from .configuration_history import record_printers
from .log import WITHHELD, as_text, jsonable
from .records import UnreadableRecord, read_record
from .relay_store import RelayStore
from .settings import SettingError

#: The form of a slice job's id (as `asking` reads one).
_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")

#: The bytes of a relay key made at start, when none is given (the development identity on).
MADE_KEY_BYTES = 32


def secret_keys(relay_package, settings):
    """(the relay's `SecretKeys`, whether the current one was made here)."""
    made = settings.relay_key is None
    current = secrets.token_bytes(MADE_KEY_BYTES) if made else settings.relay_key
    return relay_package.SecretKeys(current=current,
                                    previous=settings.relay_key_previous), made


#: The components the relay writes as (contracts/relay-caller.md, "The log"): its own lines,
#: and the connectors' telemetry it accepts.
RELAY_COMPONENTS = ("relay", "connector")
#: The names of fields only a secret could fill, in any case: the contract says no line
#: holds a pairing code, a token, a download address, a secret key, the printer's access
#: code or a whole serial number (several printers' details, "The front server's log"). A
#: field of one of these names, at any depth, is written as `WITHHELD`.
WITHHELD_NAMES = frozenset({"token", "access_code", "pairing_code", "secret_key", "download",
                            "authorization", "cookie", "username", "password", "serial"})
#: The name of an addition's or a fetch's three values (`{"serial", "address", "access_code"}`,
#: a Prusa's `{"address", "username", "password"}`): a field of this name holding an object, at
#: any depth, is written as
#: `WITHHELD` whole, since `address` is withheld by no name of its own. A list under the name
#: (the relay's `connection_change` line names which values changed, `["access_code"]`) is
#: written as it is.
VALUES_NAME = "values"
#: The words a connection change's or an addition's result is (contracts/relay-caller.md, "The
#: log"; several printers' details, "The front server's log"): the relay's `connection_change`
#: lines name each value by its name, `{"access_code": "rejected"}`, so a value under one of
#: `RESULT_NAMES` that is one of these words is the result, never the access code, the username
#: or the password, and is written as it is. Any other value under those names is withheld as
#: before.
RESULT_WORDS = frozenset({"applied", "rejected", "pending", "address_silent",
                          "address_other_serial", "not_this_printer", "taken",
                          # an addition's results, from several printers
                          "already_added", "not_accepting", "not_added", "removed",
                          # a Prusa's
                          "not_prusalink", "other_model", "printer_not_told",
                          "prusalink_too_old"})
RESULT_NAMES = frozenset({"access_code", "username", "password"})
#: The connector's line of one printer message (PR-3): kept for the file and not printed.
PRINTER_MESSAGE = "printer_message"
#: The connector's telemetry events whose lines are printed as well as kept (several printers'
#: details, "The front server's log"): those whose every field is a fixed word, a number, an
#: id or a text that cannot hold a printer's IP address or serial number. Every other event
#: of the connector (the printer's messages, `printer_connecting`, `printer_probe`,
#: `printer_followed` and `printer_follow_refused`, which name IP addresses, a note with its
#: own fields, the certificate's line, and every event carrying a free text from the
#: connector's computer: an exception's detail, message or trace, which may hold either) is
#: written to the log files only, never to the service's own output, which Railway keeps
#: beyond the owner's control. A list of those printed, so that an event the relay comes to
#: accept later is kept off the output until it is named here.
PRINTED_CONNECTOR_EVENTS = frozenset({
    "connector_started", "connector_stopping", "connector_unpaired", "pairing_offered",
    "printer_connected", "printer_reconnected", "computer_slept", "connector_late",
    "reports_dropped", "printer_messages_dropped", "printer_report_cut", "job_received",
    "fetch_done", "upload_done", "gate_answered", "start_sent", "first_status_after_start",
    "job_ended", "print_stop_sent", "print_stop_held", "warning_answer_sent",
    "warning_answer_held", "connection_change"})
#: The only name withheld inside a printer message's `message` (the plan's decision 16): a
#: printer's field named `download` or `token` is not the relay's secret, and a changed
#: message would be false evidence of what the printer sent.
PRINTER_MESSAGE_WITHHELD = frozenset({"access_code"})
#: The place of a printer message's `message` while the rest of its line is withheld.
_HELD = object()


#: The fields the front server adds to a line of the relay's: a field of the relay's of
#: either name is not written, so that each means only what the front server says.
FRONT_FIELDS = ("component_named", "withheld")


def relay_log(log, keys=()):
    """The relay's `log(component, event, fields)`: one line of that component through the
    front server's log, which adds `time`, `component` and `event` first, prints it and
    keeps it for the minute's file, as for the front server's own lines.

    - A component other than `relay` and `connector` is written as `relay`, with the name it
      gave in `component_named`, so that no line of the relay's passes for the front
      server's, the slice service's or the page's.
    - Fields of any form write one line: the line is first made what the log would write
      (`log.jsonable`: keys and values that are not text are their text, a container met
      again inside itself or past `MAX_DEPTH` is the log's note); fields that are not a
      mapping, or whose items cannot be read, are the field `fields_unreadable` naming
      their type. Fields named `component_named` or `withheld` are not written
      (`FRONT_FIELDS`).
    - Then, in every text the line holds (its event, `component_named`, every field's name
      at any depth and every text value, the text of any other value included), the relay's
      secret keys (`keys`, in each of the texts `key_texts` gives: hexadecimal in either
      case, base64 and url-safe base64, and the text of the bytes themselves) are written
      as `WITHHELD`, and so is the value of a field whose name is one of `WITHHELD_NAMES`,
      at any depth; the line's `withheld` names where (`event`, `component_named`,
      `a.b.0.c`). A name that withholding makes another field's takes the suffix ` 2`
      (` 3`, ...). A secret of another form (a token under another name, or inside a
      sentence) is not recognised.
    - A connector's `printer_message` line (PR-3) is kept for the minute's file and not
      printed. Inside its `message` only the value of a key named `access_code` (in any
      case, at any depth) is withheld; every other key and value is written as the
      connector sent it, and no key is renamed. The rest of the line is withheld as above.
    - A field named `values` holding an object (an addition's or a fetch's three values) is
      written as `WITHHELD` whole, at any depth.
    - A connector's line of an event not in `PRINTED_CONNECTOR_EVENTS` is kept for the
      minute's file and not printed, as a printer message is.

    It never raises, so no failure of the log reaches the relay, and it never calls the
    relay."""
    forms = [form for key in keys if key for form in key_texts(key)]

    def write(component, event, fields):
        try:
            own = isinstance(component, str) and component in RELAY_COMPONENTS
            # `jsonable` keeps a number a number; an event is always text.
            line = {"event": event if isinstance(event, str) else as_text(event)}
            if not own:
                line["component_named"] = component if component is None else \
                    as_text(component)
            line.update((key, value) for key, value in _items(fields).items()
                        if key not in line and key not in FRONT_FIELDS)
            withheld = []
            message = own and component == "connector" and line["event"] == PRINTER_MESSAGE
            line = jsonable(line)
            sent = line.get("message") if message else None
            if sent is not None:
                line["message"] = _HELD  # its place kept, and withheld by its own rule
            line = _withhold(line, forms, "", withheld)
            if sent is not None:
                line["message"] = _withhold(sent, (), "message", withheld,
                                            names=PRINTER_MESSAGE_WITHHELD)
            if withheld:
                line["withheld"] = withheld
            event = line.pop("event")
            printed = not message and (component != "connector"
                                       or event in PRINTED_CONNECTOR_EVENTS)
            log.write_as(component if own else "relay", event, printed, **line)
        except Exception:  # noqa: BLE001 - the log never fails the relay
            pass

    return write


def _items(fields):
    """`fields` as a dict of text keys, or the note of what could not be read."""
    if fields is None:
        return {}
    try:
        return {key if isinstance(key, str) else as_text(key): value
                for key, value in fields.items()}
    except Exception:  # noqa: BLE001 - fields of any form still write a line
        return {"fields_unreadable": type(fields).__name__}


def key_texts(key):
    """The texts a secret key's bytes are written as, longest first, so that a longer form
    is withheld whole: its hexadecimal in either case, its standard and url-safe base64
    with their padding and without, and the text Python gives its bytes between the quotes
    (what `str` of the bytes, or of a `bytearray` of them, holds), which is what the log
    writes for bytes handed over as they are."""
    standard = base64.b64encode(key).decode()
    url_safe = base64.urlsafe_b64encode(key).decode()
    forms = {key.hex(), key.hex().upper(), standard, standard.rstrip("="), url_safe,
             url_safe.rstrip("="), repr(bytes(key))[2:-1]}
    return sorted(forms, key=len, reverse=True)


def _cleaned(text, forms):
    for form in forms:
        text = text.replace(form, WITHHELD)
    return text


def _withhold(value, forms, where, withheld, names=WITHHELD_NAMES):
    """`value`, as `jsonable` made it (text, numbers, objects of text keys and lists, a tree
    no deeper than `MAX_DEPTH`), with every secret in it withheld (each of `forms` in any
    text, the value of a key whose name in lower case is one of `names`), noting where in
    `withheld`."""
    if isinstance(value, str):
        cleaned = _cleaned(value, forms)
        if cleaned != value:
            withheld.append(where)
        return cleaned
    if isinstance(value, list):
        return [_withhold(item, forms, f"{where}.{n}", withheld, names)
                for n, item in enumerate(value)]
    if not isinstance(value, dict):
        return value
    out = {}
    # A name that withholding changes may come out as another field's: it then takes the
    # first free name of `<name> 2`, `<name> 3`, ..., and no field's own name moves.
    taken = {key for key in value if _cleaned(key, forms) == key}
    for key, item in value.items():
        name = _cleaned(key, forms)
        if name != key:
            base, n = name, 2
            while name in taken:
                name, n = f"{base} {n}", n + 1
            taken.add(name)
        path = f"{where}.{name}" if where else name
        if name != key:
            withheld.append(path)
        # A connection change's result word, under `results` only.
        result = (names is WITHHELD_NAMES and name.lower() in RESULT_NAMES
                  and where.rsplit(".", 1)[-1] == "results"
                  and (item is None or (isinstance(item, str) and item in RESULT_WORDS)))
        three_values = names is WITHHELD_NAMES and name.lower() == VALUES_NAME and \
            isinstance(item, dict)
        if (name.lower() in names and not result) or three_values:
            out[name] = WITHHELD
            withheld.append(path)
        else:
            out[name] = _withhold(item, forms, path, withheld, names)
    return out


class SlicedFiles:
    """The sliced files the relay reads through (contracts/relay-caller.md, "The sliced
    files"), over the state bucket. Neither method calls the relay.

    - `open(user_key, slice)`: the sliced file of that user's slice job, read from the state
      bucket in pieces of at most `CHUNK_BYTES` (1 MB) and never held whole. It refuses
      (`SlicedFileGone`) only a sliced file already removed: no record, a record not
      `stored` (`expired`, or one that never had a file), or the file gone. It never applies
      the two-hour rule, since the relay opens a sliced file only for a delivery job that
      has not ended, which the rule always keeps. Closing the reader writes the line
      `sliced_file_served` (`to` `connector`).
    - `expiry(user_key, slice, *, print_live, last_print_ended_at)`: the delivery job's
      final report's `sliced_file_kept`, `{"slice", "expires_at", "expires_in_s"}`, reckoned
      now from the record and the two arguments alone; `null` times while `print_live`;
      None once the sliced file is no longer kept (due, or its record not `stored`).

    A state bucket that does not answer, or a record of a format this front server does not
    read, is the relay's `StoreUnavailable`."""

    def __init__(self, bucket, clock, relay_package, log):
        self._bucket = bucket
        self._clock = clock
        self._relay = relay_package
        self._log = log

    def _record(self, user_key, slice_id):
        """The slice job's record, or None when it has none (or no record could be named
        so); `StoreUnavailable` when the state bucket or the record's format fails."""
        try:
            sliced.check_user_key(user_key)
            if not isinstance(slice_id, str) or not _ID.fullmatch(slice_id):
                return None
            record, _marker = read_record(self._bucket, sliced.record_name(user_key, slice_id),
                                          sliced.KIND, self._log)
        except (BadName, NotFound):
            return None
        except (BucketUnavailable, UnreadableRecord) as exc:
            raise self._relay.StoreUnavailable(str(exc)) from None
        return record

    def open(self, user_key, slice):  # noqa: A002 - the contract's name
        record = self._record(user_key, slice)
        if record is None or record.get("state") != "stored":
            raise self._relay.SlicedFileGone(
                f"slice {str(slice)[:64]!r}: " + ("no record" if record is None else
                                                  f"its record is {record.get('state')!r}"))
        try:
            stored = self._bucket.open(sliced.file_name(user_key, slice))
        except NotFound:
            raise self._relay.SlicedFileGone(f"slice {slice}: its sliced file is gone") \
                from None
        except BucketUnavailable as exc:
            raise self._relay.StoreUnavailable(str(exc)) from None
        return _Reader(stored, self._log, user_key, record)

    def expiry(self, user_key, slice, *, print_live, last_print_ended_at):  # noqa: A002
        record = self._record(user_key, slice)
        if record is None or record.get("state") != "stored":
            return None
        use = Use(live=bool(print_live), last_ended_at=last_print_ended_at)
        moment = sliced.expires(record, use)
        now = self._clock.now()
        if moment is not None and now >= moment:
            return None
        return {"slice": slice, "expires_at": None if moment is None else sliced.utc(moment),
                "expires_in_s": None if moment is None else int(moment - now)}


class _Reader:
    """A sliced file opened for the connector's fetch: `size_bytes`, `chunks()`, `close()`."""

    def __init__(self, stored, log, user_key, record):
        self._stored = stored
        self._log = log
        self._user_key = user_key
        self._record = record
        self.size_bytes = stored.size
        self._sent = 0
        self._closed = False

    def chunks(self):
        for piece in self._stored.chunks():
            self._sent += len(piece)
            yield piece

    def close(self):
        if self._closed:
            return
        self._closed = True
        self._stored.close()
        self._log.write("sliced_file_served", user_key=self._user_key,
                        group=self._record.get("group"), slice=self._record.get("slice"),
                        to="connector", size_bytes=self.size_bytes, sent_bytes=self._sent,
                        whole=self._sent == self.size_bytes)

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        self.close()


def history_writer(bucket, log):
    """The relay's `history` callable (contracts/relay-caller.md, "The history callable"):
    `history(group, user, entry, lines) -> bool`, writing one printer entry of the Onshape
    group's history with `configuration_history.record_printers`, the relay's `user`
    (`{"user_key", "name"}`) given as the history's (`{"id", "name"}`).

    - True once the entry is written, and for a repeat of an entry already written, which
      writes nothing.
    - False when the state bucket does not answer (or the write fails in any other way that
      may pass), with no line: the relay keeps the entry due and calls again at its next
      tick, and the bucket's failure is said by every other part of the front server.
    - For a call of another shape (`ValueError`: an entry id, a user or a line the history
      does not take), the line `configuration_history_failed` with `step` `printers`, and
      True: such an entry can never be written, and calling again at every tick would only
      write the line again. It never raises."""

    def history(group, user, entry, lines):
        try:
            if not (isinstance(user, dict) and set(user) - {"via"} == {"user_key", "name"}):
                raise ValueError("the relay's user is {user_key, name} and perhaps via, "
                                 "nothing else")
            record_printers(bucket, log, group=group,
                            user={"id": user["user_key"], "name": user["name"],
                                  **({"via": user["via"]} if "via" in user else {})},
                            entry=entry, lines=lines)
        except ValueError as exc:
            from .errors import frames_of

            log.write("configuration_history_failed", group=group,
                      entry=entry if isinstance(entry, str) else None,
                      user_key=user.get("user_key") if isinstance(user, dict) else None,
                      step="printers", **frames_of(exc))
            return True
        except Exception:  # noqa: BLE001 - the relay keeps the entry due and calls again
            return False
        return True

    return history


def make_relay(relay_package, *, settings, bucket, clock, log, versions=None):
    """(the relay, whether its current key was made at start). The relay is given the history
    writer (`history_writer`) as its `history`, and what a restart would give a printer connector
    from `versions`, the one of the connector version offered (None: none is known)."""
    keys, made = secret_keys(relay_package, settings)
    relay = relay_package.Relay(
        store=RelayStore(bucket, relay_package),
        sliced_files=SlicedFiles(bucket, clock, relay_package, log),
        clock=clock,
        log=relay_log(log, keys=(keys.current, keys.previous)),
        history=history_writer(bucket, log),
        secret_keys=keys,
        settings=relay_package.RelaySettings(
            printer_messages=settings.printer_messages,
            **({"program_abilities": versions.abilities_on} if versions else {}),
            **relay_intervals(settings), **relay_rate_limits(relay_package, settings)),
    )
    return relay, made


def relay_rate_limits(relay_package, settings):
    """The relay's counts a minute the front server's settings raise
    (PENGUIN_RELAY_RATE_LIMITS); a name the relay's settings do not hold stops the start."""
    known = set(getattr(relay_package.RelaySettings, "__dataclass_fields__", ()))
    unknown = sorted(set(settings.relay_rate_limits) - known)
    if unknown:
        raise SettingError("PENGUIN_RELAY_RATE_LIMITS",
                           f"the relay has no count a minute named {', '.join(unknown)}")
    return dict(settings.relay_rate_limits)


def relay_intervals(settings):
    """The relay's intervals the front server's settings give (PENGUIN_RELAY_HELD_WAIT_S,
    PENGUIN_RELAY_STALE_AFTER_S); an interval not given is left at the relay's default."""
    given = {"held_wait_s": settings.relay_held_wait_s,
             "stale_after_s": settings.relay_stale_after_s}
    return {name: value for name, value in given.items() if value is not None}


def stop_relay(relay, log):
    """Stop the relay; a failure of its stop is a line with its trace, and the front
    server's own stop goes on."""
    try:
        relay.stop()
    except Exception as exc:  # noqa: BLE001 - the stop line and the log are still written
        from .errors import frames_of

        log.write("relay_stop_failed", trace="".join(traceback.format_exception(exc)),
                  **frames_of(exc))
