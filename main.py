#!/usr/bin/env python3
"""The World in One Image - Saturday, 5 December 2026 (news-image-20261205 v8).

Draws a 1024x1024 front-page PNG with pure stdlib (zlib + struct), no PIL,
no external file reads, deterministic output. Entry point: main.py.
Layout: masthead, SATURDAY IN NUMBERS strip, HERO ROW of 3 big cards
(Ukraine power cuts / Gaza floods / Gambia election), 10 compact cards,
world map with numbered pins 1-13, ALSO ON strip (16 items), DATE CHECK
strip (4 Dec stories, strip only), footer legend.
"""
import os
import struct
import zlib

W = 1024
H = 1024

# ---- palette: warm newsprint front page ----
PAPER = (247, 242, 231)
PAPER2 = (238, 231, 214)
INK = (26, 26, 26)
INK2 = (74, 74, 74)
RED = (179, 38, 30)
BLUE = (29, 78, 137)
GREEN = (46, 125, 50)
ORANGE = (198, 102, 8)
GREY = (110, 110, 110)
GOLD = (176, 141, 44)
SKY = (174, 205, 225)
SKY_D = (120, 165, 200)
NIGHT = (28, 42, 68)
NIGHT2 = (48, 64, 96)
SAND = (222, 196, 148)
SEA = (168, 196, 214)
LAND = (214, 196, 158)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        stride = self.w * 3
        for yy in range(y0, y1):
            i = yy * stride + x0 * 3
            self.px[i:i + len(row)] = row

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.fill_rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        r = t // 2
        for s in range(steps + 1):
            x = x0 + dx * s // steps
            y = y0 + dy * s // steps
            self.fill_rect(x - r, y - r, t, t, c)

    def circle(self, cx, cy, r, c, fill=True):
        if fill:
            for dy in range(-r, r + 1):
                dx = int((r * r - dy * dy) ** 0.5)
                self.fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)
        else:
            import math
            for a in range(360):
                rad = a * math.pi / 180.0
                self.set(int(cx + r * math.cos(rad)), int(cy + r * math.sin(rad)), c)

    def ellipse(self, cx, cy, rx, ry, c):
        for dy in range(-ry, ry + 1):
            dx = int(rx * (1.0 - (dy * dy) / float(ry * ry)) ** 0.5) if ry else 0
            self.fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, c)

    def triangle(self, p0, p1, p2, c):
        # scanline fill for any triangle
        pts = sorted([p0, p1, p2], key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        def edge_x(xa, ya, xb, yb, y):
            if yb == ya:
                return xa
            return xa + (xb - xa) * (y - ya) / float(yb - ya)
        for y in range(max(0, y0), min(self.h, y2 + 1)):
            xs = []
            if y0 <= y <= y1:
                xs.append(edge_x(x0, y0, x1, y1, y))
            if y1 <= y <= y2:
                xs.append(edge_x(x1, y1, x2, y2, y))
            if y0 <= y <= y2:
                xs.append(edge_x(x0, y0, x2, y2, y))
            if len(xs) >= 2:
                xa = int(min(xs))
                xb = int(max(xs))
                self.fill_rect(xa, y, xb - xa + 1, 1, c)

    def poly(self, pts, c):
        # even-odd scanline fill for simple polygons
        if len(pts) < 3:
            return
        ymin = max(0, min(p[1] for p in pts))
        ymax = min(self.h - 1, max(p[1] for p in pts))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (x1 - x0) * (y - y0) / float(y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.fill_rect(int(xs[k]), y, int(xs[k + 1]) - int(xs[k]) + 1, 1, c)


def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---- proportional stroke font (authored fresh, grid 5 wide x 7 tall caps) ----
# Each glyph: list of polylines; each polyline is "x,y x,y ..." in grid units.
# Caps span y 0..7, lowercase x-height y 2..7, descenders to y 9.5.
GLYPHS = {
 'A': ["0,7 2.5,0 5,7", "1.2,4.5 3.8,4.5"],
 'B': ["0,0 0,7", "0,0 3.5,0 5,1.5 3.5,3.5 0,3.5", "0,3.5 3.5,3.5 5,5 3.5,7 0,7"],
 'C': ["5,1.5 3.5,0 1.5,0 0,1.5 0,5.5 1.5,7 3.5,7 5,5.5"],
 'D': ["0,0 0,7", "0,0 3,0 5,2 5,5 3,7 0,7"],
 'E': ["5,0 0,0 0,7 5,7", "0,3.5 3.5,3.5"],
 'F': ["0,7 0,0 5,0", "0,3.5 3.5,3.5"],
 'G': ["5,1.5 3.5,0 1.5,0 0,1.5 0,5.5 1.5,7 3.5,7 5,5.5 5,3.5 3,3.5"],
 'H': ["0,0 0,7", "5,0 5,7", "0,3.5 5,3.5"],
 'I': ["2.5,0 2.5,7", "0.5,0 4.5,0", "0.5,7 4.5,7"],
 'J': ["3.5,0 3.5,5.5 2,7 0.5,7 0,5.5"],
 'K': ["0,0 0,7", "5,0 0,3.5", "1.5,4.5 5,7"],
 'L': ["0,0 0,7 5,7"],
 'M': ["0,7 0,0 2.5,3.5 5,0 5,7"],
 'N': ["0,7 0,0 5,7 5,0"],
 'O': ["1.5,0 3.5,0 5,1.5 5,5.5 3.5,7 1.5,7 0,5.5 0,1.5 1.5,0"],
 'P': ["0,7 0,0 3.5,0 5,1.5 3.5,3.5 0,3.5"],
 'Q': ["1.5,0 3.5,0 5,1.5 5,5.5 3.5,7 1.5,7 0,5.5 0,1.5 1.5,0", "3,5 5,7"],
 'R': ["0,7 0,0 3.5,0 5,1.5 3.5,3.5 0,3.5", "2.5,3.5 5,7"],
 'S': ["5,1.5 3.5,0 1.5,0 0,1.5 0,3 1.5,3.5 3.5,3.5 5,4 5,5.5 3.5,7 1.5,7 0,5.5"],
 'T': ["0,0 5,0", "2.5,0 2.5,7"],
 'U': ["0,0 0,5.5 1.5,7 3.5,7 5,5.5 5,0"],
 'V': ["0,0 2.5,7 5,0"],
 'W': ["0,0 1.2,7 2.5,3.5 3.8,7 5,0"],
 'X': ["0,0 5,7", "5,0 0,7"],
 'Y': ["0,0 2.5,3.5 5,0", "2.5,3.5 2.5,7"],
 'Z': ["0,0 5,0 0,7 5,7"],
 'a': ["0,3.5 0,5.5 1.5,7 3.5,7 5,5.5 5,2 3.5,2 1.5,2 0,3.5", "5,2 5,7"],
 'b': ["0,0 0,7", "0,3 1.5,2 3.5,2 5,3.5 5,5.5 3.5,7 1.5,7 0,5.5"],
 'c': ["5,3.5 3.5,2 1.5,2 0,3.5 0,5.5 1.5,7 3.5,7 5,5.5"],
 'd': ["5,0 5,7", "5,4 3.5,2 1.5,2 0,3.5 0,5.5 1.5,7 3.5,7 5,5.5"],
 'e': ["5,5 3.5,7 1.5,7 0,5.5 0,3.5 1.5,2 3.5,2 5,3.5 5,4.5 0,4.5"],
 'f': ["3,0 1.5,0.5 1,2 1,7", "1,3 3.5,3"],
 'g': ["5,2.5 3.5,2 1.5,2 0,3.5 0,5.5 1.5,7 3.5,7 5,5.5 5,7 5,8.5 3.5,9.5 1.5,9.5 0.5,8.5"],
 'h': ["0,0 0,7", "0,4.5 1.5,2.5 3.5,2.5 5,4 5,7"],
 'i': ["2.5,2.5 2.5,7", "2.5,0.5 2.5,0.5"],
 'j': ["3.5,2.5 3.5,7 2.5,9 1,9 0,7.5", "3.5,0.5 3.5,0.5"],
 'k': ["0,0 0,7", "4.5,2.5 1,4.5", "2,5 5,7"],
 'l': ["2.5,0 2.5,7"],
 'm': ["0,7 0,2.5 1,2 2,3 2,7", "2,3.5 3,2 4,2.5 4,7"],
 'n': ["0,7 0,2.5 1.5,2 3.5,2 5,3.5 5,7"],
 'o': ["1.5,2 3.5,2 5,3.5 5,5.5 3.5,7 1.5,7 0,5.5 0,3.5 1.5,2"],
 'p': ["0,2 0,9", "0,4 1.5,2 3.5,2 5,3.5 5,5.5 3.5,7 1.5,7 0,5.5"],
 'q': ["5,2 5,9", "5,4 3.5,2 1.5,2 0,3.5 0,5.5 1.5,7 3.5,7 5,5.5"],
 'r': ["0,7 0,2.5", "0,3.5 1.5,2 3.5,2 5,3.5"],
 's': ["5,3 3.5,2 1.5,2 0,3.5 0,4.5 1.5,5 3.5,5 5,5.5 5,6.5 3.5,7 1.5,7 0,6"],
 't': ["2.5,0.5 2.5,6 3.5,7 4.5,7", "0.5,2.5 4.5,2.5"],
 'u': ["0,2.5 0,5.5 1.5,7 3.5,7 5,5.5 5,2.5"],
 'v': ["0,2.5 2.5,7 5,2.5"],
 'w': ["0,2.5 1,7 2.5,4 4,7 5,2.5"],
 'x': ["0,2.5 5,7", "5,2.5 0,7"],
 'y': ["0,2.5 2.5,7 5,2.5", "2.5,7 2.5,9 1,9 0,7.5"],
 'z': ["0,2.5 5,2.5 0,7 5,7"],
 '0': ["1.5,0 3.5,0 5,1.5 5,5.5 3.5,7 1.5,7 0,5.5 0,1.5 1.5,0", "1.5,5.5 3.5,1.5"],
 '1': ["2.5,0 2.5,7", "1,1.5 2.5,0", "0.5,7 4.5,7"],
 '2': ["0.5,1.5 1.5,0 3.5,0 5,1.5 5,3.5 0,7 5,7"],
 '3': ["1,0 3.5,0 5,1.5 5,3 3,3.5", "3,3.5 5,3.5 5,5.5 3.5,7 1,7"],
 '4': ["0,4.5 4,0 4,7", "0,4.5 5,4.5"],
 '5': ["5,0 0,0 0,3.5 3.5,3.5 5,5 3.5,7 1.5,7 0,5.5"],
 '6': ["5,1 3.5,0 1.5,0 0,1.5 0,5.5 1.5,7 3.5,7 5,5.5 5,4 3.5,2.5 1.5,2.5"],
 '7': ["0,0 5,0 2.5,7"],
 '8': ["0,1.5 0,3 1.5,3.5 3.5,3.5 5,3 5,1.5 3.5,0 1.5,0 0,1.5",
       "0,4 0,5.5 1.5,7 3.5,7 5,5.5 5,4 3.5,3.5 1.5,3.5 0,4"],
 '9': ["0,1.5 0,3.5 1.5,4.5 3.5,4.5 5,3.5 5,1.5 3.5,0 1.5,0 0,1.5", "5,3 5,7 3.5,7"],
 '.': ["2.5,6.5 2.5,7"],
 ',': ["2.5,6.5 2.5,7", "2.5,7 1.5,8.5"],
 ':': ["2.5,2 2.5,2.5", "2.5,5.5 2.5,6"],
 ';': ["2.5,2 2.5,2.5", "2.5,5.5 2.5,6 1.5,8.5 0.5,9"],
 "'": ["2.5,0 2,2"],
 '"': ["1.5,0 1,2", "3.5,0 3,2"],
 '!': ["2.5,0 2.5,5", "2.5,6.5 2.5,7"],
 '?': ["1,1.5 2,0 4,0 5,1.5 5,3 4,4 2.5,4.5", "2.5,6 2.5,6.5"],
 '-': ["0.5,3.5 4.5,3.5"],
 '(': ["4,0 2.5,1.5 2.5,5.5 4,7"],
 ')': ["1,0 2.5,1.5 2.5,5.5 1,7"],
 '/': ["4.5,0 0.5,7"],
 '%': ["0.5,0.5 2,0.5 2,2 0.5,2 0.5,0.5", "4.5,0 1,7", "3,5 4.5,5 4.5,6.5 3,6.5 3,5"],
 '$': ["2.5,0 2.5,7", "5,1.5 3.5,0 1.5,0 0,1.5 0,3 1.5,3.5 3.5,3.5 5,4 5,5.5 3.5,7 1.5,7 0,5.5"],
 '+': ["2.5,1 2.5,6", "0.5,3.5 4.5,3.5"],
 '=': ["0.5,2.5 4.5,2.5", "0.5,5 4.5,5"],
 '*': ["2.5,1 2.5,6", "0.5,2.5 4.5,4.5", "4.5,2.5 0.5,4.5"],
 '#': ["1.5,0 1.5,7", "3.5,0 3.5,7", "0,2.5 5,2.5", "0,4.5 5,4.5"],
 '@': ["4,2 4,6 3,7 1,7 0,5 0,2 2,0 4,0 5,1.5 5,4 4,5 3,5 3,3 4,3"],
 ' ': [],
}

NARROW = set("ijlftI1.,:;'()!|")
WIDE = set("MWmw%@")

def char_adv(ch):
    if ch == ' ':
        return 3.0
    if ch in NARROW:
        return 3.2
    if ch in WIDE:
        return 6.4
    return 5.6

def text_width(s, scale):
    return sum(char_adv(ch) for ch in s) * scale

def draw_text(cv, x, y, s, string, color, bold=False):
    """Draw text; x,y = top-left of cap line. Returns width in px."""
    cx = float(x)
    t = 2 if (bold or s >= 2.6) else 1
    if s >= 3.4:
        t = 3
    for ch in string:
        adv = char_adv(ch)
        strokes = GLYPHS.get(ch)
        if strokes is None:
            strokes = GLYPHS.get('?')
        for stroke in strokes:
            pts = []
            for tok in stroke.split():
                px, py = tok.split(',')
                pts.append((float(px), float(py)))
            for k in range(len(pts) - 1):
                x0 = int(cx + pts[k][0] * s)
                y0 = int(y + pts[k][1] * s)
                x1 = int(cx + pts[k + 1][0] * s)
                y1 = int(y + pts[k + 1][1] * s)
                cv.line(x0, y0, x1, y1, color, t)
                if bold and t < 3:
                    cv.line(x0 + 1, y0, x1 + 1, y1, color, t)
        cx += adv * s
    return int(cx - x)

def wrap_text(text, max_w, scale):
    words = text.split(' ')
    lines = []
    cur = ''
    for w in words:
        trial = (cur + ' ' + w).strip()
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_chip(cv, x, y, label, bg, fg=WHITE):
    """Status chip; returns width."""
    s = 1.15
    w = int(text_width(label, s)) + 10
    h = 13
    cv.fill_rect(x, y, w, h, bg)
    cv.rect(x, y, w, h, INK, 1)
    draw_text(cv, x + 5, y + 2, s, label, fg)
    return w


# ---- scenes: every card gets a drawn picture, no text-only cards ----
def scene_ukraine(cv, x, y, w, h):
    # Night sky over Kyiv: blackout city, strike flash, power pylon, sparks
    cv.fill_rect(x, y, w, h, NIGHT)
    for i in range(26):
        sx = x + (i * 37) % w
        sy = y + (i * 23) % (h // 3)
        cv.set(sx, sy, (220, 220, 200))
    # strike flash + smoke
    cv.circle(x + w // 2 + 30, y + 34, 26, (255, 214, 90))
    cv.circle(x + w // 2 + 30, y + 34, 16, (255, 240, 170))
    cv.ellipse(x + w // 2 - 60, y + 26, 46, 12, (90, 96, 120))
    cv.ellipse(x + w // 2 + 90, y + 44, 40, 10, (70, 76, 100))
    # skyline, mostly dark, a few lit windows
    for i, (bx, bw, bh) in enumerate([(0, 34, 52), (40, 26, 70), (72, 30, 46),
                                      (108, 24, 62), (138, 34, 80), (178, 26, 56),
                                      (210, 30, 66), (246, 26, 48), (278, 30, 58)]):
        bx = x + bx
        if bx + bw > x + w:
            break
        by = y + h - bh
        cv.fill_rect(bx, by, bw, bh, (16, 20, 34))
        for wy in range(by + 6, y + h - 6, 12):
            for wx in range(bx + 4, bx + bw - 4, 10):
                if (wx * 7 + wy * 13) % 5 == 0:
                    cv.fill_rect(wx, wy, 3, 4, (255, 214, 90))
    # power pylon, leaning, lines sagging dark
    px = x + w - 52
    cv.line(px, y + h - 8, px + 12, y + 52, (10, 12, 20), 3)
    cv.line(px + 24, y + h - 8, px + 12, y + 52, (10, 12, 20), 3)
    cv.line(px - 8, y + 62, px + 32, y + 62, (10, 12, 20), 2)
    cv.line(px - 26, y + 58, px - 8, y + 84, (120, 120, 120), 1)
    cv.line(px + 50, y + 58, px + 32, y + 84, (120, 120, 120), 1)
    # sparks
    for sx, sy in [(px - 14, y + 78), (px + 40, y + 80), (px + 8, y + 96)]:
        cv.line(sx - 4, sy, sx + 4, sy, (255, 220, 100), 2)
        cv.line(sx, sy - 4, sx, sy + 4, (255, 220, 100), 2)

def scene_gaza(cv, x, y, w, h):
    # Winter storm over displacement camp: rain, grey clouds, tents in floodwater
    cv.fill_rect(x, y, w, h, (96, 110, 128))
    cv.ellipse(x + 50, y + 16, 62, 14, (70, 82, 100))
    cv.ellipse(x + 200, y + 10, 70, 15, (80, 92, 110))
    cv.ellipse(x + 290, y + 22, 50, 12, (70, 82, 100))
    for i in range(34):
        rx = x + (i * 53) % w
        ry = y + (i * 29) % (h - 30)
        cv.line(rx, ry, rx - 6, ry + 14, (200, 215, 230), 1)
    # tents on a low ridge
    gy = y + h - 58
    cv.fill_rect(x, gy, w, 58, SAND)
    for tx, tw, col in [(8, 74, (214, 190, 150)), (92, 66, (190, 170, 140)),
                        (168, 80, (214, 190, 150)), (258, 62, (190, 170, 140))]:
        cv.triangle((x + tx, gy + 34), (x + tx + tw // 2, gy - 6),
                    (x + tx + tw, gy + 34), col)
        cv.triangle((x + tx + tw // 2 - 7, gy + 34), (x + tx + tw // 2, gy + 18),
                    (x + tx + tw // 2 + 7, gy + 34), (60, 50, 44))
    # flood water with wave lines
    cv.fill_rect(x, y + h - 26, w, 26, (84, 130, 170))
    for wx in range(x + 6, x + w - 10, 26):
        cv.line(wx, y + h - 16, wx + 12, y + h - 16, (220, 235, 245), 2)
        cv.line(wx + 4, y + h - 8, wx + 16, y + h - 8, (200, 220, 238), 1)

def scene_gambia(cv, x, y, w, h):
    # Election day: sun, flag of The Gambia, ballot box, voters queue
    cv.fill_rect(x, y, w, h, (146, 190, 222))
    cv.circle(x + w - 46, y + 30, 20, (255, 214, 90))
    cv.circle(x + w - 46, y + 30, 13, (255, 232, 150))
    cv.ellipse(x + 46, y + 18, 44, 10, WHITE)
    cv.ellipse(x + 190, y + 34, 40, 9, WHITE)
    gy = y + h - 40
    cv.fill_rect(x, gy, w, 40, (120, 160, 90))
    # flag pole + Gambian flag (red / blue / green bands)
    fx = x + 24
    cv.line(fx, y + 22, fx, gy, (60, 50, 40), 3)
    cv.fill_rect(fx + 3, y + 24, 74, 14, (206, 17, 38))
    cv.fill_rect(fx + 3, y + 38, 74, 8, (12, 44, 120))
    cv.fill_rect(fx + 3, y + 46, 74, 14, (0, 122, 61))
    # ballot box
    bx, by = x + w - 128, gy - 44
    cv.fill_rect(bx, by, 84, 44, (176, 141, 44))
    cv.fill_rect(bx, by, 84, 8, (140, 108, 30))
    cv.fill_rect(bx + 30, by + 2, 24, 4, INK)
    draw_text(cv, bx + 8, by + 16, 1.7, "VOTE", INK, bold=True)
    # ballot paper going in
    cv.fill_rect(bx + 34, by - 18, 18, 20, WHITE)
    cv.rect(bx + 34, by - 18, 18, 20, INK, 1)
    cv.line(bx + 38, by - 8, bx + 46, by - 12, RED, 2)
    # voters queue silhouettes (kept clear of the ballot box)
    for i, vx in enumerate([118, 148, 178]):
        cv.circle(x + vx, gy - 26, 8, (52, 44, 40))
        cv.fill_rect(x + vx - 7, gy - 18, 14, 18, (52 + i * 18, 44 + i * 10, 40))

def scene_forthood(cv, x, y, w, h):
    # Dawn flag + courthouse columns
    cv.fill_rect(x, y, w, h, (232, 196, 140))
    cv.circle(x + w - 26, y + 18, 12, (255, 220, 120))
    cv.fill_rect(x, y + h - 26, w, 26, (120, 110, 92))
    # flag (kept clear of the number badge)
    fx = x + 30
    cv.line(fx, y + 6, fx, y + h - 26, (60, 50, 40), 2)
    cv.fill_rect(fx + 2, y + 8, 34, 18, (178, 34, 34))
    cv.fill_rect(fx + 2, y + 8, 14, 9, (29, 78, 137))
    cv.fill_rect(fx + 2, y + 17, 34, 3, WHITE)
    cv.fill_rect(fx + 2, y + 23, 34, 3, WHITE)
    # courthouse
    cx = x + 78
    cv.fill_rect(cx, y + 22, 110, 8, (240, 234, 220))
    cv.triangle((cx - 6, y + 22), (cx + 55, y + 4), (cx + 116, y + 22), (240, 234, 220))
    for i in range(4):
        cv.fill_rect(cx + 6 + i * 26, y + 30, 8, h - 56, (245, 240, 228))
    cv.fill_rect(cx, y + h - 30, 110, 4, (240, 234, 220))

def scene_kim(cv, x, y, w, h):
    # Armoured train + red flag + Beijing skyline
    cv.fill_rect(x, y, w, h, (196, 214, 228))
    cv.fill_rect(x, y + h - 18, w, 18, (90, 96, 90))
    for i in range(5):
        cv.fill_rect(x + i * 42 + 8, y + 12, 18, 26, (150, 160, 170))
    cv.fill_rect(x + 8, y + 40, w - 16, 14, (34, 34, 34))
    cv.fill_rect(x + 8, y + 40, w - 16, 14, (178, 34, 34))
    for wx in range(x + 16, x + w - 12, 18):
        cv.fill_rect(wx, y + 43, 10, 8, (255, 240, 180))
    for i in range(4):
        cv.circle(x + 26 + i * 44, y + h - 14, 5, INK)
    cv.line(x + w - 40, y + 8, x + w - 40, y + 34, (60, 50, 40), 2)
    cv.fill_rect(x + w - 38, y + 10, 26, 14, (206, 17, 38))

def scene_nvidia(cv, x, y, w, h):
    # Chip + red down arrow + filing papers
    cv.fill_rect(x, y, w, h, (24, 32, 40))
    cx, cy = x + w // 2 - 30, y + 10
    cv.fill_rect(cx, cy, 44, 34, (40, 120, 70))
    cv.rect(cx, cy, 44, 34, (120, 220, 150), 2)
    cv.fill_rect(cx + 12, cy + 10, 20, 14, (24, 32, 40))
    for i in range(4):
        cv.fill_rect(cx - 6, cy + 5 + i * 8, 6, 3, (180, 180, 180))
        cv.fill_rect(cx + 44, cy + 5 + i * 8, 6, 3, (180, 180, 180))
    draw_text(cv, cx + 14, cy + 13, 1.2, "AI", WHITE, bold=True)
    # red down arrow
    ax = x + w - 34
    cv.line(ax, y + 8, ax, y + 44, RED, 4)
    cv.line(ax - 8, y + 34, ax, y + 50, RED, 4)
    cv.line(ax + 8, y + 34, ax, y + 50, RED, 4)
    # papers
    cv.fill_rect(x + 10, y + h - 20, 30, 14, WHITE)
    cv.line(x + 14, y + h - 16, x + 34, y + h - 16, INK2, 1)
    cv.line(x + 14, y + h - 11, x + 30, y + h - 11, INK2, 1)

def scene_rbi(cv, x, y, w, h):
    # Bank columns + rising arrow + 6%
    cv.fill_rect(x, y, w, h, (214, 196, 160))
    bx = x + 14
    cv.triangle((bx, y + 16), (bx + 52, y + 2), (bx + 104, y + 16), (120, 96, 60))
    cv.fill_rect(bx, y + 16, 104, 5, (120, 96, 60))
    for i in range(4):
        cv.fill_rect(bx + 8 + i * 26, y + 21, 8, h - 40, (245, 240, 225))
    cv.fill_rect(bx, y + h - 19, 104, 5, (120, 96, 60))
    cv.line(x + w - 52, y + h - 12, x + w - 30, y + 22, GREEN, 3)
    cv.line(x + w - 40, y + 20, x + w - 30, y + 22, GREEN, 3)
    cv.line(x + w - 32, y + 32, x + w - 30, y + 22, GREEN, 3)
    draw_text(cv, x + w - 56, y + 2, 1.5, "6%", GREEN, bold=True)

def scene_parliament(cv, x, y, w, h):
    # Dome parliament + flag
    cv.fill_rect(x, y, w, h, (188, 208, 226))
    cx = x + w // 2
    cv.fill_rect(x + 20, y + 34, w - 40, h - 34, (240, 234, 220))
    cv.ellipse(cx, y + 30, 44, 18, (150, 120, 70))
    cv.fill_rect(cx - 2, y + 6, 4, 12, (150, 120, 70))
    for i in range(5):
        cv.fill_rect(x + 30 + i * 30, y + 40, 8, h - 44, (210, 200, 180))
    cv.line(x + 12, y + 8, x + 12, y + 40, (60, 50, 40), 2)
    cv.fill_rect(x + 14, y + 10, 22, 7, (255, 153, 51))
    cv.fill_rect(x + 14, y + 17, 22, 7, WHITE)
    cv.fill_rect(x + 14, y + 24, 22, 7, (19, 136, 8))

def scene_chess(cv, x, y, w, h):
    # Chess board + two pieces
    cv.fill_rect(x, y, w, h, (222, 206, 178))
    bs = 13
    ox, oy = x + 14, y + 6
    for r in range(4):
        for c in range(4):
            col = (40, 40, 40) if (r + c) % 2 == 0 else (245, 240, 225)
            cv.fill_rect(ox + c * bs, oy + r * bs, bs, bs, col)
    cv.circle(ox + 6, oy + 6, 6, WHITE)
    cv.rect(ox, oy, 13, 13, INK, 1)
    cv.circle(ox + 3 * bs + 6, oy + 3 * bs + 6, 6, INK)
    cv.circle(ox + 3 * bs + 6, oy + 3 * bs + 6, 3, WHITE)
    draw_text(cv, x + 84, y + 8, 1.4, "GAME 8", INK, bold=True)
    draw_text(cv, x + 84, y + 24, 1.4, "DRAW", INK2)

def scene_miners(cv, x, y, w, h):
    # Coal hill + mine tunnel + lamp
    cv.fill_rect(x, y, w, h, (206, 196, 176))
    cv.ellipse(x + w // 2, y + h - 6, 56, 26, (70, 64, 56))
    cv.ellipse(x + w // 2, y + h - 2, 22, 16, (12, 10, 10))
    cv.circle(x + w // 2, y + h - 12, 4, (255, 220, 100))

def scene_un(cv, x, y, w, h):
    # Globe + grain + appeal bowl
    cv.fill_rect(x, y, w, h, (168, 196, 214))
    cx, cy = x + 44, y + h // 2 + 2
    cv.circle(cx, cy, 24, (120, 170, 220))
    cv.ellipse(cx - 8, cy - 8, 8, 5, GREEN)
    cv.ellipse(cx + 8, cy + 6, 9, 5, GREEN)
    cv.ellipse(cx + 2, cy - 14, 5, 4, GREEN)
    cv.ellipse(cx - 14, cy + 2, 26, 7, WHITE)
    cv.ellipse(cx + 62, cy + 2, 26, 7, WHITE)
    draw_text(cv, x + w - 84, y + 6, 1.5, "$2.8B", BLUE, bold=True)
    draw_text(cv, x + w - 84, y + 22, 1.3, "APPEAL", BLUE)

def scene_elnino(cv, x, y, w, h):
    # Sun + ocean waves + thermometer
    cv.fill_rect(x, y, w, h, (150, 190, 220))
    cv.circle(x + 30, y + 16, 13, (255, 200, 60))
    cv.fill_rect(x, y + h - 24, w, 24, (40, 110, 170))
    for wx in range(x + 4, x + w - 12, 22):
        cv.line(wx, y + h - 16, wx + 10, y + h - 16, (220, 235, 245), 2)
    # thermometer
    tx = x + w - 30
    cv.fill_rect(tx, y + 8, 8, 34, WHITE)
    cv.rect(tx, y + 8, 8, 34, INK, 1)
    cv.circle(tx + 4, y + 46, 7, RED)
    cv.fill_rect(tx + 2, y + 26, 4, 18, RED)
    draw_text(cv, x + 60, y + 6, 1.4, "2027?", RED, bold=True)

def scene_germany(cv, x, y, w, h):
    # Embassy + German flag + summons envelope
    cv.fill_rect(x, y, w, h, (200, 206, 214))
    cv.fill_rect(x + 16, y + 18, w - 70, h - 18, (240, 234, 220))
    cv.triangle((x + 16, y + 18), (x + w // 2 - 18, y + 4), (x + w - 54, y + 18), (150, 120, 70))
    for i in range(3):
        cv.fill_rect(x + 28 + i * 34, y + 26, 8, h - 30, (210, 200, 180))
    cv.line(x + w - 40, y + 6, x + w - 40, y + 30, (60, 50, 40), 2)
    cv.fill_rect(x + w - 38, y + 8, 24, 6, INK)
    cv.fill_rect(x + w - 38, y + 14, 24, 6, RED)
    cv.fill_rect(x + w - 38, y + 20, 24, 6, (255, 206, 0))
    # envelope
    ex, ey = x + w - 52, y + h - 22
    cv.fill_rect(ex, ey, 30, 14, WHITE)
    cv.rect(ex, ey, 30, 14, INK, 1)
    cv.line(ex, ey, ex + 15, ey + 8, INK, 1)
    cv.line(ex + 30, ey, ex + 15, ey + 8, INK, 1)

def draw_map(cv, x, y, w, h, pins):
    """Stylised world map: sea + abstract continents, numbered pins 1-13."""
    cv.fill_rect(x, y, w, h, SEA)
    # continents as ellipse clusters (abstract but recognisable arrangement)
    conts = [
        (0.10, 0.30, 0.13, 0.16), (0.16, 0.18, 0.06, 0.08),   # N America
        (0.30, 0.62, 0.05, 0.10),                               # S America
        (0.47, 0.30, 0.05, 0.10), (0.52, 0.42, 0.07, 0.12),   # Europe/Africa
        (0.62, 0.24, 0.12, 0.12), (0.72, 0.34, 0.08, 0.08),   # Asia
        (0.82, 0.66, 0.07, 0.07),                               # Australia
    ]
    for fx, fy, frx, fry in conts:
        cv.ellipse(int(x + fx * w), int(y + fy * h), int(frx * w), int(fry * h), LAND)
    # graticule
    for gx in range(1, 8):
        cv.vline(x + gx * w // 8, y, h, (255, 255, 255), 1)
    for gy in range(1, 4):
        cv.hline(x, y + gy * h // 4, w, (255, 255, 255), 1)
    for num, fx, fy in pins:
        px, py = int(x + fx * w), int(y + fy * h)
        cv.circle(px, py, 9, RED)
        cv.circle(px, py, 9, INK, fill=False)
        draw_text(cv, px - 3, py - 6, 1.15, str(num), WHITE, bold=True)


# ---- verified 5 Dec 2026 stories (from state-file data; no 4 Dec stories here) ----
CHIP = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "REPORTED": ORANGE, "CLAIM": GREY}

HEROES = [
    dict(n=1, scene=scene_ukraine, head="POWER OUT ACROSS KYIV",
         body="Russian strikes kill 25, knock out power; German embassy damaged.",
         why="WHY IT MATTERS: The winter blackout deepens.",
         src="Reuters - 5 Dec", chip="CONFIRMED"),
    dict(n=2, scene=scene_gaza, head="GAZA CAMPS UNDER WATER",
         body="Winter rains flood displacement camps; families wade through water.",
         why="WHY IT MATTERS: Tents already worn thin.",
         src="AP - 5 Dec", chip="REPORTED"),
    dict(n=3, scene=scene_gambia, head="GAMBIA GOES TO THE POLLS",
         body="Voters cast ballots in the presidential election; counting begins.",
         why="WHY IT MATTERS: A test for young democracy.",
         src="AFP - 5 Dec", chip="OFFICIAL"),
]

CARDS = [
    dict(n=4, scene=scene_forthood, head="FIRST FIRING SQUAD SINCE WWII",
         body="First US military execution in 65 years.",
         src="AP - 5 Dec", chip="CONFIRMED"),
    dict(n=5, scene=scene_kim, head="KIM ENDS CHINA VISIT",
         body="Kim meets Xi, leaves by armoured train.",
         src="Reuters - 5 Dec", chip="CONFIRMED"),
    dict(n=6, scene=scene_nvidia, head="NVIDIA MISSES SEC DEADLINE",
         body="Report late amid probe of CEO Jensen Huang.",
         src="Bloomberg - 5 Dec", chip="REPORTED"),
    dict(n=7, scene=scene_rbi, head="INDIA HIKES RATE TO 6%",
         body="Repo rate up 50bp to tame inflation.",
         src="Reuters - 5 Dec", chip="OFFICIAL"),
    dict(n=8, scene=scene_parliament, head="INDIA PASSES WOMEN'S QUOTA",
         body="Women's quota and delimitation bills pass.",
         src="PTI - 5 Dec", chip="OFFICIAL"),
    dict(n=9, scene=scene_chess, head="GUKESH DRAWS GAME 8",
         body="Challenger holds Sindarov; trails in match.",
         src="FIDE - 5 Dec", chip="CONFIRMED"),
    dict(n=10, scene=scene_miners, head="11 MINERS SHOT DEAD",
         body="Miners killed days after security promise.",
         src="Reuters - 5 Dec", chip="CONFIRMED"),
    dict(n=11, scene=scene_un, head="UN APPEALS FOR $2.8B",
         body="Hunger grows in the Horn of Africa.",
         src="UN - 5 Dec", chip="OFFICIAL"),
    dict(n=12, scene=scene_elnino, head="EL NINO MAY RUN TO 2027",
         body="Warming pattern could last into next year.",
         src="WMO - 5 Dec", chip="OFFICIAL"),
    dict(n=13, scene=scene_germany, head="BERLIN SUMMONS ENVOY",
         body="Berlin protests the Kyiv strikes formally.",
         src="Reuters - 5 Dec", chip="OFFICIAL"),
]

NUMBERS = [
    ("25", "KILLED IN KYIV", "1"),
    ("65", "YEARS SINCE LAST EXEC.", "4"),
    ("$2.8B", "UN HORN APPEAL", "11"),
    ("50bp", "RBI HIKE TO 6%", "7"),
    ("11", "MINERS KILLED", "10"),
    ("1945", "LAST FIRING SQUAD", "4"),
]

ALSO_ON = [
    ("Germany summons Russian envoy", "Reuters"),
    ("Huang faces House panel Dec 10", "Bloomberg"),
    ("Women's quota clears Rajya Sabha", "PTI"),
    ("Delimitation bill passes Parliament", "PTI"),
    ("Kim travels by armoured train", "Reuters"),
    ("Kyiv embassy damaged in strikes", "Reuters"),
    ("Famine risk grows in the Horn", "UN"),
    ("Warming pattern could last to 2027", "WMO"),
    ("Macron: keep hiring the young", "AFP"),
    ("Sahel trio plan ICC exit", "Reuters"),
    ("Pakistan: attack after security promise", "Reuters"),
    ("Gambia: counting begins as polls close", "AFP"),
    ("Gaza families wade through floodwater", "AP"),
    ("Fort Hood: first squad since WWII", "AP"),
    ("RBI: sharpest move in a year", "Reuters"),
    ("Sindarov leads title match after 8 games", "FIDE"),
]

DATE_CHECK = ("DATE CHECK - NOT 5 DEC: Fujian tunnel fire, Sarov blast, Bolton sentenced, "
              "Tunisia boat, F-16 Hormuz - all 4 Dec, reported 5 Dec.")

PINS = [
    (1, 0.555, 0.24), (2, 0.565, 0.42), (3, 0.44, 0.52), (4, 0.16, 0.38),
    (5, 0.745, 0.30), (6, 0.095, 0.33), (7, 0.675, 0.46), (8, 0.71, 0.55),
    (9, 0.66, 0.54), (10, 0.635, 0.36), (11, 0.56, 0.58), (12, 0.455, 0.34),
    (13, 0.485, 0.20),
]
PIN_KEY = ["1 UKRAINE", "2 GAZA", "3 GAMBIA", "4 USA - FORT HOOD",
           "5 CHINA", "6 USA - NVIDIA", "7 INDIA - RBI", "8 INDIA - PARLIAMENT",
           "9 INDIA - CHESS", "10 PAKISTAN", "11 HORN OF AFRICA",
           "12 GENEVA - WMO", "13 BERLIN"]


def badge(cv, x, y, n):
    cv.fill_rect(x, y, 20, 20, RED)
    cv.rect(x, y, 20, 20, INK, 1)
    s = 1.5 if n < 10 else 1.2
    ox = x + (10 - int(text_width(str(n), s)) // 2)
    draw_text(cv, ox, y + 4, s, str(n), WHITE, bold=True)

def hero_card(cv, x, y, w, h, d):
    cv.fill_rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, INK, 2)
    d["scene"](cv, x + 2, y + 2, w - 4, 150)
    badge(cv, x + 8, y + 8, d["n"])
    # fixed zones: headline 158..199 (2 lines), body 202..232, why 236, source h-18
    ty = y + 158
    for line in wrap_text(d["head"], w - 16, 2.6)[:2]:
        draw_text(cv, x + 8, ty, 2.6, line, INK, bold=True)
        ty += 21
    ty = y + 202
    for line in wrap_text(d["body"], w - 16, 1.45)[:2]:
        draw_text(cv, x + 8, ty, 1.45, line, INK2)
        ty += 15
    for line in wrap_text(d["why"], w - 16, 1.2)[:1]:
        draw_text(cv, x + 8, y + 236, 1.2, line, RED)
    sy = y + h - 18
    draw_text(cv, x + 8, sy + 1, 1.3, d["src"], INK2)
    chip_w = int(text_width(d["chip"], 1.15)) + 10
    draw_chip(cv, x + w - 8 - chip_w, sy, d["chip"], CHIP[d["chip"]])

def compact_card(cv, x, y, w, h, d):
    cv.fill_rect(x, y, w, h, WHITE)
    cv.rect(x, y, w, h, INK, 1)
    d["scene"](cv, x + 1, y + 1, w - 2, 58)
    badge(cv, x + 5, y + 5, d["n"])
    # fixed zones: headline 63..99 (2 lines), body 101..129 (2 lines), source h-16
    ty = y + 63
    for line in wrap_text(d["head"], w - 12, 1.85)[:2]:
        draw_text(cv, x + 6, ty, 1.85, line, INK, bold=True)
        ty += 19
    ty = y + 101
    for line in wrap_text(d["body"], w - 12, 1.4)[:2]:
        draw_text(cv, x + 6, ty, 1.4, line, INK2)
        ty += 14
    sy = y + h - 16
    draw_text(cv, x + 6, sy + 1, 1.15, d["src"], INK2)
    chip_w = int(text_width(d["chip"], 1.15)) + 10
    draw_chip(cv, x + w - 6 - chip_w, sy, d["chip"], CHIP[d["chip"]])

def draw_page():
    cv = Canvas(W, H, PAPER)
    # ---- masthead ----
    draw_text(cv, 8, 8, 4.4, "THE WORLD IN ONE DAY", INK, bold=True)
    dt = "SATURDAY 5 DECEMBER 2026"
    draw_text(cv, W - 8 - int(text_width(dt, 2.0)), 14, 2.0, dt, RED, bold=True)
    draw_text(cv, 8, 48, 1.5,
              "29 dated stories - 6 continents - 13 drawn scenes - every item sourced",
              INK2)
    draw_text(cv, W - 8 - int(text_width("make.fun - news-image-20261205", 1.5)), 48, 1.5,
              "make.fun - news-image-20261205", INK2)
    cv.hline(8, 66, W - 16, INK, 3)
    # ---- Saturday in numbers ----
    cv.fill_rect(8, 70, W - 16, 56, PAPER2)
    cv.rect(8, 70, W - 16, 56, INK, 1)
    draw_text(cv, 14, 74, 1.4, "SATURDAY IN NUMBERS", RED, bold=True)
    cell_w = (W - 16) // 6
    for i, (num, label, card) in enumerate(NUMBERS):
        cx = 8 + i * cell_w
        if i:
            cv.vline(cx, 74, 48, INK2, 1)
        ns = 2.6 if len(num) <= 4 else 2.2
        draw_text(cv, cx + 10, 88, ns, num, INK, bold=True)
        sup = card
        draw_text(cv, cx + 10 + int(text_width(num, ns)) + 2, 88, 1.2, sup, RED, bold=True)
        draw_text(cv, cx + 10, 110, 1.15, label, INK2)
    # ---- hero row ----
    hy, hh = 130, 268
    for i, d in enumerate(HEROES):
        hero_card(cv, 8 + i * 336, hy, 328, hh, d)
    # ---- compact rows ----
    for row in range(2):
        for col in range(5):
            d = CARDS[row * 5 + col]
            compact_card(cv, 8 + col * 203, 402 + row * 152, 195, 148, d)
    # ---- map ----
    my, mh = 706, 132
    cv.fill_rect(8, my, W - 16, mh, WHITE)
    cv.rect(8, my, W - 16, mh, INK, 1)
    draw_text(cv, 14, my + 6, 1.6, "THE DAY ON THE MAP", INK, bold=True)
    draw_text(cv, 14, my + 22, 1.3, "Pins 1-13 match the cards above.", INK2)
    draw_map(cv, 14, my + 38, 620, mh - 44, PINS)
    kx = 650
    for i, item in enumerate(PIN_KEY):
        col = i // 7
        r = i % 7
        draw_text(cv, kx + col * 175, my + 40 + r * 13, 1.3, item, INK2)
    # ---- also on ----
    ay, ah = 842, 118
    cv.fill_rect(8, ay, W - 16, ah, PAPER2)
    cv.rect(8, ay, W - 16, ah, INK, 1)
    draw_text(cv, 14, ay + 5, 1.5, "ALSO ON SATURDAY 5 DECEMBER", RED, bold=True)
    for i, (item, src) in enumerate(ALSO_ON):
        col = i // 8
        r = i % 8
        ix = 14 + col * 500
        iy = ay + 22 + r * 12
        cv.circle(ix + 2, iy + 3, 2, RED)
        draw_text(cv, ix + 8, iy, 1.25, item + "  - " + src, INK)
    # ---- date check ----
    dy = 964
    cv.fill_rect(8, dy, W - 16, 26, (255, 238, 200))
    cv.rect(8, dy, W - 16, 26, ORANGE, 1)
    draw_text(cv, 14, dy + 7, 1.25, DATE_CHECK, INK)
    # ---- footer legend ----
    fy = 994
    draw_text(cv, 8, fy + 2, 1.3,
              "CHIPS: CONFIRMED = verified  -  OFFICIAL = government or agency statement  -  "
              "REPORTED = single-source report  -  CLAIM = unverified claim", INK2)
    draw_text(cv, 8, fy + 16, 1.3,
              "All 29 stories dated Saturday 5 December 2026. Sources: Reuters, AP, AFP, "
              "Bloomberg, PTI, FIDE, UN, WMO. Drawn by code, no photos.", INK2)
    return cv

def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get("OUTPUT_DIR") or "/output"
    os.makedirs(outdir, exist_ok=True)
    cv = draw_page()
    path = os.path.join(outdir, "entry.png")
    n = write_png(cv, path)
    print("wrote %s (%d bytes, %dx%d)" % (path, n, W, H))

if __name__ == "__main__":
    main()
