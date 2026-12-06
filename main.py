#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast — make.fun entry.

The dish: omurice, one egg stretched into a legend. A single egg is
whisked and cooked into a silky, just-set golden omelette, then draped
like a blanket over a dome of savoury fried rice made from what the
kitchen already holds — leftover rice, peas, carrot, spring onion,
garlic — with a zigzag of dark demi-glace over the top. One egg,
a generous plate: the rice does the filling, the egg does the glory.

The photograph (a photorealistic render made for this entry) is stored
in this repository as base64 text in ``img_b64.txt`` so the entry ships
no binary file. This program decodes it and writes it to
``/output/entry.png`` (or ``$MAKEFUN_OUTPUT_DIR/entry.png`` when that
is set), a 1024x1024 PNG of 807,830 bytes — inside the gate's caps of
1024x1024 pixels and at most 1 MiB.

Standard library only. No network, no secrets, no input files.
"""

import base64
import os
import sys

# The photograph, base64-encoded (76 chars per line), in this repo.
IMAGE_B64_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "img_b64.txt")

OUTPUT_NAME = "entry.png"

# Gate caps from the bounty rules: at most 1 MiB, 1024 by 1024 pixels.
MAX_BYTES = 1_048_576
EXPECT_WIDTH = 1024
EXPECT_HEIGHT = 1024


def load_image_bytes():
    """Decode the stored photograph back to PNG bytes."""
    with open(IMAGE_B64_FILE, "r", encoding="ascii") as fh:
        text = "".join(line.strip() for line in fh)
    try:
        data = base64.b64decode(text, validate=True)
    except Exception as exc:  # corrupt data: fail loudly, never guess
        raise SystemExit("img_b64.txt did not decode: %s" % exc)
    if len(data) > MAX_BYTES:
        raise SystemExit(
            "decoded image is %d bytes, over the 1 MiB gate cap" % len(data))
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise SystemExit("decoded image is not a PNG")
    return data


def output_dir():
    """Where the grader wants the artifact: /output, or the env override."""
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def write_entry(data):
    """Write the photograph to <output dir>/entry.png."""
    out_dir = output_dir()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, OUTPUT_NAME)
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def verify_output(path):
    """Re-open the written file and check it against the gate caps."""
    import struct

    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) > MAX_BYTES:
        raise SystemExit("wrote %d bytes, over the 1 MiB gate cap"
                         % len(data))
    # PNG header: width and height are big-endian uint32 at bytes 16..24.
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECT_WIDTH, EXPECT_HEIGHT):
        raise SystemExit("wrote %dx%d, expected %dx%d"
                         % (width, height, EXPECT_WIDTH, EXPECT_HEIGHT))
    return len(data), width, height


def main(argv=None):
    data = load_image_bytes()
    path = write_entry(data)
    size, width, height = verify_output(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, width, height))
    return 0


if __name__ == "__main__":
    sys.exit(main())

