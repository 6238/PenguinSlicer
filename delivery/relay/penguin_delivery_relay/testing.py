"""The tests any store of the relay's records must pass (contracts/relay-caller.md, "The
store").

`store_tests` maps each test's name to a function of one argument, a new empty store, that
raises AssertionError when the store breaks the contract's table. A caller runs them all:

    import pytest
    from penguin_delivery_relay.testing import store_tests

    @pytest.mark.parametrize('name', sorted(store_tests))
    def test_the_store(name, tmp_path):
        store_tests[name](make_my_store(tmp_path))

Every name a test uses begins `printer/` and holds only the contract's characters.
"""

import threading

from .contract import ConditionFailed, NotFound

A = 'printer/tests/a.json'
B = 'printer/tests/b.json'
NESTED = 'printer/tests/deep/c.json'
OTHER = 'printer/elsewhere/d.json'


def _raises(kind, call, *args, **kwargs):
    try:
        call(*args, **kwargs)
    except kind:
        return
    raise AssertionError(f'{getattr(call, "__name__", call)} did not raise {kind.__name__}')


def a_missing_record_is_not_found(store):
    _raises(NotFound, store.get, A)


def a_record_reads_back_whole_with_the_marker_put_gave(store):
    marker = store.put(A, b'{"format": 1}')
    data, read_marker = store.get(A)
    assert data == b'{"format": 1}', data
    assert isinstance(marker, str) and marker, marker
    assert read_marker == marker, (read_marker, marker)


def a_record_is_replaced_whole_and_its_marker_changes(store):
    first = store.put(A, b'{"format": 1, "long": "xxxxxxxxxxxxxxxx"}')
    second = store.put(A, b'{"format": 1}')
    data, marker = store.get(A)
    assert data == b'{"format": 1}', data
    assert second != first and marker == second


def if_absent_writes_only_when_there_is_none(store):
    store.put(A, b'1', if_absent=True)
    _raises(ConditionFailed, store.put, A, b'2', if_absent=True)
    assert store.get(A)[0] == b'1'


def if_marker_writes_only_over_that_marker(store):
    first = store.put(A, b'1')
    second = store.put(A, b'2', if_marker=first)
    _raises(ConditionFailed, store.put, A, b'3', if_marker=first)
    assert store.get(A) == (b'2', second)


def if_marker_on_a_missing_record_fails(store):
    _raises(ConditionFailed, store.put, A, b'1', if_marker='no-such-marker')
    _raises(NotFound, store.get, A)


def delete_removes_and_a_record_already_gone_is_no_error(store):
    store.put(A, b'1')
    store.delete(A)
    _raises(NotFound, store.get, A)
    store.delete(A)


def list_gives_every_name_under_the_prefix_sorted(store):
    for name in (B, NESTED, A, OTHER):
        store.put(name, b'1')
    assert store.list('printer/tests/') == sorted([A, B, NESTED]), store.list('printer/tests/')
    assert store.list('printer/') == sorted([A, B, NESTED, OTHER])
    assert store.list('printer/none/') == []
    store.delete(B)
    assert store.list('printer/tests/') == sorted([A, NESTED])


def of_threads_writing_if_absent_at_once_exactly_one_wins(store):
    count = 8
    start = threading.Barrier(count)
    won, lost = [], []

    def write(index):
        start.wait()
        try:
            store.put(A, str(index).encode(), if_absent=True)
            won.append(index)
        except ConditionFailed:
            lost.append(index)

    threads = [threading.Thread(target=write, args=(i,)) for i in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
        assert not thread.is_alive(), 'a writer did not finish'
    assert len(won) == 1 and len(lost) == count - 1, (won, lost)
    assert store.get(A)[0] == str(won[0]).encode()


def of_threads_writing_over_one_marker_exactly_one_wins(store):
    marker = store.put(A, b'start')
    count = 8
    start = threading.Barrier(count)
    won = []

    def write(index):
        start.wait()
        try:
            store.put(A, str(index).encode(), if_marker=marker)
            won.append(index)
        except ConditionFailed:
            pass

    threads = [threading.Thread(target=write, args=(i,)) for i in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
        assert not thread.is_alive(), 'a writer did not finish'
    assert len(won) == 1, won
    assert store.get(A)[0] == str(won[0]).encode()


store_tests = {function.__name__: function for function in (
    a_missing_record_is_not_found,
    a_record_reads_back_whole_with_the_marker_put_gave,
    a_record_is_replaced_whole_and_its_marker_changes,
    if_absent_writes_only_when_there_is_none,
    if_marker_writes_only_over_that_marker,
    if_marker_on_a_missing_record_fails,
    delete_removes_and_a_record_already_gone_is_no_error,
    list_gives_every_name_under_the_prefix_sorted,
    of_threads_writing_if_absent_at_once_exactly_one_wins,
    of_threads_writing_over_one_marker_exactly_one_wins,
)}
