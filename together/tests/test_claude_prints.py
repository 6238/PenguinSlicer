"""A print through Claude, joined: the fake Claude, the real front server with the real plate engine
in Node, the real slice service with its stand-in Orca, the real relay and printer connector and the
simulated printer.

What no faster test shows: that the real plate engine and the real front server agree on every
message of a whole print, the design's bytes, the plate's and the pictures among them, that the
engine's requests meet the real slice service and relay, and that a following survives the end of the
process that began it. Each half's own rules are tested in its own suite on a stand-in of the
other.

Every wait is for a line a process writes or the end of a progress stream; the following is asked
about when the print has ended, not every half minute."""

import pytest

from joined.claude import SETTINGS, Claude
from joined.paths import ROOT
from test_printer import no_secret_in, paired

DESIGN = ROOT / "wizard" / "tests" / "fixtures" / "design-files" / "nightstand-phone-bracket.3mf"


@pytest.mark.front_env(**SETTINGS)
@pytest.mark.scenario("nozzle_new_form")
def test_a_design_is_printed_through_claude_across_a_restart_of_the_front_server(
        page, front_server, connector, simulated_printer):
    _code, printer = paired(page, front_server, connector, simulated_printer)
    claude = Claude(front_server).connected(page)
    assert "start_print" in claude.tools()

    # The design, from Claude's workspace to a plate for the printer.
    [seen] = [one for one in claude.use("see_printers")[0]["printers"] if one["id"] == printer]
    plate = claude.use("make_plate")[0]["plate"]
    upload = claude.add_file(DESIGN.name, DESIGN.read_bytes())
    added, pictures = claude.use("add_parts", plate=plate, upload=upload)
    assert added["added"] and pictures, added
    chosen, _pictures = claude.use("choose_settings", plate=plate, printer=seen["name"], filament="PETG",
                                   profile="Structural", as_designed="all")
    assert not chosen["refused"] and all(part["own_settings"] for part in chosen["parts"]), chosen
    claude.use("arrange_plate", plate=plate, steps=[{"do": "arrange"}])

    # Sliced, and sent.
    page.follow(claude.use("slice_plate", plate=plate)[0]["slice"])
    sliced, _pictures = claude.use("see_slice", plate=plate, download=True)
    assert sliced["state"] == "done", sliced
    status, _headers, sliced_file = claude.send("GET", sliced["download_address"], {}, None)
    assert status == 200
    sources = claude.use("see_print_choices", plate=plate, printer=printer)[0]["sources"]
    source = next((one for one in sources if one.get("preselected")), sources[0])["source"]
    simulated_printer.hold_end()
    started, _pictures = claude.use("start_print", plate=plate, slice=sliced["slice"], printer=printer,
                                    source=source)
    following = claude.call("see_print", {"print": started["print"], "until": "news"})
    assert following["status"] == "working", following

    # A release in the middle of the print: the connection, the plate and the following go on.
    front_server.stop()
    front_server.restart()
    task = {"taskId": following["taskId"]}
    assert claude.ask("tasks/get", task)["status"] == "working"
    assert claude.use("see_plate", plate=plate)[0]["plate"] == plate
    simulated_printer.let_end()
    over = claude.follow(following, lambda _s: front_server.running.wait_for_event("delivery_ended"))
    ending = over["result"]["structuredContent"]["ending"]
    assert (over["status"], ending["how"]) == ("completed", "done"), over
    assert list(simulated_printer.received().values()) == [sliced_file]

    # The whole of it can be read from the log, and no secret is there.
    connector.stop()
    front_server.stop()
    lines = front_server.gathered()
    used = [line["tool"] for line in lines if line["event"] == "claude_tool_call"]
    assert used[:2] == ["connect_to_penguinslicer", "see_printers"] and {"add_parts", "slice_plate", "start_print"} <= set(used)
    assert not [line for line in lines if line.get("code") == "claude.unexpected"]
    no_secret_in(lines, claude.tokens["access_token"], claude.tokens["refresh_token"],
                 sliced["download_address"].rsplit("/", 1)[1])
