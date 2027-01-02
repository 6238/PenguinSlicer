"""A printer's camera picture as an ordinary picture, for Claude.

`still_of(data, format)` gives a JPEG of at most MOST_BYTES, at most MOST_WIDE pixels wide, or raises
StillRefused. `format` is the relay's word: `h264`, one key picture as an Annex B byte stream with its
parameter sets, or `jpeg`, the picture as a printer of another model sends it.

The bytes come from a printer, so a child process reads them, `python -m penguin_front.camera_still`:
it has MEMORY_BYTES of address space, CPU_S of processor time and no environment, and takes one JSON
line `{"format", "bytes"}`, the length, and the bytes on its standard input. It writes the JPEG, or ends
with REFUSED and its reason on standard error. Only the child loads PyAV.
"""

import json
import resource
import subprocess
import sys

MOST_BYTES = 70_000
MOST_WIDE = 1280
MEMORY_BYTES = 512 * 1024 * 1024
CPU_S = 10
FORMATS = ("h264", "jpeg")
REFUSED = 3
#: The largest picture read, in pixels: twice the H2S's 1680 x 1080 each way.
MOST_PIXELS = 3360 * 2160
#: JPEG's own scale (2 the finest), tried in turn until the picture is small enough.
QUALITIES = (3, 5, 8, 12, 18, 25, 31)
#: The child's interpreter: isolated, so that no folder or variable of the front server's is read.
COMMAND = (sys.executable, "-I", "-m", "penguin_front.camera_still")


class StillRefused(Exception):
    """The bytes are no picture that can be read within the limits. Its text is for the log."""


def still_of(data, format):
    """The JPEG of the camera's `data`; raises StillRefused."""
    head = json.dumps({"format": format, "bytes": len(data)}).encode() + b"\n"
    child = subprocess.run(COMMAND, input=head + bytes(data), capture_output=True, env={}, check=False)
    if child.returncode != 0:
        reason = child.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or ["it said nothing"]
        raise StillRefused(f"the camera's picture could not be read (exit {child.returncode}): {reason[0][:300]}")
    return child.stdout


def _limit():
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_S, CPU_S))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def _first_picture(data, format):
    """The first whole picture in `data`."""
    import av
    decoder = av.CodecContext.create("h264" if format == "h264" else "mjpeg", "r")
    decoder.thread_count = 1
    decoder.options = {"max_pixels": str(MOST_PIXELS)}
    for packet in [*decoder.parse(data), *decoder.parse(None)] if format == "h264" else [av.Packet(data)]:
        for frame in decoder.decode(packet):
            return frame
    for frame in decoder.decode(None):
        return frame
    raise StillRefused("no picture in it")


def _jpeg(frame, width, quality):
    import av
    from fractions import Fraction
    height = max(2, round(frame.height * width / frame.width / 2) * 2)
    encoder = av.CodecContext.create("mjpeg", "w")
    encoder.width, encoder.height, encoder.pix_fmt = width, height, "yuvj420p"
    encoder.time_base = Fraction(1, 1)
    encoder.thread_count = 1
    encoder.options = {"flags": "+qscale", "global_quality": str(quality * 118)}
    still = frame.reformat(width=width, height=height, format="yuvj420p")
    still.pts = 0
    return b"".join(bytes(packet) for packet in [*encoder.encode(still), *encoder.encode(None)])


def _made(data, format):
    if format not in FORMATS:
        raise StillRefused(f"the format is {format!r}")
    frame = _first_picture(data, format)
    width = min(MOST_WIDE, frame.width) // 2 * 2
    while width >= 16:
        for quality in QUALITIES:
            jpeg = _jpeg(frame, width, quality)
            if len(jpeg) <= MOST_BYTES:
                return jpeg
        width = width // 4 * 2
    raise StillRefused(f"a picture of {frame.width} x {frame.height}")


def main():
    _limit()
    source = sys.stdin.buffer
    head = json.loads(source.readline())
    data = source.read(head["bytes"])
    try:
        if len(data) != head["bytes"]:
            raise StillRefused("bytes are missing")
        jpeg = _made(data, head["format"])
    except Exception as error:      # whatever the decoder makes of hostile bytes, the answer is one
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        return REFUSED
    sys.stdout.buffer.write(jpeg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
