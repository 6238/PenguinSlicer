"""Runs a component's own start command with none of its limits of real time.

    python unhurried.py <module> <argument>…      as python -m <module> <argument>…

A component gives up on another after so many seconds: a printer whose last report is 15 s old, a
relay that has heard nothing for 40 s, a request with no answer in 20 s. Beside a joined test those
limits measure the machine: on a slow one a report is late, and the component does what it does for
a printer that is gone. The rule and the figure of each are tested in its component, on a clock the
test moves; a joined test shows the parts working together, in whatever time they take. So each
limit below never passes here. The waits of the components (how often they ask) stay as the run
sets them, and what the code does is otherwise its own.

The limits are taken out of the source as Python loads it, so that a limit read as an argument's
default, or imported by another module, is out too. A name that is no longer in its module stops
the start: this list follows the code."""

import re
import runpy
import shutil
import sys
from importlib.abc import MetaPathFinder
from importlib.machinery import PathFinder, SourceFileLoader
from pathlib import Path

#: Longer than any run: eleven days, which every wait of Python's and every date can hold.
NEVER_S = 1_000_000.0

CONNECTOR = "penguin_delivery_connector"
RELAY = "penguin_delivery_relay"
LIMITS = {
    f"{CONNECTOR}.run_loop": ("START_SLOW_SECONDS", "GATE_YES_SECONDS", "FRESH_REPORT_SECONDS",
                              "WARNING_REPORT_SECONDS", "WARNING_REPORT_WAIT_SECONDS", "HELD_WORD_SECONDS",
                              "PRINTER_WAIT_SECONDS", "GATE_WAIT_SECONDS"),
    f"{CONNECTOR}.print_sighting": ("SIGHT_SECONDS", "WATCH_GAP_SECONDS"),
    f"{CONNECTOR}.additions": ("FIRST_STATUS_SECONDS",),
    f"{CONNECTOR}.observe": ("PORT_LIMIT_S", "TOOL_LIMIT_S"),
    f"{CONNECTOR}.connection_check": ("PORT_LIMIT_S", "LOGIN_LIMIT_S", "FIRST_MESSAGE_WAIT_S"),
    f"{CONNECTOR}.camera_reader": ("PICTURE_WAIT_S",),
    f"{CONNECTOR}.camera_pictures": ("STOP_WAIT_S",),
    f"{CONNECTOR}.chamber_light": ("LIGHT_ON_S", "LIGHT_OFF_S", "OWED_S"),
    f"{CONNECTOR}.printer": ("STOP_PUBLISH_LIMIT_S", "BEFORE_START_WAIT_SECONDS"),
    f"{RELAY}.deliveries": ("STALE_AFTER_SECONDS", "PRINTER_QUIET_SECONDS", "PRINT_VANISH_SECONDS",
                            "RESTORED_VANISH_SECONDS"),
    f"{RELAY}.contract": ("online_s", "offer_fresh_s", "code_life_s", "token_collection_s",
                          "printer_notice_after_s", "print_stop_lapse_s", "printer_not_stopped_s",
                          "warning_answer_lapse_s", "warning_not_answered_s", "picture_wait_s",
                          "picture_kept_s"),
    f"{RELAY}.relay": ("STATUS_ONLINE_SECONDS", "JOB_PENDING_TIMEOUT_SECONDS",
                       "JOB_HANDED_OUT_TIMEOUT_SECONDS"),
    "penguin_front.server": ("FINISH_STORING_S", "CONNECTOR_ANSWERS_S", "FINISH_REQUESTS_S",
                             "FINISH_BACKGROUND_S", "DISPATCHER_S"),
    "penguin_front.slice_client": ("SLICE_TIMEOUT_S",),
    "penguin_slice.__main__": ("STOP_ANSWERS_S", "GATHER_BOUND_S"),
    "penguin_slice.slicer": ("DEFAULT_TIMEOUT_S", "STOP_GRACE_S", "ORCA_SWEEP_TIMEOUT_S"),
}


#: The page's limits, in the wizard's build (`pages_without_limits`).
PAGE = "page-constants"
LIMITS[PAGE] = ("PANEL_LINE_PASSING_S", "ROW_SLOW_S", "RETRY_QUIET_S", "RETRY_TOTAL_S", "ATTEMPT_TIMEOUT_S",
                "UPLOAD_ATTEMPT_TIMEOUT_S", "STREAM_REOPEN_FAIL_S", "STREAM_SILENT_S", "PAIRED_POLL_FOR_S",
                "RECONNECTED_LINE_S", "PICTURE_DECODE_S", "RELOAD_IDLE_S")


def without_limits(module, source):
    """The source of `module` with each of its LIMITS set to NEVER_S, its lines where they were."""
    for name in LIMITS.get(module, ()):
        source, found = re.subn(rf"^((?:export )?(?:const )?\s*{name}(?:\s*:\s*\w+)?\s*=\s*)[^#;\n]*?(\s*(?:[#;].*)?)$",
                                rf"\g<1>{NEVER_S}\g<2>", source, count=1, flags=re.MULTILINE)
        if not found:
            raise ImportError(f"{module} has no limit {name}: bring LIMITS in {__file__} up to date")
    return source


def pages_without_limits(dist, folder):
    """A copy of the wizard's build `dist` in `folder` whose page has none of its limits; the
    folder. The file keeps its name, by which the page asks for it."""
    shutil.copytree(dist, folder)
    [constants] = (folder / "assets").glob(f"{PAGE}.*.js")
    constants.write_text(without_limits(PAGE, constants.read_text(encoding="utf-8")), encoding="utf-8")
    return folder


class _Loader(SourceFileLoader):
    def get_code(self, fullname):       # past the cached bytecode, which holds the limits
        path = self.get_filename(fullname)
        return compile(without_limits(fullname, Path(path).read_text(encoding="utf-8")), path, "exec",
                       dont_inherit=True)


class _Finder(MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname not in LIMITS:
            return None
        spec = PathFinder.find_spec(fullname, path, target)
        if spec is not None:
            spec.loader = _Loader(fullname, spec.origin)
        return spec


def main(module, *arguments):
    sys.meta_path.insert(0, _Finder())
    sys.path[0] = str(Path(__file__).resolve().parents[2] / "test_support")
    import no_real_limits
    no_real_limits.install()                # the sockets', the HTTP client's and the MQTT client's
    sys.path[0] = ""                        # as `python -m` has it
    sys.argv = [module, *arguments]
    runpy.run_module(module, run_name="__main__", alter_sys=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
