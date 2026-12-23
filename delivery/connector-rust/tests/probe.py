"""TEMPORARY: what this system does, and the connections before and after the repair."""
import collections, os, platform, select, socket, ssl, struct, sys, threading, time, traceback
import test_connections as t


def say(*what):
    print("PROBE", platform.system(), *what, flush=True)


def held_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); place = s.getsockname()
    for name in ("bound, not listening", "let go"):
        c = socket.socket(); c.settimeout(4); began = time.monotonic()
        try:
            c.connect(place); how = "connected"
        except OSError as error:
            how = repr(error)
        say("connect to a port", name, how, f"{time.monotonic() - began:.2f} s")
        c.close(); s.close()


def pair():
    listener = socket.create_server(("127.0.0.1", 0))
    a = socket.create_connection(listener.getsockname()); b, _ = listener.accept()
    listener.close()
    return a, b


def wake():
    for name, timeout in (("blocking", None), ("timeout 8", 8)):
        for own in ("same handle", "second handle"):
            a, b = pair(); a.settimeout(timeout); ends = a if own == "same handle" else a.dup()
            told = []
            def read():
                began = time.monotonic()
                try:
                    got = repr(a.recv(1))
                except OSError as error:
                    got = repr(error)
                told.append(f"{got} after {time.monotonic() - began:.2f} s")
            reader = threading.Thread(target=read, daemon=True); reader.start()
            time.sleep(0.5); ends.shutdown(socket.SHUT_RDWR); reader.join(4)
            say("shutdown while a read waits,", name, own, told or "NOT WOKEN in 4 s")
            b.close(); reader.join(5)


def reset():
    for unread in (False, True):
        a, b = pair()
        if unread:
            b.sendall(b"ticket"); time.sleep(0.1)
        a.sendall(b"said"); a.shutdown(socket.SHUT_RDWR); a.close(); time.sleep(0.3)
        got = []
        for _ in range(2):
            try:
                got.append(b.recv(100))
            except OSError as error:
                got.append(repr(error)); break
        say("sent, then ended with unread data" if unread else "sent, then ended", got); b.close()


class Case(t.ConnectionsCase):
    def runTest(self):
        pass


def with_case(work, *given):
    case = Case(); case.setUp()
    try:
        work(case, *given)
    except BaseException:
        say("FAULT", traceback.format_exc())
    finally:
        for function, args, kwargs in reversed(case._cleanups):
            try:
                function(*args, **kwargs)
            except AssertionError:
                pass    # the marks on the error output are expected here
        case._cleanups.clear()


def uploads(case, old):
    printer = case.printer(); program = case.program(file_silence_s=2)
    program.do("connect", **case.place(printer)); program.until("connected")
    path, ended = case.file(), collections.Counter()
    for number in range(100):
        del program.errors[:]
        done = program.do("upload", file=path, name="part.3mf")
        time.sleep(0.01)
        early = sum("early 0" not in line for line in program.errors if "early" in line)
        whole = str(done.get("note")).startswith("the printer has all")
        ended["whole" if whole else str(done.get("failed")), f"{early} greetings with the handshake"] += 1
    say("uploads", "BEFORE" if old else "AFTER", dict(ended))


def stops(case, old):
    program = case.program()
    for number in range(1 if old else 20):
        camera = t.simulated_camera.SimulatedCamera
        with socket.create_server(("127.0.0.1", 0)) as mute:
            asked = program.begin("picture", camera=mute.getsockname()[1], serial=t.SERIAL, access_code=t.CODE)
            with mute.accept()[0] as connection:
                connection.recv(1); time.sleep(0.05); began = time.monotonic()
                program.do("cancel")
                with program.arrived:
                    came = program.arrived.wait_for(lambda: asked in program.answers, 5)
                if number == 0 or not came:
                    say("stop of a mute camera", "BEFORE" if old else "AFTER", "ended" if came else "NOT ENDED in 5 s",
                        f"{time.monotonic() - began:.2f} s")


say(platform.platform(), sys.version, ssl.OPENSSL_VERSION)
for look in (held_port, wake, reset):
    try:
        look()
    except BaseException:
        say("FAULT", traceback.format_exc())
os.environ["PENGUIN_PROBE"] = "1"
for old in (True, False):
    os.environ.pop("PENGUIN_PROBE_OLD", None)
    if old:
        os.environ["PENGUIN_PROBE_OLD"] = "1"
    with_case(uploads, old); with_case(stops, old)
for name in ("PENGUIN_PROBE", "PENGUIN_PROBE_OLD"):
    os.environ.pop(name, None)
import unittest
F = "test_connections."
names = [F + n for n in ("FilePort", "SerialCheck", "CameraPicture.test_a_stop_ends_the_reading_and_the_secure_connection_that_does_not_come",
         "StatusPort.test_each_failure_to_connect_has_its_word", "Checks")]
bad = 0; began = time.monotonic()
for turn in range(15):
    result = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, "w")).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    for test, trace in result.failures + result.errors:
        bad += 1; say("REPEAT FAILED", turn, test, trace[-1500:])
say("repeated 15 times, failures:", bad, f"{time.monotonic() - began:.0f} s")
