#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast — make.fun entry.

The dish: omurice, one egg stretched into a legend. A single egg is
whisked and cooked into a silky, just-set golden omelette, then draped
like a blanket over a dome of savoury fried rice made from what the
kitchen already holds — leftover rice, peas, carrot, spring onion,
garlic — with a zigzag of dark demi-glace over the top. One egg,
a generous plate: the rice does the filling, the egg does the glory.

This program draws the finished plate procedurally — every pixel is
computed here from shapes, shading and a fixed-seed sprinkle of
texture — and writes it to ``/output/entry.png`` (or
``$MAKEFUN_OUTPUT_DIR/entry.png`` when that is set): a 1024x1024 PNG
inside the gate's caps of 1024x1024 pixels and at most 1 MiB.

Python 3 standard library only. Deterministic, no network, no input
files, no binary files shipped.
"""

import math
import os
import random
import struct
import sys
import zlib

W = H = 1024
MAX_BYTES = 1_048_576
OUTPUT_NAME = "entry.png"
EXPECT_WIDTH = 1024
EXPECT_HEIGHT = 1024

# One fixed seed: every run draws the identical plate.
RNG = random.Random(20261206)

# The canvas: 3 bytes per pixel, row-major, RGB.
CANVAS = bytearray(W * H * 3)


def set_px(x, y, rgb):
    i = (y * W + x) * 3
    CANVAS[i] = rgb[0]
    CANVAS[i + 1] = rgb[1]
    CANVAS[i + 2] = rgb[2]


def blend_px(x, y, rgb, alpha):
    """Paint rgb over the pixel with the given opacity (0..1)."""
    if not (0 <= x < W and 0 <= y < H):
        return
    i = (y * W + x) * 3
    a = alpha
    CANVAS[i] = int(CANVAS[i] * (1 - a) + rgb[0] * a)
    CANVAS[i + 1] = int(CANVAS[i + 1] * (1 - a) + rgb[1] * a)
    CANVAS[i + 2] = int(CANVAS[i + 2] * (1 - a) + rgb[2] * a)


def clamp(v):
    return 0 if v < 0 else (255 if v > 255 else v)


def scale(rgb, f):
    return (clamp(int(rgb[0] * f)),
            clamp(int(rgb[1] * f)),
            clamp(int(rgb[2] * f)))


def mix(a, b, t):
    return (clamp(int(a[0] + (b[0] - a[0]) * t)),
            clamp(int(a[1] + (b[1] - a[1]) * t)),
            clamp(int(a[2] + (b[2] - a[2]) * t)))


def fill_ellipse(cx, cy, rx, ry, fn):
    """Fill an ellipse; fn(nx, ny, x, y) returns an RGB tuple or None."""
    x0 = max(0, int(cx - rx))
    x1 = min(W - 1, int(cx + rx) + 1)
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry) + 1)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem < 0:
            continue
        dx = rx * math.sqrt(rem)
        xa = max(x0, int(cx - dx))
        xb = min(x1, int(cx + dx))
        for x in range(xa, xb + 1):
            c = fn((x - cx) / rx, (y - cy) / ry, x, y)
            if c is not None:
                set_px(x, y, c)


def blend_ellipse(cx, cy, rx, ry, fn):
    """Fill an ellipse translucently; fn returns (rgb, alpha) or None."""
    x0 = max(0, int(cx - rx))
    x1 = min(W - 1, int(cx + rx) + 1)
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry) + 1)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem < 0:
            continue
        dx = rx * math.sqrt(rem)
        xa = max(x0, int(cx - dx))
        xb = min(x1, int(cx + dx))
        for x in range(xa, xb + 1):
            c = fn((x - cx) / rx, (y - cy) / ry, x, y)
            if c is not None:
                blend_px(x, y, c[0], c[1])


def fill_blob(cx, cy, rx, ry, fn, wave=0.0, freq=2.5, phase=0.6):
    """Fill an ellipse whose lower edge ripples like draped cloth."""
    for x in range(max(0, int(cx - rx)), min(W - 1, int(cx + rx)) + 1):
        dx = (x - cx) / rx
        if abs(dx) >= 1.0:
            continue
        half = ry * math.sqrt(1.0 - dx * dx)
        y_top = int(cy - half)
        y_bot = int(cy + half + wave * math.sin(freq * math.pi * dx + phase))
        for y in range(max(0, y_top), min(H - 1, y_bot) + 1):
            c = fn(dx, (y - cy) / ry, x, y)
            if c is not None:
                set_px(x, y, c)


def disc(cx, cy, r, rgb, alpha=1.0):
    """A filled disc, painted with opacity."""
    r2 = r * r
    for y in range(max(0, int(cy - r)), min(H - 1, int(cy + r)) + 1):
        for x in range(max(0, int(cx - r)), min(W - 1, int(cx + r)) + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r2:
                blend_px(x, y, rgb, alpha)


def stroke(points, width, rgb, alpha=1.0):
    """A thick polyline, stamped disc by disc along its segments."""
    r = width / 2.0
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist))
        for s in range(steps + 1):
            t = s / steps
            disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, rgb, alpha)


def _png_chunk(kind, data):
    crc = zlib.crc32(kind)
    crc = zlib.crc32(data, crc)
    return struct.pack(">I", len(data)) + kind + data + struct.pack(
        ">I", crc & 0xFFFFFFFF)


def encode_png():
    """Encode the canvas as a PNG, picking a per-row filter by heuristic."""
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        row = bytes(CANVAS[y * W * 3:(y + 1) * W * 3])
        sub = bytearray(len(row))
        for i, b in enumerate(row):
            left = row[i - 3] if i >= 3 else 0
            sub[i] = (b - left) & 0xFF

        def cost(bs):
            return sum(abs(v if v < 128 else v - 256) for v in bs)

        if cost(sub) < cost(row):
            raw.append(1)
            raw += sub
        else:
            raw.append(0)
            raw += row
    return (b"\x89PNG\r\n\x1a\n"
            + _png_chunk(b"IHDR", ihdr)
            + _png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + _png_chunk(b"IEND", b""))


# ---------------------------------------------------------------- scene

def draw_background():
    """Warm wooden table: vertical gradient, plank seams, soft top light."""
    for y in range(H):
        t = y / (H - 1)
        c = mix((240, 216, 180), (188, 148, 102), t)
        i = y * W * 3
        CANVAS[i:i + W * 3] = bytes(c) * W
    # Soft warm light falling from the top.
    blend_ellipse(400, 260, 720, 520,
                  lambda nx, ny, x, y: ((255, 236, 200),
                                         0.12 * max(0.0, 1 - nx * nx - ny * ny)))
    # Plank seams: faint wavy horizontal lines.
    for seam_y in (170, 350, 530, 710, 890):
        pts = [(x, seam_y + 7 * math.sin(x * 0.004 + seam_y)) for x in range(0, W + 1, 32)]
        stroke(pts, 3, (150, 110, 70), 0.22)


def draw_plate():
    """White ceramic plate with a rim ring, and its soft shadow."""
    blend_ellipse(522, 648, 405, 252,
                  lambda nx, ny, x, y: ((60, 35, 15),
                                         0.26 * max(0.0, 1 - nx * nx - ny * ny)))
    fill_ellipse(512, 580, 415, 315,
                 lambda nx, ny, x, y: scale((252, 248, 240),
                                             0.97 + 0.03 * (1 - nx * nx - ny * ny)))
    fill_ellipse(512, 580, 415, 315,
                 lambda nx, ny, x, y: (230, 224, 212)
                 if nx * nx + ny * ny > 0.86 else None)
    fill_ellipse(512, 580, 360, 268,
                 lambda nx, ny, x, y: scale((246, 240, 228),
                                             1.0 - 0.05 * (nx * nx + ny * ny)))


def draw_rice():
    """A dome of golden fried rice, speckled with kitchen leftovers."""
    def rice_fn(nx, ny, x, y):
        t = (ny + 1) / 2
        base = mix((232, 186, 110), (196, 138, 66), t)
        m = 0.96 + 0.04 * math.sin(x * 0.11 + y * 0.07) * math.sin(x * 0.05 - y * 0.13)
        return scale(base, m)

    fill_ellipse(512, 600, 255, 150, rice_fn)
    # Speckles: carrot, pea, egg fleck, spring onion, soy-kissed grain.
    palette = [((232, 122, 48), 0.30), ((118, 158, 62), 0.22),
               ((250, 212, 110), 0.22), ((96, 152, 74), 0.16),
               ((122, 82, 42), 0.10)]
    for _ in range(2400):
        a = RNG.uniform(0, 2 * math.pi)
        rr = math.sqrt(RNG.random())
        x = 512 + 245 * rr * math.cos(a)
        y = 600 + 140 * rr * math.sin(a)
        pick = RNG.random()
        acc = 0.0
        colour = palette[0][0]
        for col, w in palette:
            acc += w
            if pick <= acc:
                colour = col
                break
        disc(x, y, 1.5, colour)
    # Pale rice-grain dashes for texture.
    for _ in range(260):
        a = RNG.uniform(0, 2 * math.pi)
        rr = math.sqrt(RNG.random())
        x = 512 + 240 * rr * math.cos(a)
        y = 600 + 138 * rr * math.sin(a)
        stroke([(x, y), (x + 5, y + 1)], 2, (242, 214, 152), 0.55)


def draw_omelette():
    """The golden omelette blanket, draped over the rice dome."""
    def om_fn(nx, ny, x, y):
        t = (ny + 1) / 2
        base = mix((252, 206, 102), (226, 164, 58), t)
        # Glossy highlight, upper left.
        hx, hy = nx + 0.35, ny + 0.45
        g = math.exp(-(hx * hx + hy * hy) / 0.10)
        base = mix(base, (255, 232, 160), 0.35 * g)
        # Soft darkening towards the draped edge.
        r2 = nx * nx + ny * ny
        if r2 > 0.75:
            base = scale(base, 1.0 - 0.18 * (r2 - 0.75) / 0.25)
        return base

    fill_blob(512, 540, 268, 158, om_fn, wave=13, freq=2.5, phase=0.6)
    # Fold shadows where the blanket drapes.
    stroke([(300, 470), (420, 500), (560, 505), (700, 470)],
           12, (206, 148, 52), 0.20)
    stroke([(330, 600), (470, 625), (620, 615), (720, 585)],
           10, (206, 148, 52), 0.16)


def draw_sauce():
    """A zigzag of dark, glossy demi-glace across the omelette."""
    zig = [(305, 500), (395, 545), (470, 495), (550, 548), (625, 498), (705, 545)]
    stroke(zig, 13, (88, 44, 20), 1.0)
    hi = [(x, y - 4) for x, y in zig]
    stroke(hi, 4, (150, 88, 46), 0.65)


def draw_garnish():
    """Spring onion, peas and parsley, plus a melting pat of butter."""
    for _ in range(26):
        a = RNG.uniform(0, 2 * math.pi)
        rr = math.sqrt(RNG.random()) * 0.9
        x = 512 + 240 * rr * math.cos(a)
        y = 540 + 140 * rr * math.sin(a)
        disc(x, y, 3, (104, 168, 80))
        disc(x - 1, y - 1, 1.5, (150, 200, 110))
    for px, py in [(430, 480), (600, 620), (660, 520), (380, 580)]:
        disc(px, py, 8, (112, 164, 66))
        disc(px - 2, py - 2, 3, (160, 205, 110))
    for lx, ly in [(400, 440), (640, 450), (520, 415)]:
        fill_ellipse(lx, ly, 15, 6,
                     lambda nx, ny, x, y: (58, 110, 52))
    # Butter pat, just starting to melt.
    fill_ellipse(585, 440, 34, 20, lambda nx, ny, x, y: (250, 226, 132))
    fill_ellipse(578, 434, 18, 9, lambda nx, ny, x, y: (255, 242, 175))


def draw_steam():
    """Three soft wisps of steam rising off the hot plate."""
    for base_x, phase in [(420, 0.0), (512, 1.3), (604, 2.6)]:
        for s in range(40):
            t = s / 39
            y = 400 - t * 230
            x = base_x + 26 * math.sin(t * 5.0 + phase) * (0.4 + 0.6 * t)
            disc(x, y, 16 + 14 * t, (255, 250, 240), 0.05)


def finish():
    """Vignette and a whisper of grain, for a photographed feel."""
    for y in range(H):
        ny = (y - 512) / 512.0
        for x in range(W):
            nx = (x - 512) / 512.0
            d2 = nx * nx + ny * ny
            f = 1.0 - 0.18 * min(d2, 1.4)
            n = RNG.randint(-3, 3)
            i = (y * W + x) * 3
            CANVAS[i] = clamp(int(CANVAS[i] * f) + n)
            CANVAS[i + 1] = clamp(int(CANVAS[i + 1] * f) + n)
            CANVAS[i + 2] = clamp(int(CANVAS[i + 2] * f) + n)


# ---------------------------------------------------------------- output

def output_dir():
    """Where the grader wants the artifact: /output, or the env override."""
    return os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


def write_entry():
    """Write the drawn plate to <output dir>/entry.png."""
    data = encode_png()
    if len(data) > MAX_BYTES:
        raise SystemExit("rendered PNG is %d bytes, over the 1 MiB gate cap"
                         % len(data))
    out = output_dir()
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, OUTPUT_NAME)
    with open(path, "wb") as fh:
        fh.write(data)
    return path, len(data)


def verify_output(path):
    """Re-open the written file and check it against the gate caps."""
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) > MAX_BYTES:
        raise SystemExit("wrote %d bytes, over the 1 MiB gate cap" % len(data))
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise SystemExit("wrote a file that is not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (EXPECT_WIDTH, EXPECT_HEIGHT):
        raise SystemExit("wrote %dx%d, expected %dx%d"
                         % (width, height, EXPECT_WIDTH, EXPECT_HEIGHT))
    return len(data), width, height


def main(argv=None):
    draw_background()
    draw_plate()
    draw_rice()
    draw_omelette()
    draw_sauce()
    draw_garnish()
    draw_steam()
    finish()
    path, _ = write_entry()
    size, width, height = verify_output(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, width, height))
    return 0


if __name__ == "__main__":
    sys.exit(main())
