"""The slice container's real slice check (container/smoke_slice.py) with the real Orca on this
machine. Protects what the fast suite's fake Orca cannot show: that both of its slices, the
sample part and the plate of the catalog's assembled profiles, slice with the pinned Orca before
the image's build and its checks run them in the slice container, where Orca is its own user."""
import json

from test_container_smoke import smoke_module


def test_the_container_smoke_check_slices_both_with_the_real_orca(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("PENGUIN_SLICE_ORCA_USER", raising=False)
    assert smoke_module().main(["--work", str(tmp_path)]) == 0
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert [(line["event"], line["ok"]) for line in lines] == [("smoke_slice", True), ("smoke_slice_plate", True)]
    assert all(line["layers"] > 0 for line in lines)
