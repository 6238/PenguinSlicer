"""The Parts step in Chromium (wizard/README-details.md, "The Parts step"): the upload area by a
chosen file, a drop and the keyboard, the switch and its kept choice, a row with its picture, name,
size, quantity and remove button, the line under the list, the red messages at the top past 150
instances and past 25 different parts, each kind of notification, a warning on its row, the amber
line of a part the browser could not save, a part whose upload is slow, a part the page cannot draw,
Remove all parts with its confirmation, hostile names, and one column of rows at most 480 px wide
with no sideways scroll at each width. Time is the page's fake clock; the uploads reach the
fake front server."""
import hashlib
import json
import struct

import pytest

from tests_browser.fake_front_server import error_report, example

PARTS = "section.step[data-step=parts]"


def box_stl(header=b"box", size=(20.0, 10.0, 5.0)):
    """A binary STL of a box, its header `header`, so that two files of one box differ."""
    x, y, z = size
    corners = [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)]
    faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
             (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
    data = header.ljust(80, b" ")[:80] + struct.pack("<I", len(faces))
    for face in faces:
        data += struct.pack("<3f", 0, 0, 0)
        for i in face:
            data += struct.pack("<3f", *corners[i])
        data += b"\x00\x00"
    return data


def choose(w, *files):
    """Chooses files in the upload area's file chooser, as the user does: (name, bytes) each."""
    w.page.set_input_files("#f-upload", [{"name": n, "mimeType": "application/octet-stream", "buffer": b} for n, b in files])


def uploads(server):
    return [(path, body) for (method, path, body) in server.bodies if method == "POST" and path.startswith("/api/parts")]


def reports(server):
    return [json.loads(body) for (method, path, body) in server.bodies if path == "/api/reports/failure"]


def rows_settled(w, count):
    w.until(f"return wizard.parts.rows().length === {count} && wizard.parts.rows().every((r) => !r.arriving && r.drawn) "
            f"&& document.querySelectorAll('#parts-list canvas.thumb').length === {count};")


def no_sideways_scroll(page):
    return page.evaluate("""() => {
        const w = document.getElementById('wizard');
        const bad = [];
        if (document.documentElement.scrollWidth > document.documentElement.clientWidth) bad.push('page');
        for (const el of w.querySelectorAll('*')) {
            if (el.offsetParent === null) continue;
            const r = el.getBoundingClientRect();
            if (r.right > w.getBoundingClientRect().right + 0.5) bad.push(el.id || el.className || el.tagName);
        }
        return bad;
    }""")


# ---- the upload area and a row

def test_an_empty_parts_step_has_the_upload_area_its_switch_and_no_parts(wizard):
    w = wizard(320)
    assert w.page.locator("#dropzone").inner_text() == "Drop STL files here, or click to choose"
    assert w.page.locator("#f-upload").get_attribute("accept") == ".stl"
    assert w.page.locator("#upload-units").inner_text() == "Read STL files in:  inches /  millimetres"
    assert w.page.locator("#upload-units input[value=mm]").is_checked()     # the built-in default's
    assert w.page.locator("#parts-total").inner_text() == "No parts yet."
    assert w.page.locator("#btn-next").is_disabled()


def test_a_chosen_file_becomes_a_row_with_its_picture_name_size_and_quantity_and_is_uploaded_byte_for_byte(wizard):
    w = wizard(320)
    data = box_stl(b"gusset")
    choose(w, ("Gusset Plate.STL", data))
    rows_settled(w, 1)
    row = w.page.locator("#parts-list .part-item")
    assert row.locator(".name").inner_text() == "Gusset Plate"
    # the fake front server's record measures the example's part, 50.8 by 50.8 by 4.775 mm
    assert row.locator(".dims").inner_text() == "50.8 × 50.8 × 4.8 mm"
    # every title in the panel becomes the panel's own tooltip
    assert row.locator(".dims").get_attribute("data-tip") == "Size as modelled, in millimetres (this file was read in millimetres)"
    assert row.locator(".part-qty").input_value() == "1"
    assert row.locator(".remove").get_attribute("aria-label") == "Remove Gusset Plate"
    assert row.locator("canvas.thumb").count() == 1
    assert w.page.locator("#parts-total").inner_text() == "1 part, 1 instance on one plate."
    assert not w.page.locator("#btn-next").is_disabled()
    [(path, body)] = uploads(w.server)
    assert path == "/api/parts?units=mm"
    assert body == data
    assert w.problems == []


def test_the_upload_area_opens_the_file_chooser_on_a_click_and_on_enter(wizard):
    w = wizard(320)
    with w.page.expect_file_chooser() as chooser:
        w.page.click("#dropzone")
    assert chooser.value.is_multiple()
    chooser.value.set_files([])                 # answered, as a user closes the dialog
    # The Enter's chooser is seen because the page fixture keeps file-chooser interception on
    # (see the test below and conftest.py's `page`).
    w.page.focus("#dropzone")
    with w.page.expect_file_chooser():
        w.page.keyboard.press("Enter")


def test_file_chooser_interception_stays_on_between_two_choosers(wizard):
    """Playwright for Python turns file-chooser interception on when the page's first
    'filechooser' listener is added and off when the last one goes, at the end of each
    `expect_file_chooser`, without waiting for the browser to hear it. A key pressed right after
    can then reach Chromium while interception is off, and its chooser opens unseen: the flake of
    the Enter's chooser on a busy machine. The page fixture holds a listener for the page's whole
    life, so interception never goes off."""
    w = wizard(320)
    with w.page.expect_file_chooser() as chooser:
        w.page.click("#dropzone")
    chooser.value.set_files([])
    # the count Playwright itself reads to decide (ChannelOwner.on and .remove_listener)
    assert w.page._impl_obj.listener_count("filechooser") >= 1


def test_files_dropped_on_the_upload_area_are_added(wizard):
    w = wizard(320)
    w.run("""const t = new DataTransfer();
             t.items.add(new File([new Uint8Array(arg.a)], 'a.stl'));
             t.items.add(new File([new Uint8Array(arg.b)], 'b.stl'));
             document.getElementById('dropzone').dispatchEvent(new DragEvent('drop', {dataTransfer: t, bubbles: true, cancelable: true}));""",
          {"a": list(box_stl(b"a")), "b": list(box_stl(b"b"))})
    rows_settled(w, 2)
    assert w.page.locator("#parts-list .name").all_inner_texts() == ["a", "b"]


def test_the_upload_area_takes_the_mockups_drag_look_while_a_file_is_over_it(wizard):
    w = wizard(320)
    drag = "document.getElementById('dropzone').dispatchEvent(new DragEvent(arg, {dataTransfer: new DataTransfer(), bubbles: true, cancelable: true}));"
    looks = "return document.getElementById('dropzone').classList.contains('drag');"
    assert w.run(looks) is False
    for over, gone in (("dragenter", "dragleave"), ("dragover", "drop")):
        w.run(drag, over)
        assert w.run(looks) is True, over
        w.run(drag, gone)
        assert w.run(looks) is False, gone


def test_the_same_file_twice_is_one_row_with_quantity_2_and_the_other_units_another_row(wizard):
    w = wizard(320)
    data = box_stl(b"twice")
    choose(w, ("twice.stl", data))
    rows_settled(w, 1)
    choose(w, ("twice.stl", data))
    w.until("return wizard.parts.rows()[0].quantity === 2;")
    assert w.page.locator("#parts-list .part-qty").input_value() == "2"
    w.page.check("#upload-units input[value=in]")
    choose(w, ("twice.stl", data))
    rows_settled(w, 2)
    assert w.page.locator("#parts-list .dims").nth(1).inner_text() == "2.000 × 2.000 × 0.188 in"
    assert [p for p, _ in uploads(w.server)] == ["/api/parts?units=mm", "/api/parts?units=in"]


def test_the_switch_is_kept_through_a_refresh(wizard):
    w = wizard(320)
    w.page.check("#upload-units input[value=in]")
    w.until("return wizard.parts.units() === 'in';")
    # the browser has stored it: a refresh before then may lose it
    assert w.run("return wizard.storage.choice('uploadUnits');") == "in"
    w.reload()
    w.until("return wizard.parts.units() === 'in';")   # and the step has drawn it
    assert w.page.locator("#upload-units input[value=in]").is_checked()


def test_a_quantity_cannot_be_typed_past_150_and_parts_past_150_give_the_red_message_and_next_off(wizard):
    w = wizard(320)
    choose(w, ("a.stl", box_stl(b"a")), ("b.stl", box_stl(b"b")))
    rows_settled(w, 2)
    first = w.page.locator("#parts-list .part-qty").nth(0)
    first.fill("200")
    assert first.input_value() == "150"
    first.press("Tab")
    w.until("return wizard.parts.rows()[0].quantity === 150;")
    holds = w.page.locator(f"{PARTS} .step-holds")
    assert holds.locator(".msg.error .what").inner_text() == "151 instances are too many to print together."
    assert holds.locator(".msg.error .todo").inner_text() == "Up to 150 can be printed together. Lower some quantities and print the rest later."
    assert w.page.locator("#parts-total .msg").count() == 0
    assert_at_the_top(w)
    assert w.page.locator("#btn-next").is_disabled()
    first.fill("149")
    first.press("Tab")
    w.until("return wizard.parts.rows()[0].quantity === 149;")
    assert holds.locator(".msg").count() == 0
    assert not w.page.locator("#btn-next").is_disabled()


@pytest.mark.parametrize("width", [320, 680])
def test_the_red_message_that_holds_next_comes_into_sight_when_a_quantity_low_in_the_list_makes_it(wizard, width):
    """The final review, round 1: with eight parts the list runs past the panel; a quantity typed
    low in it that passes 150 instances brings the red message at the top into sight."""
    w = wizard(width)
    choose(w, *[(f"p{n}.stl", box_stl(f"p{n}".encode())) for n in range(8)])
    rows_settled(w, 8)
    last = w.page.locator("#parts-list .part-qty").nth(7)
    last.scroll_into_view_if_needed()
    w.run("const b = document.querySelector('#wiz-body'); b.scrollTop = b.scrollHeight;")
    assert w.run("return document.querySelector('#wiz-body').scrollTop;") > 0
    last.fill("150")
    last.press("Tab")
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 1;")
    box =w.page.locator(f"{PARTS} .step-holds .msg.error").bounding_box()
    body = w.run("const r = document.querySelector('#wiz-body').getBoundingClientRect(); return [r.top, r.bottom];")
    assert body[0] - 1 <= box["y"] and box["y"] + box["height"] <= body[1] + 1, (box, body)
    assert w.page.locator("#btn-next").is_disabled()


def assert_at_the_top(w):
    """The holds sit at the top of the step: under its title, above the upload area."""
    title = w.page.locator(f"{PARTS} h2").bounding_box()
    holds = w.page.locator(f"{PARTS} .step-holds").bounding_box()
    upload = w.page.locator("#parts-upload").bounding_box()
    assert title["y"] + title["height"] <= holds["y"] < upload["y"]


def hold_look(w, locator):
    """What makes a message's style: its border colours, background and its first line's look."""
    return w.page.evaluate("""(el) => {
        const s = getComputedStyle(el), what = getComputedStyle(el.querySelector('.what'));
        return [s.borderTopColor, s.borderLeftColor, s.borderLeftWidth, s.backgroundColor, s.borderRadius,
                what.color, what.fontWeight];
    }""", locator.element_handle())


def test_a_twenty_sixth_part_is_refused_by_a_red_message_at_the_top_in_the_same_style_as_too_many_instances(wizard):
    w = wizard(320)
    choose(w, *[(f"p{i}.stl", box_stl(f"p{i}".encode())) for i in range(25)])
    rows_settled(w, 25)
    w.page.locator("#parts-list .part-qty").nth(0).fill("130")
    w.page.locator("#parts-list .part-qty").nth(0).press("Tab")
    choose(w, ("Gusset Plate.stl", box_stl(b"gusset")))
    holds = w.page.locator(f"{PARTS} .step-holds .msg.error")
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 2;")
    assert holds.locator(".what").all_inner_texts() == [
        "154 instances are too many to print together.",
        "Up to 25 different parts can be printed together, so Gusset Plate was not added."]
    assert holds.nth(1).locator(".todo").inner_text() == "Remove a part to make room, or print it later."
    assert w.page.locator("#notices .notice").count() == 0
    assert hold_look(w, holds.nth(0)) == hold_look(w, holds.nth(1))
    assert_at_the_top(w)
    # the refusal closes by its ×; the lasting message has none
    assert holds.nth(0).locator(".n-x").count() == 0
    holds.nth(1).locator(".n-x").click()
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 1;")
    assert w.problems == []


def test_a_message_already_shown_stays_in_place_as_others_come_and_go_so_it_is_not_read_out_again(wizard):
    """The holds' box is a polite live region: a message removed and put back would be read out
    again. A refusal coming or going leaves the instance message's element alone."""
    w = wizard(320)
    choose(w, *[(f"p{i}.stl", box_stl(f"p{i}".encode())) for i in range(25)])
    rows_settled(w, 25)
    w.page.locator("#parts-list .part-qty").nth(0).fill("130")
    w.page.locator("#parts-list .part-qty").nth(0).press("Tab")
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 1;")
    w.run("window.__first = document.querySelector('.step-holds .msg'); window.__gone = []; "
          "new MutationObserver((list) => { for (const m of list) window.__gone.push(...[...m.removedNodes].map((n) => n.textContent)); })"
          ".observe(document.querySelector('.step-holds'), { childList: true });")
    choose(w, ("Gusset Plate.stl", box_stl(b"gusset")))
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 2;")
    w.page.locator(f"{PARTS} .step-holds .msg.error").nth(1).locator(".n-x").click()
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 1;")
    assert w.run("return document.querySelector('.step-holds .msg') === window.__first;")
    gone = w.run("return window.__gone;")
    assert len(gone) == 1 and "Gusset Plate" in gone[0], gone
    assert w.problems == []


OUTRUNS = """() => [...document.querySelectorAll('.step-holds .msg')].flatMap((m) => {
    const box = m.getBoundingClientRect(); const right = box.right - parseFloat(getComputedStyle(m).borderRightWidth);
    return [...m.querySelectorAll('.what, .todo')].filter((t) => { const r = document.createRange(); r.selectNodeContents(t);
        return [...r.getClientRects()].some((c) => c.right > right + 0.5); }).map((t) => t.textContent); })"""


@pytest.mark.parametrize("name", ["A" * 120, "Bracket_left_side_rev3_final_export_from_cad_tool_v2"])
def test_a_long_part_name_wraps_inside_the_twenty_sixth_parts_message(wizard, name):
    w = wizard(320)
    choose(w, *[(f"p{i}.stl", box_stl(f"p{i}".encode())) for i in range(25)])
    rows_settled(w, 25)
    choose(w, (f"{name}.stl", box_stl(b"long")))
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 1;")
    assert name in w.page.locator(f"{PARTS} .step-holds .msg .what").inner_text()
    assert w.page.evaluate(OUTRUNS) == []
    assert no_sideways_scroll(w.page) == []


def test_closing_a_refusal_by_the_keyboard_keeps_focus_in_the_step(wizard):
    w = wizard(320)
    choose(w, *[(f"p{i}.stl", box_stl(f"p{i}".encode())) for i in range(25)])
    rows_settled(w, 25)
    choose(w, ("one.stl", box_stl(b"one")), ("two.stl", box_stl(b"two")))
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 2;")
    # the first refusal's × by the keyboard: focus goes to the next refusal's ×
    w.page.focus(f"{PARTS} .step-holds .msg >> nth=0 >> .n-x")
    w.page.keyboard.press("Enter")
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 1;")
    assert w.page.evaluate("document.activeElement.matches('.step-holds .n-x')")
    # the last one's: focus goes to the upload area, the first thing of the step
    w.page.keyboard.press("Enter")
    w.until("return document.querySelectorAll('.step-holds .msg.error').length === 0;")
    assert w.page.evaluate("document.activeElement.id") == "dropzone"
    assert w.problems == []


def test_removing_a_part_drops_its_row(wizard):
    w = wizard(320)
    choose(w, ("gone.stl", box_stl(b"gone")))
    rows_settled(w, 1)
    w.page.click("#parts-list .remove")
    w.until("return wizard.parts.rows().length === 0;")
    assert w.page.locator("#parts-list .part-item").count() == 0
    assert w.page.locator("#parts-total").inner_text() == "No parts yet."


# ---- the notifications

def test_a_file_over_the_size_limit_is_refused_by_the_page_with_nothing_sent(wizard):
    w = wizard(320)
    choose(w, ("bracket.stl", b"\x00" * 7_864_321))           # one byte over 7.5 × 1,048,576
    w.page.wait_for_selector("#notices .notice.error")
    assert w.page.locator("#notices .n-what").inner_text() == \
        "bracket.stl is 7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added."
    assert w.page.locator("#notices .n-todo").inner_text() == "Export it again from your CAD program at a coarser resolution."
    assert uploads(w.server) == []
    assert w.page.locator("#parts-list .part-item").count() == 0


def test_a_file_the_browser_cannot_read_is_a_notification_and_the_others_are_added_and_an_over_size_file_is_never_read(wizard):
    w = wizard(320)
    # Chromium's own failure of a file moved or deleted after it was chosen, for two of the files;
    # the over-size one must be refused by its size before anything reads it.
    w.page.evaluate("""() => {
        const read = File.prototype.arrayBuffer;
        File.prototype.arrayBuffer = function () {
            if (this.name === 'gone.stl' || this.name === 'huge.stl') {
                window.unreadable = (window.unreadable || 0) + 1;
                return Promise.reject(new DOMException('A requested file or directory could not be found.', 'NotReadableError'));
            }
            return read.call(this);
        };
    }""")
    choose(w, ("good.stl", box_stl(b"good")), ("gone.stl", box_stl(b"gone")))
    rows_settled(w, 1)
    assert w.page.locator("#parts-list .name").all_inner_texts() == ["good"]
    notice = w.page.locator("#notices .notice.error")
    assert notice.locator(".n-what").inner_text() == "gone.stl could not be read, so it was not added."
    assert notice.locator(".n-todo").inner_text() == "Your other parts are fine. Check that the file is still there, then add it again."
    assert w.run("return window.unreadable;") == 1
    choose(w, ("huge.stl", b"\x00" * 7_864_321))
    w.page.wait_for_selector("#notices .n-what:text-is('huge.stl is 7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added.')")
    assert w.run("return window.unreadable;") == 1
    assert [p for p, _ in uploads(w.server)] == ["/api/parts?units=mm"]
    assert w.problems == []


def test_a_part_the_slice_service_refuses_is_a_notification_naming_it_and_no_row(wizard):
    w = wizard(320)
    w.page.check("#upload-units input[value=in]")      # read in inches, so the reminder follows
    choose(w, ("kept.stl", box_stl(b"kept")))
    rows_settled(w, 1)
    w.server.script("POST", "/api/parts", (422, error_report("slice.part_too_large")))
    choose(w, ("Shooter Hood Rib.stl", box_stl(b"rib")))
    w.page.wait_for_selector("#notices .notice.error")
    report = error_report("slice.part_too_large")
    assert w.page.locator("#notices .n-what").inner_text() == f"Shooter Hood Rib: {report['message']}"
    assert w.page.locator("#notices .n-todo").inner_text() == \
        f"Your other parts are fine. {report['remedy']} STL files are being read in inches."
    assert "fake detail" not in w.page.locator("#notices").inner_text()
    w.until("return wizard.parts.rows().length === 1;")
    assert w.page.locator("#parts-list .name").all_inner_texts() == ["kept"]


def test_a_warning_stays_on_its_row_in_amber_and_next_stays_on(wizard):
    w = wizard(320)
    data = box_stl(b"leaky")
    record = {**example("wizard-front/part-record.json"), "sha256": hashlib.sha256(data).hexdigest(), "units": "mm"}
    w.server.script("POST", "/api/parts", (201, record))
    choose(w, ("Gusset Plate.stl", data))
    rows_settled(w, 1)
    warning = w.page.locator("#parts-list .part-item .sub .msg.warn")
    assert warning.locator(".what").inner_text() == "This part is not watertight: its mesh has 14 open edges in 2 places."
    assert warning.locator(".todo").inner_text().startswith("It may still slice and print.")
    assert not w.page.locator("#btn-next").is_disabled()


def test_a_part_the_page_cannot_draw_is_not_added_with_the_wizards_notification_and_one_report(wizard):
    w = wizard(320)
    data = b"\x00" * 84
    choose(w, ("broken.stl", data))
    w.page.wait_for_selector("#notices .notice.error")
    assert w.page.locator("#notices .n-what").inner_text() == "broken: PenguinSlicer could not read this part's shape and did not add it."
    assert w.page.locator("#notices .n-todo").inner_text() == "Export the part again as a binary STL and add it again."
    w.until("return wizard.parts.rows().length === 0;")
    w.server.until_asked("/api/reports/failure", 1)
    sent = reports(w.server)
    assert [(r["what"], r["part_sha256"]) for r in sent] == [("part_not_drawable", hashlib.sha256(data).hexdigest())]


def test_a_part_whose_upload_is_slow_says_so_on_its_row_at_4_s(wizard):
    w = wizard(320)
    w.page.route("**/api/parts*", lambda route: route.abort())
    choose(w, ("far.stl", box_stl(b"far")))
    w.page.wait_for_selector("#parts-list .part-item.arriving")
    assert w.page.locator("#parts-list .dims").inner_text() == "Uploading…"
    assert w.page.locator("#parts-list .arrive-bar").is_visible()
    w.until("return wizard.api.waiting() === 1;")
    w.page.clock.run_for(3900)
    assert w.page.locator("#parts-list .dims").inner_text() == "Uploading…"
    w.page.clock.run_for(100)
    w.page.wait_for_selector("#parts-list .dims.slow")
    assert w.page.locator("#parts-list .dims").inner_text() == "Taking longer than usual; still trying…"
    assert w.page.locator("#parts-list .part-qty").is_disabled()
    assert w.page.locator("#parts-total").inner_text() == "0 parts, 0 instances on one plate; 1 more arriving."
    assert not w.page.locator("#btn-next").is_disabled()


def test_a_part_the_browser_could_not_save_has_the_amber_line(page, front_server):
    page.add_init_script("""
        const put = IDBObjectStore.prototype.put;
        IDBObjectStore.prototype.put = function (value, key) {
            if (typeof key === 'string' && key.startsWith('part-bytes/')) throw new DOMException('The quota has been exceeded.', 'QuotaExceededError');
            return put.call(this, value, key);
        };""")
    from tests_browser.conftest import Wizard
    w = Wizard(page, front_server, 320)
    choose(w, ("unsaved.stl", box_stl(b"unsaved")))
    rows_settled(w, 1)
    assert w.page.locator("#parts-list .sub .not-saved").inner_text() == \
        "This part could not be saved in this browser, so a refresh will lose it."


# ---- Remove all parts

def test_remove_all_parts_with_parts_asks_first_in_the_same_words_and_cancel_changes_nothing(wizard):
    w = wizard(320)
    choose(w, ("a.stl", box_stl(b"a")))
    rows_settled(w, 1)
    assert w.page.locator(f"{PARTS} .remove-all .btn").inner_text() == "Remove all parts"
    w.page.click(f"{PARTS} .remove-all .btn")
    assert w.page.locator(".confirm-pop p").inner_text() == "Remove all parts?"
    assert w.page.locator(".confirm-pop .btn").all_inner_texts() == ["Cancel", "Remove all"]
    assert "plate" not in w.page.locator(".confirm-pop").inner_text().lower()
    w.page.keyboard.press("Escape")
    assert w.page.locator(".confirm-pop").count() == 0
    assert w.page.locator("#parts-list .part-item").count() == 1
    w.page.click(f"{PARTS} .remove-all .btn")
    w.page.click(".confirm-pop .btn:text-is('Cancel')")
    assert w.page.locator(".confirm-pop").count() == 0
    assert w.page.locator("#parts-list .part-item").count() == 1


def test_remove_all_parts_under_a_long_list_asks_above_itself_inside_the_panel(wizard):
    w = wizard(320, 600)
    choose(w, *[(f"p{i}.stl", box_stl(f"p{i}".encode())) for i in range(6)])
    rows_settled(w, 6)
    # From phase 3 the Sign out line under Back and Next makes the footer tall enough for the
    # question to fit under the button, over the footer; without it, as in Onshape's panel, it
    # does not, which is the case shown here.
    w.run("document.getElementById('nav-foot').hidden = true;")
    w.page.evaluate("() => { const b = document.getElementById('wiz-body'); b.scrollTop = b.scrollHeight; }")
    w.page.click(f"{PARTS} .remove-all .btn")
    box = w.page.locator(".confirm-pop").bounding_box()
    button = w.page.locator(f"{PARTS} .remove-all .btn").bounding_box()
    panel = w.page.locator("#wizard").bounding_box()
    assert box["y"] + box["height"] <= button["y"]
    assert box["y"] >= panel["y"] and box["y"] + box["height"] <= panel["y"] + panel["height"]
    assert w.page.evaluate("document.documentElement.scrollTop") == 0


def test_remove_all_parts_confirmed_empties_the_plate_with_a_new_plate_id_and_keeps_the_filament_and_profile(wizard):
    w = wizard(320)
    choose(w, ("a.stl", box_stl(b"a")))
    rows_settled(w, 1)
    before = w.run("return {plate: wizard.store.get().plateId, settings: wizard.storage.plate().settings};")
    w.page.click(f"{PARTS} .remove-all .btn")
    w.page.click(".confirm-pop .btn.primary")
    w.until("return wizard.parts.rows().length === 0 && wizard.store.get().plateId !== arg;", before["plate"])
    assert w.page.locator("#parts-list .part-item").count() == 0
    assert w.run("return wizard.storage.plate().settings;") == before["settings"]
    assert w.page.locator("#btn-next").is_disabled()


def test_remove_all_parts_shows_only_while_the_plate_holds_parts(wizard):
    w = wizard(320)
    assert not w.page.locator(f"{PARTS} .remove-all .btn").is_visible()
    choose(w, ("a.stl", box_stl(b"a")))
    w.page.wait_for_selector(f"{PARTS} .remove-all .btn", state="visible")
    w.page.click("#parts-list .remove")
    w.page.wait_for_selector(f"{PARTS} .remove-all .btn", state="hidden")


# ---- hostile names and the widths

def test_a_hostile_file_name_is_shown_as_text(wizard):
    w = wizard(320)
    name = '<img src=x onerror="window.hacked=1">.stl'
    choose(w, (name, box_stl(b"hostile")))
    rows_settled(w, 1)
    assert w.page.locator("#parts-list .name").inner_text() == '<img src=x onerror="window.hacked=1">'
    assert w.page.locator("#parts-list .name img").count() == 0
    assert w.page.evaluate("window.hacked") is None


def test_the_parts_step_with_long_names_a_warning_and_the_red_message_has_no_sideways_scroll(wizard):
    w = wizard(320)
    data = box_stl(b"leaky")
    record = {**example("wizard-front/part-record.json"), "sha256": hashlib.sha256(data).hexdigest(), "units": "mm"}
    w.server.script("POST", "/api/parts", (201, record))
    choose(w, ("A part with a very long name that goes on and on without stopping anywhere.stl", data),
           ("Averyveryverylongnamewithnospacesatallthatcannotwrapanywhereatall.stl", box_stl(b"b")))
    rows_settled(w, 2)
    w.page.locator("#parts-list .part-qty").nth(0).fill("150")
    w.page.locator("#parts-list .part-qty").nth(0).press("Tab")
    w.page.wait_for_selector(f"{PARTS} .step-holds .msg.error")
    for width in (320, 479, 480, 519, 520, 679, 680):
        w.width(width)
        assert no_sideways_scroll(w.page) == [], width
        # one column at every width, at most 480 px wide, held at the left (phase 2 review, item 3)
        lists = w.page.locator("#parts-list").bounding_box()
        rows = [w.page.locator("#parts-list .part-item").nth(i).bounding_box() for i in range(2)]
        body = w.page.locator("#wiz-body").bounding_box()
        assert rows[0]["x"] == rows[1]["x"] == lists["x"], width
        assert rows[1]["y"] > rows[0]["y"], width
        assert lists["width"] <= 480, width
        assert lists["x"] - body["x"] == pytest.approx(16, abs=0.5), width   # the panel's edge (type.css)
        if width >= 680:
            assert lists["width"] == 480
    assert w.problems == []
