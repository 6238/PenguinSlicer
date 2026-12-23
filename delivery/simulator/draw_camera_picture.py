"""Draws the picture the simulated printer's camera gives (camera.py), `camera_picture.h264`: a
made-up chamber with a build plate and two parts, 1680 x 1080 as the H2S's, one H.264 key picture with its
parameter sets, as a byte stream. Run by hand when the picture is to change, from delivery/:

    uv run --no-project --with av --with pillow python simulator/draw_camera_picture.py
"""

import os
from fractions import Fraction

import av
from PIL import Image, ImageDraw

WIDTH, HEIGHT = 1680, 1080
#: The drawing is wider than the picture and cut equally at both sides.
DRAWN_WIDTH = 1920


def drawn():
    picture = Image.new('RGB', (DRAWN_WIDTH, HEIGHT), (38, 40, 44))
    draw = ImageDraw.Draw(picture)
    draw.polygon([(0, 0), (420, 260), (420, 760), (0, 1080)], fill=(52, 54, 59))
    draw.polygon([(1920, 0), (1500, 260), (1500, 760), (1920, 1080)], fill=(52, 54, 59))
    draw.rectangle([420, 0, 1500, 260], fill=(64, 66, 72))
    draw.rectangle([560, 40, 1360, 78], fill=(236, 238, 228))                    # the light
    draw.polygon([(480, 560), (1440, 560), (1700, 960), (220, 960)], fill=(92, 88, 70))
    draw.polygon([(500, 572), (1420, 572), (1656, 936), (264, 936)], fill=(120, 114, 88))
    draw.polygon([(700, 640), (900, 640), (886, 800), (640, 800)], fill=(224, 122, 48))
    draw.polygon([(700, 640), (900, 640), (900, 600), (706, 600)], fill=(244, 160, 88))
    draw.ellipse([1050, 660, 1300, 800], fill=(224, 122, 48))
    draw.ellipse([1110, 692, 1240, 766], fill=(120, 114, 88))
    draw.rectangle([850, 190, 1070, 400], fill=(24, 25, 28))                     # the nozzle
    draw.polygon([(930, 400), (990, 400), (968, 440), (952, 440)], fill=(190, 160, 90))
    side = (DRAWN_WIDTH - WIDTH) // 2
    return picture.crop((side, 0, side + WIDTH, HEIGHT))


def main():
    coder = av.CodecContext.create('libx264', 'w')
    coder.width, coder.height, coder.pix_fmt = WIDTH, HEIGHT, 'yuv420p'
    coder.time_base = Fraction(1, 30)
    coder.options = {'crf': '26', 'x264-params': 'annexb=1:repeat-headers=1:slices=1:bframes=0'}
    frame = av.VideoFrame.from_image(drawn())
    data = b''.join(bytes(p) for p in [*coder.encode(frame), *coder.encode(None)])
    with open(os.path.join(os.path.dirname(__file__), 'camera_picture.h264'), 'wb') as handle:
        handle.write(data)


if __name__ == '__main__':
    main()
