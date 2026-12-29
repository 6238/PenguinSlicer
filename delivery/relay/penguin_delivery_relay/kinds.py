"""The kinds of printer, and which printer connector can serve each
(contracts/relay-caller.md, "Prusa printers";
docs/specs/2026-12-29-prusa-printers-design-details.md, "Printer connectors of different ages").

A printer's `kind` is in its record, left out for a Bambu Lab printer. A Prusa is served only by a
printer connector that lists the ability `prusa_link`, and one that is no MK3S+ only by one that lists
`prusa_models` too (docs/specs/2026-12-29-prusa-filaments-and-models-models.md); `adds_word` says in one word what would
give one that does not list it the ability, and `lacks_kind` the error report that says so.

Free of Flask imports and of the store, so it unit-tests alone.
"""

from . import errors
from . import printer_reading as pr

BAMBU, PRUSA = 'bambu', 'prusa'
#: The abilities a printer connector needs for a Prusa: the first for each, the second for every model
#: but the one the first came with.
ABILITY, MODELS_ABILITY = 'prusa_link', 'prusa_models'
ALL_ABILITIES = (ABILITY, MODELS_ABILITY)
FIRST_MODEL = 'Prusa MK3S+'
#: Every model of Prusa a person can choose, as the page and the printer record name them.
MODELS = tuple(pr.full_name(name) for name in pr.PRUSA_MODELS)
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


def needs(record):
    """The abilities a printer connector needs to serve the printer of this record."""
    if kind_of(record) == BAMBU:
        return ()
    return (ABILITY,) if record.get('model') in (None, FIRST_MODEL) else ALL_ABILITIES


def can_serve(listed, record):
    """Can a printer connector that lists `listed` serve the printer of this record?"""
    return all(name in listed for name in needs(record))


def failure_variant(record, detail):
    """The sentence of a print's failure by its printer (errors.VARIANTS): a Prusa with its own
    PrusaLink has no Raspberry Pi, and answers 507 when it has no USB drive to write to."""
    if MODELS_ABILITY not in needs(record):
        return kind_of(record)
    return 'prusa_no_room' if 'answered 507' in (detail or '') else 'prusa_built_in'


def adds_word(listed, needed=(ABILITY,), *, heard, system, runtime, program_abilities):
    """The word of `adds` for a Prusa that needs the abilities `needed`: `listed` the abilities the printer connector listed
    last, `heard` whether it was heard since the relay started, `system` and `runtime` its
    computer's system and its program's runtime as it reports them, or None."""
    if all(name in listed for name in needed):
        return YES
    program = program_abilities(system) if heard and system else None
    if program is None:
        return NOT_KNOWN
    if not all(name in program for name in needed):
        return NOT_OUT
    if isinstance(runtime, str) and runtime.startswith(OTHER_PROGRAMS_RUNTIME):
        return OTHER_PROGRAM
    return RESTART


def lacks_kind(word, on, *, connector, lacks=(ABILITY,), model=None, name=None, system=None, job=None):
    """The error report `delivery.connector_lacks_kind`: `on` is what was asked (`add`, `send`,
    `change`, `values`, `stop` or `job`), `lacks` the abilities the printer connector does not list,
    `model` the printer's when it is no MK3S+, `name` the printer connector's."""
    said = {'add': 'add', 'send': 'send', 'job': 'job'}.get(on, 'use')
    detail = f'{word}: connector {connector} lists no {", ".join(lacks)}'
    if job is not None:
        detail += f'; delivery job {job} was not started at the printer'
    report = errors.report_for_code(
        'delivery.connector_lacks_kind', variant=f'{said}:{word}', name=name,
        model=model if model != FIRST_MODEL else None,
        computer=COMPUTERS.get(system), detail=detail)
    if on == 'job':
        report['where'] = {'stage': 'waiting_for_connector'}
    return report
