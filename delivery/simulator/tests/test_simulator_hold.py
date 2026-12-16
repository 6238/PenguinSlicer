"""`python -m simulator --hold-end-while FILE`: the scenario's last step (a print's end) waits
while FILE exists, so that a joined test decides by an event when the print may end."""

from simulator.__main__ import end_held

STEP = ('document', {'print': {}}, None)


def test_the_last_step_waits_while_the_file_exists(tmp_path):
    hold = tmp_path / 'hold'
    hold.write_text('')
    assert end_held([STEP], str(hold))
    hold.unlink()
    assert not end_held([STEP], str(hold))


def test_only_the_last_step_waits(tmp_path):
    hold = tmp_path / 'hold'
    hold.write_text('')
    assert not end_held([STEP, STEP], str(hold))
    assert not end_held([], str(hold))


def test_without_the_setting_nothing_waits():
    assert not end_held([STEP], None)
