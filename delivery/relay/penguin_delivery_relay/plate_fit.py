"""What a plate needs against what the printer reports: the relay's one rule for the nozzle,
which the printer's status (`for_plate`) and the send both answer with, and the printer
object's nozzle and filament sources (contracts/wizard-front-server.md, "The printer object:
the nozzle, the filament sources and the verdict on a plate").

A send is refused when the printer reports a diameter and the plate needs another, or reports
a flow and the plate needs another; whatever either side lacks is not checked. The two
diameters are compared after each is rounded to 0.01 mm.
"""

import math
from typing import Optional

from . import errors
from .contract import PlateNeeds
from .printer_reading import DIAMETER_PLACES, UNIT_KINDS, Nozzle

#: The flow as a sentence says it.
FLOW_WORDS = {'standard': 'standard', 'high_flow': 'high-flow'}
#: Why a source cannot be chosen.
CANNOT_START_FROM = 'The printer connector cannot start a print from this unit.'
EMPTY_SLOT = 'This slot is empty.'


def _rounded(value):
    """A diameter rounded to 0.01 mm; None for anything but a positive finite number, which
    is then not checked."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return round(number, DIAMETER_PLACES) if math.isfinite(number) and number > 0 else None


def _flow(value):
    return value if value in FLOW_WORDS else None


def _words(diameter, flow):
    """`0.6 mm high-flow`, or the part that is known; None when neither is."""
    parts = []
    if diameter is not None:
        parts.append(f'{diameter:g} mm')
    if flow is not None:
        parts.append(FLOW_WORDS[flow])
    return ' '.join(parts) or None


def nozzle_refusal(needs: Optional[PlateNeeds], nozzle: Optional[Nozzle]) -> Optional[dict]:
    """The error report `delivery.nozzle_mismatch` when the printer's nozzle is not the one
    the plate was sliced for, the sentence naming both; None when it is, or as far as either
    side says."""
    if needs is None or nozzle is None:
        return None
    needed_mm, needed_flow = _rounded(needs.nozzle_diameter_mm), _flow(needs.nozzle_flow)
    has_mm, has_flow = _rounded(nozzle.diameter_mm), _flow(nozzle.flow)
    if not ((needed_mm is not None and has_mm is not None and needed_mm != has_mm)
            or (needed_flow is not None and has_flow is not None
                and needed_flow != has_flow)):
        return None
    needed = (f'{needed_mm:g} mm' if needed_mm is not None else 'any diameter',
              needed_flow or 'any flow')
    has = (f'{has_mm:g} mm' if has_mm is not None else 'no diameter',
           has_flow or 'no flow')
    return errors.report_for_code(
        'delivery.nozzle_mismatch', plate_nozzle=_words(needed_mm, needed_flow),
        printer_nozzle=_words(has_mm, has_flow),
        detail=f'the plate needs a nozzle of {needed[0]}, {needed[1]}; '
               f'the printer reports {has[0]}, {has[1]}')


def for_plate(needs: Optional[PlateNeeds], nozzle: Optional[Nozzle]) -> dict:
    """The printer object's `for_plate`: the verdict on sending this plate. No connector can
    start from a chosen source yet (PR-14), so nothing is preselected and nothing warned of."""
    refusal = nozzle_refusal(needs, nozzle)
    return {'print_from': None, 'send_allowed': refusal is None, 'refusal': refusal,
            'warnings': []}


def nozzle_object(nozzle: Optional[Nozzle]) -> Optional[dict]:
    """The printer object's `nozzle`."""
    if nozzle is None:
        return None
    return {'diameter_mm': nozzle.diameter_mm, 'flow': nozzle.flow}


def _why_not(source, can_choose):
    """The reason a source cannot be chosen, or None. Without the connector's ability to start
    from a chosen source, only the external spool can be."""
    if source.place.get('kind') == 'external':
        return None
    kind = UNIT_KINDS.get(source.unit_kind)
    if not can_choose or kind is None or not kind.start_can_name:
        return CANNOT_START_FROM
    if source.empty:
        return EMPTY_SLOT
    return None


def source_objects(sources, *, can_choose: bool) -> Optional[list]:
    """The printer object's `filament_sources`, None when the printer reported none.
    `can_choose`: the connector lists the ability to start from a chosen source."""
    if sources is None:
        return None
    objects = []
    for source in sources:
        reason = _why_not(source, can_choose)
        objects.append({
            'place': dict(source.place), 'material': source.material,
            'colour': source.colour, 'name': source.name, 'identified': source.identified,
            'loaded': source.loaded, 'empty': source.empty, 'choosable': reason is None,
            'reason': reason})
    return objects
