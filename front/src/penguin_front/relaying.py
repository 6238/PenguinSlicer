"""Making the relay, from phase 5 (README-details.md, "Running the relay, from phase 5";
contracts/relay-caller.md, "Making the relay" and "What the front server supplies").

The relay is printer delivery's, and runs inside the front server's process. The front
server is handed its package (`relay_package`: an object offering the names the contract's
import lists) and never imports one itself here, so that it is built and tested against a
stand-in until printer delivery's `penguin_delivery_relay` joins it (item 10 of the details'
phase 5 list). Without a package no relay is made, and no path under `/printer/` is served.

`make_relay` makes the one relay of an application with what the front server supplies: the
store over the state bucket (`RelayStore`), the sliced files, the front server's clock, a
`log` function, the relay's secret keys and `RelaySettings(dev=...)`, `dev` being the
development identity and no other field set. With the development identity on and no key
given, the current key is made here, 32 random bytes kept in memory only: a restart then
makes every daemon's token fail, which on one machine is accepted. The running server starts
the relay before it serves and stops it first when asked to stop (`server.py`).
"""

import secrets
import traceback

from .relay_store import RelayStore

#: The bytes of a relay key made at start, when none is given (the development identity on).
MADE_KEY_BYTES = 32


def secret_keys(relay_package, settings):
    """(the relay's `SecretKeys`, whether the current one was made here)."""
    made = settings.relay_key is None
    current = secrets.token_bytes(MADE_KEY_BYTES) if made else settings.relay_key
    return relay_package.SecretKeys(current=current,
                                    previous=settings.relay_key_previous), made


def relay_log(log):
    """The relay's `log(component, event, fields)`: one line of that component through the
    front server's log, which adds `time`, `component` and `event` first, prints it and
    keeps it for the minute's file. It never raises, so no failure of the log reaches the
    relay."""

    def write(component, event, fields):
        try:
            log.write_as(component, event, **dict(fields or {}))
        except Exception:  # noqa: BLE001 - the log never fails the relay
            pass

    return write


class SlicedFilesNotBuilt:
    """The sliced files the relay reads through, until item 7 of the details' phase 5 list
    builds them: each method says so plainly. Only the stand-in relay is made with this, and
    it never calls them."""

    def open(self, user_key, slice):
        raise NotImplementedError("the sliced files for the relay are item 7 of phase 5, "
                                  "not yet built")

    def expiry(self, user_key, slice, *, print_live, last_print_ended_at):
        raise NotImplementedError("the sliced files for the relay are item 7 of phase 5, "
                                  "not yet built")


def make_relay(relay_package, *, settings, bucket, clock, log):
    """(the relay, whether its current key was made at start)."""
    keys, made = secret_keys(relay_package, settings)
    relay = relay_package.Relay(
        store=RelayStore(bucket, relay_package),
        sliced_files=SlicedFilesNotBuilt(),
        clock=clock,
        log=relay_log(log),
        secret_keys=keys,
        settings=relay_package.RelaySettings(dev=settings.dev_identity),
    )
    return relay, made


def stop_relay(relay, log):
    """Stop the relay; a failure of its stop is a line with its trace, and the front
    server's own stop goes on."""
    try:
        relay.stop()
    except Exception as exc:  # noqa: BLE001 - the stop line and the log are still written
        log.write("relay_stop_failed", trace="".join(traceback.format_exception(exc)))
