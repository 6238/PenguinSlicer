"""A toy that stands for the printer connector's package in the test with the real `uv`
(test_connector_file_with_uv.py): the same name and version, so that `connector.py` fetches
and runs it, and nothing of the printer. The test writes a new MARK, and the packages to
import in EXTRA, into a copy of this folder to stand for a new deploy."""

MARK = "first"
EXTRA = ()
