"""Printer delivery's connector: a plain Python program, started by hand on the connector's
computer, on the printer's network (Windows, macOS or Linux), that takes jobs from the
relay and starts them on one Bambu Lab printer.

A person starts it from `connector.py`, which the front server hands out and which fetches
this package, packed as one wheel, from the same front server at each start (entry.py); the
suites start it with `python -m penguin_delivery_connector`. The relay never imports this
package, and this package never imports the relay; the only thing they share is the HTTP
protocol in relay_client.py.

The connector has no version number. What identifies the code it runs is its code id and
its build time, which its packing writes into the wheel (the relay's connector_files.py):
shown on its start line and by `status`, and sent in its User-Agent,
`penguinslicer-connector/<code id> (built <build time>)`.
"""

import calendar
import time

try:
    # Written into the wheel by its packing, and in no checkout: the code id, the first
    # twelve hexadecimal digits of the SHA-256 of the package's files, and the build time,
    # the commit time in UTC of the last commit that changed them (None when not known).
    from penguin_delivery_connector import _code_of
except ImportError:
    #: Run from the checkout, which holds no packing: no code id, no build time.
    CODE_OF = None
    BUILD_TIME = None
else:
    CODE_OF = _code_of.CODE_OF
    BUILD_TIME = getattr(_code_of, 'BUILD_TIME', None)

#: Not packed: the User-Agent's word where the code id goes, read by the relay as not known.
NOT_PACKED = 'unpacked'


def user_agent(code_of=CODE_OF, build_time=BUILD_TIME):
    """The User-Agent every request carries: the code id and, when known, the build time."""
    agent = f'penguinslicer-connector/{code_of or NOT_PACKED}'
    return f'{agent} (built {build_time})' if code_of and build_time else agent


USER_AGENT = user_agent()


def code_words(code_of=CODE_OF, build_time=BUILD_TIME, *, local=time.localtime):
    """The code the connector runs, as a person reads it on its screen and in its log file:
    "code fd9f31483dc2, built Sat 2026-12-05 14:03 PST", the build time in this computer's
    own time zone (`local` is `time.localtime`'s shape)."""
    if not code_of:
        return 'code not packed, run from a checkout'
    moment = _parsed(build_time)
    if moment is None:
        return f'code {code_of}, build time not known'
    shown = local(moment)
    zone = getattr(shown, 'tm_zone', None) or _offset(getattr(shown, 'tm_gmtoff', None))
    return f'code {code_of}, built {time.strftime("%a %Y-%m-%d %H:%M", shown)} {zone}'


def _parsed(build_time):
    try:
        return calendar.timegm(time.strptime(build_time, '%Y-%m-%dT%H:%M:%SZ'))
    except (TypeError, ValueError):
        return None


def _offset(seconds):
    if not isinstance(seconds, int):
        return 'local time'
    sign = '-' if seconds < 0 else '+'
    minutes = abs(seconds) // 60
    return f'UTC{sign}{minutes // 60:02d}:{minutes % 60:02d}'
