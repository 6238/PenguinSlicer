"""What one person has through Claude is nobody else's: plates, uploads and followings of another are
answered as if there were none. And two requests on one plate."""

import pytest

from claude_case import Case, document
from claude_helpers import BEN
from front_fakes import FakeClock
from front_helpers import Lines
from penguin_front.buckets import FolderBucket
from penguin_front.claude_plates import ClaudePlates, NoPlate, PlateMoved

SHA = "ab" * 32


@pytest.fixture
def made(tmp_path):
    clock = FakeClock()
    return clock, ClaudePlates(bucket=FolderBucket(tmp_path, clock), clock=clock, log=Lines())


def test_a_plate_its_parts_and_the_list_are_the_persons_alone(made):
    _clock, plates = made
    plates.save("anna", "p1", {"n": 1}, [(SHA, "mm", b"bytes")])
    assert plates.open("anna", "p1").document == {"n": 1}
    assert plates.part("anna", "p1", SHA, "mm") == b"bytes"
    assert [p.plate for p in plates.listing("anna")] == ["p1"]
    for other in ("ann", "anna/p1", "..", "ANNA"):
        assert plates.listing(other) == []
        for look in (lambda: plates.open(other, "p1"), lambda: plates.part(other, "p1", SHA, "mm")):
            with pytest.raises(NoPlate):
                look()
    # the same id under another person is another plate
    plates.save("ben", "p1", {"n": 2})
    assert plates.open("anna", "p1").document == {"n": 1}


@pytest.mark.parametrize("plate", ["../ben/p1", "", "p1/plate.json", None, "x" * 65, "%2E"])
def test_an_id_that_names_no_plate_is_no_plate(made, plate):
    with pytest.raises(NoPlate):
        made[1].open("anna", plate)


def test_a_plate_changed_meanwhile_is_not_written_over(made):
    _clock, plates = made
    first = plates.save("anna", "p1", {"n": 1})
    plates.save("anna", "p1", {"n": 2}, opened=first)
    with pytest.raises(PlateMoved):
        plates.save("anna", "p1", {"n": 3}, opened=first)
    with pytest.raises(PlateMoved):
        plates.save("anna", "p1", {"n": 4})              # a new plate under an id in use
    assert plates.open("anna", "p1").document == {"n": 2}


def test_looking_at_a_plate_moves_its_time_once_an_hour_and_spoils_no_save(made):
    clock, plates = made
    saved = plates.save("anna", "p1", {"n": 1})
    clock.advance(3599)
    assert plates.open("anna", "p1") == saved
    clock.advance(1)
    looked = plates.open("anna", "p1")
    assert looked.last_used_at == saved.last_used_at + 3600 and looked.marker != saved.marker
    # a change made from the plate as it was before the time moved on is written
    plates.save("anna", "p1", {"n": 2}, opened=saved)
    assert plates.open("anna", "p1").document == {"n": 2}


def test_the_list_has_the_plate_last_used_first(made):
    clock, plates = made
    for plate in ("p1", "p2", "p3"):
        plates.save("anna", plate, {})
        clock.advance(4000)
    plates.open("anna", "p1")
    assert [p.plate for p in plates.listing("anna")] == ["p1", "p3", "p2"]


def test_through_the_address_another_persons_things_are_as_if_there_were_none(tmp_path):
    """Plate and upload are refused alike with the id of another's and with one nobody has. (A
    following is in test_claude_following.py, a file exchange's state in test_claude_files.py.)"""
    case = Case(tmp_path)
    try:
        anna, ben = case.connected(), case.connected(BEN)
        case.ctx["claude_plates"].save("person-a", "p1", document())
        upload = anna.add_file("a.stl", b"solid")
        case.ctx["claude_plates"].save("person-b", "own", document("own"))

        def answer(**arguments):
            result = ben.call("add_parts", arguments)
            assert result["isError"] is True
            return result["structuredContent"]

        assert answer(plate="p1") == answer(plate="nobodys")
        assert answer(plate="own", upload=upload) == answer(plate="own", upload="up_" + "0" * 16)
        assert [p["plate"] for p in ben.call("see_plate")["structuredContent"]["plates"]] == ["own"]
        assert case.engine.calls == []
    finally:
        case.close()
