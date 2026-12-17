"""The whole catalog in the slice service's memory (the plan before other Onshape groups, unit
1B's gate): loaded once however many requests ask for it, and a process that has loaded it
and worked out everything its routes answer stays under half the slice container's ceiling.
The time the load took is reported as a property of the test, never checked."""
import subprocess
import sys
import time
from unittest import mock

from penguin_slice import catalog as catalog_module
from penguin_slice import catalog_routes
from test_web import app_with, work  # noqa: F401 - a fixture

#: Half the slice container's ceiling of 6,000 MB, which must also hold Orca's slices.
GATE_MB = 3000

LOAD = """
import resource, sys, time
started = time.monotonic()
from penguin_slice import web, catalog, catalog_routes
catalog.load_catalog()
catalog_routes.served()
took = time.monotonic() - started
status = open("/proc/self/status").read()
hwm = next(int(line.split()[1]) for line in status.splitlines() if line.startswith("VmHWM:"))
print(hwm, took)
"""


def test_a_process_that_loaded_the_catalog_stays_under_the_gate(record_property):
    started = time.monotonic()
    # timeout=120 is a hang guard, generous enough that only a hang meets it; never a check of speed.
    done = subprocess.run([sys.executable, "-c", LOAD], capture_output=True, text=True, timeout=120, check=True)
    hwm_kb, load_s = done.stdout.split()
    record_property("catalog_load_s", float(load_s))
    record_property("process_s", round(time.monotonic() - started, 2))
    record_property("vm_hwm_mb", int(hwm_kb) // 1024)
    assert int(hwm_kb) // 1024 < GATE_MB


def test_the_catalog_is_loaded_once_however_many_requests_ask_for_it(work):  # noqa: F811
    catalog_module.load_catalog.cache_clear()
    catalog_module.process_values.cache_clear()
    catalog_routes.served.cache_clear()
    try:
        with mock.patch.object(catalog_module.Catalog, "load", wraps=catalog_module.Catalog.load) as spy:
            client = app_with(work, upload_box=False)[0]
            for _ in range(3):
                client.get("/settings-table?format=2")
                client.get("/catalog/offered")
                client.post("/catalog/entries", json={"printers": [], "filaments": ["Generic PLA"]})
            app_with(work, upload_box=False)
        assert spy.call_count == 1
    finally:
        catalog_module.load_catalog.cache_clear()
        catalog_module.process_values.cache_clear()
        catalog_routes.served.cache_clear()
