"""The toy's entry: the contract's call, which prints what it was given, its mark and the
code id its packing wrote as one line of JSON, and imports its dependency and any EXTRA."""

import importlib
import json

import toydep

from penguin_delivery_connector import EXTRA, MARK, _code_of


def run(*, address, script, home, fetched, fetch_error, argv):
    extra = [importlib.import_module(name).NAME for name in EXTRA]
    print(json.dumps({"mark": MARK, "code_of": _code_of.CODE_OF,
                      "dependencies": [toydep.NAME, *extra],
                      "address": address, "script": script, "home": home,
                      "fetched": fetched, "fetch_error": fetch_error, "argv": argv}))
    return 0
