"""An exception in a slice job's thread for every slice job is one error, then repeats (details,
"Each sender", required test): 1,000 threads named as a slice job's (`orca-memory`) each raise,
through the sender's own threading.excepthook; never more errors than the day's share. A
fault's name holds no text, so 1,000 different messages give the same."""
import threading

import pytest

from penguin_slice import sentry
from sentry_helpers import made_sender

THREADS = 1000


def watch_memory(message):
    raise RuntimeError(message)


@pytest.mark.parametrize("different", [False, True], ids=["the same message", "different messages"])
def test_a_thousand_threads_raising_give_one_error_then_repeat_lines(tmp_path, sentry_sent, sentry_lines,
                                                                     monkeypatch, different):
    monkeypatch.setattr(threading, "excepthook", lambda args: None)        # Python's own hook, quiet
    sender, log, buffer = made_sender(tmp_path)
    sender.install_hooks()
    flushes = []
    monkeypatch.setattr(sentry, "flush", flushes.append)
    write = sentry._write_json                 # the record's file: written, then not a thousand times
    monkeypatch.setattr(sentry, "_write_json", lambda path, record: path.exists() or write(path, record))
    for start in range(0, THREADS, 100):
        batch = [threading.Thread(target=watch_memory, args=(f"failed {n}" if different else "failed",),
                                  name="orca-memory") for n in range(start, start + 100)]
        for thread in batch:
            thread.start()
        for thread in batch:
            thread.join(10)
        sender.clock.advance(30)
    assert len(sentry_sent) == 1 <= sentry.SENTRY_ERRORS_PER_DAY
    (error,) = sentry_sent
    assert error["message"] == "Unexpected failure: RuntimeError in watch_memory (slice service)"
    assert error["extra"]["thread"] == "orca-memory"
    assert {line["kind"] for line in sentry_lines} == {"repeat"}
    assert sum(line["attributes"]["count"] for line in sentry_lines) < THREADS
    assert len([line for line in buffer.read(0)["lines"] if line["event"] == "thread_failed"]) == THREADS
    assert flushes and set(flushes) == {sentry.SENTRY_FLUSH_S}
    assert sender.sent_path.is_file()                     # written at once by the hook
