"""The one rule for every size a user reads (contracts/README.md, "Sizes a user reads"):
a kilobyte of 1,024 bytes and a megabyte of 1,048,576, rounded up to a tenth, tested at each
boundary the rule names; and the sentences of the front server that state a limit."""

import pytest

from penguin_front import configuration, parts, sliced
from penguin_front.errors import FRONT_REPORTS
from penguin_front.sizes import size_text


@pytest.mark.parametrize("n, text", [
    (0, "0 bytes"), (1, "1 byte"), (684, "684 bytes"), (1_000, "1,000 bytes"),
    (1_023, "1,023 bytes"),
    (1_024, "1 kB"), (1_025, "1.1 kB"), (12_697, "12.4 kB"), (12_698, "12.5 kB"),
    (262_144, "256 kB"), (262_145, "256.1 kB"),
    (1_048_473, "1,023.9 kB"), (1_048_474, "1 MB"), (1_048_576, "1 MB"),
    (1_048_577, "1.1 MB"),
    (7_864_284, "7.5 MB"), (7_864_320, "7.5 MB"), (7_864_321, "7.6 MB"),
    (52_428_800, "50 MB"), (52_428_801, "50.1 MB"),
    (53_791_948, "51.3 MB"), (53_791_950, "51.4 MB"),
    (1_073_741_824, "1,024 MB"),
])
def test_a_size_is_written_by_the_rule(n, text):
    assert size_text(n) == text


def test_the_parts_limit_is_7_5_megabytes_of_1_048_576_bytes():
    assert parts.MAX_PART_BYTES == 7_864_320 == int(7.5 * 1_048_576)
    assert size_text(parts.MAX_PART_BYTES) == "7.5 MB"


def test_the_largest_binary_stl_of_157_284_triangles_fits_the_parts_limit():
    largest = 84 + 50 * 157_284
    assert largest <= parts.MAX_PART_BYTES < largest + 50


def test_the_sliced_files_limit_reads_50_megabytes_in_its_sentence():
    assert sliced.MAX_SLICED_FILE_BYTES == 52_428_800
    assert f"larger than {size_text(sliced.MAX_SLICED_FILE_BYTES)}." in \
        FRONT_REPORTS["front.sliced_file_too_large"]["message"]


def test_the_configurations_limit_reads_256_kilobytes_in_its_sentence():
    assert configuration.TOO_LARGE.why == \
        f"it is larger than {size_text(configuration.MAX_CONFIGURATION_BYTES)}"
    assert configuration.TOO_LARGE.why.endswith("256 kB")


def test_the_parts_over_size_sentence_states_the_limit_by_the_rule():
    assert parts.over_size(parts.MAX_PART_BYTES + 1)["message"] == \
        "This part is too detailed to print here: it is larger than 7.5 MB."
