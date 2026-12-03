"""Parts nested by hand across both seams (the owner's feedback on the phase 2 review, item 14;
contracts/plate-configuration.md, "The spacing rule: shadows"): the spacing between two
instances is measured between their shadows, in the wizard's placement check and in the real
slice service's check alike, so a plate the wizard shows green is accepted and sliced, and
one it holds back the slice service refuses for the same pair.

- Over HTTP, each of the eight shared plates of nested parts (nested corners with supports off
  and on, a spacer in a ring's hole, two overhanging ledges), each part uploaded through the
  front server and the plate submitted with the configuration's first profile: a passing plate
  is accepted and sliced, a failing one refused `slice.placement_too_close` naming its pair.
- In a browser, three L-shaped corners nested by hand on the Layout step, 5.5 mm apart between
  their shadows while their convex outlines overlap: the wizard shows them green and the real
  slice service slices them; the third moved to 4 mm from the second, the wizard names that
  pair and holds Next, and the slice service refuses that plate for the same pair.
"""

import json

import pytest

from joined.page import Page, Refused, local_time, new_id
from joined.paths import EXAMPLES
from joined.plates import Placed, first_profile, plate

PLACEMENT = EXAMPLES / "placement"
PARTS = EXAMPLES / "parts"
NESTED = ["nested-pass", "nested-fail", "nested-supports-pass", "nested-supports-fail",
          "ring-pass", "ring-fail", "overhang-pass", "overhang-fail"]
CORNER = PARTS / "corner.stl"


def shared_plate_as_the_page_sends_it(page, shared):
    """The shared plate's parts uploaded and its instances placed as it places them, with the
    configuration's first profile and the shared plate's own `enable_support`."""
    profile = first_profile(page.configuration()["configuration"])
    configuration = shared["plate_configuration"]
    placed = []
    for key, part in configuration["parts"].items():
        record = page.upload(PARTS / f"{key}.stl", units=part["units"])
        assert record["sha256"] == part["sha256"]
        placed.append(Placed(key, part["name"], record, [
            (i["orientation"], i["angle"], i["x"], i["y"])
            for i in configuration["instances"] if i["ref"] == key]))
    return plate(placed, profile, overrides=configuration["overrides"])


@pytest.mark.parametrize("name", NESTED)
def test_each_shared_plate_of_nested_parts_is_answered_by_the_real_slice_service_as_expected(
        name, page, slice_service):
    shared = json.loads((PLACEMENT / f"{name}.json").read_text())
    configuration = shared_plate_as_the_page_sends_it(page, shared)
    expected = shared["expected"]
    if expected.get("accepted"):
        accepted = page.submit(configuration)
        assert page.stream(accepted["id"]).wait_closed().final["state"] == "done"
        return
    with pytest.raises(Refused) as refused:
        page.submit(configuration)
    report = refused.value.report
    assert (refused.value.status, report["code"]) == (422, expected["code"])
    assert expected["instance"] in report["message"] and expected["other_instance"] in report["message"]


def nest(w, places):
    """Every instance moved to its place, `(x, y)` of its footprint's centre, as drags would,
    and the Layout step's check settled."""
    ids = w.run("return wizard.layout.model().instances.map((i) => i.id);")
    w.run("wizard.layout.place(arg); await wizard.layout.endDrag();",
          [{"id": i, "x": x, "y": y} for i, (x, y) in zip(ids, places)])
    w.run("await wizard.layout.idle();")


def test_corners_nested_by_hand_pass_the_wizards_check_and_the_slice_services_alike(
        wizard, wizard_front, slice_service):
    w = wizard(width=680, height=900)
    w.add_parts([CORNER])
    w.run("wizard.parts.setQuantity(wizard.parts.rows()[0].key, 3);")
    w.next("settings")
    w.next("layout")
    w.layout_settled(3)
    # The corner lies as modelled, its hollow towards +x +y: each one's outer corner in the
    # last one's hollow, 5.5 mm apart between what is printed.
    lies = w.run("return wizard.layout.model().instances.map((i) => [i.lay, i.angle]);")
    assert all(lay == [1, 0, 0, 0] and angle == 0 for lay, angle in lies), lies
    nest(w, [(100 + 15.5 * k, 100 + 15.5 * k) for k in range(3)])
    assert w.run("return wizard.layout.model().status.ok;")
    w.until("return document.querySelector('#layout-alert').innerText === arg;",
            arg="✓ All 3 instances fit the plate.", what="the green status line")
    assert not w.page.locator("#btn-next").is_disabled()
    w.next("preview")
    details = w.sliced()
    assert details["summary"]["instances"] == 3
    [queued] = [line for line in slice_service.lines("slice_job")
                if line["state"] == "queued" and line["job"] == details["slice"]]

    # The third 1.5 mm nearer the second: 4 mm between them. The wizard names that pair and
    # holds Next.
    w.go("layout")
    nest(w, [(100, 100), (115.5, 115.5), (129.5, 129.5)])
    # The step draws its messages at the next animation frame after the check's answer.
    w.until("return document.querySelectorAll('#layout-errors .msg.error').length > 0;",
            what="the Layout step's red message")
    errors = w.page.locator("#layout-errors .msg.error .what")
    assert errors.all_inner_texts() == [
        "corner #2 and corner #3 are 4 mm apart; instances need 5 mm between them with supports off."]
    assert w.page.locator("#btn-next").is_disabled()
    assert w.problems == []

    # The plate the page sent, as the slice service logged it, with the third instance moved as
    # the wizard moved it, is refused by the slice service for the same pair.
    instances = [{k: v for k, v in i.items() if k != "name"} for i in queued["instances"]]
    second, third = instances[1], instances[2]
    assert (round(third["x"] - second["x"], 3), round(third["y"] - second["y"], 3)) == (15.5, 15.5), instances
    third.update(x=second["x"] + 14.0, y=second["y"] + 14.0)
    configuration = {
        "plate_id": new_id(), "submission_id": new_id(),
        "parts": {key: {field: part[field] for field in ("name", "sha256", "units")}
                  for key, part in queued["parts"].items()},
        "instances": instances,
        "printer": queued["printer"], "filament": queued["filament"], "process": queued["process"],
        "overrides": queued["overrides"], "local_time": local_time()}
    page = Page(wizard_front).sign_in()
    try:
        with pytest.raises(Refused) as refused:
            page.submit(configuration)
        report = refused.value.report
        assert report["code"] == "slice.placement_too_close"
        # The part is named from its file, corner.stl, on both sides of the seam.
        assert "corner #2" in report["message"] and "corner #3" in report["message"]
    finally:
        page.close()
