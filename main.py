#!/usr/bin/env python3
"""Deny Everything: a cat caught on the keyboard, paw still on ENTER.

Procedural cartoon, drawn at 2x and downscaled to 1024x1024.
Standard library only: the grader image has no Pillow and no fonts,
so the rasterizer, stroke font and PNG encoder below are hand-rolled.
Writes /output/entry.png (optional argv[1] overrides for local runs).
"""

import math
import struct
import sys
import zlib
from pathlib import Path

S = 2  # supersample factor
W = H = 1024

INK = (43, 22, 8)
ORANGE = (245, 158, 66)
ORANGE_D = (217, 119, 6)
CREAM = (255, 241, 214)
PINK = (255, 143, 163)
PINK_D = (240, 101, 128)
GOLD = (255, 209, 102)
RED = (239, 71, 111)
SCREEN = (223, 246, 255)
SCREEN_INK = (23, 54, 93)
KEY = (232, 236, 248)
KEY_D = (167, 176, 214)
BOARD = (35, 41, 70)

# Stroke glyphs on a 4-wide, 6-tall grid (y down). Each glyph is a list
# of polylines; lowercase reuses the capital shape at x-height, with
# ascenders full height and descenders dropping below the baseline.
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    "B": [[(0, 0), (0, 6)], [(0, 0), (2.6, 0), (3.6, 1), (3.6, 2),
           (2.6, 3), (0, 3)], [(2.6, 3), (3.8, 3.8), (3.8, 5),
           (2.6, 6), (0, 6)]],
    "C": [[(3.8, 1.2), (2.8, 0.2), (1.2, 0.2), (0.2, 1.5), (0.2, 4.5),
           (1.2, 5.8), (2.8, 5.8), (3.8, 4.8)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.2, 0), (3.8, 1.8), (3.8, 4.2),
           (2.2, 6), (0, 6)]],
    "E": [[(3.6, 0), (0, 0), (0, 6), (3.6, 6)], [(0, 3), (3, 3)]],
    "F": [[(3.6, 0), (0, 0), (0, 6)], [(0, 3), (2.8, 3)]],
    "G": [[(3.8, 1.2), (2.8, 0.2), (1.2, 0.2), (0.2, 1.5), (0.2, 4.5),
           (1.2, 5.8), (2.8, 5.8), (4, 5), (4, 3.4), (2.2, 3.4)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.8, 0), (3.2, 0)], [(0.8, 6), (3.2, 6)]],
    "J": [[(3.6, 0), (3.6, 4.6), (2.6, 6), (0.8, 6), (0.2, 4.8)]],
    "K": [[(0, 0), (0, 6)], [(3.8, 0), (0.4, 3.2)], [(1.2, 2.6), (4, 6)]],
    "L": [[(0, 0), (0, 6), (3.6, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1.2, 0), (2.8, 0), (4, 1.6), (4, 4.4), (2.8, 6), (1.2, 6),
           (0, 4.4), (0, 1.6), (1.2, 0)]],
    "P": [[(0, 6), (0, 0), (2.8, 0), (4, 1.2), (4, 2.6), (2.8, 3.6),
           (0, 3.6)]],
    "Q": [[(1.2, 0), (2.8, 0), (4, 1.6), (4, 4.4), (2.8, 6), (1.2, 6),
           (0, 4.4), (0, 1.6), (1.2, 0)], [(2.6, 4.4), (4.2, 6.2)]],
    "R": [[(0, 6), (0, 0), (2.8, 0), (4, 1.2), (4, 2.6), (2.8, 3.6),
           (0, 3.6)], [(2.2, 3.6), (4, 6)]],
    "S": [[(3.8, 1), (2.8, 0.1), (1.2, 0.1), (0.2, 1.2), (0.4, 2.6),
           (3.6, 3.6), (3.8, 5), (2.8, 6), (1, 6), (0.2, 5)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.6), (1.2, 6), (2.8, 6), (4, 4.6), (4, 0)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "W": [[(0, 0), (0.9, 6), (2, 2.4), (3.1, 6), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Y": [[(0, 0), (2, 2.8), (4, 0)], [(2, 2.8), (2, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    ".": [[(2, 5.8), (2, 6)]],
    ",": [[(2.2, 5.2), (1.6, 6.4)]],
    ";": [[(2, 2.8), (2, 3)], [(2.2, 5.2), (1.6, 6.4)]],
    ":": [[(2, 1.8), (2, 2)], [(2, 4.8), (2, 5)]],
    "!": [[(2, 0), (2, 4)], [(2, 5.6), (2, 5.9)]],
    "'": [[(2.2, 0), (1.8, 1.4)]],
    "-": [[(0.6, 3), (3.4, 3)]],
    " ": [],
}
ASCENDERS = set("bdfhklt")
DESCENDERS = set("gjpqy")


class Canvas:
    """Tiny RGB rasterizer at S-times resolution, scene coords 1024."""

    def __init__(self):
        self.w = W * S
        self.h = H * S
        self.px = bytearray(bytes((11, 16, 38)) * (self.w * self.h))

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if len(color) == 3 or color[3] >= 255:
            self.px[base:base + 3 * n] = bytes(color[:3]) * n
        else:
            a = color[3] / 255.0
            for i in range(base, base + 3 * n, 3):
                self.px[i] = int(color[0] * a + self.px[i] * (1 - a))
                self.px[i + 1] = int(color[1] * a + self.px[i + 1] * (1 - a))
                self.px[i + 2] = int(color[2] * a + self.px[i + 2] * (1 - a))

    def _ellipse_fill(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, cx - dx, cx + dx, color)

    def ell(self, cx, cy, rx, ry, fill, outline=None, width=0):
        if outline and width:
            self._ellipse_fill(cx, cy, rx, ry, outline)
            self._ellipse_fill(cx, cy, rx - width, ry - width, fill)
        else:
            self._ellipse_fill(cx, cy, rx, ry, fill)

    def _rrect_fill(self, x0, y0, x1, y1, r, color):
        x0, y0, x1, y1, r = x0 * S, y0 * S, x1 * S, y1 * S, r * S
        for y in range(int(y0), int(y1) + 1):
            cy = min(max(y + 0.5, y0 + r), y1 - r)
            dy = y + 0.5 - cy
            inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            self.span(y, x0 + inset, x1 - inset, color)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=None, width=0):
        if outline and width:
            self._rrect_fill(x0, y0, x1, y1, r, outline)
            self._rrect_fill(x0 + width, y0 + width, x1 - width,
                             y1 - width, max(1, r - width), fill)
        else:
            self._rrect_fill(x0, y0, x1, y1, r, fill)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * S), int(y1 * S) + 1):
            self.span(y, x0 * S, x1 * S, color)

    def poly(self, pts, fill, outline=None, width=0):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            yc = y + 0.5
            nodes = []
            for i in range(len(p)):
                xa, ya = p[i]
                xb, yb = p[(i + 1) % len(p)]
                if (ya <= yc < yb) or (yb <= yc < ya):
                    nodes.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], fill)
        if outline and width:
            self.line(list(pts) + [pts[0]], outline, width)

    def line(self, pts, fill, width):
        r = width * S / 2.0
        p = [(x * S, y * S) for x, y in pts]
        if len(p) == 1:
            p = p * 2
        for (xa, ya), (xb, yb) in zip(p, p[1:]):
            dist = math.hypot(xb - xa, yb - ya)
            steps = max(1, int(dist / max(1.0, r * 0.5)))
            for i in range(steps + 1):
                cx = xa + (xb - xa) * i / steps
                cy = ya + (yb - ya) * i / steps
                for y in range(int(cy - r), int(cy + r) + 1):
                    t = (y + 0.5 - cy) / r if r else 1
                    if abs(t) >= 1:
                        continue
                    dx = r * math.sqrt(1 - t * t)
                    self.span(y, cx - dx, cx + dx, fill)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width):
        # PIL angles: 0 at 3 o'clock, growing clockwise (y down).
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        hw = width * S / 2.0
        for y in range(int(cy - ry - hw), int(cy + ry + hw) + 1):
            for x in range(int(cx - rx - hw), int(cx + rx + hw) + 1):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                q = math.hypot(dx / rx, dy / ry)
                if abs(q - 1.0) * min(rx, ry) > hw:
                    continue
                ang = math.degrees(math.atan2(dy / ry, dx / rx)) % 360
                if a0 % 360 <= ang <= a1 % 360 or a0 > a1:
                    self.span(y, x, x, fill)

    def text(self, x, y, s, size, fill, anchor="la", bold=True, rot=0):
        cap = size * 0.72            # cap height in scene px
        unit = cap / 6.0             # one glyph-grid unit
        advance = size * 0.54
        total = advance * len(s) - (advance - 4 * unit)
        if anchor == "mm":
            x -= total / 2
            y -= cap / 2
        elif anchor == "rm":
            x -= total
            y -= cap / 2
        stroke = max(2.0, size * (0.17 if bold else 0.12))
        cosr, sinr = math.cos(rot), math.sin(rot)
        ox, oy = x, y
        for ch in s:
            glyph = GLYPHS.get(ch.upper(), [])
            if ch.islower() and ch in ASCENDERS:
                top, scale = 0.0, 1.0
            elif ch.islower() and ch in DESCENDERS:
                top, scale = 1.9, 0.85
            elif ch.islower():
                top, scale = 1.9, 0.68
            else:
                top, scale = 0.0, 1.0
            for stroke_pts in glyph:
                pts = []
                for gx, gy in stroke_pts:
                    px = x + gx * unit
                    py = y + (top + gy * scale) * unit
                    if rot:
                        dx, dy = px - ox, py - oy
                        px = ox + dx * cosr - dy * sinr
                        py = oy + dx * sinr + dy * cosr
                    pts.append((px, py))
                self.line(pts, fill, stroke)
            x += advance

    def keycap(self, cx, cy, size, angle, label, fill=KEY):
        # Rotated rounded square via inverse-rotation point test.
        half = size / 2.0
        rad = math.radians(-angle)
        cosr, sinr = math.cos(rad), math.sin(rad)
        reach = int((half + 8) * 1.45)
        for yy in range(cy - reach, cy + reach + 1):
            run = None
            for xx in range(cx - reach, cx + reach + 1):
                dx, dy = xx - cx, yy - cy
                lx = dx * cosr - dy * sinr
                ly = dx * sinr + dy * cosr
                qx = max(abs(lx) - (half - 12), 0.0)
                qy = max(abs(ly) - (half - 12), 0.0)
                d = math.hypot(qx, qy) - 12
                col = None
                if d <= 0:
                    col = INK if d > -6 else fill
                if col is not None and run is None:
                    run = [xx, xx, col]
                elif col is not None and run and run[2] == col:
                    run[1] = xx
                elif run:
                    for sy in range(yy * S, (yy + 1) * S):
                        self.span(sy, run[0] * S, (run[1] + 1) * S - 1,
                                  run[2])
                    run = [xx, xx, col] if col is not None else None
            if run:
                for sy in range(yy * S, (yy + 1) * S):
                    self.span(sy, run[0] * S, (run[1] + 1) * S - 1, run[2])
        self.text(cx, cy, label, int(size * 0.52), SCREEN_INK, anchor="mm",
                  rot=math.radians(-angle))

    def halo_ring(self, cx, cy, rx, ry, angle, color, width):
        rad = math.radians(angle)
        cosr, sinr = math.cos(rad), math.sin(rad)
        reach = int(rx + width)
        for yy in range(int(cy - reach), int(cy + reach) + 1):
            for xx in range(int(cx - reach), int(cx + reach) + 1):
                dx, dy = xx - cx, yy - cy
                lx = dx * cosr + dy * sinr
                ly = -dx * sinr + dy * cosr
                q = math.hypot(lx / rx, ly / ry)
                if abs(q - 1.0) * ry <= width / 2.0:
                    for sy in range(yy * S, (yy + 1) * S):
                        self.span(sy, xx * S, (xx + 1) * S - 1, color)


def background(c):
    top, bot = (27, 38, 78), (9, 12, 32)
    for y in range(H * S):
        t = y / (H * S)
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        c.span(y, 0, W * S - 1, col)
    # screen-glow halo behind the monitor
    for r, a in ((430, 26), (360, 34), (300, 42)):
        c.ell(720, 270, r, r * 0.72, (94, 200, 255, a))
    # desk
    c.poly([(0, 760), (1024, 700), (1024, 1024), (0, 1024)], (44, 30, 66))
    c.line([(0, 760), (1024, 700)], (90, 64, 120), 6)


def monitor(c):
    c.rrect(452, 52, 992, 492, 26, (13, 17, 32), INK, 7)
    c.rrect(478, 78, 966, 438, 14, SCREEN)
    # window bar
    c.rrect(478, 78, 966, 128, 14, (174, 226, 248))
    c.rect(478, 108, 966, 128, (174, 226, 248))
    for i, col in enumerate((RED, GOLD, (80, 200, 140))):
        c.ell(508 + i * 34, 103, 11, 11, col)
    c.text(946, 103, "mail", 26, SCREEN_INK, anchor="rm")
    # gibberish the cat just typed, big enough to read as a thumbnail
    c.text(640, 150, "asdfghjkl;", 47, SCREEN_INK)
    c.text(640, 212, "qwertyuiop", 47, SCREEN_INK)
    c.text(640, 274, "zxcvbnm,,,", 47, SCREEN_INK)
    c.text(640, 336, "pppppppppp", 47, (120, 150, 190))
    # the twist: it already sent
    c.rrect(612, 392, 952, 442, 10, RED, INK, 5)
    c.text(818, 417, "SENT: EVERYONE!", 27, (255, 255, 255), anchor="mm")
    # stand
    c.poly([(690, 492), (760, 492), (790, 560), (660, 560)], (13, 17, 32), INK, 6)


def keyboard(c):
    # board in slight perspective, foreground
    c.poly([(36, 724), (988, 724), (1024, 972), (0, 972)], BOARD, INK, 8)
    rows = [(742, 62, "QWERTYUIOP"), (812, 66, "ASDFGHJKL;"),
            (884, 70, "ZXCVBNM,.")]
    for y, kh, letters in rows:
        n = len(letters)
        kw = 880 / n
        for i, ch in enumerate(letters):
            x = 52 + i * kw
            c.rrect(x + 4, y, x + kw - 4, y + kh, 10,
                    KEY if (i + y) % 3 else KEY_D, INK, 4)
            c.text(x + kw / 2, y + kh / 2, ch, 30, SCREEN_INK, anchor="mm")
    # spacebar
    c.rrect(300, 950, 700, 1006, 12, KEY, INK, 5)


def enter_key(c):
    # big red ENTER, bottom right, visibly depressed under the paw
    c.rrect(716, 826, 976, 916, 14, (176, 32, 66), INK, 6)
    c.rrect(716, 814, 976, 904, 14, RED, INK, 6)
    c.text(770, 880, "ENTER", 33, (255, 255, 255), anchor="mm")


def tail(c):
    # thin tail curling up the far right edge, clear of the planted arm
    pts = []
    for i in range(41):
        t = i / 40
        # quadratic bezier: out along the desk, then curling up
        x = (1 - t) ** 2 * 650 + 2 * (1 - t) * t * 1010 + t ** 2 * 948
        y = (1 - t) ** 2 * 866 + 2 * (1 - t) * t * 850 + t ** 2 * 548
        pts.append((x, y))
    c.line(pts, INK, 52)
    c.line(pts, ORANGE, 40)
    for t in (0.5, 0.68, 0.86):
        x = (1 - t) ** 2 * 650 + 2 * (1 - t) * t * 1010 + t ** 2 * 948
        y = (1 - t) ** 2 * 866 + 2 * (1 - t) * t * 850 + t ** 2 * 548
        c.line([(x - 20, y - 6), (x + 18, y + 10)], ORANGE_D, 15)
    c.ell(pts[-1][0], pts[-1][1], 24, 24, CREAM, INK, 5)


def cat_body(c):
    # haunches planted squarely on the keys
    c.ell(420, 726, 272, 208, ORANGE, INK, 9)
    c.ell(420, 760, 168, 150, CREAM)
    # side stripes
    for x, y, a in ((196, 660, -30), (186, 730, -10), (646, 660, 30), (656, 730, 10)):
        c.line([(x, y), (x + a, y + 52)], ORANGE_D, 18)
    # hind paws splayed on the board
    c.ell(196, 884, 92, 46, ORANGE, INK, 8)
    c.ell(612, 892, 92, 46, ORANGE, INK, 8)
    for cx in (196, 612):
        for dx in (-38, 0, 38):
            c.line([(cx + dx, 856), (cx + dx, 884)], INK, 6)


def raised_paw(c):
    # left arm up, palm out: "stop, wasn't me"
    c.line([(238, 640), (150, 520)], ORANGE, 86)
    c.line([(238, 640), (150, 520)], ORANGE, 86)
    c.ell(140, 452, 74, 84, ORANGE, INK, 8)
    # toe beans facing the viewer
    c.ell(140, 478, 34, 28, PINK, INK, 5)
    for dx, dy in ((-46, -44), (-16, -62), (16, -62), (46, -44)):
        c.ell(140 + dx, 452 + dy, 16, 20, PINK, INK, 5)


def planted_paw(c):
    # right arm reaching down, paw still planted on ENTER
    c.line([(580, 660), (836, 812)], ORANGE, 88)
    c.line([(580, 660), (836, 812)], ORANGE, 88)
    for t in (0.35, 0.55):
        x = 580 + 256 * t
        y = 660 + 152 * t
        c.line([(x - 26, y - 18), (x + 10, y + 34)], ORANGE_D, 18)
    c.ell(868, 838, 80, 58, ORANGE, INK, 8)
    for dx in (-46, -16, 16, 46):
        c.line([(868 + dx, 806), (868 + dx, 838)], INK, 6)
    # impact burst where the paw lands
    for ang in (-70, -40, -12, 18):
        r0, r1 = 96, 140
        a = math.radians(ang)
        c.line([(868 + r0 * math.cos(a), 838 + r0 * math.sin(a)),
                (868 + r1 * math.cos(a), 838 + r1 * math.sin(a))], GOLD, 12)


def head(c):
    # ears: left up, right folded in guilt
    c.poly([(228, 268), (196, 84), (372, 168)], ORANGE, INK, 9)
    c.poly([(248, 232), (232, 132), (330, 182)], PINK)
    c.poly([(520, 168), (668, 108), (612, 292)], ORANGE, INK, 9)
    c.poly([(548, 196), (624, 152), (592, 258)], PINK)
    # face
    c.ell(420, 392, 258, 222, ORANGE, INK, 9)
    # forehead stripes
    for dx in (-72, 0, 72):
        c.line([(420 + dx, 196), (420 + dx, 252)], ORANGE_D, 20)
    for dx in (-196, 196):
        c.line([(420 + dx, 420), (420 + dx * 0.82, 452)], ORANGE_D, 16)
    # muzzle
    c.ell(420, 512, 138, 88, CREAM)
    # huge innocent eyes, pupils slid toward the guilty paw
    for cx in (322, 518):
        c.ell(cx, 392, 72, 84, (255, 255, 255), INK, 8)
        c.ell(cx + 30, 404, 30, 42, (24, 24, 32))
        c.ell(cx + 20, 384, 12, 16, (255, 255, 255))
        c.ell(cx + 42, 424, 6, 8, (255, 255, 255))
    # raised brows
    c.arc(322, 330, 74, 52, 200, 330, INK, 11)
    c.arc(518, 330, 74, 52, 210, 340, INK, 11)
    # nose + tiny caught-open mouth, one fang
    c.poly([(396, 486), (444, 486), (420, 512)], PINK_D, INK, 5)
    c.ell(420, 552, 26, 32, (120, 40, 50), INK, 6)
    c.poly([(404, 528), (420, 528), (412, 552)], (255, 255, 255), INK, 4)
    # blush + whiskers
    c.ell(252, 500, 44, 24, (255, 150, 140, 150))
    c.ell(588, 500, 44, 24, (255, 150, 140, 150))
    for dy, tilt in ((-26, -14), (0, 0), (26, 14)):
        c.line([(286, 500 + dy), (140, 500 + dy + tilt)], (255, 255, 255), 6)
        c.line([(554, 500 + dy), (700, 500 + dy + tilt)], (255, 255, 255), 6)


def halo(c):
    # crooked halo: innocence, slightly slipped
    c.halo_ring(422, 106, 150, 41, -13, INK, 23)
    c.halo_ring(422, 106, 150, 41, -13, GOLD, 15)


def bubble(c):
    c.ell(150, 150, 132, 72, (255, 255, 255), INK, 7)
    c.poly([(232, 196), (292, 252), (196, 214)], (255, 255, 255), INK, 6)
    c.ell(182, 156, 70, 40, (255, 255, 255))
    c.text(150, 150, "wasn't me.", 40, INK, anchor="mm")


def render():
    c = Canvas()
    background(c)
    monitor(c)
    keyboard(c)
    tail(c)
    cat_body(c)
    raised_paw(c)
    head(c)
    halo(c)
    bubble(c)
    enter_key(c)
    planted_paw(c)
    # flying keycaps + one stuck to the forehead
    c.keycap(96, 648, 66, 24, "Q")
    c.keycap(726, 614, 60, -20, "P")
    c.keycap(690, 952, 58, 14, ";")
    c.keycap(596, 238, 64, -16, ";", fill=GOLD)
    for x, y in ((96, 716), (726, 680)):
        c.arc(x, y, 44, 26, 20, 150, (255, 255, 255, 200), 7)
    return c


def downscale(c):
    """Box-average the 2x buffer down to 1024x1024 RGB rows."""
    rows = []
    src = c.px
    stride = c.w * 3
    for y in range(H):
        row = bytearray(W * 3)
        top = (2 * y) * stride
        bot = top + stride
        for x in range(W):
            i = top + 6 * x
            j = bot + 6 * x
            o = 3 * x
            row[o] = (src[i] + src[i + 3] + src[j] + src[j + 3] + 2) >> 2
            row[o + 1] = (src[i + 1] + src[i + 4] + src[j + 1]
                          + src[j + 4] + 2) >> 2
            row[o + 2] = (src[i + 2] + src[i + 5] + src[j + 2]
                          + src[j + 5] + 2) >> 2
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = bytearray()
    prev = bytes(W * 3)
    for row in rows:
        # pick the cheapest of None / Sub / Up by signed-byte magnitude
        cands = []
        for ftype in (0, 1, 2):
            if ftype == 0:
                filt = row
            elif ftype == 1:
                filt = bytes((row[i] - (row[i - 3] if i >= 3 else 0)) & 255
                             for i in range(len(row)))
            else:
                filt = bytes((row[i] - prev[i]) & 255
                             for i in range(len(row)))
            cost = sum(b if b < 128 else 256 - b for b in filt)
            cands.append((cost, ftype, filt))
        _, ftype, filt = min(cands)
        raw.append(ftype)
        raw += filt
        prev = row
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/output/entry.png")
    target.parent.mkdir(parents=True, exist_ok=True)
    data = png_bytes(downscale(render()))
    assert 0 < len(data) <= 1_048_576, \
        f"entry.png is {len(data)} bytes, gate is 1 MiB"
    target.write_bytes(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
