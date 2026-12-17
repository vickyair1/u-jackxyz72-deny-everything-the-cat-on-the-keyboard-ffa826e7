#!/usr/bin/env python3
"""Deny Everything: a cat caught on the keyboard, paw still on ENTER.

Procedural PIL cartoon, drawn at 2x and downscaled to 1024x1024.
Writes /output/entry.png (optional argv[1] overrides for local runs).
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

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


def font(size, bold=True):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for name in names:
        try:
            return ImageFont.truetype(name, size * S)
        except OSError:
            continue
    return ImageFont.load_default(size=size * S)


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, H * S), (11, 16, 38))
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def box(self, x0, y0, x1, y1):
        return [x0 * S, y0 * S, x1 * S, y1 * S]

    def ell(self, cx, cy, rx, ry, fill, outline=None, width=0):
        self.d.ellipse(self.box(cx - rx, cy - ry, cx + rx, cy + ry),
                       fill=fill, outline=outline, width=width * S)

    def rrect(self, x0, y0, x1, y1, r, fill, outline=None, width=0):
        self.d.rounded_rectangle(self.box(x0, y0, x1, y1), radius=r * S,
                                 fill=fill, outline=outline, width=width * S)

    def poly(self, pts, fill, outline=None, width=0):
        p = [(x * S, y * S) for x, y in pts]
        self.d.polygon(p, fill=fill)
        if outline and width:
            self.d.line(p + [p[0]], fill=outline, width=width * S, joint="curve")

    def line(self, pts, fill, width):
        p = [(x * S, y * S) for x, y in pts]
        self.d.line(p, fill=fill, width=width * S, joint="curve")
        for x, y in (p[0], p[-1]):
            r = width * S / 2
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width):
        self.d.arc(self.box(cx - rx, cy - ry, cx + rx, cy + ry),
                   a0, a1, fill=fill, width=width * S)

    def text(self, x, y, s, size, fill, anchor="la", bold=True):
        self.d.text((x * S, y * S), s, font=font(size, bold),
                    fill=fill, anchor=anchor)

    def keycap(self, cx, cy, size, angle, label, fill=KEY):
        cap = Image.new("RGBA", (size * 2 * S, size * 2 * S), (0, 0, 0, 0))
        cd = ImageDraw.Draw(cap)
        m = size * S // 2
        cd.rounded_rectangle([m, m, m + size * S, m + size * S],
                             radius=12 * S, fill=fill + (255,),
                             outline=INK + (255,), width=6 * S)
        cd.text((size * S, size * S), label, font=font(int(size * 0.52)),
                fill=SCREEN_INK + (255,), anchor="mm")
        cap = cap.rotate(angle, resample=Image.BICUBIC, expand=False)
        self.img.paste(cap, (int((cx - size) * S), int((cy - size) * S)), cap)
        self.d = ImageDraw.Draw(self.img, "RGBA")


def background(c):
    top, bot = (27, 38, 78), (9, 12, 32)
    for y in range(H * S):
        t = y / (H * S)
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        c.d.line([(0, y), (W * S, y)], fill=col)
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
    c.d.rectangle(c.box(478, 108, 966, 128), fill=(174, 226, 248))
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
    ring = Image.new("RGBA", (340 * S, 150 * S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring)
    rd.ellipse([20 * S, 34 * S, 320 * S, 116 * S], outline=GOLD + (255,),
               width=17 * S)
    rd.ellipse([20 * S, 34 * S, 320 * S, 116 * S], outline=INK + (255,),
               width=3 * S)
    ring = ring.rotate(-13, resample=Image.BICUBIC, expand=False)
    c.img.paste(ring, (int(252 * S), int(26 * S)), ring)
    c.d = ImageDraw.Draw(c.img, "RGBA")


def bubble(c):
    c.ell(150, 150, 132, 72, (255, 255, 255), INK, 7)
    c.poly([(232, 196), (292, 252), (196, 214)], (255, 255, 255), INK, 6)
    c.d.ellipse(c.box(112, 116, 252, 196), fill=(255, 255, 255))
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
    img = c.img.resize((W, H), Image.LANCZOS)
    return img


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/output/entry.png")
    target.parent.mkdir(parents=True, exist_ok=True)
    img = render()
    assert img.size == (1024, 1024)
    img.save(target, format="PNG", optimize=True)
    size = target.stat().st_size
    assert 0 < size <= 1_048_576, f"entry.png is {size} bytes, gate is 1 MiB"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
