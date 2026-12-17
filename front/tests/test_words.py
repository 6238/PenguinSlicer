"""Every sentence the front server itself writes for a user, held to the error report's rule
(contracts/error-report.md, "Two kinds of failure", "The service's words" and "What a user
never reads"; README-details.md, "Error reports").

The walk is exhaustive by construction: the front server's own reports are made only by
`errors.error_report` from the table `FRONT_REPORTS`; the only `message` given in place of a
code's own is a configuration file's refusal, which names the file, each walked below; and
the two reports the front server writes in the slice
service's name (a part and a plate configuration over their limits) are walked by
themselves. A test below fails if a module starts giving its own `message`."""

import importlib.util
import re
from pathlib import Path

import pytest

from penguin_front import configuration, parts, slices
from penguin_front.errors import (FRONT_REPORTS, ONSHAPE_REPORTS, SERVICE, SERVICE_MESSAGE,
                                  SERVICE_REMEDY, USER, error_report)

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "contracts" / "error-report.md"
SOURCE = ROOT / "front" / "src" / "penguin_front"


def _check_user_words():
    """The contract's own check (contracts/scripts/check_user_words.py), for its list of the
    words a user never reads and its reading of the table of kinds."""
    spec = importlib.util.spec_from_file_location(
        "check_user_words", ROOT / "contracts" / "scripts" / "check_user_words.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WORDS = _check_user_words()
#: The kind of each code as built: the tables of "Every code and its kind" outside its
#: subsections headed "To be built".
KINDS = WORDS.kinds(CONTRACT.read_text())
#: "team" is never a user's word. Nor are the printer connector's names of before its rename
#: (the contracts' list NOT_THE_CONNECTORS_WORDS, held once in check_user_words.py). The front
#: server's own sentences say "your CAD program", never "Onshape", but for the term "Onshape
#: group", which every sentence a user reads uses for a group.
NOT_THE_USERS = re.compile(r"student|mentor|\bteam\b|Onshape(?! groups?\b)|\b(?:"
                           + "|".join(WORDS.NOT_THE_CONNECTORS_WORDS) + r")\b", re.IGNORECASE)


def _check_to_be_built():
    """The contracts' check of the examples of shapes not yet built
    (contracts/scripts/check_to_be_built.py), run wherever check_user_words.py is."""
    spec = importlib.util.spec_from_file_location(
        "check_to_be_built", ROOT / "contracts" / "scripts" / "check_to_be_built.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TO_BE_BUILT = _check_to_be_built()


def test_the_examples_of_shapes_not_yet_built_hold_to_their_rules():
    assert TO_BE_BUILT.check(ROOT) == []


def test_the_check_of_shapes_not_yet_built_fails_on_each_bad_file_it_plants():
    assert TO_BE_BUILT.self_test() == []


def _check_no_old_name():
    """The standing check that the printer connector's name of before its rename is in no
    tracked file (contracts/scripts/check_no_old_name.py), run wherever check_user_words.py
    is."""
    spec = importlib.util.spec_from_file_location(
        "check_no_old_name", ROOT / "contracts" / "scripts" / "check_no_old_name.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NO_OLD_NAME = _check_no_old_name()


def test_no_tracked_file_holds_the_connectors_name_of_before_the_rename():
    assert NO_OLD_NAME.check(ROOT) == []


def test_the_check_of_the_old_name_fails_on_each_name_it_plants():
    assert NO_OLD_NAME.self_test() == []


def test_the_check_of_the_words_fails_on_each_retired_phrase_and_contraction_it_plants():
    assert WORDS.self_test() == []


def assert_readable(code, message, remedy):
    for field, text in (("message", message), ("remedy", remedy)):
        hit = WORDS.NEVER_READ_RE.search(text)
        assert hit is None, f"{code}: the {field} holds {hit and hit.group(0)!r}: {text!r}"
        assert not NOT_THE_USERS.search(text), \
            f"{code}: the {field} names a word of the inside or of a user: {text!r}"
        assert text.endswith(".") and text[0].isupper(), f"{code}: {text!r} is no sentence"


@pytest.mark.parametrize("text", [
    "Start the daemon.", "The PenguinSlicer program has not finished pairing.",
    "Ask at the computer beside the printer.", "PenguinSlicer's printer program 1.0",
    "Check the computer beside it.", "Ask your team.",
    "Tell the PenguinSlicer team what you were doing when it happened.",
    "Sign in to Onshape again.",
    "Run the printer connector on a computer next to the printers.",
    "Restart the computer at the printer.", "Keep the laptop near a printer."])
def test_a_sentence_with_a_word_a_user_never_reads_is_refused(text):
    with pytest.raises(AssertionError):
        assert_readable("front.planted", text, "Try again.")


@pytest.mark.parametrize("text", [
    "Pairing is not finished. The printer connector has not connected yet.",
    "Check the computer running the printer connector.", "Put it beside the plate.",
    "Ask someone at the printer to resume or cancel the paused print.",
    "Choose one of your own Onshape groups and try again."])
def test_a_sentence_in_the_printer_connectors_words_is_readable(text):
    assert_readable("front.planted", text, "Try again.")


def test_the_service_words_are_the_contracts_character_for_character():
    assert WORDS.service_words(CONTRACT.read_text()) == {"message": SERVICE_MESSAGE,
                                                         "remedy": SERVICE_REMEDY}


#: The kinds with the rows under "To be built: the codes of the build before other Onshape
#: groups" standing over the as-built ones.
KINDS_TO_BE_BUILT = WORDS.kinds(CONTRACT.read_text(), to_be_built=True)
#: The front server's codes the stages before other Onshape groups built so far added or whose
#: kind they changed, before the documents unit moves their rows into the table as built (the
#: plan's decision 9): each takes its kind from its row "To be built", every other code from
#: the table as built.
STAGE_CODES = {"front.configuration_invalid",  # 1F: its kind changed to the service's
               "front.configuration_file_invalid",  # 1F
               "front.configuration_save_unknown"}  # 1H


def test_each_code_of_the_stage_is_a_front_server_code_with_a_row_to_be_built():
    to_be_built_rows = {code for code, kind in KINDS_TO_BE_BUILT.items()
                        if KINDS.get(code) != kind or code not in KINDS}
    assert STAGE_CODES <= set(FRONT_REPORTS)
    assert STAGE_CODES <= to_be_built_rows
    # The front server's codes of the rows "To be built" are exactly the stage's.
    assert {code for code in to_be_built_rows if code.startswith("front.")} == STAGE_CODES


@pytest.mark.parametrize("code", sorted(FRONT_REPORTS))
def test_each_code_is_of_the_kind_the_contract_gives_it(code):
    table = KINDS_TO_BE_BUILT if code in STAGE_CODES else KINDS
    assert code in table, f"{code} has no kind in contracts/error-report.md"
    assert FRONT_REPORTS[code]["kind"] == (SERVICE if table[code] == "service" else USER)


@pytest.mark.parametrize("code", sorted(FRONT_REPORTS))
def test_every_report_of_the_front_server_holds_to_the_rule_of_its_kind(code):
    report = error_report(code, "the evidence, by the test")
    if FRONT_REPORTS[code]["kind"] == SERVICE:
        assert (report["message"], report["remedy"]) == (SERVICE_MESSAGE, SERVICE_REMEDY)
        # What went wrong is told to the log alone: the code's own sentence first.
        own = FRONT_REPORTS[code]["own"]
        assert report["detail"] == f"{own}\nthe evidence, by the test"
        assert "message" not in FRONT_REPORTS[code] and "remedy" not in FRONT_REPORTS[code]
    else:
        assert_readable(code, report["message"], report["remedy"])
        assert report["detail"] == "the evidence, by the test"


#: The Onshape integration's sentences may name Onshape, and nothing else of the inside or
#: of a user (contracts/onshape-front-server.md, "The refusals").
NOT_THE_USERS_IN_ONSHAPE = re.compile(r"student|mentor|\bteam\b", re.IGNORECASE)


@pytest.mark.parametrize("code", sorted(ONSHAPE_REPORTS))
def test_each_onshape_code_is_of_its_kind_and_its_sentences_hold_to_the_rule(code):
    assert code in KINDS, f"{code} has no kind in contracts/error-report.md"
    assert ONSHAPE_REPORTS[code]["kind"] == (SERVICE if KINDS[code] == "service" else USER)
    for name in (None, "Shooter Hood Rib"):
        report = error_report(code, "the evidence", name=name)
        if ONSHAPE_REPORTS[code]["kind"] == SERVICE:
            assert (report["message"], report["remedy"]) == (SERVICE_MESSAGE, SERVICE_REMEDY)
            continue
        for text in (report["message"], report["remedy"]):
            assert WORDS.NEVER_READ_RE.search(text) is None, text
            assert not NOT_THE_USERS_IN_ONSHAPE.search(text), text
            assert text.endswith(".") and text[0].isupper(), text
        if name and "named" in ONSHAPE_REPORTS[code]:
            assert name in report["message"] and report["where"] == {"part": name}


#: The two codes for which the contract gives no sentence without a name; the front server's
#: own, said in its record's contract gaps (docs/orchestration/phase-4/records/front.md).
UNNAMED_NOT_IN_CONTRACT = {"onshape.standard_content", "onshape.part_too_detailed"}


def test_the_onshape_integrations_sentences_are_the_contracts():
    contract = (ROOT / "contracts" / "onshape-front-server.md").read_text()
    for code, entry in ONSHAPE_REPORTS.items():
        for field in ("message", "named", "remedy"):
            if field not in entry or (field == "message" and code in UNNAMED_NOT_IN_CONTRACT):
                continue
            text = entry[field].replace("{name}", "`<name>`")
            assert text in contract, (code, field)


def test_a_failure_of_the_service_without_evidence_has_its_own_sentence_as_its_detail():
    assert error_report("front.unexpected", "")["detail"] == FRONT_REPORTS[
        "front.unexpected"]["own"]


def test_a_failure_of_the_service_takes_no_message_of_its_own():
    with pytest.raises(ValueError, match="service's words"):
        error_report("front.bad_request", "d", message="A sentence of its own.")


@pytest.mark.parametrize("why", ["rule", "value"])
def test_each_sentence_of_a_file_refused_names_the_file_and_is_readable(why):
    # The only `message` given in place of a code's own: a file put back, by its name.
    # A file's name may begin in lower case; the sentence is read here with one that does not.
    message = configuration.file_message("Penguinslicer-6238-2026-12-15.json", why)
    report = error_report("front.configuration_file_invalid", "d", message=message)
    assert report["message"].startswith("Penguinslicer-6238-2026-12-15.json ")
    assert_readable("front.configuration_file_invalid", report["message"], report["remedy"])


def test_the_configuration_over_its_size_is_a_failure_of_the_service_naming_256_kb():
    report = configuration.over_size(300_000)
    assert (report["message"], report["remedy"]) == (SERVICE_MESSAGE, SERVICE_REMEDY)
    assert "larger than 256 kB" in report["detail"]


def test_the_reports_the_front_server_writes_in_the_slice_services_name_hold_to_the_rule():
    part = parts.over_size(parts.MAX_PART_BYTES + 1)
    assert KINDS[part["code"]] == "user"
    assert_readable(part["code"], part["message"], part["remedy"])
    plate = slices.over_size("evidence")
    assert KINDS[plate["code"]] == "service"
    assert (plate["message"], plate["remedy"]) == (SERVICE_MESSAGE, SERVICE_REMEDY)


def test_only_the_configuration_gives_a_message_in_place_of_a_codes_own():
    # Were another module to give its own `message`, the walk above would miss it.
    givers = sorted(path.name for path in SOURCE.glob("*.py")
                    if re.search(r"\bmessage=(?!None|message\b)", path.read_text()))
    assert givers == ["configuration.py"]
