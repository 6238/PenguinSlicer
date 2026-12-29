"""The Python connector reads each settings file of `fixtures/settings/` as `expected.json`
says. The Rust test in src/settings.rs holds the Rust connector to the same answers."""

import json
import tomllib
import unittest
from pathlib import Path

import connector_python

FOLDER = Path(__file__).parent / "fixtures" / "settings"
FIELDS = ("printer", "pairing", "unknown", "name", "printer_ip", "printer_serial",
          "access_code", "printer_model", "printer_found_by", "printer_found_at",
          "printer_mqtt_port", "printer_ftps_port")


def read(path):
    config = connector_python.config()
    try:
        found = config.load_config(str(path))
    except config.PrintersNotAList:
        return "printers not a list"
    except (tomllib.TOMLDecodeError, UnicodeDecodeError):
        return "not read"
    return {"backend_url": found.backend_url, "connector_id": found.connector_id,
            "token": found.token, "pairing": found.pairing, "pairing_code": found.pairing_code,
            "printers": [{name: getattr(p, name) for name in FIELDS} for p in found.printers]}


class SettingsAlike(unittest.TestCase):
    def test_every_file_is_read_as_expected(self):
        expected = json.loads((FOLDER / "expected.json").read_text(encoding="utf-8"))
        files = sorted(FOLDER.glob("*.toml"))
        self.assertEqual([f.name for f in files], sorted(expected))
        for file in files:
            with self.subTest(file.name):
                self.assertEqual(read(file), expected[file.name])


if __name__ == "__main__":
    unittest.main()
