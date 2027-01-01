"""What a plate needs against what the printer reports: the relay's one rule for the nozzle,
which the printer's status (`for_plate`) and the send both answer with, and the printer
object's nozzle and filament sources (contracts/wizard-front-server.md, "The printer object:
the nozzle, the filament sources and the verdict on a plate").

A send is refused when the printer reports a diameter and the plate needs another, or reports
a flow and the plate needs another; whatever either side lacks is not checked. The two
diameters are compared after each is rounded to 0.01 mm. A plate for a 0.2 mm nozzle is
checked by its diameter only: Orca slices a 0.2 mm nozzle as standard whatever the printer
reports.

The filament source (PR-14): which sources can be chosen, the one preselected, the warnings,
and the refusals of a send naming one, all from the relay's reading of the printer's report
(printer_reading.py, whose tables say what the printer is believed to send) and the one table
of the kinds of unit a start can name (`UNIT_KINDS`).
"""

import json
import math
import os
from dataclasses import dataclass
from typing import Optional

from . import errors
from .contract import PlateNeeds
from .printer_reading import DIAMETER_PLACES, UNIT_KINDS, Nozzle

#: A plate for a nozzle of this diameter (after rounding) is checked by its diameter only.
STANDARD_ONLY_MM = 0.2
#: The flow as a sentence says it.
FLOW_WORDS = {'standard': 'standard', 'high_flow': 'high-flow'}
#: Why a source cannot be chosen.
CANNOT_START_FROM = 'The printer connector cannot start a print from this unit.'
EMPTY_SLOT = 'This slot is empty.'
#: The warnings on a choosable source (a warning never refuses a send): what is wrong, then
#: what to do. A material set on the printer's screen counts as a tag's: whether the tag was
#: read plays no part.
MATERIAL_DIFFERS = ('The printer reports this spool as {spool}, but the plate was sliced for '
                    "{plate}. Load {plate}, or correct the material on the printer's screen.")
NO_MATERIAL = ('The printer reports no material for this spool. The plate was sliced for '
               "{plate}. Set the spool's material on the printer's screen.")
#: The contract's table of filament profile names (contracts/sliced-file.md, "Filament profile
#: names"), the slice service's catalog's ids with their profiles' short names; this copy is
#: held to the contract's by a test. It names a source's profile in `filament_sources`; a
#: profile never warns (the owner, Mon 2026-12-07: profiles of one material are interchangeable
#: here, and the H2S's spools set to PETG report PolyLite PETG beside the default Generic PETG;
#: G-Flex PETG is the known case where they are not, and is not warned of either: the design
#: of Sun 2026-12-13, "The Send step and the G-Flex spool").
with open(os.path.join(os.path.dirname(__file__), 'filament_profile_names.json'),
          encoding='utf-8') as _fh:
    PROFILE_NAMES = json.load(_fh)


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
    if needed_mm == STANDARD_ONLY_MM:
        # A 0.2 mm nozzle is standard in Orca whatever the printer reports, so its flow is
        # not compared (the wider catalog's details, "Printer delivery at Send").
        needed_flow = has_flow = None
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


#: The build plate every connector names in its start command, whatever it is told.
TEXTURED_PEI = 'textured_plate'


def other_build_plate(needs: Optional[PlateNeeds]) -> Optional[str]:
    """The word of the build plate the plate was sliced for when it is another than Textured
    PEI, else None."""
    word = needs.build_plate if needs is not None else None
    return word if isinstance(word, str) and word.strip() and word != TEXTURED_PEI else None


def build_plate_refusal(needs: Optional[PlateNeeds], *, can_name: bool,
                        connector_name: Optional[str] = None) -> Optional[dict]:
    """The error report of a plate sliced for another build plate than Textured PEI, for a
    connector that does not list `build_plate` (`can_name` False) and so would tell the
    printer to expect Textured PEI; else None."""
    word = other_build_plate(needs)
    if word is None or can_name:
        return None
    return errors.report_for_code(
        'delivery.connector_needs_restart', variant='build_plate', name=connector_name,
        detail=f'the plate was sliced for the build plate {word[:40]}, '
               "which is not among the printer connector's abilities (build_plate)")


def for_plate(needs: Optional[PlateNeeds], nozzle: Optional[Nozzle], sources, *,
              can_choose: bool, model_refusal: Optional[dict] = None,
              connector_refusal: Optional[dict] = None) -> dict:
    """The printer object's `for_plate`: the verdict on sending this plate, with the source
    preselected and the warnings. `can_choose`: the connector lists `filament_sources`.
    `model_refusal`: the refusal for the printer's model, the plate's printer type or the
    storage card (model_families.send_refusal), which comes before the nozzle's.
    `connector_refusal`: build_plate_refusal's, which comes after it."""
    refusal = model_refusal or nozzle_refusal(needs, nozzle) or connector_refusal
    offered = choices(needs, sources, can_choose=can_choose)
    return {'print_from': offered.print_from, 'send_allowed': refusal is None,
            'refusal': refusal, 'warnings': offered.warnings}


@dataclass(frozen=True)
class Choices:
    """The source preselected for a plate (a place, or None) and the warnings
    (`[{"place", "message"}]`)."""
    print_from: Optional[dict]
    warnings: list


def _same_material(one, other):
    """Two materials are the same when equal after trimming and upper-casing. Both sides name
    a filament type in one vocabulary (the plate's from the profile's `filament_type`, the
    printer's `tray_type`), so no family is guessed: `PETG` is not `PETG-CF`."""
    return (isinstance(one, str) and isinstance(other, str)
            and one.strip().upper() == other.strip().upper() and bool(one.strip()))


def _profile_id(value):
    return value.strip().upper() if isinstance(value, str) and value.strip() else None


def _same_profile(source, needs):
    """True when the plate and the printer both give a filament profile id for the spool and
    the two are the same; it only orders the preselection, and never warns."""
    plate, spool = _profile_id(getattr(needs, 'filament_id', None)), _profile_id(source.profile_id)
    return plate is not None and plate == spool


def profile_name(source):
    """The short name of the filament profile the printer reports for a source, from the
    table of filament profile names; None for an id the table does not hold, or none."""
    return PROFILE_NAMES.get(_profile_id(source.profile_id) or '')


def _warning(source, material):
    """The relay's sentence for a choosable source against the plate's material, or None:
    none when the printer reports the plate's material, whatever the filament profile and
    whether a tag or a person on the printer's screen set it; otherwise the material that
    differs, or that none is reported."""
    if source.material is None:
        return NO_MATERIAL.format(plate=material)
    if not _same_material(source.material, material):
        return MATERIAL_DIFFERS.format(spool=source.material, plate=material)
    return None


def _first_in_order(sources):
    """The loaded source, else the first AMS slot, else the external spool, else None."""
    ams = [s for s in sources if s.place.get('kind') == 'ams']
    external = [s for s in sources if s.place.get('kind') == 'external']
    return ([s for s in sources if s.loaded] or ams or external or [None])[0]


def choices(needs: Optional[PlateNeeds], sources, *, can_choose: bool) -> Choices:
    """Among the choosable sources only, first those of the plate's material and filament
    profile, then those of its material, each in the order: the loaded source, the first AMS slot, the external spool; else None. With no
    material for the plate, or no sources, nothing is preselected and nothing warned of."""
    material = needs.material if needs is not None else None
    if not isinstance(material, str) or not material.strip() or not sources:
        return Choices(None, [])
    material = material.strip()
    choosable = [s for s in sources if _why_not(s, can_choose) is None]
    matching = [s for s in choosable if _same_material(s.material, material)]
    picked = (_first_in_order([s for s in matching if _same_profile(s, needs)])
              or _first_in_order(matching))
    warnings = []
    for source in choosable:
        message = _warning(source, material)
        if message is not None:
            warnings.append({'place': dict(source.place), 'message': message})
    return Choices(dict(picked.place) if picked is not None else None, warnings)


def place_of(value):
    """A place of one of the two forms, as a plain dict; None for anything else (a boolean
    is no number here, though Python counts True equal to 1)."""
    if isinstance(value, dict) and value == {'kind': 'external'}:
        return {'kind': 'external'}
    if (isinstance(value, dict) and set(value) == {'kind', 'unit', 'slot'}
            and value['kind'] == 'ams'
            and all(type(value[key]) is int for key in ('unit', 'slot'))):
        return {'kind': 'ams', 'unit': value['unit'], 'slot': value['slot']}
    return None


def _named(place):
    return (f"ams unit {place['unit']} slot {place['slot']}" if place['kind'] == 'ams'
            else 'the external spool')


def source_refusal(print_from, sources, *, can_choose: bool) -> Optional[dict]:
    """The error report a send naming `print_from` is refused with, or None. No choice, or
    the external spool, is what a send has always printed from and is never refused; any
    other source is `gone` when the printer's last report does not list it, `empty` when its
    slot holds no spool, `unnamable` when the start cannot name its unit or the connector
    cannot start from a chosen source. A warning never refuses."""
    if print_from is None:
        return None
    place = place_of(print_from)
    if place is None:
        return errors.report_for_code(
            'delivery.filament_source_unnamable',
            detail=f'print_from of another shape: {str(print_from)[:80]}')
    if place['kind'] == 'external':
        return None
    found = next((s for s in sources or () if place_of(s.place) == place), None)
    if found is None:
        return errors.report_for_code(
            'delivery.filament_source_gone',
            detail=f"print_from {_named(place)} is not among the printer's filament sources "
                   'in its last report')
    if found.empty:
        return errors.report_for_code(
            'delivery.filament_source_empty',
            detail=f"print_from {_named(place)} is empty in the printer's last report")
    kind = UNIT_KINDS.get(found.unit_kind)
    if kind is None or not kind.start_can_name:
        return errors.report_for_code(
            'delivery.filament_source_unnamable',
            detail=f'print_from {_named(place)}: a unit of a kind the start command cannot '
                   'name')
    if not can_choose:
        return errors.report_for_code(
            'delivery.filament_source_unnamable',
            detail=f'print_from {_named(place)}: the printer connector does not list '
                   'filament_sources')
    return None


def needs_object(needs: PlateNeeds) -> dict:
    """A delivery job's record's `needs`, each field as `PlateNeeds` has it, but a number
    JSON cannot hold (not finite) as None, and `build_plate` only when it is another than
    Textured PEI."""
    build_plate = other_build_plate(needs)
    diameter = needs.nozzle_diameter_mm
    if isinstance(diameter, float) and not math.isfinite(diameter):
        diameter = None
    return {'material': needs.material, 'nozzle_diameter_mm': diameter,
            'nozzle_flow': needs.nozzle_flow,
            **({'build_plate': build_plate} if build_plate else {})}


def send_choice(needs: Optional[PlateNeeds], nozzle: Optional[Nozzle], sources, print_from, *,
                can_choose: bool) -> dict:
    """The six fields of the relay's line `send` (contracts/relay-caller.md, "The line of a
    send"): what the plate needs, the sources and the nozzle the printer reported, the place
    `choices` preselects from them, the place the send named, and whether the two differ as
    written. Only places, materials, Orca's profile ids, booleans and figures: never a
    colour or a spool's name. `print_from` of another shape than a place reads `null`."""
    preselected = choices(needs, sources, can_choose=can_choose).print_from
    named = place_of(print_from)
    return {
        'needs': None if needs is None else dict(
            needs_object(needs),
            filament_id=needs.filament_id if isinstance(needs.filament_id, str) else None),
        'sources': None if sources is None else [
            {'place': dict(source.place), 'material': source.material,
             'profile_id': source.profile_id, 'identified': source.identified,
             'loaded': source.loaded, 'can_choose': _why_not(source, can_choose) is None}
            for source in sources],
        'nozzle': nozzle_object(nozzle),
        'preselected': preselected,
        'print_from': named,
        'changed': named != preselected,
    }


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
            'colour': source.colour, 'name': source.name,
            'profile': None if source.empty else profile_name(source),
            'identified': source.identified,
            'loaded': source.loaded, 'empty': source.empty, 'choosable': reason is None,
            'reason': reason})
    return objects
