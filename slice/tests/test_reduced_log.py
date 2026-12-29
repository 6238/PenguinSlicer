"""The reduced record (reduced_log.py): the shared texts, every line the slice service can
write, and who decides that a line is kept whole."""
import json

import pytest
from helpers import CONTRACTS, box_stl, in_full, part_entry, submit, upload
from penguin_slice import reduced_log, sentry
from penguin_slice.jobs import JobPool, SafeLog
from penguin_slice.web import create_app, remove_job_files
from sentry_helpers import IPV4, IPV6, PART, SERIAL
from test_sentry_planted import every_routed_line, run_every_path
from test_web import ImmediateExecutor

TEXTS = json.loads((CONTRACTS / "examples" / "reduced-texts.json").read_text(encoding="utf-8"))["cases"]
PLANTED = (PART, "PLANTED_PART", IPV4, IPV6, SERIAL)


@pytest.mark.parametrize("case", TEXTS, ids=[case["text"][:30] for case in TEXTS])
def test_a_text_is_kept_as_the_contract_says_and_a_kept_one_stays(case):
    kept = reduced_log.text(case["text"], case["names"])
    assert kept == case["kept"]
    assert reduced_log.text(kept, case["names"]) == kept


def test_nothing_planted_is_in_any_line_a_group_not_kept_in_full_has_written_or_sent(
        tmp_path, monkeypatch, fake_sender, capsys):
    written = []
    writes = SafeLog.__call__

    def read_after(log, *args, **kwargs):
        if written.append not in log.after:
            log.after.append(written.append)
        return writes(log, *args, **kwargs)
    monkeypatch.setattr(SafeLog, "__call__", read_after)
    sent, lines = run_every_path(tmp_path, monkeypatch, fake_sender, full=False)
    assert {line["event"] for line in written} >= set(sentry.ROUTES)
    assert len(sent) >= 5 and len(lines) >= 10
    everything = json.dumps([written, sent, lines]) + capsys.readouterr().err
    assert [value for value in PLANTED if value in everything] == []


def test_a_line_kept_in_full_is_whole_and_says_so():
    written = []
    log = SafeLog(written.append)
    given = every_routed_line()
    for line in given:
        log(line, full=True)
    assert written == [{**line, "in_full": True} for line in given]


def test_a_reduced_slice_job_keeps_what_finds_and_measures_it():
    entry = {"event": "slice_job", "job": "j18b82be40bed9734", "state": "done", "user_key": "a" * 24, "wall_s": 2.5,
             "printer": "Bambu Lab H2S 0.6 nozzle", "overrides": {"wall_loops": "3", "sparse_infill_density": "40%"},
             "parts": {"k1": {"name": "done", "sha256": "ab" * 32, "triangles": 12, "size_mm": [1.0, 2.0, 3.0]},
                       "k2": {"name": "Arm (v2)", "sha256": "cd" * 32, "triangles": 8, "size_mm": [1.0, 2.0, 3.0]}},
             "instances": [{"name": "Arm__v2_ #1", "ref": "k2", "x": 4.0}], "file": "done_plus1-20261229-0810.gcode.3mf",
             "orca_sentence": "Arm__v2_ #1 has an empty layer", "a_field_added_later": "Arm (v2)"}
    assert reduced_log.reduced(entry) == {
        **{key: value for key, value in entry.items() if key != "a_field_added_later"},
        "parts": {"k1": {**entry["parts"]["k1"], "name": "part 1"}, "k2": {**entry["parts"]["k2"], "name": "part 2"}},
        "instances": [{"name": "part 2 #1", "ref": "k2", "x": 4.0}], "file": "part 1_plus1-20261229-0810.gcode.3mf",
        "orca_sentence": "part 2 #1 has an empty layer"}


def test_the_front_servers_word_for_the_request_holds_for_the_slice_jobs_every_line(tmp_path):
    def slices(client):
        logs = []

        def fails(job_id, payload, context):
            raise ValueError("no layer")
        pool = JobPool(fails, executor=ImmediateExecutor(), log=logs.append, cleanup=remove_job_files)
        app = create_app(tmp_path / client, pool, start_sweeper=False, log=logs.append)
        made = in_full(app.test_client()) if client == "full" else app.test_client()
        box = box_stl(20, 20, 10)
        assert upload(made, box).status_code == 201
        job = submit(made, {"plate_id": "p", "submission_id": "s", "parts": {"box": part_entry(PART, box)},
                            "instances": [{"ref": "box", "orientation": "+z", "angle": 0, "x": 90.0, "y": 90.0}]})
        assert job.status_code == 202
        return [line for line in logs if line["event"] in ("part_upload", "slice_job")]

    whole, short = slices("full"), slices("reduced")
    assert [line["state"] for line in whole] == [line["state"] for line in short]
    assert len(whole) >= 3 and all(line["in_full"] for line in whole) and PART in json.dumps(whole)
    assert not any("in_full" in line for line in short) and PART not in json.dumps(short)
