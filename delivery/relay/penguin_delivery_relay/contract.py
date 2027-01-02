"""The names that pass between the relay and its caller (contracts/relay-caller.md): the
objects of its calls and the exceptions they and the caller's store raise. Nothing here
does any work."""

from dataclasses import dataclass, field
from typing import Callable, Optional

from .deliveries import END_SETTLE_SECONDS, STALE_AFTER_SECONDS


# -- the exceptions -------------------------------------------------------------------------

class UnknownDelivery(LookupError):
    """A delivery job not known, sent by another user than the asker, or of another group
    than the asker's, the three alike. The front server answers `404`
    `front.delivery_unknown`."""


class StoreUnavailable(Exception):
    """A read or a write of the store failed, or a record is of a format the relay does
    not read. A call that raises it has changed nothing."""


class NotFound(LookupError):
    """The store holds no record of that name."""


class ConditionFailed(Exception):
    """A conditional write found its condition false; nothing was written."""


class SlicedFileGone(Exception):
    """The sliced file is no longer kept: its record missing or `expired`, or the file
    itself gone."""


# -- the objects ------------------------------------------------------------------------------

#: The shortest secret key the relay takes, in bytes.
MIN_KEY_BYTES = 32


@dataclass(frozen=True)
class SecretKeys:
    """The relay's secret keys: the current one signs every new token; the previous one is
    still accepted for a week after a replacement. Never shown in a repr."""

    current: bytes = field(repr=False)
    previous: Optional[bytes] = field(default=None, repr=False)


@dataclass(frozen=True)
class Asker:
    """The signed-in user a page's request is made for, and the current group it acts for,
    already checked against the cookie by the front server."""

    user_key: str
    user_name: str
    group: str
    #: By what means the user asked, `claude`; None: on the page.
    via: Optional[str] = None


def person(asker):
    """An asker as a record keeps them: `{"user_key", "name"}`, and `via` when it was not on
    the page, so that a record of the page's stays as a relay of before writes it."""
    return {'user_key': asker.user_key, 'name': asker.user_name,
            **({} if asker.via is None else {'via': asker.via})}


def via_of(found):
    """`{"via": …}` of a person in a record, or `{}`: what an answer showing them gains."""
    via = found.get('via') if isinstance(found, dict) else None
    return {'via': via} if isinstance(via, str) else {}


@dataclass(frozen=True)
class PlateNeeds:
    """What a plate needs of the printer, from the sliced file's summary: the filament's
    material, the nozzle's diameter in millimetres and its flow (`standard`, `high_flow`),
    and the filament profile's id and short name (`GFG99`, `Generic PETG`), and the printer
    type sliced for (`Bambu Lab H2S`, the summary's `printer_model`), and the word of the
    build plate sliced for (`hot_plate`, None meaning Textured PEI); each None when the
    summary does not say it (the last four for every sliced file of before they were
    written)."""

    material: Optional[str]
    nozzle_diameter_mm: Optional[float]
    nozzle_flow: Optional[str]
    filament_id: Optional[str] = None
    filament_profile: Optional[str] = None
    printer_model: Optional[str] = None
    build_plate: Optional[str] = None


@dataclass(frozen=True)
class SlicedFile:
    """What a send hands the relay: the slice job's id, the user key under which the front
    server keeps its sliced file, the sliced file's name, size and SHA-256, the plate's
    one-line description, and what the plate needs (None for a sliced file whose summary
    carries none of it)."""

    slice: str
    user_key: str
    file: str
    size_bytes: int
    sha256: str
    description: str
    needs: Optional[PlateNeeds] = None


@dataclass(frozen=True)
class Answer:
    """What a call hands back for a page: the status, the JSON body and the headers
    (only `Retry-After`, on a `429`)."""

    status: int
    body: dict
    headers: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SliceUse:
    """Whether a delivery job of the group that uses a slice job has not ended, and when
    the latest one that used it ended (seconds since the epoch), None when none has."""

    live: bool
    last_ended_at: Optional[float]


@dataclass(frozen=True)
class RelaySettings:
    """Every figure of the relay's, with its default. The front server sets
    `printer_messages`, and `held_wait_s`, `stale_after_s` and the counts a minute only when
    its settings give them (contracts/relay-caller.md). The connector's requests are taken
    over plain HTTP as well as HTTPS, always."""

    #: The held wait: the longest the relay holds an idle connector's sync that asks to be held
    #: (connector_app.py, README-details.md "How often a connector talks to the relay").
    held_wait_s: float = 55.0
    #: The rate limits, each a count per minute (README-details.md, "Limits on the rate of
    #: requests").
    status_per_minute: int = 120
    progress_per_minute: int = 120
    changes_per_minute: int = 10
    wrong_codes_per_minute: int = 10
    syncs_per_minute: int = 120
    connector_requests_per_minute: int = 60
    offers_per_minute: int = 60
    offers_per_address_per_minute: int = 10
    downloads_per_address_per_minute: int = 30
    #: A connector is online while its last sync is at most this old.
    online_s: float = 120.0
    #: An offer of a pairing code counts as made now while it was last repeated within
    #: this many seconds (the connector repeats it every 6 s).
    offer_fresh_s: float = 90.0
    #: A pairing code is on offer for at most this long after its first offer, however
    #: often it is repeated (the connector makes a new code when it runs out).
    code_life_s: float = 15 * 60.0
    #: A paired-printer record whose token is not collected within this long of the typing
    #: is removed.
    token_collection_s: float = 15 * 60.0
    #: How long a delivery job's record is kept after it ended.
    record_keep_s: float = 24 * 60 * 60.0
    #: How often the relay's own thread does its round (`tick`).
    tick_s: float = 5.0
    #: How often a delivery job's `delivery_progress` line comes from the relay's round
    #: while its sliced file is fetched or uploaded, and while it prints
    #: (contracts/relay-caller.md, "What the front server's Sentry sender reads").
    delivery_transfer_progress_s: float = 60.0
    delivery_print_progress_s: float = 600.0
    #: How long after its start another front server's relay may still write the store (a
    #: deploy: the old front server lives on for the draining time, 45 seconds, after the new
    #: one serves; README-details.md, "Two relays at once"). Until then, and for good once it
    #: has stood down, the relay reads the store before it answers that it does not know a
    #: delivery job, a connector or a pairing; once it is over, a round reads every group it
    #: holds once more.
    overlap_s: float = 120.0
    #: No word from the connector for longer than this while a print runs, and its report is
    #: marked stale (deliveries.STALE_AFTER_SECONDS). Shorter only for a joined run whose
    #: connector syncs a running print more often than its ten seconds.
    stale_after_s: float = STALE_AFTER_SECONDS
    #: A print shown ended other than finished, with no sign of a stop, is held this long
    #: for a cancelling code that comes after the end (deliveries.END_SETTLE_SECONDS). Shorter
    #: only for a joined run.
    end_settle_s: float = END_SETTLE_SECONDS
    #: A health report of level 1 or 2 that has stood this long while no print is going is the
    #: printer notice (README-details.md, "The printer notice"): short prompts, such as one
    #: during a filament change, are hidden. The front server does not set it; the relay's
    #: suite moves the fake clock past it.
    printer_notice_after_s: float = 30.0
    #: A print stop the connector has not said it sent lapses this long after it was asked;
    #: one it sent is not_stopped when the print still goes this long after the sending
    #: (README-details.md, "The print stop"). Shorter only for a joined run.
    print_stop_lapse_s: float = 60.0
    printer_not_stopped_s: float = 30.0
    #: A warning answer the connector has not said it sent lapses this long after it was asked;
    #: one it sent had no effect when the same pause stands this long after the sending
    #: (warning_answers.py). Shorter only for a joined run.
    warning_answer_lapse_s: float = 60.0
    warning_not_answered_s: float = 30.0
    #: A connection change is held in memory for the connector this long after it was
    #: entered, then ends `not_collected`; an ended one is kept, without its values, this long
    #: after it ended (README-details.md, "A connection change"). The front server sets
    #: neither; the relay's suite sets them near zero.
    connection_change_hold_s: float = 600.0
    connection_change_kept_s: float = 3600.0
    #: The longest a page's request for a printer's three values waits for its connector's
    #: answer (printer_values.py), then `504 delivery.values_no_answer`. The front server
    #: does not set it; the relay's suite moves the fake clock past it.
    values_wait_s: float = 15.0
    #: What a program of the connector version served can do, for the word of `adds` (kinds.py):
    #: given a computer's system as a connector reports it, the abilities of the program a
    #: restart would give a connector there, or None when no connector version is served.
    program_abilities: Callable = lambda system: None
    #: Camera pictures (camera_pictures.py): a user's asks a minute; how long one of the page's
    #: fetches waits for a picture being taken; how long an ask waits for its connector (a
    #: connector following a print syncs every 10 s, then has 15 s for the picture); and how
    #: long a picture nobody fetched is held.
    pictures_per_minute: int = 20
    picture_hold_s: float = 10.0
    picture_wait_s: float = 45.0
    picture_kept_s: float = 120.0
    #: Connector telemetry's limits (README-details.md, "Connector telemetry"). A paired connector:
    #: requests a minute (`429` past them), reports kept a minute (the rest sent later) and
    #: reports kept a day (the rest dropped, with one line).
    telemetry_requests_per_minute: int = 12
    telemetry_reports_per_minute: int = 60
    telemetry_reports_per_day: int = 5000
    #: The bytes of printer messages one paired connector may have written in one UTC day,
    #: counted in the relay's memory (printer messages count toward no other limit); past
    #: it they are dropped, with one `telemetry_day_full` line when the day is out.
    telemetry_printer_message_day_bytes: int = 1_073_741_824
    #: Whether the relay takes the printer messages a connector sends. Off, they are
    #: dropped and counted in one `printer_messages_refused` line a minute.
    printer_messages: bool = True
    #: Without a token, for the request's address: requests and reports a minute, reports
    #: a day.
    telemetry_unverified_requests_per_minute: int = 60
    telemetry_unverified_reports_per_minute: int = 30
    telemetry_unverified_reports_per_day: int = 1000
    #: Without a token, for the whole relay: reports a minute and a day.
    telemetry_relay_unverified_reports_per_minute: int = 300
    telemetry_relay_unverified_reports_per_day: int = 10_000
    #: The relay's memory of what it took from requests without a token: at most this many
    #: keys, each forgotten this long after its last request.
    telemetry_unverified_keys: int = 2000
    telemetry_unverified_key_s: float = 3600.0
