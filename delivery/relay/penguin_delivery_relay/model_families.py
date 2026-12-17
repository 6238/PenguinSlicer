"""The Bambu Lab models and their families (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"Which models, and the family table").

Landed by unit 2A of the build before other Onshape groups as a seam: every call the relay's
service makes into this module is in place, and each function answers as the code did before
the module existed. Unit 2M fills the family table (`MODEL_FAMILIES`, `TWO_NOZZLE_MODELS`), the
refusals at Send, the printer's warnings, the start's refusal, the line
`printer_model_not_yet_seen` and the lookups keyed by model.

A model is named in either form, "H2S" (the connector's short form) or "Bambu Lab H2S" (the
printer record's and the printer object's); both read the same.
"""

from typing import Optional

#: The standings a model can have (contracts/wizard-front-server.md, To be built:
#: `model_standing`).
STANDINGS = ('seen', 'believed', 'slicing_only', 'two_nozzles', 'not_in_catalog',
             'model_not_known')

#: The one family the seam holds: the H2S, seen at the real printer on Sat 2026-12-05.
#: 2M replaces this with the whole table, each cell marked.
MODEL_FAMILIES = {
    'H2': {
        'models': {'H2S': 'seen'},
        'start_address': 'store',
        'upload_folder': '',
        'whole_report_every_s': 3,
        'reports': 'whole',
    },
}

_PREFIX = 'Bambu Lab '


def short_model(model) -> Optional[str]:
    """The model in the connector's short form ("H2S"), or None when it is not a text."""
    if not isinstance(model, str) or not model.strip():
        return None
    model = model.strip()
    return model[len(_PREFIX):] if model.startswith(_PREFIX) else model


def _family_of(model):
    short = short_model(model)
    for name, family in MODEL_FAMILIES.items():
        if short in family['models']:
            return name, family
    return None, None


def model_standing(model) -> str:
    """The model's standing: its row's for a listed model, else `model_not_known` (2M adds
    `two_nozzles` and `not_in_catalog`)."""
    _name, family = _family_of(model)
    if family is None:
        return 'model_not_known'
    return family['models'][short_model(model)]


def printer_family(model) -> Optional[dict]:
    """The family's facts a sync answer gives the connector for one printer
    (contracts/connector-relay.md, To be built: `printer_family`), or None when the model is
    not known."""
    _name, family = _family_of(model)
    if family is None:
        return None
    return {'standing': model_standing(model), 'start_address': family['start_address'],
            'upload_folder': family['upload_folder'],
            'whole_report_every_s': family['whole_report_every_s'],
            'reports': family['reports']}


def send_refusal(printer, plate) -> Optional[dict]:
    """The error report refusing a send for the printer's model or the plate's printer type
    (`delivery.model_cannot_be_sent_to`, `delivery.plate_for_another_model`, the storage
    card's two codes), or None. None for every send until 2M fills it, as before."""
    return None


def printer_fields(printer) -> dict:
    """The printer object's `model_standing` and `printer_warnings` for a printer (its
    record), as the H2S has them until 2M works them out from the record's model. With no
    printer, `model_not_known`, so the field is never null."""
    if printer is None:
        return {'model_standing': 'model_not_known', 'printer_warnings': []}
    return {'model_standing': 'seen', 'printer_warnings': []}


def start_refusal(answer) -> Optional[str]:
    """The code a printer's answer to the start command ends its delivery job with
    (`delivery.start_refused_unverified`), or None. None for every answer until 2M fills it,
    as before: the acknowledgement's own code stands."""
    return None


def model_seen(printer_id, model, write_line) -> None:
    """A printer's model taken from a report: 2M writes `printer_model_not_yet_seen` here,
    once for each printer id, for a model not yet seen. Nothing until then."""
    return None


def table_key(model, serial) -> Optional[str]:
    """The key of the fault and reading tables for a printer: the first three characters of
    its serial number, upper case, as before (2M keys them by model)."""
    if not isinstance(serial, str) or not serial:
        return None
    return serial[:3].upper()
