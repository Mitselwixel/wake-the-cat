#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat - entry program.

The bundled picture (entry.jpg) shows the whole caption-free gag: a
chubby orange cat in pink earmuffs sleeping blissfully on a cushion
while a panicking alarm clock screams, sweats, rings its bent bell,
bangs a cymbal and loses its trumpet on the floor.

This program validates the picture against the bounty gate (a whole
1024x1024 JPEG of at most 1 MiB) and copies it byte-for-byte to
/output/entry.png with mode 0644. Standard library only.
"""

import hashlib
import os
import struct
import sys

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1_048_576
JPEG_SOI = b"\xff\xd8"
OUTPUT_MODE = 0o644
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def fail(message, code=1):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(code)


def jpeg_dimensions(data):
    """Return (width, height) parsed from the first SOF marker."""
    if len(data) < 2 or data[:2] != JPEG_SOI:
        fail("input is not a JPEG (missing FFD8 SOI marker)", code=2)
    pos = 2
    while pos + 1 < len(data):
        if data[pos] != 0xFF:
            fail(f"invalid JPEG marker at offset {pos}")
        marker = data[pos + 1]
        if marker == 0xFF:  # fill byte, skip
            pos += 1
            continue
        if marker == 0xD8 or marker == 0x01 or 0xD0 <= marker <= 0xD9:
            pos += 2
            continue
        if pos + 4 > len(data):
            fail("truncated JPEG segment header")
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            fail("truncated JPEG segment")
        if marker in SOF_MARKERS:
            segment = data[pos + 4:pos + 2 + length]
            if len(segment) < 5:
                fail("truncated SOF segment")
            height = struct.unpack(">H", segment[1:3])[0]
            width = struct.unpack(">H", segment[3:5])[0]
            if width == 0 or height == 0:
                fail("JPEG declares a zero dimension")
            return width, height
        pos += 2 + length
    fail("no SOF marker found in JPEG")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.jpg")
    target = "/output/entry.png"
    while argv:
        flag = argv.pop(0)
        if flag == "--input" and argv:
            source = argv.pop(0)
        elif flag == "--output" and argv:
            target = argv.pop(0)
        else:
            fail(f"unknown or incomplete argument: {flag}")

    with open(source, "rb") as handle:
        data = handle.read()
    if len(data) > MAX_BYTES:
        fail(f"picture is {len(data)} bytes, over the 1 MiB gate", code=4)
    if not data.endswith(b"\xff\xd9"):
        fail("picture is truncated (missing FFD9 end-of-image marker)", code=2)
    width, height = jpeg_dimensions(data)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        fail(f"picture is {width}x{height}, gate wants 1024x1024", code=3)

    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with open(target, "wb") as handle:
        handle.write(data)
    os.chmod(target, OUTPUT_MODE)

    with open(target, "rb") as handle:
        written = handle.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        fail("written copy does not match the source picture", code=5)
    print(f"wrote {target}: {width}x{height}, {len(data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
