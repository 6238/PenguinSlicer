"""The build plates: the word of each between the components (`build_plate`), Orca's names for it
and the filament settings that hold its temperatures (docs/specs/2027-01-01-build-plate-design.md).

Orca picks the bed temperature and the start G-code's height correction by the printer
profile's `curr_bed_type`, and writes the word below as `bed_type` in the sliced file's
`Metadata/plate_1.json`. A plate configuration without `build_plate` is for TEXTURED_PEI.
"""
import math
from typing import NamedTuple


class BuildPlate(NamedTuple):
    """`name` is Orca's value of `curr_bed_type`, `number` its place in Orca's list (the only
    form `default_bed_type` is read in), `label` the name a printer model's
    `not_support_bed_type` gives, `setting` the filament setting of its temperature, the first
    layer's being the same with FIRST_LAYER at its end."""
    name: str
    number: str
    label: str
    setting: str


FIRST_LAYER = "_initial_layer"
TEXTURED_PEI = "textured_plate"
BUILD_PLATES = {
    TEXTURED_PEI: BuildPlate("Textured PEI Plate", "4", "Textured PEI Plate", "textured_plate_temp"),
    "hot_plate": BuildPlate("High Temp Plate", "3", "Smooth High Temp Plate", "hot_plate_temp"),
    "eng_plate": BuildPlate("Engineering Plate", "2", "Engineering Plate", "eng_plate_temp"),
    "cool_plate": BuildPlate("Cool Plate", "1", "Smooth Cool Plate", "cool_plate_temp"),
    "textured_cool_plate": BuildPlate("Textured Cool Plate", "5", "Textured Cool Plate", "textured_cool_plate_temp"),
    "supertack_plate": BuildPlate("Supertack Plate", "6", "Cool Plate (SuperTack)", "supertack_plate_temp"),
}
WORD_OF_NAME = {plate.name: word for word, plate in BUILD_PLATES.items()}


def taken_by(not_supported):
    """The words of the build plates a printer model takes, from its `not_support_bed_type`
    (Orca's labels joined by ";", None when it names none). Raises ValueError for a label not
    known here."""
    labels = [label for label in (not_supported or "").split(";") if label]
    unknown = sorted(set(labels) - {plate.label for plate in BUILD_PLATES.values()})
    if unknown:
        raise ValueError(f"not_support_bed_type names build plates not known: {unknown}")
    return [word for word, plate in BUILD_PLATES.items() if plate.label not in labels]


def _temperature(value):
    value = value[0] if isinstance(value, list) and value else value
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def temperatures(filament):
    """{word: [the first layer's, the other layers']} for every build plate the filament
    profile `filament` states a temperature for; one of the two not stated, or not a number, is
    null."""
    stated = {}
    for word, plate in BUILD_PLATES.items():
        pair = [_temperature(filament.get(plate.setting + FIRST_LAYER)), _temperature(filament.get(plate.setting))]
        if pair != [None, None]:
            stated[word] = pair
    return stated


def supported(filament, word):
    """Whether the filament profile `filament` can be printed on the build plate `word`: Orca
    refuses one whose temperature is 0, and a temperature nobody stated is no support. Textured
    PEI needs no statement: every slice was for it, and one profile of Orca's holds a typing
    mistake there."""
    pair = temperatures(filament).get(word, [None, None])
    return 0 not in pair and (word == TEXTURED_PEI or None not in pair)
