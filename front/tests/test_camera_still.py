"""A camera's picture becomes a JPEG small enough for Claude, and bytes that are no picture are
refused, by a child process whose memory and processor time are bounded (penguin_front.camera_still).
The picture is the one the simulated printer's camera sends (delivery/simulator/)."""

import io
import json
import sys
from fractions import Fraction
from pathlib import Path

import av
import pytest

from penguin_front import camera_still
from penguin_front.camera_still import MOST_BYTES, MOST_WIDE, StillRefused, still_of

CAMERA = (Path(__file__).resolve().parents[2] / "delivery/simulator/camera_picture.h264").read_bytes()


def read(jpeg):
    with av.open(io.BytesIO(jpeg), format="jpeg_pipe") as file:
        return next(file.decode(video=0))


def noise(width, height):
    """A JPEG that compresses badly, larger than an answer may hold."""
    planes, seed = [], 1
    for size in (width * height, width * height // 4, width * height // 4):
        line = bytearray()
        for _ in range(size):
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            line.append(seed >> 16 & 255)
        planes.append(bytes(line))
    frame = av.VideoFrame(width, height, "yuvj420p")
    for plane, pixels in zip(frame.planes, planes):
        wide = plane.width
        padded = b"".join(pixels[at:at + wide].ljust(plane.line_size, b"\0") for at in range(0, len(pixels), wide))
        plane.update(padded)
    encoder = av.CodecContext.create("mjpeg", "w")
    encoder.width, encoder.height, encoder.pix_fmt, encoder.time_base = width, height, "yuvj420p", Fraction(1, 1)
    encoder.options = {"flags": "+qscale", "global_quality": "118"}
    frame.pts = 0
    return b"".join(bytes(p) for p in [*encoder.encode(frame), *encoder.encode(None)])


def test_the_h2s_frame_becomes_a_jpeg_of_the_same_picture():
    still = still_of(CAMERA, "h264")
    assert still[:2] == b"\xff\xd8" and len(still) <= MOST_BYTES
    picture = read(still)
    decoder = av.CodecContext.create("h264", "r")
    frames = [f for p in [*decoder.parse(CAMERA), *decoder.parse(None)] for f in decoder.decode(p)]
    sent = [*frames, *decoder.decode(None)][0]
    assert picture.width == min(MOST_WIDE, sent.width)
    assert abs(picture.height / picture.width - sent.height / sent.width) < 0.01
    # the same light and dark in the same places, a few levels apart at most
    def small(frame):
        plane = frame.reformat(width=16, height=8, format="rgb24").planes[0]
        rows = bytes(plane)
        return b"".join(rows[y * plane.line_size:][:16 * 3] for y in range(8))

    a, b = small(sent), small(picture)
    assert max(a) - min(a) > 100
    assert max(abs(x - y) for x, y in zip(a, b)) < 16


def test_a_jpeg_is_read_and_written_again_within_the_size():
    sent = noise(1600, 900)
    assert len(sent) > 5 * MOST_BYTES
    still = still_of(sent + b"what follows the picture", "jpeg")
    assert len(still) <= MOST_BYTES
    assert b"what follows" not in still
    assert read(still).width <= MOST_WIDE


@pytest.mark.parametrize("data, format", [
    (b"", "h264"), (b"", "jpeg"), (b"no picture at all" * 400, "h264"), (b"no picture at all" * 400, "jpeg"),
    (CAMERA[:60], "h264"), (CAMERA, "jpeg"), (CAMERA, "png"), (b"\xff\xd8\xff\xe0", "jpeg"),
])
def test_what_is_no_picture_is_refused(data, format):
    with pytest.raises(StillRefused):
        still_of(data, format)


def test_a_picture_that_says_it_is_huge_is_refused():
    sent = bytearray(noise(64, 64))
    at = sent.index(b"\xff\xc0")
    sent[at + 5:at + 9] = b"\xff\xdc\xff\xdc"      # 65,500 by 65,500
    with pytest.raises(StillRefused):
        still_of(bytes(sent), "jpeg")


def test_a_child_that_dies_is_a_refusal(monkeypatch):
    """What the limits do to a child: it is killed, and says nothing."""
    monkeypatch.setattr(camera_still, "COMMAND", (sys.executable, "-c", "import os, signal; os.kill(os.getpid(), signal.SIGXCPU)"))
    with pytest.raises(StillRefused, match="said nothing"):
        still_of(CAMERA, "h264")


def test_the_child_has_its_limits_and_no_environment(monkeypatch):
    monkeypatch.setenv("PENGUIN_MADE_UP", "a secret of the front server's")
    asks = ("import json, os, resource; from penguin_front import camera_still; camera_still._limit(); "
            "print(json.dumps([resource.getrlimit(resource.RLIMIT_AS), resource.getrlimit(resource.RLIMIT_CPU), "
            "[n for n in os.environ if n != 'LC_CTYPE']]))")
    monkeypatch.setattr(camera_still, "COMMAND", (sys.executable, "-I", "-c", asks))
    memory, cpu, names = json.loads(still_of(b"", "jpeg"))
    assert memory == [camera_still.MEMORY_BYTES] * 2
    assert cpu == [camera_still.CPU_S] * 2
    assert names == []
