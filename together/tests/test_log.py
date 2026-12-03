"""The log across the seam: the front server gathers the slice service's lines
(`GET /log?after=<n>`) into the log folder, each placed in its group, none twice."""

from joined.plates import clamp_plate


def test_the_gathered_log_holds_the_slice_services_lines_in_their_group(page, slice_service, front_server):
    accepted = page.submit(clamp_plate(page))
    assert page.stream(accepted["id"]).wait_closed().final["state"] == "done"

    # The front server gathers once at start and then every 5 seconds. A front server started
    # now gathers at once, from where the one before it stopped; it is stopped once the
    # slice service has answered its request, and its stop writes what it gathered.
    # The slice service writes no line for an answer it gives, so the sign is the front
    # server's own: its first gathering after the start says where it went on from.
    front_server.stop()
    front_server.restart()
    front_server.running.wait_for_event("slice_log_resumed")
    front_server.stop()

    gathered = sorted((line for line in front_server.gathered() if line.get("component") == "slice"),
                      key=lambda line: line["n"])
    own = slice_service.lines()
    assert [line["n"] for line in gathered] == list(range(1, len(gathered) + 1)), "each line once"
    assert len(gathered) >= len([line for line in own if line.get("event") == "slice_job"])
    of_the_job = [line for line in gathered if line.get("job") == accepted["id"]]
    states = [line["state"] for line in of_the_job if line["event"] == "slice_job"]
    assert states[0] == "queued" and "done" in states and "file_deleted" in states
    for line in of_the_job:
        assert (line["user_key"], line["group"]) == ("dev-user", "dev-group")
        assert line["time"].endswith("Z") and len(line["time"]) == len("2026-11-27T22:14:05.123Z")
    # Each gathered line is the slice service's line as it wrote it, with `n` and the group.
    written = {(line.get("event"), line.get("state"), line.get("job")) for line in own}
    assert all((line.get("event"), line.get("state"), line.get("job")) in written for line in gathered)


def test_a_slice_service_stopped_just_after_writing_lines_exits_once_the_front_server_has_gathered_them(
        page, slice_service, front_server):
    """A deploy of the slice container loses none of its lines from the log bucket
    (contracts/slice-http-interface.md, "Gathered before it exits"): a slice service asked to
    stop writes its last lines (the slice job's, then its own stopping and stopped), waits for
    the front server's gathering, which asks again at once when the answer says `stopping`, and
    exits only on that receipt, well inside its bound of 10 seconds, which it would otherwise
    meet and say so in a line of its own. Its every line, the last included, is then in the
    front server's log folder."""
    accepted = page.submit(clamp_plate(page))
    assert page.stream(accepted["id"]).wait_closed().final["state"] == "done"

    slice_service.stop()
    assert slice_service.wait_stopped() == 0
    own = slice_service.lines()
    assert [line for line in own if line.get("event") == "slice_service_lines_not_gathered"] == [], \
        "the slice service met its bound: the front server never gathered its last lines"
    stopped = [line for line in own if line.get("event") == "slice_service_stopped"]
    assert [line["how"] for line in stopped] == ["drained"]

    # The front server writes what it gathered to the log folder at its own stop.
    front_server.stop()
    gathered = [line for line in front_server.gathered() if line.get("component") == "slice"]
    events = [line.get("event") for line in sorted(gathered, key=lambda line: line["n"])]
    assert events[-1] == "slice_service_stopped", events[-5:]
    assert "slice_service_stopping" in events
    # Every line the slice service process wrote to its own output is in the log folder, once.
    numbers = sorted(line["n"] for line in gathered)
    assert numbers == list(range(1, len(numbers) + 1)), "each line once"
    assert len(gathered) == len([line for line in own if line.get("component") == "slice"])
    of_the_job = [line["state"] for line in gathered
                  if line.get("event") == "slice_job" and line.get("job") == accepted["id"]]
    assert of_the_job[0] == "queued" and "done" in of_the_job and "file_deleted" in of_the_job
