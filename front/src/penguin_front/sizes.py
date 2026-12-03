"""The one rule for every size of a file a user reads (contracts/README.md, "Sizes a user
reads"): a kilobyte is 1,024 bytes and a megabyte 1,048,576, written "kB" and "MB", rounded up
to a tenth so that a file over a limit never reads as the limit itself."""

KILOBYTE = 1_024
MEGABYTE = 1_048_576


def size_text(n):
    """The size of `n` bytes as a user reads it: "684 bytes", "12.4 kB", "7.5 MB"."""
    if n < KILOBYTE:
        return "1 byte" if n == 1 else f"{n:,} bytes"
    tenths = (10 * n + KILOBYTE - 1) // KILOBYTE
    unit = "kB"
    if tenths >= 10 * KILOBYTE:
        tenths = (10 * n + MEGABYTE - 1) // MEGABYTE
        unit = "MB"
    whole, tenth = divmod(tenths, 10)
    return f"{whole:,}.{tenth} {unit}" if tenth else f"{whole:,} {unit}"
