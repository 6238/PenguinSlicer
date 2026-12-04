"""The log across the seam: the front server gathers the slice service's lines
(`GET /log?after=<n>`) into the log folder, none twice, and a stopping slice service exits only
once they are gathered. The front server gathers every 0.05 s in the run
(`PENGUIN_LOG_GATHER_S`, `joined.servers.FRONT_INTERVALS`; 5 s by default), so the stopping
slice service waits for no interval. Where each line is placed, its group, is held by the front
server's own suite."""

from joined.plates import clamp_plate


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
