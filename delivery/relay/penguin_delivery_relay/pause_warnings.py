"""The warnings of a paused print that a user may answer from the page: the two lists, what each
set risks, the relay's words beside them, and the pause a printer's report shows
(docs/specs/2026-12-22-printer-warnings-design.md, "Which warnings"; warning_answers.py)."""

import hashlib
import re

from . import errors
from . import faults

CAMERA, BED = 'camera', 'bed'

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
}

#: What can go wrong when the warning is true: said in the page's question.
RISKS = {
    CAMERA: "The printer's camera checks may miss a problem with this print.",
    BED: 'If something is on the build plate, or the build plate is missing, wrong or out of '
         'place, the print can damage the printer.',
}
#: What to do, beside the printer's own sentence.
TODO = {
    CAMERA: 'Clean or uncover the camera, then press Try again. To print without its checks, '
            'press Ignore and continue.',
    BED: 'Take a picture and look at the build plate before you answer.',
}
TODO_NO_PICTURE = ('This warning can be answered here only after a look at the build plate, and '
                   'PenguinSlicer cannot take a picture of it. Answer it on the printer\'s '
                   'screen.')

_WATCH_ID = re.compile(r'w[0-9a-f]{16}')


def warning_set(key):
    """`camera` or `bed` for a key of the lists, else None."""
    row = ANSWERABLE.get(key) if isinstance(key, str) else None
    return row[0] if row else None


def at_the_printer(code, stop_offered):
    """The relay's sentence at the printer for a print that waits (`at_the_printer`): for a warning
    of the lists, that it can be ignored there too (on Fri 2026-12-18 a resume alone brought the
    same warning back); and Stop print, when the print can be stopped from here. `code` is the
    fault's, as shown (`0500-8072`) or None."""
    text = errors.AT_THE_PRINTER
    if isinstance(code, str) and warning_set(code.replace('-', '')) is not None:
        text += errors.IGNORE_AT_THE_PRINTER
    return text + (errors.STOP_INSTEAD if stop_offered else '')


def pause_of(reading, watching):
    """The pause a printer's report shows, when it is one that may be answered: `{"id", "code",
    "print_error", "mark", "watch"}`, else None. The id is worked out from the rest, so every
    front server gives the same pause the same id."""
    if reading is None or not isinstance(watching, dict) or reading.main != 'PAUSE':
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
