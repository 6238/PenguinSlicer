"""The guide page "Getting a Bambu Lab printer ready for PenguinSlicer" against the relay's
table of models (docs/specs/2026-12-15-other-bambu-models-design-details.md, "The guide
pages"): its list "Which models PenguinSlicer sends to" names every model of the relay's
family table, each with its standing in words, and nothing else; and it has a section for each
family. A calibration run that changes a model's standing fails this test until the guide,
and its page, say the same."""

import re
from pathlib import Path

from penguin_delivery_relay import model_families

from penguin_front import guides

CHECKOUT = Path(__file__).resolve().parents[2]
GUIDE = CHECKOUT / "docs" / "guides" / "bambu-lab-printer-ready.md"
#: Each standing a model of the family table can have, as the guide says it.
WORDS = {"seen": "printed on", "believed": "not yet printed on",
         "slicing_only": "slicing and download only"}
ITEM = re.compile(r"^- (Bambu Lab [^:]+): (.+)$")


def section(markdown, heading):
    """The lines of the section under `heading` (a level-2 heading), up to the next."""
    lines = markdown.splitlines()
    start = lines.index(f"## {heading}") + 1
    end = next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


def test_the_list_of_models_is_the_relays_family_table():
    listed = {}
    for line in section(GUIDE.read_text(encoding="utf-8"), "Which models PenguinSlicer sends to"):
        found = ITEM.match(line)
        if found:
            listed[found.group(1)] = found.group(2)
    table = {model_families.one_form(model): WORDS[fact.value]
             for family in model_families.MODEL_FAMILIES.values()
             for model, fact in family["models"].items()}
    assert listed == table


def test_every_family_has_its_section_and_every_model_is_named_in_it():
    markdown = GUIDE.read_text(encoding="utf-8")
    headings = [line[4:] for line in markdown.splitlines() if line.startswith("### ")]
    for name, family in model_families.MODEL_FAMILIES.items():
        models = list(family["models"])
        holding = [h for h in headings if all(m in h for m in models)]
        assert holding, (name, models)


def test_the_two_guide_pages_are_served():
    pages = guides.load()
    assert {"bambu-lab-printer-ready", "first-prints-on-a-new-model"} <= set(pages)
