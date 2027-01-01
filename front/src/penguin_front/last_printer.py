"""The printer a user last sent to, from any page (README-details.md, "The printer a user last
sent to"; contracts/wizard-front-server.md, "Choosing a printer").

One record for each user in the state bucket, `last-printer/<user id>.json`, holding the
printer's id and when it was sent to. It is written once the relay accepted a send and read for
each `GET /api/me`. Neither ever fails its request: a write that fails is the line
`last_printer_unwritten`, and a record that cannot be read answers no printer, with the line
`last_printer_unread` when the state bucket did not answer.
"""

from . import sliced
from .buckets import BucketUnavailable, NotFound
from .records import UnreadableRecord, read_record, write_record

KIND = "last_printer"


def _name(user_key):
    return f"last-printer/{user_key}.json"


def last_printer(ctx, user_key):
    """The id of the printer the user last sent to, or None."""
    try:
        record, _marker = read_record(ctx["state_bucket"], _name(user_key), KIND, ctx["log"])
    except (NotFound, UnreadableRecord):
        return None
    except BucketUnavailable as exc:
        ctx["log"].write("last_printer_unread", user_key=user_key, why=str(exc))
        return None
    printer = record.get("printer")
    return printer if isinstance(printer, str) else None


def note_sent(ctx, user_key, printer):
    """The user's accepted send went to `printer`."""
    try:
        write_record(ctx["state_bucket"], _name(user_key), KIND,
                     {"printer": printer, "at": sliced.utc(ctx["clock"].now())})
    except BucketUnavailable as exc:
        ctx["log"].write("last_printer_unwritten", user_key=user_key, printer=printer,
                         why=str(exc))
