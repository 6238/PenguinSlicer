"""scripts/catalog_calibration.py, the one-off slice per printer type and nozzle: its record
and the sentence it keeps of a failure, without Orca (the run itself is a calibration run,
never part of a suite)."""
from catalog_calibration import _sentence, record

ROWS = [("Bambu Lab A1 0.4 nozzle", "standard", "slices", "the summary names a 0.4 mm standard nozzle and Bambu Lab A1"),
        ("Bambu Lab P1P 0.2 nozzle", "standard", "fails", "slice.orca_failed: Nothing to be sliced.")]
NO_FORM = ("Generic PLA @BBL X1C", "Bambu Lab P1S 0.4 nozzle", "standard values used: nozzle_temperature 220")


def test_the_record_lists_each_pair_and_the_entries_for_the_offered_list():
    text = record(ROWS, NO_FORM, "2.4.2", "Thu 2026-12-17")
    assert text.startswith("# The one-off slice per printer type and nozzle, Thu 2026-12-17\n")
    assert "| Bambu Lab A1 0.4 nozzle | standard | slices | the summary names" in text
    assert ("- Bambu Lab P1P 0.2 nozzle, standard: not offered, \"the one-off slice: slice.orca_failed: "
            "Nothing to be sliced.\".") in text
    assert "Generic PLA @BBL X1C on Bambu Lab P1S 0.4 nozzle, High Flow nozzle: standard values used" in text


def test_the_record_counts_the_slices_of_another_makers_printer_and_names_each_failure():
    done = ("Prusa XL 0.4 nozzle", "standard", "Generic PLA, thin", "slices", "the summary names ...")
    failed = (*done[:2], "Generic TPU, thick", "fails", "slice.orca_failed: Nothing to be sliced.")
    text = record(ROWS, NO_FORM, "2.4.2", "Thu 2026-12-17", [done, failed])
    assert "| Prusa XL 0.4 nozzle | standard | 1 of 2 |" in text and "1 of 2 slices were done." in text
    assert "- Prusa XL 0.4 nozzle, standard, Generic TPU, thick: slice.orca_failed: Nothing to be sliced." in text


def test_a_record_with_no_failure_says_nothing_goes_into_the_offered_list():
    assert "nothing goes into `not_offered`" in record(ROWS[:1], NO_FORM, "2.4.2", "Thu 2026-12-17")


def test_the_sentence_of_a_failure_is_orcas_else_the_users_never_the_detail():
    error = {"code": "slice.orca_failed", "message": "The slicer failed.", "orca_sentence": "Nothing to be sliced.",
             "detail": "/tmp/work/scratch-1: exit 1"}
    assert _sentence({"state": "failed", "error": error}) == "slice.orca_failed: Nothing to be sliced."
    assert _sentence({"code": "slice.unknown_printer", "message": "The printer is not one the slicer knows.",
                      "detail": "/a/path"}) == "slice.unknown_printer: The printer is not one the slicer knows."
