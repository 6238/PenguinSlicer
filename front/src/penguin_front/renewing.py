"""The command that lists the connectors still to be given a new token after the relay's secret
key is replaced (README-details.md, "Running the relay, from phase 5"; the architecture's
"Replacing a secret"; printer delivery's procedure, step 3):

    uv run --project front python -m penguin_front previous-key-connectors

It reads the same settings as `serve` (the two relay keys and the state folder), makes the
relay as `serve` makes it, without starting it, and prints the relay's
`previous_key_connectors()`: each paired connector whose record still shows the previous key, one
line each. It writes one log line, `previous_key_connectors_listed` (`count`, `previous_key`),
or `previous_key_connectors_unlisted` (`detail`) when the state bucket cannot be read, on
standard error and into the log folder, so that standard output holds the list alone.
Statuses: 0 listed, 1 the state bucket unreadable, 2 a setting refused.
"""

from . import hosting
from .log import Log, line_text, utc_milliseconds
from .reduced_log import Record
from .relaying import make_relay
from .settings import Settings, SettingError

COMMAND = "penguin_front previous-key-connectors"


def run(*, environ, stdout, stderr, clock, relay_package):
    try:
        settings = Settings.from_environ(environ)
    except SettingError as exc:
        print(line_text({"time": utc_milliseconds(clock.now()), "component": "front",
                         "event": "start_refused", "setting": exc.setting,
                         "detail": str(exc)}), file=stderr, flush=True)
        print(f"{COMMAND}: {exc}", file=stderr, flush=True)
        return 2
    log = Log(clock, stderr, hosting.log_bucket(settings, clock), record=Record(settings.log_in_full))
    relay, _made = make_relay(relay_package, settings=settings,
                              bucket=hosting.state_bucket(settings, clock), clock=clock,
                              log=log)
    try:
        return _list(relay, relay_package, settings, log, stdout, stderr)
    finally:
        log.stop()


def _list(relay, relay_package, settings, log, stdout, stderr):
    try:
        connectors = relay.previous_key_connectors()
    except relay_package.StoreUnavailable as exc:
        log.write("previous_key_connectors_unlisted", detail=str(exc))
        print(f"{COMMAND}: the state bucket could not be read, so the connectors could not be "
              f"listed: {exc}", file=stderr, flush=True)
        return 1
    previous = settings.relay_key_previous is not None
    log.write("previous_key_connectors_listed", count=len(connectors), previous_key=previous)
    if not previous:
        print("No previous relay secret key is set (PENGUIN_RELAY_SECRET_KEY_PREVIOUS): no "
              "replacement is under way, so no connector waits for a new token.", file=stdout)
    elif not connectors:
        print("No connector is still to be given a new token: every paired connector uses a token "
              "under the current key, so PENGUIN_RELAY_SECRET_KEY_PREVIOUS can be removed.",
              file=stdout)
    else:
        noun = "connector" if len(connectors) == 1 else "connectors"
        print(f"{len(connectors)} {noun} still to be given a new token:", file=stdout)
        for connector in connectors:
            print(_listed(connector), file=stdout)
        print("Each is given one at its next sync and leaves this list at its next request; "
              "one still listed when the previous key is removed must be paired again.",
              file=stdout)
    stdout.flush()
    return 0


def _listed(connector):
    """A listed connector's line: with the printer connector record's own `name` (several
    printers), or, from a relay that still reads the paired-printer records, the paired
    printer's `printer_name`."""
    if "name" in connector:
        return (f"  Onshape group {connector['group']}  printer connector "
                f"{connector['connector']}  named {connector['name']}")
    return (f"  group {connector['group']}  connector {connector['connector']}  printer "
            f"{connector['printer_name']}")
