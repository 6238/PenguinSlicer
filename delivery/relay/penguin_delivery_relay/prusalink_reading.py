"""PrusaLink's report as the relay reads it (contracts/connector-relay.md, "Prusa
printers", `printer_report`): the answers of `GET /api/v1/status` and `GET /api/v1/job`, read by
one table into the same `Reading` as a Bambu Lab printer's.

Every row is read in PrusaLink's source (tag 0.8.1; `buddy`: the one in a printer's own firmware,
Prusa-Firmware-Buddy 9.2.0) or believed; none was seen from a printer. A
state that corrects a row changes the table, never the code below.
"""

from typing import NamedTuple, Optional

from . import printer_reading as pr


class State(NamedTuple):
    """What one word of `printer.state` says: the main state the relay's rules know, whether the
    print waits for a person, and the row's mark."""
    main: str
    waiting: bool
    mark: str


#: `printer.state`, by the word.
STATES = {
    'IDLE': State('IDLE', False, 'read: printer_adapter/state_manager.py:688'),
    'READY': State('IDLE', False, 'read: printer_adapter/state_manager.py:688'),
    'BUSY': State('IDLE', False, 'read: PrusaLink itself starts a print in BUSY'),
    'PRINTING': State('RUNNING', False, 'read: heating before a print is PRINTING too'),
    'PAUSED': State('PAUSE', True, 'read: printer_adapter/state_manager.py:688'),
    'ATTENTION': State('PAUSE', True, 'read: printer_adapter/state_manager.py:507, :757'),
    'FINISHED': State('FINISH', False, 'read: held 11 s, const.py:100; buddy: until its screen is left'),
    'STOPPED': State('FAILED', False, 'read: held 11 s, const.py:100; buddy: until its screen is left'),
    'ERROR': State('FAILED', False, 'read: conditions.py:47, :79'),
}
#: ATTENTION with no job: a question on the printer's screen, and no print waits for it.
ATTENTION_WITHOUT_A_JOB = State('IDLE', False, 'read: printer_adapter/state_manager.py:757')
#: The word of a print stopped, at the printer or through PrusaLink.
STOPPED = 'STOPPED'

#: The largest number of seconds left that is read: a week.
MAX_REMAINING_S = 7 * 24 * 60 * 60


def _object(value):
    return value if isinstance(value, dict) else {}


def _number(value, largest):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if 0 <= value <= largest else None


def _figure(job, key, largest, log):
    value = job.get(key)
    if value is None:
        return None
    number = _number(value, largest)
    if number is None:
        log(f'prusalink.status.job.{key}', value)
    return number


#: The model by what `/api/version` says: `original` of a Raspberry Pi's PrusaLink, `printer` of a printer's
#: own (read: buddy, include/common/printer_model_data.hpp). An MK3.5S, MK3.9, MK3.9S and XL+ are added as
#: the MK3.5, MK4, MK4S and XL.
STATED = {
    'PrusaLink I3MK3S': 'MK3S+',
    '1.3.5': 'MK3.5', '1.3.6': 'MK3.5',
    '1.3.9': 'MK4', '1.4.0': 'MK4',
    '1.3.10': 'MK4S', '1.4.1': 'MK4S',
    '2.1.0': 'MINI+',
    '3.1.0': 'XL', '3.1.1': 'XL',
    '7.1.0': 'CORE One', '7.2.0': 'CORE One',
    '8.1.0': 'CORE One L',
}


def stated(version):
    """What PrusaLink says of itself, for the log and the printer object: `stated_as` in its own words,
    `stated_model` as the printer record names one (None: not told, or none the relay knows), and the versions of the
    printer's firmware, of PrusaLink and of its interface. None with no `/api/version`."""
    if not isinstance(version, dict):
        return None

    def said(name):
        value = version.get(name)
        return value[:pr.MAX_UNLISTED_CHARS] if isinstance(value, str) and value else None
    stated_as = said('original') or said('printer')
    model = STATED.get(stated_as)
    return {'stated_as': stated_as, 'stated_model': pr.full_name(model) if model else None,
            'firmware': said('firmware'),
            'prusalink_version': said('server'), 'api_version': said('api')}


def _nozzle(value, flow, log) -> Optional[pr.Nozzle]:
    if value is None:
        return None
    diameter = _number(value, pr.MAX_DIAMETER_MM)
    if not diameter:
        log('prusalink.nozzle_diameter', value)
        return None
    return pr.Nozzle(round(float(diameter), pr.DIAMETER_PLACES), flow)


def read(report, log, model=None) -> pr.Reading:
    """The reading of `{"version", "status", "job", "nozzle_diameter"}` of a Prusa added as `model` (its
    short form). `log` takes (key path, value) for
    each value or form not known."""
    if report is None:
        return pr.NOTHING
    if not isinstance(report, dict) or not isinstance(report.get('status'), dict):
        log('prusalink', report)
        return pr.NOTHING
    status = report['status']
    word = _object(status.get('printer')).get('state')
    job = status.get('job') if isinstance(status.get('job'), dict) else None
    state = STATES.get(word) if isinstance(word, str) else None
    if state is None and word is not None:
        log('prusalink.status.printer.state', word)
    if word == 'ATTENTION' and job is None:
        state = ATTENTION_WITHOUT_A_JOB
    percent = _figure(job, 'progress', 100, log) if job is not None else None
    seconds = _figure(job, 'time_remaining', MAX_REMAINING_S, log) if job is not None else None
    if word == 'FINISHED':
        percent, seconds = 100, 0           # the job is gone from the answers at once
    file = _object(_object(report.get('job')).get('file'))
    name = file.get('display_name') or file.get('name')
    return pr.Reading(
        main=state.main if state is not None else None,
        waiting=state.waiting if state is not None else False,
        percent=int(percent) if percent is not None else None,
        remaining_min=-int(-seconds // 60) if seconds is not None else None,
        name=name[:pr.MAX_NAME_CHARS] if isinstance(name, str) and name else None,
        nozzle=_nozzle(report.get('nozzle_diameter'),
                       None if model in pr.PRUSA_HIGH_FLOW else 'standard', log),
        end_fault=pr.STOPPED_AT_THE_PRINTER if word == STOPPED else None,
        given={'main_state': word[:pr.MAX_FAIL_REASON_CHARS * 4] if isinstance(word, str) else None,
               'print_error': None, 'fail_reason': None},
        own_figures=True)
