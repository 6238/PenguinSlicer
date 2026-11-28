"""The store for the relay's records: the adapter over the state bucket (README-details.md,
"Running the relay, from phase 5" and "Phase 5: the printer", item 2;
contracts/relay-caller.md, "The store").

Until printer delivery's own store tests (`penguin_delivery_relay.testing.store_tests`) can
be run against it (item 10), these are the contract's table, method by method: what each
does, what it raises, and the bucket's failures turned into the relay's exceptions, which
are the relay package's own classes (here the stand-in's)."""

import threading

import pytest

import relay_fake
from front_fakes import BACKSTOP_S
from penguin_front.buckets import FolderBucket
from penguin_front.relay_store import RelayStore

NAME = "printer/paired/g6238.json"


@pytest.fixture
def bucket(tmp_path, clock):
    return FolderBucket(tmp_path / "state", clock)


@pytest.fixture
def store(bucket):
    return RelayStore(bucket, relay_fake)


@pytest.fixture
def broken(tmp_path, clock):
    """A store whose state bucket cannot be read or written: its folder is a file."""
    root = tmp_path / "broken"
    root.write_text("not a folder")
    return RelayStore(FolderBucket(root, clock), relay_fake)


def test_a_record_written_is_read_whole_with_its_marker(store):
    marker = store.put(NAME, b'{"format": 1}')
    assert isinstance(marker, str) and marker
    assert store.get(NAME) == (b'{"format": 1}', marker)


def test_the_marker_changes_whenever_the_contents_change(store):
    first = store.put(NAME, b"one")
    second = store.put(NAME, b"two")
    assert first != second
    assert store.get(NAME)[1] == second


def test_the_record_is_kept_in_the_state_bucket_under_its_own_name(store, bucket):
    store.put("printer/deliveries/g6238/j5b20e7c4.json", b"{}")
    assert bucket.get("printer/deliveries/g6238/j5b20e7c4.json")[0] == b"{}"


def test_a_record_not_there_is_the_relays_not_found(store):
    with pytest.raises(relay_fake.NotFound):
        store.get(NAME)


def test_a_write_with_the_current_marker_is_written(store):
    marker = store.put(NAME, b"one")
    new = store.put(NAME, b"two", if_marker=marker)
    assert store.get(NAME) == (b"two", new)


def test_a_write_with_a_marker_no_longer_current_writes_nothing(store):
    old = store.put(NAME, b"one")
    store.put(NAME, b"two")
    with pytest.raises(relay_fake.ConditionFailed):
        store.put(NAME, b"three", if_marker=old)
    assert store.get(NAME)[0] == b"two"


def test_a_write_with_a_marker_of_a_record_gone_writes_nothing(store):
    marker = store.put(NAME, b"one")
    store.delete(NAME)
    with pytest.raises(relay_fake.ConditionFailed):
        store.put(NAME, b"two", if_marker=marker)
    with pytest.raises(relay_fake.NotFound):
        store.get(NAME)


def test_a_write_only_if_absent_writes_when_there_is_none_and_never_over_one(store):
    store.put(NAME, b"one", if_absent=True)
    with pytest.raises(relay_fake.ConditionFailed):
        store.put(NAME, b"two", if_absent=True)
    assert store.get(NAME)[0] == b"one"


def test_eight_writers_on_one_marker_leave_exactly_one_winner(store):
    marker = store.put(NAME, b"start")
    gate = threading.Barrier(8, timeout=BACKSTOP_S)
    won, lost = [], []

    def writer(n):
        gate.wait()
        try:
            store.put(NAME, f"writer {n}".encode(), if_marker=marker)
            won.append(n)
        except relay_fake.ConditionFailed:
            lost.append(n)

    threads = [threading.Thread(target=writer, args=(n,)) for n in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(BACKSTOP_S)
    assert len(won) == 1 and len(lost) == 7
    assert store.get(NAME)[0] == f"writer {won[0]}".encode()


def test_a_delete_removes_the_record_and_one_already_gone_is_not_an_error(store):
    store.put(NAME, b"one")
    store.delete(NAME)
    store.delete(NAME)
    with pytest.raises(relay_fake.NotFound):
        store.get(NAME)


def test_a_listing_gives_the_names_under_a_prefix_sorted(store):
    for name in ("printer/deliveries/g2/j2.json", "printer/deliveries/g1/j9.json",
                 "printer/deliveries/g1/j1.json", "printer/paired/g1.json"):
        store.put(name, b"{}")
    assert store.list("printer/deliveries/g1/") == ["printer/deliveries/g1/j1.json",
                                                     "printer/deliveries/g1/j9.json"]
    assert store.list("printer/") == ["printer/deliveries/g1/j1.json",
                                      "printer/deliveries/g1/j9.json",
                                      "printer/deliveries/g2/j2.json",
                                      "printer/paired/g1.json"]
    assert store.list("printer/paired/g") == ["printer/paired/g1.json"]
    assert store.list("printer/nothing/") == []


def test_a_listing_never_names_the_front_servers_own_records(store, bucket):
    bucket.put("config/g1.json", b"{}")
    store.put("printer/paired/g1.json", b"{}")
    assert store.list("printer/") == ["printer/paired/g1.json"]


@pytest.mark.parametrize("call", [
    lambda s: s.get(NAME), lambda s: s.put(NAME, b"x"), lambda s: s.delete(NAME),
    lambda s: s.list("printer/")])
def test_a_state_bucket_that_fails_is_the_relays_store_unavailable(broken, call):
    with pytest.raises(relay_fake.StoreUnavailable):
        call(broken)


@pytest.mark.parametrize("name", [
    "config/g6238.json",            # the front server's own record
    "slices/u/j.json",
    "printer",                      # not under printer/
    "printers/x.json",
    "printer/../config/g.json",     # leaves printer/
    "printer/a b.json",             # a character the contract does not allow
    "printer/é.json",
    "printer/" + "a" * 1017,        # 1,025 bytes
    "",
])
def test_a_name_outside_the_relays_part_of_the_bucket_is_refused_and_nothing_written(
        store, bucket, name):
    with pytest.raises(ValueError):
        store.put(name, b"x")
    with pytest.raises(ValueError):
        store.get(name)
    with pytest.raises(ValueError):
        store.delete(name)
    assert bucket.list("") == []


@pytest.mark.parametrize("prefix", ["", "config/", "printer", "printer/../", "printer/a b"])
def test_a_listing_outside_the_relays_part_of_the_bucket_is_refused(store, prefix):
    with pytest.raises(ValueError):
        store.list(prefix)


def test_a_name_that_is_not_text_is_refused(store):
    with pytest.raises(ValueError):
        store.get(None)


@pytest.mark.parametrize("data", [3, "text", None, [1, 2]])
def test_contents_that_are_not_bytes_are_refused_and_nothing_written(store, bucket, data):
    # `bytes(3)` would write three zero bytes: a fault of the caller is never a record.
    with pytest.raises(TypeError):
        store.put(NAME, data)
    assert list(bucket.list("printer/")) == []


@pytest.mark.parametrize("data", [b"one", bytearray(b"one"), memoryview(b"one")])
def test_contents_of_any_bytes_like_kind_are_written_as_bytes(store, data):
    store.put(NAME, data)
    assert store.get(NAME)[0] == b"one"


def test_a_name_of_the_contracts_longest_is_taken(store):
    name = "printer/" + "/".join(["a" * 200] * 6)[:1016]
    assert len(name.encode()) == 1024
    store.put(name, b"x")
    assert store.get(name)[0] == b"x"


def test_the_exceptions_are_the_relay_packages_own_classes(store):
    # The relay catches its own classes; a bucket's exception escaping would be a fault.
    from penguin_front import buckets

    with pytest.raises(relay_fake.NotFound) as raised:
        store.get(NAME)
    assert not isinstance(raised.value, buckets.NotFound)
