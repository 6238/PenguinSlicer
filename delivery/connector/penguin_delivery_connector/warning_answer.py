"""A warning answer, the connector's side (contracts/connector-relay.md, "A warning answer, to the
connector"; README-details.md, "The warning answer").

The relay gives a warning answer at each sync, `{"id", "watch", "answer", "print_error",
"mark"}`: a user's answer to the warning a print is paused on. The connector sends the printer
its one message (PrinterLink.answer_warning) at most once for each, and only while the printer's
report, taken again at that moment, shows the very pause it is for. The relay cannot see a pause
that came after its last sync, so that rule is the connector's.

Which answers this process took and sent is a print_stop.Acted, in memory only: a restarted
connector watches the print under another id, which no earlier answer names.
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


def why_held(answer, watch, known, report, stopped_watch):
    """The rule, in one place: None when the message may be sent now, else a word for why not
    (`warning_answer_held`'s `why`). `known`: what is known of the printer is whole and fresh;
    `report`: its report now; `stopped_watch`: the watch this process sent a stop under."""
    if not known:
        return 'not_known'
    if watch is None or watch.id != answer['watch']:
        return 'another_watch'
    if watch.id == stopped_watch:
        return 'stop_sent'
    if report.get('gcode_state') != 'PAUSE':
        return 'not_paused'
    error, mark = report.get('print_error'), report.get('err')
    if not isinstance(error, int) or error % 2 ** 32 != answer['print_error'] \
            or not isinstance(mark, str) or mark.upper() != answer['mark']:
        return 'another_pause'
    return None


def job_id(report):
    """The report's `job_id`, which the message carries back; `"0"` when it gives none."""
    found = report.get('job_id')
    return found if isinstance(found, str) and _JOB_ID.fullmatch(found) else '0'
