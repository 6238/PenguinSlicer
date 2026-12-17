"""The rule of the table of layers (the profiles design's "The table of layers"), as the
catalog's build applies it to the made-up tree (catalog_tree.py): each case the rule names."""
import pytest

from catalog_tree import A_04, H2_02, H2_04, H2_06, build
from flatten_orca_profiles import layers_row


@pytest.fixture
def rows(tmp_path):
    return build(tmp_path / "tree")["layers"]["rows"]


def row(thin, medium, thick, thin_as_medium=False, thick_as_medium=False):
    return {"thin": thin, "medium": medium, "thick": thick, "thin_as_medium": thin_as_medium,
            "thick_as_medium": thick_as_medium}


def test_exactly_three_candidates_give_thin_medium_and_thick_in_order_whatever_the_default(rows):
    # The 0.6 mm nozzle's default is the thickest, as the H2S's is: Medium is not Orca's default.
    assert rows[H2_06] == row("0.18mm Balanced Quality @Maker H2 0.6 nozzle",
                              "0.24mm Balanced Quality @Maker H2 0.6 nozzle", "0.30mm Standard @Maker H2 0.6 nozzle")


def test_more_than_three_take_the_default_as_medium_and_the_next_thinner_and_thicker_of_any_family(rows):
    # 0.08 High Quality and 0.20 Strength are no candidates; at 0.20 the default's family
    # ("Standard") stands for the height over "Balanced Quality".
    assert rows[H2_04] == row("0.16mm Standard @Maker H2", "0.20mm Standard @Maker H2", "0.24mm Draft @Maker H2")


def test_two_candidates_leave_a_word_as_medium(rows):
    # The 0.08 mm High Quality set is no candidate: Thin has nothing thinner than the default.
    assert rows[H2_02] == row("0.10mm Standard @Maker H2 0.2 nozzle", "0.10mm Standard @Maker H2 0.2 nozzle",
                              "0.12mm Balanced Quality @Maker H2 0.2 nozzle", thin_as_medium=True)


def test_a_strength_default_stands_for_the_nearest_candidate_the_thinner_on_a_tie(rows):
    # The default is 0.26 mm "Strength": 0.24 and 0.28 are as near, and the thinner is Medium.
    assert rows[A_04] == row("0.18mm Fine @Maker A", "0.24mm Standard @Maker A", "0.28mm Standard @Maker A")


def test_a_candidate_the_offered_list_names_is_no_candidate(tmp_path):
    offered = {"format": 1, "removed": [],
               "not_offered": [{"process": "0.24mm Draft @Maker H2", "reason": "a made-up reason"}]}
    rows = build(tmp_path / "tree", offered=offered)["layers"]["rows"]
    assert rows[H2_04] == row("0.16mm Standard @Maker H2", "0.20mm Standard @Maker H2",
                              "0.28mm Extra Draft @Maker H2")


def test_a_default_with_nothing_thicker_leaves_thick_as_medium():
    heights = {"0.10mm Standard @X": 0.1, "0.12mm Fine @X": 0.12, "0.16mm Fine @X": 0.16, "0.20mm Standard @X": 0.2}
    assert layers_row("X", list(heights), heights, "0.20mm Standard @X") == row(
        "0.16mm Fine @X", "0.20mm Standard @X", "0.20mm Standard @X", thick_as_medium=True)


def test_one_candidate_is_every_word():
    heights = {"0.20mm Standard @X": 0.2}
    assert layers_row("X", list(heights), heights, "0.20mm Standard @X") == row(
        "0.20mm Standard @X", "0.20mm Standard @X", "0.20mm Standard @X", True, True)


def test_a_printer_with_no_candidate_fails_the_build():
    with pytest.raises(ValueError, match="printer X: no general-purpose Orca print settings fit it"):
        layers_row("X", [], {}, "0.20mm Standard @X")
