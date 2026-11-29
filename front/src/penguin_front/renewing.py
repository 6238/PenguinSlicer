"""The command that lists the daemons still to be given a new token after the relay's secret
key is replaced (README-details.md, "Running the relay, from phase 5"; the architecture's
"Replacing a secret"; printer delivery's procedure, step 3):

    uv run --project front python -m penguin_front previous-key-daemons

It reads the same settings as `serve` (the two relay keys and the state folder), makes the
relay as `serve` makes it, without starting it, and prints the relay's
`previous_key_daemons()`: each paired daemon whose record still shows the previous key, one
line each. It writes one log line, `previous_key_daemons_listed` (`count`, `previous_key`),
or `previous_key_daemons_unlisted` (`detail`) when the state bucket cannot be read, on
standard error and into the log folder, so that standard output holds the list alone.
Statuses: 0 listed, 1 the state bucket unreadable, 2 a setting refused.
"""

from .buckets import FolderBucket
from .log import Log, line_text, utc_milliseconds
from .relaying import make_relay
from .settings import Settings, SettingError

COMMAND = "penguin_front previous-key-daemons"


def run(*, environ, stdout, stderr, clock, relay_package):
    try:
        settings = Settings.from_environ(environ)
    except SettingError as exc:
        print(line_text({"time": utc_milliseconds(clock.now()), "component": "front",
                         "event": "start_refused", "setting": exc.setting,
                         "detail": str(exc)}), file=stderr, flush=True)
        print(f"{COMMAND}: {exc}", file=stderr, flush=True)
        return 2
    log = Log(clock, stderr, FolderBucket(settings.log_dir, clock))
    relay, _made = make_relay(relay_package, settings=settings,
                              bucket=FolderBucket(settings.state_dir, clock), clock=clock,
                              log=log)
    try:
        return _list(relay, relay_package, settings, log, stdout, stderr)
    finally:
        log.stop()


def _list(relay, relay_package, settings, log, stdout, stderr):
    try:
        daemons = relay.previous_key_daemons()
    except relay_package.StoreUnavailable as exc:
        log.write("previous_key_daemons_unlisted", detail=str(exc))
        print(f"{COMMAND}: the state bucket could not be read, so the daemons could not be "
              f"listed: {exc}", file=stderr, flush=True)
        return 1
    previous = settings.relay_key_previous is not None
    log.write("previous_key_daemons_listed", count=len(daemons), previous_key=previous)
    if not previous:
        print("No previous relay secret key is set (PENGUIN_RELAY_SECRET_KEY_PREVIOUS): no "
              "replacement is under way, so no daemon waits for a new token.", file=stdout)
    elif not daemons:
        print("No daemon is still to be given a new token: every paired daemon uses a token "
              "under the current key, so PENGUIN_RELAY_SECRET_KEY_PREVIOUS can be removed.",
              file=stdout)
    else:
        noun = "daemon" if len(daemons) == 1 else "daemons"
        print(f"{len(daemons)} {noun} still to be given a new token:", file=stdout)
        for daemon in daemons:
            print(f"  group {daemon['group']}  daemon {daemon['daemon']}  printer "
                  f"{daemon['printer_name']}", file=stdout)
        print("Each is given one at its next sync and leaves this list at its next request; "
              "one still listed when the previous key is removed must be paired again.",
              file=stdout)
    stdout.flush()
    return 0
