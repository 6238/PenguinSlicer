"""The limit on a sliced file's size, which both servers hold, across the seam: a sliced file
of exactly the contract's figure passes the slice service as done and is stored by the front
server; one byte more is the slice service's own failure, never the front server's second
defence. Two components holding two figures (as 50,000,000 against 52,428,800 bytes once
did) fail the first test."""

import re

from joined.paths import ROOT
from joined.plates import clamp_plate


def contract_limit():
    """The bytes of contracts/sliced-file.md's "At most 50 MB"."""
    text = (ROOT / "contracts" / "sliced-file.md").read_text()
    [figure] = re.findall(r"A sliced file larger than ([\d,]+) bytes", text)
    return int(figure.replace(",", ""))


def test_the_contract_counts_50_megabytes_of_1_048_576_bytes():
    assert contract_limit() == 52_428_800


def test_a_sliced_file_of_exactly_the_limit_is_done_and_stored_whole(page, slice_service):
    limit = contract_limit()
    slice_service.pad_sliced_files(limit)
    accepted = page.submit(clamp_plate(page))
    final = page.stream(accepted["id"]).wait_closed().final
    assert final["state"] == "done", final.get("error")
    assert final["sliced_file"]["size_bytes"] == limit
    content, _headers = page.download(accepted["id"])
    assert len(content) == limit


def test_a_sliced_file_one_byte_over_the_limit_is_the_slice_services_failure(page, slice_service):
    slice_service.pad_sliced_files(contract_limit() + 1)
    accepted = page.submit(clamp_plate(page))
    final = page.stream(accepted["id"]).wait_closed().final
    assert final["state"] == "failed"
    assert final["error"]["code"] == "slice.output_too_large"
