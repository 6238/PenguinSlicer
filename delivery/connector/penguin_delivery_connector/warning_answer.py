"""A warning answer, the connector's side (contracts/connector-relay.md, "A warning answer, to the
connector"; README-details.md, "The warning answer").

The relay gives a warning answer at each sync, `{"id", "watch", "answer", "print_error",
"mark"}`: a user's answer to the warning a print is paused on. The connector sends the printer
its one message (PrinterLink.answer_warning) at most once for each, and only while the printer's
report, taken again at that moment, shows the very pause it is for. The relay cannot see a pause
that came after its last sync, so that rule is the connector's. An answer that cannot be sent at once is
held, which is its end: the sync names it with the reason, and it is never sent later. Only for want
of a recent report does it wait, for one the connector asks the printer for (run_loop.py,
WARNING_REPORT_WAIT_SECONDS).

One pause takes one message: the connector remembers the pause it last published for until the
printer's report shows that pause left, whatever watch or answer names it.

Which answers this process took and sent is a print_stop.Acted, and that pause, in memory only: a
restarted connector watches the print under another id, which no earlier answer names, and the
relay offers no other answer for a pause whose answer it had handed out.
"""

import re

ABILITY = 'warning_answers'
#: The printer's command for each answer.
COMMANDS = {'try_again': 'resume', 'ignore': 'ignore'}
KEYS = frozenset({'id', 'watch', 'answer', 'print_error', 'mark'})
_ID = re.compile(r'a[0-9a-f]{16}')
_WATCH = re.compile(r'w[0-9a-f]{16}')
_MARK = re.compile(r'[0-9A-F]{9,24}')
_JOB_ID = re.compile(r'[0-9]{1,20}')


def read(value):
    """A warning answer when it has the contract's form, else None."""
    if not isinstance(value, dict) or set(value) != KEYS:
        return None
    error = value['print_error']
    texts = ((_ID, value['id']), (_WATCH, value['watch']), (_MARK, value['mark']))
    if not all(isinstance(text, str) and form.fullmatch(text) for form, text in texts):
        return None
    if not isinstance(value['answer'], str) or value['answer'] not in COMMANDS:
        return None
    if not isinstance(error, int) or isinstance(error, bool) or not 0 < error < 2 ** 32:
        return None
    return dict(value)


def why_held(answer, watch, known, report, stopped_watch, answered=None):
    """The rule, in one place: None when the message may be sent now, else a word for why not
    (`warning_answer_held`'s `why`). `known`: what is known of the printer is whole and fresh;
    `report`: its report now; `stopped_watch`: the watch this process sent a stop under;
    `answered`: the pause it last published an answer for (`pause_of`)."""
    if not known:
        return 'not_known'
    if watch is None or watch.id != answer['watch']:
        return 'another_watch'
    if watch.id == stopped_watch:
        return 'stop_sent'
    if report.get('gcode_state') != 'PAUSE':
        return 'not_paused'
    pause = pause_of(report)
    if pause is None or pause != (answer['print_error'], answer['mark']):
        return 'another_pause'
    return 'already_answered' if pause == answered else None


def pause_of(report):
    """The pause a paused print's report shows, `(print_error, mark)`, or None when it does not say
    both."""
    error, mark = report.get('print_error'), report.get('err')
    if report.get('gcode_state') != 'PAUSE' or not isinstance(error, int) \
            or not isinstance(mark, str) or not _MARK.fullmatch(mark.upper()):
        return None
    return error % 2 ** 32, mark.upper()


def left(report, pause):
    """Does the report show that the printer left this pause? Not when it does not say."""
    state = report.get('gcode_state')
    if not isinstance(state, str) or not state:
        return False
    if state != 'PAUSE':
        return True
    shown = pause_of(report)
    return shown is not None and shown != pause


def job_id(report):
    """The report's `job_id`, which the message carries back; `"0"` when it gives none."""
    found = report.get('job_id')
    return found if isinstance(found, str) and _JOB_ID.fullmatch(found) else '0'
