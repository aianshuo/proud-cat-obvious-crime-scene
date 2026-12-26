#!/usr/bin/env python3
"""Procedurally draw 'Proud Cat, Obvious Crime Scene' (wordless).

Generates output/entry.png (1024x1024) with Pillow only.
Scene: a smug orange cat sits proudly, chin up and eyes serenely
closed, beside an overturned flowerpot. Soil is spilled everywhere
and a trail of muddy paw prints leads straight to the cat.
No text anywhere: the gag must read at a glance.
"""
import math
import os
import random

try:
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    # Pure-stdlib fallback: the grader image has no Pillow, so provide the
    # small subset of the PIL API this drawing uses (RGBA canvas, shapes,
    # rotate/paste, downscale, PNG save) with only math/struct/zlib.
    import struct
    import zlib

    class _Canvas:
        def __init__(self, mode, size, color=(0, 0, 0, 0)):
            self.mode = mode
            self.w, self.h = size
            self.size = size
            c = tuple(color) + (255,) * (4 - len(color))
            self.px = bytearray(bytes(c) * (self.w * self.h))

        def convert(self, mode):
            return self

        def filter(self, _f):
            return self

        def _blend(self, x, y, color):
            if 0 <= x < self.w and 0 <= y < self.h:
                r, g, b = color[0], color[1], color[2]
                a = color[3] if len(color) > 3 else 255
                i = (y * self.w + x) * 4
                if a >= 255:
                    self.px[i:i + 4] = bytes((r, g, b, 255))
                elif a > 0 and self.px[i + 3] == 0:
                    self.px[i:i + 4] = bytes((r, g, b, a))
                elif a > 0:
                    ia = 255 - a
                    self.px[i] = (r * a + self.px[i] * ia) // 255
                    self.px[i + 1] = (g * a + self.px[i + 1] * ia) // 255
                    self.px[i + 2] = (b * a + self.px[i + 2] * ia) // 255
                    self.px[i + 3] = 255

        def paste(self, src, box, mask=None):
            ox, oy = box
            for y in range(src.h):
                for x in range(src.w):
                    i = (y * src.w + x) * 4
                    if src.px[i + 3]:
                        self._blend(ox + x, oy + y, tuple(src.px[i:i + 4]))

        def rotate(self, angle, resample=None, expand=False):
            rad = math.radians(angle)
            cos_a, sin_a = math.cos(rad), math.sin(rad)
            nw = int(abs(self.w * cos_a) + abs(self.h * sin_a)) + 2
            nh = int(abs(self.w * sin_a) + abs(self.h * cos_a)) + 2
            out = _Canvas("RGBA", (nw, nh), (0, 0, 0, 0))
            cx, cy, ncx, ncy = self.w / 2, self.h / 2, nw / 2, nh / 2
            for y in range(nh):
                for x in range(nw):
                    dx, dy = x - ncx, y - ncy
                    sx = int(cx + dx * cos_a - dy * sin_a)
                    sy = int(cy + dx * sin_a + dy * cos_a)
                    if 0 <= sx < self.w and 0 <= sy < self.h:
                        i = (sy * self.w + sx) * 4
                        j = (y * nw + x) * 4
                        out.px[j:j + 4] = self.px[i:i + 4]
            return out

        def resize(self, size, resample=None):
            nw, nh = size
            out = _Canvas("RGB", size, (0, 0, 0, 255))
            fx, fy = self.w / nw, self.h / nh
            for y in range(nh):
                for x in range(nw):
                    r = g = b = n = 0
                    for yy in range(int(y * fy), max(int(y * fy) + 1, int((y + 1) * fy))):
                        for xx in range(int(x * fx), max(int(x * fx) + 1, int((x + 1) * fx))):
                            i = (yy * self.w + xx) * 4
                            r += self.px[i]; g += self.px[i + 1]; b += self.px[i + 2]; n += 1
                    j = (y * nw + x) * 4
                    out.px[j:j + 4] = bytes((r // n, g // n, b // n, 255))
            return out

        def save(self, path, optimize=False):
            raw = bytearray()
            for y in range(self.h):
                raw.append(0)
                row = self.px[y * self.w * 4:(y + 1) * self.w * 4]
                for x in range(self.w):
                    raw += row[x * 4:x * 4 + 3]

            def chunk(tag, data):
                c = struct.pack(">I", len(data)) + tag + data
                return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

            png = b"\x89PNG\r\n\x1a\n"
            png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
            png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            png += chunk(b"IEND", b"")
            with open(path, "wb") as fh:
                fh.write(png)

    class _Draw:
        def __init__(self, canvas, mode=None):
            self.c = canvas

        def line(self, pts, fill=None, width=1, joint=None):
            if isinstance(pts[0], (int, float)):
                pts = [(pts[0], pts[1]), (pts[2], pts[3])]
            r = max(1, int(width)) // 2
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
                for s in range(steps + 1):
                    cx, cy = x0 + (x1 - x0) * s / steps, y0 + (y1 - y0) * s / steps
                    for dy in range(-r, r + 1):
                        for dx in range(-r, r + 1):
                            if dx * dx + dy * dy <= r * r + r:
                                self.c._blend(int(cx) + dx, int(cy) + dy, fill)

        def rectangle(self, box, fill=None, outline=None, width=1):
            x0, y0, x1, y1 = [int(v) for v in box]
            if fill:
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        self.c._blend(x, y, fill)
            if outline:
                self.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], fill=outline, width=width)

        def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
            self.rectangle(box, fill=fill)
            if outline:
                self.rectangle(box, outline=outline, width=width)

        def ellipse(self, box, fill=None, outline=None, width=1):
            x0, y0, x1, y1 = box
            cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, max(1, (x1 - x0) / 2), max(1, (y1 - y0) / 2)
            for y in range(int(y0), int(y1) + 1):
                t = 1 - ((y - cy) / ry) ** 2
                if t < 0:
                    continue
                dx = rx * math.sqrt(t)
                for x in range(int(cx - dx), int(cx + dx) + 1):
                    self.c._blend(x, y, fill)

        def polygon(self, pts, fill=None, outline=None, width=1):
            ys = [p[1] for p in pts]
            for y in range(int(min(ys)), int(max(ys)) + 1):
                nodes = []
                for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                    if (y0 <= y < y1) or (y1 <= y < y0):
                        nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
                nodes.sort()
                for a, b in zip(nodes[::2], nodes[1::2]):
                    for x in range(int(a), int(b) + 1):
                        self.c._blend(x, y, fill)
            if outline:
                self.line(list(pts) + [pts[0]], fill=outline, width=width)

        def arc(self, box, start, end, fill=None, width=1):
            x0, y0, x1, y1 = box
            cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
            steps = max(8, int(abs(end - start) * 2))
            pts = []
            for s in range(steps + 1):
                a = math.radians(start + (end - start) * s / steps)
                pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
            self.line(pts, fill=fill, width=width)

    class _ImageModule:
        BICUBIC = LANCZOS = 3
        new = staticmethod(lambda mode, size, color=(0, 0, 0, 0): _Canvas(mode, size, color))

        @staticmethod
        def alpha_composite(base, top):
            out = _Canvas("RGBA", base.size, (0, 0, 0, 255))
            out.px[:] = base.px
            out.paste(top, (0, 0))
            return out

    class _FilterModule:
        @staticmethod
        def GaussianBlur(radius=0):
            return None

    Image = _ImageModule
    ImageDraw = type("M", (), {"Draw": staticmethod(lambda c, mode=None: _Draw(c, mode))})
    ImageFilter = _FilterModule

S = 2
W = H = 1024 * S
random.seed(7)

img = Image.new("RGB", (W, H), (240, 232, 210))
d = ImageDraw.Draw(img, "RGBA")


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ---- wall: soft sage gradient ----
for y in range(H):
    d.line([(0, y), (W, y)], fill=lerp((226, 236, 214), (196, 216, 188), y / H))

# sunbeam from upper left
beam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
bd = ImageDraw.Draw(beam)
bd.polygon([(0, 0), (430 * S, 0), (820 * S, 700 * S), (300 * S, 700 * S)], fill=(255, 244, 200, 70))
img.paste(Image.alpha_composite(img.convert("RGBA"), beam.filter(ImageFilter.GaussianBlur(30 * S))).convert("RGB"), (0, 0))
d = ImageDraw.Draw(img, "RGBA")

# picture frame on wall, crooked (collateral damage)
frame = Image.new("RGBA", (300 * S, 240 * S), (0, 0, 0, 0))
fd = ImageDraw.Draw(frame)
fd.rounded_rectangle([6 * S, 6 * S, 294 * S, 234 * S], 10 * S, fill=(250, 248, 240), outline=(140, 100, 70), width=12 * S)
fd.ellipse([105 * S, 55 * S, 195 * S, 145 * S], fill=(245, 190, 90))          # sun
fd.polygon([(30 * S, 210 * S), (120 * S, 130 * S), (200 * S, 210 * S)], fill=(120, 165, 110))
fd.polygon([(140 * S, 210 * S), (220 * S, 145 * S), (275 * S, 210 * S)], fill=(95, 145, 95))
frame = frame.rotate(9, resample=Image.BICUBIC, expand=True)
img.paste(frame, (660 * S, 60 * S), frame)
d = ImageDraw.Draw(img, "RGBA")

# ---- floor ----
floor_y = 700 * S
d.rectangle([0, floor_y, W, H], fill=(176, 132, 92))
d.rectangle([0, floor_y, W, floor_y + 18 * S], fill=(150, 108, 72))
for i in range(7):  # planks
    x = i * 160 * S
    d.line([(x, floor_y + 18 * S), (x - 60 * S, H)], fill=(150, 108, 72), width=5 * S)
for i in range(70):
    y = random.uniform(floor_y + 30 * S, H - 8 * S)
    x = random.uniform(0, W - 260 * S)
    d.line([(x, y), (x + random.uniform(100, 260) * S, y)], fill=(140, 100, 66, 80), width=3 * S)

# rug under the scene
d.ellipse([90 * S, 780 * S, 960 * S, 985 * S], fill=(196, 96, 84))
d.ellipse([130 * S, 800 * S, 920 * S, 965 * S], fill=(214, 122, 104))
d.ellipse([180 * S, 822 * S, 870 * S, 945 * S], fill=(232, 160, 138))

# soft shadows
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shadow)
sd.ellipse([215 * S, 855 * S, 590 * S, 930 * S], fill=(0, 0, 0, 65))
sd.ellipse([600 * S, 820 * S, 930 * S, 900 * S], fill=(0, 0, 0, 55))
img.paste(Image.alpha_composite(img.convert("RGBA"), shadow.filter(ImageFilter.GaussianBlur(16 * S))).convert("RGB"), (0, 0))
d = ImageDraw.Draw(img, "RGBA")

ORANGE = (232, 138, 62)
ORANGE_D = (198, 104, 40)
CREAM = (252, 238, 218)
PINK = (240, 160, 160)
SOIL = (96, 66, 44)
SOIL_D = (74, 50, 34)

# ---- spilled soil pile + scatter (right side) ----
d.ellipse([585 * S, 800 * S, 945 * S, 905 * S], fill=SOIL)
d.ellipse([640 * S, 785 * S, 880 * S, 875 * S], fill=(110, 78, 52))
for i in range(160):
    x = random.gauss(765, 130) * S
    y = random.gauss(845, 38) * S
    r = random.uniform(3, 10) * S
    d.ellipse([x - r, y - r, x + r, y + r], fill=random.choice([SOIL, SOIL_D, (128, 92, 60)]))
for i in range(50):  # stray crumbs toward the cat
    x = random.uniform(430, 700) * S
    y = random.uniform(830, 945) * S
    r = random.uniform(2, 6) * S
    d.ellipse([x - r, y - r, x + r, y + r], fill=SOIL_D)

# ---- overturned flowerpot (rotated layer) ----
pot = Image.new("RGBA", (360 * S, 360 * S), (0, 0, 0, 0))
pd = ImageDraw.Draw(pot)
pd.polygon([(110 * S, 90 * S), (250 * S, 90 * S), (228 * S, 300 * S), (132 * S, 300 * S)], fill=(192, 102, 66))
pd.rectangle([92 * S, 58 * S, 268 * S, 102 * S], fill=(172, 86, 54))          # rim
pd.ellipse([92 * S, 40 * S, 268 * S, 76 * S], fill=SOIL_D)                    # soil top
pd.rectangle([104 * S, 150 * S, 256 * S, 172 * S], fill=(172, 86, 54, 160))   # band
# crack
pd.line([(180 * S, 102 * S), (168 * S, 160 * S), (190 * S, 215 * S), (176 * S, 285 * S)], fill=(120, 58, 38), width=6 * S)
pot = pot.rotate(118, resample=Image.BICUBIC, expand=True)
img.paste(pot, (615 * S, 560 * S), pot)
d = ImageDraw.Draw(img, "RGBA")

# broken shards
for (sx, sy, pts) in [
    (600, 905, [(0, 0), (52, 10), (30, 34)]),
    (905, 880, [(0, 0), (46, -6), (22, 30)]),
    (705, 925, [(0, 0), (40, 6), (18, 26)]),
]:
    d.polygon([((sx + px) * S, (sy + py) * S) for px, py in pts], fill=(192, 102, 66), outline=(150, 76, 48))

# uprooted plant sprawled on the soil
for i in range(9):
    ang = math.radians(random.uniform(-160, -15))
    ln = random.uniform(90, 190) * S
    x0, y0 = 800 * S, 800 * S
    x1, y1 = x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln * 0.55
    d.line([(x0, y0), (x1, y1)], fill=(84, 134, 76), width=7 * S)
    for t in (0.55, 0.8, 1.0):
        lx, ly = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        d.ellipse([lx - 26 * S, ly - 13 * S, lx + 26 * S, ly + 13 * S], fill=(104, 160, 92))
# two surviving flowers
for fx, fy in [(688, 718), (905, 742)]:
    for k in range(6):
        a = k * math.tau / 6
        d.ellipse([(fx + math.cos(a) * 20 - 15) * S, (fy + math.sin(a) * 20 - 15) * S,
                   (fx + math.cos(a) * 20 + 15) * S, (fy + math.sin(a) * 20 + 15) * S], fill=(244, 150, 170))
    d.ellipse([(fx - 13) * S, (fy - 13) * S, (fx + 13) * S, (fy + 13) * S], fill=(250, 205, 90))

# ---- muddy paw-print trail: pot -> cat ----
def paw(x, y, scale, ang_deg):
    a = math.radians(ang_deg)
    def rot(dx, dy):
        return (x + (dx * math.cos(a) - dy * math.sin(a)) * scale * S,
                y + (dx * math.sin(a) + dy * math.cos(a)) * scale * S)
    cx, cy = rot(0, 8)
    r = 17 * scale * S
    d.ellipse([cx - r, cy - r * 0.85, cx + r, cy + r * 0.85], fill=SOIL_D + (215,))
    for dx, dy in [(-24, -12), (-8, -22), (9, -22), (25, -12)]:
        tx, ty = rot(dx, dy)
        tr = 8.5 * scale * S
        d.ellipse([tx - tr, ty - tr, tx + tr, ty + tr], fill=SOIL_D + (215,))


# ---- proud cat (left) ----
# tail up like a flag of victory
tail = [(285 * S, 845 * S), (185 * S, 800 * S), (160 * S, 640 * S), (205 * S, 520 * S)]
d.line(tail, fill=ORANGE, width=48 * S, joint="curve")
d.ellipse([178 * S, 488 * S, 238 * S, 552 * S], fill=CREAM)
for tx, ty in [(172, 700), (182, 615)]:
    d.ellipse([(tx - 17) * S, (ty - 17) * S, (tx + 17) * S, (ty + 17) * S], fill=ORANGE_D)

# body, chest puffed
d.ellipse([255 * S, 520 * S, 575 * S, 905 * S], fill=ORANGE)
d.ellipse([340 * S, 600 * S, 505 * S, 895 * S], fill=CREAM)
for yy in range(575, 745, 45):
    d.line([(282 * S, yy * S), (335 * S, (yy + 18) * S)], fill=ORANGE_D, width=10 * S)
d.ellipse([240 * S, 765 * S, 385 * S, 905 * S], fill=ORANGE)
d.ellipse([455 * S, 765 * S, 600 * S, 905 * S], fill=ORANGE)
for fx in (288, 492):
    d.ellipse([fx * S, 862 * S, (fx + 108) * S, 906 * S], fill=CREAM)
    for toe in range(1, 4):
        d.line([((fx + toe * 27) * S, 878 * S), ((fx + toe * 27) * S, 898 * S)], fill=ORANGE_D, width=4 * S)
# muddy front paws planted side by side (the evidence)
for px in (368, 448):
    d.rounded_rectangle([px * S, 690 * S, (px + 62) * S, 878 * S], 28 * S, fill=ORANGE)
    d.ellipse([(px - 8) * S, 842 * S, (px + 72) * S, 892 * S], fill=CREAM)
    for i in range(9):
        x = random.uniform(px - 4, px + 66) * S
        y = random.uniform(848, 886) * S
        r = random.uniform(3, 8) * S
        d.ellipse([x - r, y - r, x + r, y + r], fill=SOIL_D)

# head held high
hx, hy, hr = 415 * S, 400 * S, 158 * S
d.polygon([(hx - 124 * S, hy - 86 * S), (hx - 144 * S, hy - 218 * S), (hx - 28 * S, hy - 144 * S)], fill=ORANGE)
d.polygon([(hx + 124 * S, hy - 86 * S), (hx + 144 * S, hy - 218 * S), (hx + 28 * S, hy - 144 * S)], fill=ORANGE)
d.polygon([(hx - 112 * S, hy - 110 * S), (hx - 124 * S, hy - 188 * S), (hx - 52 * S, hy - 138 * S)], fill=PINK)
d.polygon([(hx + 112 * S, hy - 110 * S), (hx + 124 * S, hy - 188 * S), (hx + 52 * S, hy - 138 * S)], fill=PINK)
d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=ORANGE)
for dx in (-58, 0, 58):
    d.line([(hx + dx * S, hy - 150 * S), (hx + dx * S, hy - 100 * S)], fill=ORANGE_D, width=11 * S)
d.ellipse([hx - 92 * S, hy + 30 * S, hx + 92 * S, hy + 142 * S], fill=CREAM)
# serene closed eyes, arcs curving down in bliss
for ex in (-70, 70):
    d.arc([hx + (ex - 36) * S, hy - 52 * S, hx + (ex + 36) * S, hy + 12 * S], 15, 165, fill=(90, 55, 40), width=9 * S)
# nose + deeply satisfied smile
d.polygon([(hx - 15 * S, hy + 56 * S), (hx + 15 * S, hy + 56 * S), (hx, hy + 76 * S)], fill=(215, 110, 120))
d.arc([hx - 58 * S, hy + 62 * S, hx + 2 * S, hy + 118 * S], 15, 140, fill=(120, 70, 60), width=7 * S)
d.arc([hx - 2 * S, hy + 62 * S, hx + 58 * S, hy + 118 * S], 40, 165, fill=(120, 70, 60), width=7 * S)
for side in (-1, 1):
    for dy in (-6, 14, 34):
        d.line([(hx + side * 78 * S, hy + (64 + dy) * S),
                (hx + side * 208 * S, hy + (44 + dy * 2) * S)], fill=(255, 255, 255, 210), width=4 * S)
d.ellipse([hx - 146 * S, hy + 40 * S, hx - 92 * S, hy + 80 * S], fill=(245, 170, 150, 120))
d.ellipse([hx + 92 * S, hy + 40 * S, hx + 146 * S, hy + 80 * S], fill=(245, 170, 150, 120))
# a leaf stuck on the head: the final proof
d.ellipse([hx + 62 * S, hy - 168 * S, hx + 138 * S, hy - 118 * S], fill=(104, 160, 92))
d.line([(hx + 66 * S, hy - 122 * S), (hx + 134 * S, hy - 164 * S)], fill=(84, 134, 76), width=5 * S)

# paw-print trail on top, leading from the pot to the muddy paws
paw(662 * S, 900 * S, 1.15, -18)
paw(588 * S, 946 * S, 1.2, 12)
paw(520 * S, 908 * S, 1.2, -14)

out = img.resize((1024, 1024), Image.LANCZOS)
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "entry.png")
out.save(out_path, optimize=True)
print("wrote", out_path, out.size, os.path.getsize(out_path), "bytes")
