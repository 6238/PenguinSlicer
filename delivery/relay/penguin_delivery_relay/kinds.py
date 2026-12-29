"""The kinds of printer, and which printer connector can serve each
(contracts/relay-caller.md, "To be built: Prusa printers";
docs/specs/2026-12-29-prusa-printers-design-details.md, "Printer connectors of different ages").

A printer's `kind` is in its record, left out for a Bambu Lab printer. A Prusa is served only by a
printer connector that lists the ability `prusa_link`; `adds_word` says in one word what would
give one that does not list it the ability, and `lacks_kind` the error report that says so.

Free of Flask imports and of the store, so it unit-tests alone.
"""

from . import errors

BAMBU, PRUSA = 'bambu', 'prusa'
#: The ability a printer connector needs for a printer of each kind but a Bambu Lab one.
ABILITY = 'prusa_link'
#: The typed values of a printer of each kind.
VALUES = {BAMBU: ('serial', 'address', 'access_code'), PRUSA: ('address', 'username', 'password')}

#: The words of `adds`, in the order they are decided in.
YES, NOT_KNOWN, NOT_OUT, OTHER_PROGRAM, RESTART = (
    'yes', 'not_known', 'not_out', 'other_program', 'restart')
#: How the telemetry of `connector.py` begins its `platform.runtime`.
OTHER_PROGRAMS_RUNTIME = 'CPython'
#: A computer as a sentence names it, by the system a printer connector reports.
COMPUTERS = {'macOS': 'a Mac', 'Windows': 'a Windows computer', 'Linux': 'a Linux computer'}


def kind_of(record):
    """The kind of a printer, from its record."""
    return PRUSA if (record or {}).get('kind') == PRUSA else BAMBU


def can_serve(listed, record):
    """Can a printer connector that lists `listed` serve the printer of this record?"""
    return kind_of(record) == BAMBU or ABILITY in listed


def adds_word(listed, *, heard, system, runtime, program_abilities):
    """The word of `adds` for a Prusa: `listed` the abilities the printer connector listed
    last, `heard` whether it was heard since the relay started, `system` and `runtime` its
    computer's system and its program's runtime as it reports them, or None."""
    if ABILITY in listed:
        return YES
    program = program_abilities(system) if heard and system else None
    if program is None:
        return NOT_KNOWN
    if ABILITY not in program:
        return NOT_OUT
    if isinstance(runtime, str) and runtime.startswith(OTHER_PROGRAMS_RUNTIME):
        return OTHER_PROGRAM
    return RESTART


def lacks_kind(word, on, *, connector, name=None, system=None, job=None):
    """The error report `delivery.connector_lacks_kind`: `on` is what was asked (`add`, `send`,
    `change`, `values`, `stop` or `job`), `name` the printer connector's."""
    said = {'add': 'add', 'send': 'send', 'job': 'job'}.get(on, 'use')
    detail = f'{word}: connector {connector} lists no {ABILITY}'
    if job is not None:
        detail += f'; delivery job {job} was not started at the printer'
    report = errors.report_for_code(
        'delivery.connector_lacks_kind', variant=f'{said}:{word}', name=name,
        computer=COMPUTERS.get(system), detail=detail)
    if on == 'job':
        report['where'] = {'stage': 'waiting_for_connector'}
    return report
