"""The report `sends` names the configuration's filament and profile of each send, from the
slice job's line of the same slice (`filament_name`, `profile_name`), read from as far back
as a sliced file lives before the span, so that "name not known" shows only when that line is
lost (the profiles design's details, "What the printer is told at Send")."""

import io
import json
from datetime import datetime, timezone

from penguin_front import log_reading
from penguin_front.buckets import FolderBucket
from penguin_front.sliced import SLICED_FILE_KEPT_S

#: Sat 2026-12-05 17:03:00 PT.
NOW = datetime(2026, 12, 6, 1, 3, 0, tzinfo=timezone.utc).timestamp()


class Clock:
    def now(self):
        return NOW


def write(folder, written, *lines, name_part="0a1b2c3d"):
    moment = datetime.fromisoformat(written.replace("Z", "+00:00"))
    FolderBucket(folder, Clock()).put(moment.strftime(f"%Y/%m/%d/%H%M%S-{name_part}.jsonl"),
                                      "\n".join(json.dumps(line) for line in lines).encode())


def send(time, slice_id):
    return {"time": time, "component": "relay", "event": "send", "status": 202, "group": "g1",
            "user_key": "u1", "slice": slice_id,
            "needs": {"material": "PETG", "filament_id": "GFG99", "nozzle_diameter_mm": 0.4,
                      "nozzle_flow": "standard"},
            "sources": [], "nozzle": None, "preselected": None, "print_from": None,
            "changed": False}


def sliced(time, slice_id, event="slice_submitted", **names):
    return {"time": time, "component": "front", "event": event, "group": "g1",
            "user_key": "u1", "slice": slice_id, **names}


def run(folder, *args):
    out, err = io.StringIO(), io.StringIO()
    status = log_reading.main(["--folder", str(folder), "--report", "sends", *args],
                              environ={}, stdout=out, stderr=err, clock=Clock())
    return status, out.getvalue().splitlines()


def test_the_slice_lines_are_read_from_as_long_before_the_span_as_a_sliced_file_lives():
    assert log_reading.SLICE_LINES_BEFORE.total_seconds() == SLICED_FILE_KEPT_S == 7200


def test_each_send_names_its_filament_and_profile_from_its_slices_line(tmp_path):
    folder = tmp_path / "log"
    # --since 2h is 15:03 PT (23:03 UTC); a slice of 13:31 PT is within the two hours before.
    write(folder, "2026-12-05T21:31:00Z",
          sliced("2026-12-05T21:30:00Z", "s0000001", filament_name="G-Flex PETG",
                 profile_name="Standard", config_filament_id="dgflex"),
          name_part="11111111")
    write(folder, "2026-12-05T20:30:00Z",          # 2 h 33 min before the span: not read
          sliced("2026-12-05T20:29:00Z", "s0000002", filament_name="PLA",
                 profile_name="Standard"), name_part="22222222")
    write(folder, "2026-12-06T00:50:00Z",
          sliced("2026-12-06T00:38:00Z", "s0000003", "slice_accepted",
                 filament_name="PETG", profile_name="name not known"),
          send("2026-12-06T00:40:00Z", "s0000001"),
          send("2026-12-06T00:41:00Z", "s0000002"),
          send("2026-12-06T00:42:00Z", "s0000003"),
          send("2026-12-06T00:43:00Z", "s0000004"),            # its slice's line lost
          name_part="33333333")
    status, out = run(folder, "--since", "2h", "--event", "send")
    assert status == 0
    assert out[2:] == [
        "Sat 12-05 16:40:00.000 PT  filament G-Flex PETG  profile Standard  Generic PETG  "
        "preselected none  sent none  as preselected  accepted",
        "Sat 12-05 16:41:00.000 PT  filament name not known  profile name not known  "
        "Generic PETG  preselected none  sent none  as preselected  accepted",
        "Sat 12-05 16:42:00.000 PT  filament PETG  profile name not known  Generic PETG  "
        "preselected none  sent none  as preselected  accepted",
        "Sat 12-05 16:43:00.000 PT  filament name not known  profile name not known  "
        "Generic PETG  preselected none  sent none  as preselected  accepted",
        "4 sends (4 accepted, 0 refused, 0 repeated), 0 changed"]


def test_a_slice_line_without_the_names_names_nothing_and_the_first_with_them_counts(
        tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:50:00Z",
          sliced("2026-12-06T00:30:00Z", "s0000001"),          # a line of before 1F's names
          sliced("2026-12-06T00:31:00Z", "s0000001", "slice_accepted", profile_name="Old"),
          {"time": "2026-12-06T00:32:00Z", "component": "slice", "event": "slice_job",
           "job": "s0000002", "filament_name": "From the job field", "profile_name": "P"},
          sliced("2026-12-06T00:33:00Z", "s0000002", filament_name="Later",
                 profile_name="Later"),
          send("2026-12-06T00:40:00Z", "s0000001"),
          send("2026-12-06T00:41:00Z", "s0000002"))
    _status, out = run(folder, "--since", "2h")
    assert [text.split("  Generic PETG")[0] for text in out[2:4]] == [
        "Sat 12-05 16:40:00.000 PT  filament name not known  profile name not known",
        "Sat 12-05 16:41:00.000 PT  filament From the job field  profile P"]


def test_a_send_whose_choice_is_not_known_still_names_its_filament_and_profile(tmp_path):
    folder = tmp_path / "log"
    write(folder, "2026-12-06T00:50:00Z",
          sliced("2026-12-06T00:30:00Z", "s0000001", filament_name="PETG",
                 profile_name="Structural"),
          dict(send("2026-12-06T00:40:00Z", "s0000001"), needs=None, changed=None))
    _status, out = run(folder, "--since", "2h")
    assert out[2] == ("Sat 12-05 16:40:00.000 PT  filament PETG  profile Structural  -  "
                      "choice not known  accepted")
