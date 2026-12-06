"""The retry policy's figures, the one place the front server holds them (README-details.md,
"Retrying")."""

from penguin_front import retrying
from penguin_front.retrying import Waits

#: The policy's sequence as the design writes it, to the nearest tenth of a second.
DESIGN = [1, 1.4, 2, 2.8, 4, 5.7, 8, 11.3, 16, 22.6, 32, 45.2, 60, 60, 60]


def test_the_waits_grow_from_one_second_by_1_414_to_a_ceiling_of_60():
    assert (retrying.FIRST_WAIT_S, retrying.RATIO, retrying.CEILING_S, retrying.SPREAD) == \
        (1.0, 1.414, 60.0, 0.1)
    waits = Waits(draw=lambda: 0.5)
    taken = [waits.take() for _ in DESIGN]
    assert [round(w, 1) for w in taken] == DESIGN


def test_each_wait_is_spread_by_up_to_a_tenth_either_way():
    low, high = Waits(draw=lambda: 0.0), Waits(draw=lambda: 1.0)
    for n in range(15):
        base = retrying.unspread(n)
        assert (low.take(), high.take()) == (round(base * 0.9, 3), round(base * 1.1, 3))


def test_a_reset_starts_again_from_the_first_wait():
    waits = Waits(draw=lambda: 0.5)
    waits.take(), waits.take()
    waits.reset()
    assert waits.take() == 1.0


def test_one_failing_request_makes_at_most_twelve_attempts_in_any_minute():
    # The shortest waits the spread allows: attempts at 0 and after each wait.
    waits = Waits(draw=lambda: 0.0)
    at, attempts = 0.0, [0.0]
    for _ in range(40):
        at += waits.take()
        attempts.append(at)
    most = max(sum(1 for t in attempts if start <= t < start + 60) for start in attempts)
    assert most <= retrying.MOST_ATTEMPTS_A_MINUTE


def test_without_a_draw_of_its_own_a_wait_reads_the_modules_draw(monkeypatch):
    monkeypatch.setattr(retrying, "draw", lambda: 1.0)
    assert Waits().take() == 1.1
