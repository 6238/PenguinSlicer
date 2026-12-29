"""The warnings of a paused print that a user may answer from the page: the three lists, what each
set risks and may be answered with, the relay's words beside them, and the pause a printer's report shows
(docs/specs/2026-12-22-printer-warnings-design.md, "Which warnings"; warning_answers.py)."""

import hashlib
import re

from . import errors
from . import faults
from .printer_reading import PRUSA_MODELS

CAMERA, BED, FAILING = 'camera', 'bed', 'failing'
TRY_AGAIN, IGNORE = 'try_again', 'ignore'
#: `shown_by`: a report that shows no pause on a warning.
OTHER = 'other'

#: Every warning that may be answered from the page, by its key: its set, and when the H2S was seen
#: to go on after `ignore` for it (at its own screen), or None: believed, from the action table
#: Bambu Studio and OrcaSlicer ship for the H2S. A code not here is never answered from the page.
ANSWERABLE = {
    '05008072': (CAMERA, 'Fri 2026-12-18'),
    '05008084': (CAMERA, None),
    '05008085': (CAMERA, None),
    '05008086': (CAMERA, None),
    '05008092': (CAMERA, None),
    '0C008034': (CAMERA, None),
    '05008061': (BED, None),
    '05008062': (BED, 'Fri 2026-12-18'),
    '0500808C': (BED, None),
    '05008051': (BED, None),
    '0500806E': (BED, 'Fri 2026-12-18'),
    '03008003': (FAILING, None),
}

#: What a user may answer a warning of each set with, and the answer the connector is given for it.
#: The H2S makes a camera or plate check again on its command `resume` (the connector's `try_again`)
#: and passes it on `ignore`. For a print it takes for failing Bambu's programs offer to go on or to
#: stop, and going on ("Resume (defects acceptable)") is `resume`: nothing is checked again first, so
#: there is no Try again, and `ignore` goes to the connector as `try_again`. Believed: no such pause
#: was seen.
ANSWERS = {
    CAMERA: {TRY_AGAIN: TRY_AGAIN, IGNORE: IGNORE},
    BED: {TRY_AGAIN: TRY_AGAIN, IGNORE: IGNORE},
    FAILING: {IGNORE: TRY_AGAIN},
}

#: The models whose warnings may be answered from the page, each with its evidence. Every rule that
#: keeps an answer to its one pause rests on the report's `err`, so a model is added only once the
#: log holds, from a printer of that model: status reports that are whole (each with `gcode_state`,
#: `print_error` and `err` together, never `err` a message later), at least two pauses in one
#: print with another `err` at each, and `ignore` taken on a warning of the lists. Every other model
#: keeps the text that sends the user to the printer's screen.
ANSWERABLE_MODELS = {
    'H2S': 'seen Fri 2026-12-18: whole reports, another err at each of its pauses, ignore taken '
           'three times at its own screen',
}

#: What can go wrong when the warning is true: said in the page's question.
RISKS = {
    CAMERA: "The printer's camera checks may miss a problem with this print.",
    BED: 'If something is on the build plate, or the build plate is missing, wrong or out of '
         'place, the print can damage the printer.',
    FAILING: 'If the print is failing, going on wastes filament, and loose plastic can damage the '
             'printer.',
}
#: What to do, beside the printer's own sentence.
TODO = {
    CAMERA: 'Clean or uncover the camera, then press Try again. To print without its checks, '
            'press Ignore and continue.',
    BED: 'Check that the build plate is in place and clear before you answer.',
    FAILING: 'To go on with the print as it is, press Ignore and continue.',
}

_WATCH_ID = re.compile(r'w[0-9a-f]{16}')


def warning_set(key):
    """`camera`, `bed` or `failing` for a key of the lists, else None."""
    row = ANSWERABLE.get(key) if isinstance(key, str) else None
    return row[0] if row else None


def at_the_printer(code, stop_offered, model):
    """The relay's sentence at the printer for a print that waits (`at_the_printer`): for a camera or
    bed warning on a model of ANSWERABLE_MODELS, that it can be ignored there too (on Fri 2026-12-18 a
    resume alone brought the same warning back); and Stop print, when the print can be stopped
    from here. `code` is the fault's, as shown (`0500-8072`) or None; `model` the short form."""
    if model in PRUSA_MODELS:
        return errors.LOOK_AT_THE_PRINTER
    text = errors.AT_THE_PRINTER
    if model in ANSWERABLE_MODELS and isinstance(code, str) \
            and warning_set(code.replace('-', '')) in (CAMERA, BED):
        text += errors.IGNORE_AT_THE_PRINTER
    return text + (errors.STOP_INSTEAD if stop_offered else '')


def shown_by(reading):
    """What a report says of the pause, whoever watches the print: `(print_error, mark)` of the
    pause it shows, OTHER when it shows no pause on a warning, or None when it does not say."""
    if reading is None or reading.main is None:
        return None
    if reading.main != 'PAUSE' or reading.print_error is None:
        return OTHER
    return (reading.print_error, reading.pause_mark) if reading.pause_mark is not None else None


def pause_of(reading, watching, model):
    """The pause a printer's report shows, when it is one that may be answered on this model: `{"id", "code",
    "print_error", "mark", "watch"}`, else None. The id is worked out from the rest, so every
    front server gives the same pause the same id."""
    if model not in ANSWERABLE_MODELS or reading is None or not isinstance(watching, dict) \
            or reading.main != 'PAUSE':
        return None
    watch, error, mark = watching.get('id'), reading.print_error, reading.pause_mark
    if error is None or mark is None or not reading.plain_print \
            or not (isinstance(watch, str) and _WATCH_ID.fullmatch(watch)):
        return None
    key = faults.print_error_key(error)
    if warning_set(key) is None or not mark.endswith(key):
        return None
    made = hashlib.sha256(f'{watch}|{key}|{mark}'.encode('ascii')).hexdigest()[:16]
    return {'id': f'q{made}', 'code': key, 'print_error': error, 'mark': mark, 'watch': watch,
            'job': watching.get('job')}
