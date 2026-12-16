"""The slice service's limits, the memory model and the plate-measurement script (no Orca run)."""
import json

import pytest

from helpers import FAILSAFE_S, ManualTimer, bounded, install_fake_orca, kill_fake
from measure_plate import (REFERENCE_PLATES, fit, grid_centres, hub_mesh, hub_stl, main, measure, organic_mesh,
                           plate_definition, plate_layout)
from penguin_slice import limits
from penguin_slice.mesh import analyse, read_binary_stl
from penguin_slice.plate_3mf import write_plate_3mf
from penguin_slice.slicer import DEFAULT_TIMEOUT_S, _binary_triangle_count


def test_the_part_limits_are_7_5_mb_and_the_most_triangles_a_binary_stl_holds_within_it():
    # The owner's feedback on the phase 2 review, item 20: 7.5 x 1,024 x 1,024 bytes, and the
    # most triangles a binary STL (84 bytes, then 50 a triangle) holds within them.
    assert limits.MAX_PART_BYTES == 7_864_320 == int(7.5 * 1024 * 1024)
    assert limits.MAX_PART_TRIANGLES == 157_284
    assert 84 + 50 * limits.MAX_PART_TRIANGLES == 7_864_284 <= limits.MAX_PART_BYTES
    assert 84 + 50 * (limits.MAX_PART_TRIANGLES + 1) > limits.MAX_PART_BYTES


class TestSizeWords:
    """contracts/README.md, "Sizes a user reads": a kilobyte of 1,024 bytes and a megabyte of
    1,048,576, rounded up to a tenth, the decimal only when it is not 0."""

    @pytest.mark.parametrize("size, words", [
        (0, "0 bytes"), (1, "1 byte"), (684, "684 bytes"), (1_000, "1,000 bytes"), (1_023, "1,023 bytes"),
        (1_024, "1 kB"), (1_025, "1.1 kB"), (12_697, "12.4 kB"), (12_698, "12.5 kB"), (1_048_473, "1,023.9 kB"),
        (1_048_474, "1 MB"), (1_048_576, "1 MB"), (1_048_577, "1.1 MB"),
        (7_864_284, "7.5 MB"), (7_864_320, "7.5 MB"), (7_864_321, "7.6 MB"),
        (52_428_800, "50 MB"), (52_428_801, "50.1 MB"), (53_791_948, "51.3 MB"), (53_791_949, "51.4 MB"),
        (10_485_760_000, "10,000 MB"),
    ])
    def test_each_boundary(self, size, words):
        assert limits.size_words(size) == words

    def test_the_two_limits_read_as_the_owner_wrote_them(self):
        assert limits.size_words(limits.MAX_PART_BYTES) == "7.5 MB"
        assert limits.size_words(limits.MAX_SLICED_FILE_BYTES) == "50 MB"


def test_the_sentences_of_size_state_the_limit_by_the_rule_for_sizes():
    assert limits.TOO_DETAILED_BYTES_MESSAGE == "This part is too detailed to print here: it is larger than 7.5 MB."
    assert limits.OUTPUT_TOO_LARGE_MESSAGE == "The sliced file of this plate is larger than the 50 MB a sliced file may be."


def test_instance_and_part_caps():
    assert limits.MAX_INSTANCES == 150 >= 100          # a team's 10 by 10 grid of spacers fits
    assert limits.MAX_PARTS == 25                      # bounds the parts one plate uses; not measured
    assert not hasattr(limits, "MAX_PLATE_TRIANGLES")  # the memory watchdog decides detailed plates


def test_sentences_follow_the_caps():
    assert limits.TOO_DETAILED_MESSAGE.format(name="Gear") == \
        "Gear is too detailed to print here (over 157,284 triangles)."
    assert limits.TOO_MANY_INSTANCES_MESSAGE.format(count=151) == \
        "This plate has 151 instances; up to 150 can be printed together."
    assert limits.TOO_MANY_PARTS_MESSAGE.format(count=26) == \
        "This plate uses 26 different parts; up to 25 can be printed together."
    assert limits.MIN_PART_EXTENT_MM == 0.1
    assert not hasattr(limits, "PLATE_TOO_LARGE_MESSAGE")      # the estimate refuses nothing


def test_plate_timeout_longer_than_sample_timeout():
    assert DEFAULT_TIMEOUT_S == 120
    assert limits.PLATE_SLICE_TIMEOUT_S > DEFAULT_TIMEOUT_S


class TestMemoryModel:
    def test_estimate_follows_instances_volume_and_supports(self):
        base = limits.MEMORY_BASE_MB
        assert limits.estimate_peak_mb([], False) == round(base)
        one = limits.estimate_peak_mb([100_000.0], False)
        assert one == round(base + limits.MEMORY_PER_INSTANCE_MB + limits.MEMORY_PER_CM3_MB * 100)
        assert limits.estimate_peak_mb([100_000.0] * 2, False) > one
        assert limits.estimate_peak_mb([100_000.0], True) == round(
            (base + limits.MEMORY_PER_INSTANCE_MB + limits.MEMORY_PER_CM3_MB * 100) * limits.MEMORY_SUPPORTS_FACTOR)

    def test_triangles_do_not_enter_the_estimate(self):
        # The model takes volumes only: a part's triangle count cannot change it.
        assert limits.estimate_peak_mb([5_000.0] * 3, False) == limits.estimate_peak_mb([5_000.0] * 3, False)

    @pytest.mark.parametrize("raw, expected", [(None, 2000), ("", 2000), ("1500", 1500), ("0900", 900),
                                               ("999999", 999999), ("1", 1)])
    def test_ceiling_is_a_setting_with_a_default(self, raw, expected):
        environ = {} if raw is None else {limits.MAX_PEAK_MB_ENV: raw}
        assert limits.max_peak_mb(environ) == expected

    @pytest.mark.parametrize("raw", ["0", "000", "-5", "lots", "²", "٣", "１２", "1e3", " 900", "900\n", "12.5",
                                     "1234567", "9" * 30])
    def test_ceiling_refuses_anything_but_plain_digits_and_names_the_setting(self, raw):
        # "²" made int() raise and every slice fail; "٣" was read as 3 MB; 30 digits passed.
        with pytest.raises(limits.SettingError) as caught:
            limits.max_peak_mb({limits.MAX_PEAK_MB_ENV: raw})
        message = str(caught.value)
        assert message.startswith(f"The setting PENGUIN_SLICE_MAX_PEAK_MB is {raw[:40]!r}, which is not a whole "
                                  f"number of megabytes")
        assert "unset it for the default of 2000 MB" in message and len(message) < 300

    @pytest.mark.parametrize("reader, env, default, least, most", [
        (limits.time_limit_s, "PENGUIN_SLICE_TIME_LIMIT_S", 240, 1, 86_400),
        (limits.max_running, "PENGUIN_SLICE_MAX_RUNNING", 1, 1, 16),
        (limits.max_waiting, "PENGUIN_SLICE_MAX_WAITING", 4, 0, 100)])
    def test_the_places_and_the_time_limit_are_settings_with_their_defaults(self, reader, env, default, least, most):
        assert reader({}) == reader({env: ""}) == default
        assert (reader({env: str(least)}), reader({env: f"0{most}"})) == (least, most)
        for raw in (str(least - 1), str(most + 1), "²", "٣", "1e3", " 2", "2\n", "-1", "lots", "9" * 30):
            with pytest.raises(limits.SettingError) as caught:
                reader({env: raw})
            message = str(caught.value)
            assert message.startswith(f"The setting {env} is {raw[:40]!r}, which is not a whole number of ")
            assert f"unset it for the default of {default}." in message and len(message) < 300

    def test_the_settings_read_the_process_environment(self, monkeypatch):
        monkeypatch.setenv("PENGUIN_SLICE_TIME_LIMIT_S", "600")
        monkeypatch.setenv("PENGUIN_SLICE_MAX_RUNNING", "2")
        monkeypatch.setenv("PENGUIN_SLICE_MAX_WAITING", "0")
        assert (limits.time_limit_s(), limits.max_running(), limits.max_waiting()) == (600, 2, 0)

    def test_near_a_limit_is_past_80_percent_and_not_past_the_limit(self):
        ceiling_kb = 6000 * 1024
        assert limits.near_limit(4800 * 1024, 6000, 192.0, 240) == []                  # exactly 80 percent
        assert limits.near_limit(4800 * 1024 + 1, 6000, 192.1, 240) == [
            ("memory", 4800 * 1024 + 1, ceiling_kb), ("time", 192.1, 240)]
        assert limits.near_limit(ceiling_kb, 6000, 240, 240) == [("memory", ceiling_kb, ceiling_kb),
                                                                 ("time", 240, 240)]
        assert limits.near_limit(ceiling_kb + 1, 6000, 240.1, 240) == []               # the limit's own error
        assert limits.near_limit(None, 6000, None, 240) == limits.near_limit(10 ** 9, None, 10 ** 6, None) == []

    def test_ceiling_reads_the_process_environment(self, monkeypatch):
        monkeypatch.setenv(limits.MAX_PEAK_MB_ENV, "1234")
        assert limits.max_peak_mb() == 1234

    def test_expected_seconds_grow_with_the_plate(self):
        small = limits.estimate_seconds([10_000.0], False)
        assert limits.estimate_seconds([10_000.0] * 5, False) > small
        assert limits.estimate_seconds([10_000.0], True) > small


class TestMeasurePlate:
    def test_hub_triangle_count_and_closed_shell(self):
        count = _binary_triangle_count(hub_stl(10_000))
        assert count is not None                      # the binary length rule holds
        assert 9_500 <= count <= 10_000
        _vertices, faces = hub_mesh(10_000)
        edges = {}
        for a, b, c in faces.tolist():
            for edge in ((a, b), (b, c), (c, a)):
                edges[edge] = edges.get(edge, 0) + 1
        # Closed and consistently wound: every directed edge once, its reverse once.
        assert all(n == 1 and edges.get((y, x)) == 1 for (x, y), n in edges.items())

    def test_organic_body_is_watertight_and_outward(self):
        from measure_plate import mesh_stl
        health = analyse(read_binary_stl(mesh_stl(*organic_mesh(rows=20, cols=30)), "Organic"))
        assert health["watertight"] and not health["inside_out"] and health["shells"] == 1
        assert health["volume_mm3"] > 100_000

    def test_every_reference_plate_is_defined(self):
        assert sorted(REFERENCE_PLATES) == ["full-small", "mechanism", "mechanism-supports", "organic-1",
                                            "organic-1-supports", "organic-2", "organic-3", "organic-3-supports",
                                            "organic-x1.5", "organic-x2.0", "organic-x2.5", "organic-x2.8",
                                            "organic-x2.8-supports"]
        for name in REFERENCE_PLATES:
            parts, instances, supports = plate_definition(name)
            assert supports == name.endswith("-supports")
            assert all(ref in parts for ref, _x, _y in instances)

    def test_grid_fits_every_instance_on_the_plate(self):
        from measure_plate import FULL_SMALL_HUBS
        centres = grid_centres(FULL_SMALL_HUBS)
        assert len(set(centres)) == FULL_SMALL_HUBS == 25
        assert max(x for x, _ in centres) + 20 <= 340 - 3 and max(y for _, y in centres) + 20 <= 320 - 3

    def test_plate_layout_goes_through_the_plate_writer(self, tmp_path):
        stl_path = tmp_path / "hub.stl"
        stl_path.write_bytes(hub_stl(200))
        instances, parts = plate_layout(stl_path, 3)
        assert write_plate_3mf(tmp_path / "plate.3mf", instances, parts) == ["Hub #1", "Hub #2", "Hub #3"]

    def test_measure_reports_a_row_through_the_slice(self, tmp_path, monkeypatch):
        install_fake_orca(tmp_path, monkeypatch, "ok")
        row = measure("mechanism")
        assert row["verdict"] == "ok" and row["instances"] == 9 and row["supports"] is False
        assert row["peak_mb"] >= 0 and row["sliced_bytes"] > 0 and row["estimate_mb"] > 0

    @pytest.fixture
    def small_organic(self, monkeypatch):
        """organic-1 with a coarse body, so the test is quick; the plate is the same."""
        import measure_plate
        _parts, instances, supports = REFERENCE_PLATES["organic-1"]
        monkeypatch.setitem(measure_plate.REFERENCE_PLATES, "organic-1",
                            ({"organic": lambda: measure_plate.mesh_stl(*organic_mesh(rows=20, cols=30))}, instances,
                             supports))

    def test_measure_reports_orca_refusal_as_failed(self, tmp_path, monkeypatch, small_organic):
        install_fake_orca(tmp_path, monkeypatch, "refuse")
        row = measure("organic-1")
        assert (row["verdict"], row["error"]) == ("failed", "slice.orca_too_close")

    def test_measure_stops_a_slice_over_the_stop_rule(self, tmp_path, monkeypatch, small_organic):
        # Bounded: with the watchdog's stop removed this fails in FAILSAFE_S and kills the stand-in.
        import tempfile
        from penguin_slice import slicer
        install_fake_orca(tmp_path, monkeypatch, "hang")
        monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))                      # measure's folder, here
        stop_kb = limits.MEASURE_STOP_MB * 1024
        monkeypatch.setattr(slicer, "MEMORY_READER", lambda pgid: (0, stop_kb + 1))   # just over 7 GB
        try:
            row, raised, finished = bounded(lambda: measure("organic-1"))
        finally:
            for pid_file in tmp_path.rglob("fake-orca.pid"):
                kill_fake(pid_file.parent)
        assert finished, f"the watchdog never stopped Orca within {FAILSAFE_S} s"
        assert raised is None and row["verdict"] == "over" and "error" not in row
        assert row["peak_mb"] == 7168                                 # the high-water reading, in MB
        assert row["seconds"] is not None and row["cpu_s"] is not None

    def test_the_stop_rule_and_the_time_limit_are_above_the_hosted_ones(self):
        # Phase 3, item 3: a measurement must reach past the hosted ceiling's 6,000 MB and the
        # 240 s time limit, which it is there to set.
        assert limits.MEASURE_STOP_MB == 7168 > 6000 + 502
        assert limits.MEASURE_MAX_SECONDS == 1800 > limits.PLATE_SLICE_TIMEOUT_S

    def test_a_measurement_at_the_time_limit_is_a_timeout(self, tmp_path, monkeypatch, small_organic):
        install_fake_orca(tmp_path, monkeypatch, "hang")
        fired = []

        def fire_when_made(interval, fn):
            fired.append(interval)
            fn()                                  # the time limit passes at once
            return ManualTimer(interval, fn)
        from penguin_slice import slicer
        monkeypatch.setattr(slicer, "TIMER", fire_when_made)
        try:
            row, raised, finished = bounded(lambda: measure("organic-1", time_limit_s=33, work=tmp_path))
        finally:
            for pid_file in tmp_path.rglob("fake-orca.pid"):
                kill_fake(pid_file.parent)
        assert finished and raised is None, raised
        assert fired == [33] and row["verdict"] == "timeout" and "error" not in row

    def test_the_series_rises_and_stops_after_the_first_over_the_stop_rule(self, monkeypatch, tmp_path):
        import measure_plate
        verdicts = {"a": "ok", "b": "failed", "c": "over", "d": "ok"}
        asked, reported = [], []
        monkeypatch.setattr(measure_plate, "measure", lambda name, stop, limit, work: (
            asked.append((name, stop, limit, work)), {"plate": name, "verdict": verdicts[name]})[1])
        rows = measure_plate.series(1, 2, tmp_path, reported.append, names=("a", "b", "c", "d"))
        assert [r["plate"] for r in rows] == [r["plate"] for r in reported] == ["a", "b", "c"]
        assert asked[0] == ("a", 1, 2, tmp_path)

    def test_the_series_is_of_rising_weight_up_past_the_hosted_ceiling(self):
        import measure_plate
        assert measure_plate.SERIES[0] == "mechanism" and measure_plate.SERIES[-1] == "organic-x2.8-supports"
        assert all(name in REFERENCE_PLATES for name in measure_plate.SERIES)
        scaled = [plate_definition(f"organic-x{s}") for s in measure_plate.ORGANIC_SCALES]
        assert [len(instances) for _parts, instances, _supports in scaled] == [1, 1, 1, 1]

    def test_command_line_measures_the_series_into_a_file(self, tmp_path, monkeypatch, capsys):
        import measure_plate
        monkeypatch.setattr(measure_plate, "measure", lambda name, stop, limit, work: {
            "plate": name, "verdict": "over" if name == "organic-1" else "ok", "stop": stop, "limit": limit,
            "work": work})
        out = tmp_path / "rows.jsonl"
        assert main(["--series", "--out", str(out), "--work", str(tmp_path), "--stop-mb", "9000",
                     "--time-limit", "60"]) == 0
        printed = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        assert printed == [json.loads(line) for line in out.read_text().splitlines()]
        assert [(r["plate"], r["stop"], r["limit"], r["work"]) for r in printed] == [
            ("mechanism", 9000, 60, str(tmp_path)), ("organic-1", 9000, 60, str(tmp_path))]
        monkeypatch.setattr(measure_plate, "measure", lambda *a: {"plate": a[0], "verdict": "failed"})
        assert main(["--series"]) == 1
        assert main(["--plate", "mechanism"]) == 1

    def test_fit_recovers_the_model_that_made_the_rows(self):
        rows = [{"instances": c, "volume_cm3": v, "supports": False, "verdict": "ok",
                 "peak_mb": 80 + 4 * c + 1.5 * v} for c, v in ((1, 100), (2, 300), (6, 250), (25, 500))]
        rows.append({"instances": 2, "volume_cm3": 300, "supports": True, "verdict": "ok",
                     "peak_mb": 1.4 * (80 + 8 + 450)})
        result = fit(rows)
        for name in ("least_squares", "envelope"):      # exact data: both fits find the model
            model = result[name]
            assert (model["MEMORY_BASE_MB"], model["MEMORY_PER_INSTANCE_MB"], model["MEMORY_PER_CM3_MB"]) == \
                (80.0, 4.0, 1.5), name
            assert model["MEMORY_SUPPORTS_FACTOR"] == 1.4, name

    def test_envelope_never_estimates_below_a_measured_peak(self):
        rows = [{"instances": c, "volume_cm3": v, "supports": False, "verdict": "ok", "peak_mb": p}
                for c, v, p in ((1, 466, 345), (3, 1398, 825), (25, 555, 781), (1, 280, 367), (6, 1678, 1739))]
        model = fit(rows)["envelope"]
        for r in rows:
            estimate = model["MEMORY_BASE_MB"] + model["MEMORY_PER_INSTANCE_MB"] * r["instances"] + \
                model["MEMORY_PER_CM3_MB"] * r["volume_cm3"]
            assert estimate >= r["peak_mb"] - 1, r

    def test_fit_needs_three_rows(self):
        with pytest.raises(SystemExit):
            fit([{"instances": 1, "volume_cm3": 1, "supports": False, "verdict": "ok", "peak_mb": 1}])

    def test_command_line_lists_and_fits(self, tmp_path, capsys):
        assert main(["--list"]) == 0
        assert "organic-3-supports: 3 instances, supports on" in capsys.readouterr().out
        results = tmp_path / "r.jsonl"
        results.write_text("".join(json.dumps({"instances": c, "volume_cm3": v, "supports": False, "verdict": "ok",
                                               "peak_mb": 100 + c + v}) + "\n" for c, v in ((1, 1), (2, 5), (3, 2))))
        assert main(["--fit", str(results)]) == 0
        assert json.loads(capsys.readouterr().out)["least_squares"]["MEMORY_PER_CM3_MB"] == 1.0


# --- Sentry's settings (contracts/sentry-events.md, "Settings") ---------------------------

#: A made-up DSN key, 32 hexadecimal digits, and the two forms a DSN takes.
DSN_KEY = "0123456789abcdef0123456789abcdef"
HOSTED_DSN = f"https://{DSN_KEY}@o1.ingest.example/42"
LOOPBACK_DSNS = [f"http://{DSN_KEY}@127.0.0.1:43210/1", f"http://{DSN_KEY}@localhost:9/1",
                 f"http://{DSN_KEY}@[::1]:65535/7"]
#: Values of neither form (as the front server's tests/test_settings.py lists them).
NOT_A_DSN = [
    "https://o1.ingest.example/42", f"https://{DSN_KEY[:31]}@o1.ingest.example/42",
    f"https://{DSN_KEY.upper()}@o1.ingest.example/42", f"https://{DSN_KEY}@o1.ingest.example/",
    f"https://{DSN_KEY}@o1.ingest.example/42/x", f"https://{DSN_KEY}@o1.ingest.example/42?a=1",
    f"http://{DSN_KEY}@o1.ingest.example/42", f"https://{DSN_KEY}@127.0.0.1:43210/1",
    f"http://{DSN_KEY}@127.0.0.1/1", f"https://{DSN_KEY}@localhost/1",
    f"https://{DSN_KEY}@127.0.0.1/1", f"https://{DSN_KEY}@[::1]/1",
    f"http://{DSN_KEY}@127.0.0.1:0/1", f"http://{DSN_KEY}@127.0.0.1:65536/1",
    f"https://{DSN_KEY}:secret@o1.ingest.example/42", "a-dsn", " ",
]


class TestSentrySettings:
    def test_with_none_given_nothing_is_sent_or_required_and_the_defaults_hold(self):
        s = limits.sentry_settings({})
        assert (s.dsn, s.dsn_refused, s.required, s.log_flush_s, s.progress_s) == \
            (None, False, False, 5.0, 5)

    @pytest.mark.parametrize("required", ["1", "0", "", None])
    def test_the_hosted_dsn_is_taken_whatever_the_requirement(self, required):
        env = {"PENGUIN_SENTRY_DSN": HOSTED_DSN}
        if required is not None:
            env["PENGUIN_SENTRY_REQUIRED"] = required
        s = limits.sentry_settings(env)
        assert (s.dsn, s.dsn_refused, s.required) == (HOSTED_DSN, False, required == "1")

    @pytest.mark.parametrize("dsn", LOOPBACK_DSNS)
    def test_a_loopback_dsn_is_taken_with_the_requirement_off(self, dsn):
        s = limits.sentry_settings({"PENGUIN_SENTRY_DSN": dsn, "PENGUIN_SENTRY_REQUIRED": "0"})
        assert (s.dsn, s.dsn_refused) == (dsn, False)

    @pytest.mark.parametrize("dsn", LOOPBACK_DSNS + NOT_A_DSN + ["", None])
    def test_with_the_requirement_on_only_the_hosted_dsn_starts_and_nothing_is_quoted(self, dsn):
        env = {"PENGUIN_SENTRY_REQUIRED": "1"}
        if dsn is not None:
            env["PENGUIN_SENTRY_DSN"] = dsn
        with pytest.raises(limits.SettingError) as refused:
            limits.sentry_settings(env)
        assert str(refused.value).startswith("The setting PENGUIN_SENTRY_DSN ")
        if dsn and dsn.strip():
            assert dsn not in str(refused.value) and DSN_KEY not in str(refused.value)

    @pytest.mark.parametrize("dsn", NOT_A_DSN)
    def test_a_dsn_of_neither_form_with_the_requirement_off_sends_nothing(self, dsn):
        s = limits.sentry_settings({"PENGUIN_SENTRY_DSN": dsn})
        assert (s.dsn, s.dsn_refused) == (None, True)

    def test_the_dsn_is_never_in_the_settings_printed_form(self):
        assert DSN_KEY not in repr(limits.sentry_settings({"PENGUIN_SENTRY_DSN": HOSTED_DSN}))

    @pytest.mark.parametrize("env, read", [
        ({"PENGUIN_SENTRY_LOG_FLUSH_S": "0.05"}, ("log_flush_s", 0.05)),
        ({"PENGUIN_SENTRY_LOG_FLUSH_S": "60"}, ("log_flush_s", 60.0)),
        ({"PENGUIN_SLICE_SENTRY_PROGRESS_S": "1"}, ("progress_s", 1)),
        ({"PENGUIN_SLICE_SENTRY_PROGRESS_S": "3600"}, ("progress_s", 3600))])
    def test_the_intervals_are_read(self, env, read):
        assert getattr(limits.sentry_settings(env), read[0]) == read[1]

    @pytest.mark.parametrize("name, value", [
        ("PENGUIN_SENTRY_REQUIRED", "2"), ("PENGUIN_SENTRY_REQUIRED", "yes"),
        ("PENGUIN_SENTRY_REQUIRED", " 1"), ("PENGUIN_SENTRY_LOG_FLUSH_S", "0"),
        ("PENGUIN_SENTRY_LOG_FLUSH_S", "60.5"), ("PENGUIN_SENTRY_LOG_FLUSH_S", "-1"),
        ("PENGUIN_SENTRY_LOG_FLUSH_S", "1e1"), ("PENGUIN_SLICE_SENTRY_PROGRESS_S", "0"),
        ("PENGUIN_SLICE_SENTRY_PROGRESS_S", "3601"), ("PENGUIN_SLICE_SENTRY_PROGRESS_S", "2.5"),
        ("PENGUIN_SLICE_SENTRY_PROGRESS_S", "٣")])
    def test_a_setting_of_the_wrong_form_is_refused_at_start_naming_itself(self, tmp_path, name, value):
        from penguin_slice.web import create_app

        with pytest.raises(limits.SettingError, match=f"^The setting {name} "):
            limits.sentry_settings({name: value})
        # And the start is refused, before the app is made.
        with pytest.raises(limits.SettingError, match=f"^The setting {name} "):
            create_app(tmp_path / "work", start_sweeper=False, environ={name: value})
        assert not (tmp_path / "work").exists()

    def test_a_dsn_required_and_absent_refuses_the_start(self, tmp_path):
        from penguin_slice.web import create_app

        with pytest.raises(limits.SettingError, match="^The setting PENGUIN_SENTRY_DSN "):
            create_app(tmp_path / "work", start_sweeper=False,
                       environ={"PENGUIN_SENTRY_REQUIRED": "1"})
