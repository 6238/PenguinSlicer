"""The retry policy's figures (retrying.py): the waits after a failure, their ceiling, their
spread, and the most attempts one failing request makes in any minute."""

import pytest

from penguin_delivery_connector import retrying


def test_the_waits_grow_by_1_414_from_one_second_to_a_ceiling_of_60_seconds():
    waits = [retrying.FIRST_WAIT_S]
    while len(waits) < 14:
        waits.append(retrying.next_wait(waits[-1]))
    assert [float(f'{wait:.3g}') for wait in waits] == [
        1, 1.41, 2, 2.83, 4, 5.66, 8, 11.3, 16, 22.6, 32, 45.3, 60, 60]
    assert f'{waits[1]:.4g}' == '1.414'


def test_the_figures():
    assert retrying.FIRST_WAIT_S == 1.0
    assert retrying.CEILING_S == 60.0
    assert retrying.SPREAD == 0.1
    assert retrying.MOST_ATTEMPTS_A_MINUTE == 12


def test_a_first_wait_given_by_a_setting_grows_the_same_way_to_the_same_ceiling():
    assert retrying.next_wait(0.05) == pytest.approx(0.05 * 1.41421356)
    assert retrying.next_wait(59.0) == 60.0
    assert retrying.next_wait(60.0) == 60.0


@pytest.mark.parametrize('draw, factor', [(0.0, 0.9), (0.5, 1.0), (1.0, 1.1),
                                          (-3.0, 0.9), (7.0, 1.1)])
def test_each_wait_is_spread_by_up_to_a_tenth_either_way(draw, factor):
    assert retrying.spread(8.0, draw) == pytest.approx(8.0 * factor)


def attempts(draw, seconds):
    """The times of the attempts of one request that fails every time, the first at 0."""
    times, wait = [0.0], retrying.FIRST_WAIT_S
    while times[-1] < seconds:
        times.append(times[-1] + retrying.spread(wait, draw))
        wait = retrying.next_wait(wait)
    return times


def most_in_a_minute(times):
    return max(sum(1 for t in times if start <= t < start + 60.0) for start in times)


@pytest.mark.parametrize('draw', [0.0, 0.5, 1.0])
def test_one_failing_request_makes_at_most_12_attempts_in_any_60_seconds(draw):
    # The shortest waits (every draw at 0) give 10; the ceiling's 54 s at the least, one.
    times = attempts(draw, 3600.0)
    assert most_in_a_minute(times) <= retrying.MOST_ATTEMPTS_A_MINUTE
    assert most_in_a_minute(times[12:]) <= 2
