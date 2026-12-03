#!/usr/bin/env python3
"""THE WORLD IN ONE DAY - Thursday 3 December 2026.

A one-page newspaper drawn entirely in code (pure stdlib Python).
Renders 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (default
/output/entry.png). Deterministic: same bytes on every run.

Layout (dense strip, champion pattern): top bar, masthead + kicker +
standfirst + region bar, BY THE NUMBERS, UTC strip, 3 lead panels,
10 grid panels, map + AND ALSO band, DATE CHECK strip, footer.
36 stories, 13 illustrated panels, dot-matrix world map with numbered
pins, verification label + source on every story.
"""
from __future__ import annotations

import json
import math
import os
import random
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import data

W = 1024
H = 1024

PAPER = (244, 239, 230)
CREAM = (250, 246, 238)
NAVY = (26, 42, 68)
NAVY2 = (38, 58, 88)
INK = (22, 22, 22)
GREY = (110, 104, 92)
RED = (178, 44, 36)
REDD = (140, 32, 26)
GOLD = (176, 128, 28)
SKY = (214, 230, 238)
SAND = (232, 214, 178)

TEXT_BOXES = []  # (x0, y0, x1, y1, size, zone) for the auditor


class Canvas:
    """An RGB pixel buffer with simple drawing primitives."""

    def __init__(self, w, h, bg=PAPER):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.px), 3):
            self.px[i] = r
            self.px[i + 1] = g
            self.px[i + 2] = b

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def get(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            return (self.px[i], self.px[i + 1], self.px[i + 2])
        return (0, 0, 0)

    def rect(self, x, y, w, h, c):
        x0 = max(0, int(x))
        y0 = max(0, int(y))
        x1 = min(self.w, int(x + w))
        y1 = min(self.h, int(y + h))
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i] = c[0]
                self.px[i + 1] = c[1]
                self.px[i + 2] = c[2]

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for s in range(steps + 1):
            x = int(round(x0 + dx * s / steps))
            y = int(round(y0 + dy * s / steps))
            if t <= 1:
                self.set(x, y, c)
            else:
                self.rect(x - t // 2, y - t // 2, t, t, c)

    def circle(self, cx, cy, r, c, fill=True):
        r = int(r)
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.set(xx, yy, c)
                else:
                    if r * r - r <= d <= r * r + r:
                        self.set(xx, yy, c)

    def blit(self, src, dx, dy, clip=None):
        """Paste src canvas clipped to clip=(x0,y0,x1,y1) on this canvas."""
        if clip is None:
            clip = (0, 0, self.w, self.h)
        cx0, cy0, cx1, cy1 = clip
        for sy in range(src.h):
            ty = dy + sy
            if ty < cy0 or ty >= cy1:
                continue
            srow = sy * src.w * 3
            trow = (ty * self.w + dx) * 3
            for sx in range(src.w):
                tx = dx + sx
                if tx < cx0 or tx >= cx1:
                    continue
                si = srow + sx * 3
                ti = trow + sx * 3
                self.px[ti] = src.px[si]
                self.px[ti + 1] = src.px[si + 1]
                self.px[ti + 2] = src.px[si + 2]

    def blend_px(self, x, y, c, a):
        """Alpha-blend colour c (0..255 alpha) onto pixel (x, y)."""
        if 0 <= x < self.w and 0 <= y < self.h and a > 0:
            i = (y * self.w + x) * 3
            inv = 255 - a
            self.px[i] = (c[0] * a + self.px[i] * inv) // 255
            self.px[i + 1] = (c[1] * a + self.px[i + 1] * inv) // 255
            self.px[i + 2] = (c[2] * a + self.px[i + 2] * inv) // 255


def png_bytes(cv):
    """Encode the canvas as PNG (filter 0 vs filter 2, keep smaller)."""
    raw0 = bytearray()
    raw2 = bytearray()
    prev = bytearray(cv.w * 3)
    for y in range(cv.h):
        row = bytes(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
        raw0.append(0)
        raw0 += row
        raw2.append(2)
        for i, b in enumerate(row):
            raw2.append((b - prev[i]) & 0xFF)
        prev = bytearray(row)
    comp0 = zlib.compress(bytes(raw0), 9)
    comp2 = zlib.compress(bytes(raw2), 9)
    raw = comp2 if len(comp2) < len(comp0) else comp0

    def chunk(tag, payload):
        out = struct.pack(">I", len(payload)) + tag + payload
        out += struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


# ---------------------------------------------------------------- text
class Atlas:
    """A GLYF1 binary glyph atlas (see tools/gen_atlas.py)."""

    def __init__(self, path):
        with open(path, "rb") as fh:
            raw = fh.read()
        magic, ver, count, aw, ah, pt, asc, desc = struct.unpack_from(
            "<5sBHHHHHH", raw, 0)
        assert magic == b"GLYF1", path
        self.pt = pt
        self.ascent = asc
        self.descent = desc
        self.aw = aw
        self.ah = ah
        hdr = struct.calcsize("<5sBHHHHHH")
        self.img = raw[hdr + 20 * count:]
        self.glyphs = {}
        off = hdr
        for _ in range(count):
            cp, adv, dx, dy, w, h, gx, gy = struct.unpack_from(
                "<IfhhhhHH", raw, off)
            off += 20
            self.glyphs[cp] = (adv, dx, dy, w, h, gx, gy)

    def glyph(self, ch):
        return self.glyphs.get(ord(ch))

    def width(self, text, size):
        s = size / self.pt
        total = 0.0
        for ch in text:
            g = self.glyph(ch)
            if g is None:
                g = self.glyph("?")
            total += g[0] * s
        return total

    def stamp(self, cv, text, x, baseline, size, color, zone=""):
        """Draw text; returns (width, x0, y0, x1, y1) and records the box."""
        s = size / self.pt
        px = float(x)
        x0 = int(math.floor(x))
        top = baseline - self.ascent * s
        y0 = int(math.floor(top))
        y1 = int(math.ceil(baseline + self.descent * s))
        for ch in text:
            g = self.glyph(ch)
            if g is None:
                g = self.glyph("?")
            adv, dx, dy, w, h, gx, gy = g
            if w > 0 and h > 0:
                tw = max(1, int(round(w * s)))
                th = max(1, int(round(h * s)))
                bx = int(round(px + dx * s))
                by = int(round(baseline - self.ascent * s + dy * s))
                self._stamp_glyph(cv, bx, by, tw, th, gx, gy, w, h, color)
            px += adv * s
        x1 = int(math.ceil(px))
        if zone:
            TEXT_BOXES.append((x0, y0, x1, y1, size, zone))
        return (px - x, x0, y0, x1, y1)

    def _stamp_glyph(self, cv, bx, by, tw, th, gx, gy, w, h, color):
        # Area-averaging downsample: each target pixel averages the
        # source pixels it covers, so thin strokes survive at 8-11pt.
        aw = self.aw
        img = self.img

        def axis_weights(n_src, n_dst):
            out = []
            for d in range(n_dst):
                a = d * n_src / n_dst
                b = (d + 1) * n_src / n_dst
                ws = []
                i0 = int(a)
                i1 = int(b)
                if i1 <= i0:
                    ws.append((min(n_src - 1, i0), 1.0))
                else:
                    for i in range(i0, i1 + 1):
                        lo = max(a, float(i))
                        hi = min(b, float(i + 1))
                        if hi > lo:
                            ws.append((min(n_src - 1, i), hi - lo))
                out.append(ws)
            return out

        xw = axis_weights(w, tw)
        yw = axis_weights(h, th)
        for ty in range(th):
            srow_y = gy
            for tx in range(tw):
                total = 0.0
                wsum = 0.0
                for (sy, wy) in yw[ty]:
                    srow = (srow_y + sy) * aw + gx
                    for (sx, wx) in xw[tx]:
                        a = img[srow + sx]
                        wsum += wx * wy
                        if a:
                            total += a * wx * wy
                if wsum > 0:
                    a = int(round(total / wsum))
                    if a:
                        cv.blend_px(bx + tx, by + ty, color, a)


ATLAS_R = None
ATLAS_B = None


def atlas(bold):
    global ATLAS_R, ATLAS_B
    if bold:
        if ATLAS_B is None:
            ATLAS_B = Atlas(os.path.join(HERE, "atlas_bold.bin"))
        return ATLAS_B
    if ATLAS_R is None:
        ATLAS_R = Atlas(os.path.join(HERE, "atlas_regular.bin"))
    return ATLAS_R


HERE = os.path.dirname(os.path.abspath(__file__))


def text_w(t, size, bold=False):
    return atlas(bold).width(t, size)


def draw_text(cv, t, x, baseline, size, color, bold=False, zone=""):
    return atlas(bold).stamp(cv, t, x, baseline, size, color, zone)


def draw_centered(cv, t, cx, baseline, size, color, bold=False, zone=""):
    w = text_w(t, size, bold)
    return draw_text(cv, t, cx - w / 2, baseline, size, color, bold, zone)


def wrap(t, size, bold, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    words = t.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(trial, size, bold) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def one_line(t, size, bold, max_w):
    """Truncate to one line with an ellipsis if it does not fit."""
    if text_w(t, size, bold) <= max_w:
        return t
    ell = "…"
    lo, hi = 0, len(t)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if text_w(t[:mid] + ell, size, bold) <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return t[:lo] + ell


def fit_lines(t, size, bold, max_w, max_lines):
    """Wrap text to at most max_lines; ellipsis on the last line."""
    lines = wrap(t, size, bold, max_w)
    if len(lines) <= max_lines:
        return lines
    out = lines[:max_lines]
    out[-1] = one_line(out[-1], size, bold, max_w)
    return out


# ---------------------------------------------------------------- scenes
def _grad(cv, top, bot):
    h = cv.h
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        cv.hline(0, y, cv.w, c)


def _sun(cv, x, y, r, c=(232, 176, 64)):
    cv.circle(x, y, r, c)
    for k in range(8):
        a = k * math.pi / 4
        cv.line(int(x + math.cos(a) * (r + 2)), int(y + math.sin(a) * (r + 2)),
                int(x + math.cos(a) * (r + 7)), int(y + math.sin(a) * (r + 7)),
                c, 2)


def _cloud(cv, x, y, s, c=(255, 255, 255)):
    cv.circle(x, y, int(s * 0.55), c)
    cv.circle(x + int(s * 0.5), y + 2, int(s * 0.45), c)
    cv.circle(x - int(s * 0.5), y + 3, int(s * 0.4), c)
    cv.rect(x - int(s * 0.6), y, int(s * 1.2), int(s * 0.4), c)


def _flagpole(cv, x, y0, y1, colors):
    cv.vline(x, y0, y1 - y0, (60, 60, 60), 2)
    fw, fh = 34, 20
    for i, c in enumerate(colors):
        cv.rect(x + 2, y0 + i * (fh // len(colors)), fw,
                fh // len(colors) + 1, c)


def scene_summit(w, h, seed):
    cv = Canvas(w, h, SKY)
    _grad(cv, (216, 232, 240), (244, 239, 230))
    _sun(cv, w - 26, 24, 13)
    _cloud(cv, 40, 22, 16)
    _cloud(cv, w // 2, 16, 12)
    # Great Hall columns
    cv.rect(0, h - 52, w, 52, (196, 178, 148))
    for i in range(7):
        x = 14 + i * (w - 28) // 6
        cv.rect(x, h - 52, 10, 52, (232, 222, 198))
    cv.rect(0, h - 58, w, 6, (140, 32, 28))
    # red carpet
    cv.rect(0, h - 14, w, 14, (178, 44, 36))
    # two flags
    _flagpole(cv, 30, 14, h - 58, [(222, 32, 32)])
    cv.circle(30 + 12, 20, 3, (250, 220, 60))
    _flagpole(cv, w - 66, 14, h - 58, [(30, 80, 160), (255, 255, 255),
                                       (200, 40, 40)])
    # two figures shaking hands at a table
    cv.rect(w // 2 - 46, h - 46, 92, 12, (90, 60, 40))
    cv.circle(w // 2 - 18, h - 58, 8, (52, 44, 38))
    cv.rect(w // 2 - 26, h - 50, 16, 16, (30, 30, 34))
    cv.circle(w // 2 + 18, h - 58, 8, (52, 44, 38))
    cv.rect(w // 2 + 10, h - 50, 16, 16, (40, 40, 44))
    return cv


def scene_freeze(w, h, seed):
    cv = Canvas(w, h, (226, 232, 238))
    _grad(cv, (226, 232, 238), (244, 239, 230))
    cv.rect(0, h - 30, w, 30, (120, 128, 140))
    # gate bars
    for i in range(9):
        x = 10 + i * (w - 20) // 8
        cv.rect(x, 8, 7, h - 30, (52, 60, 74))
    cv.rect(0, 8, w, 6, (52, 60, 74))
    cv.rect(0, h - 36, w, 6, (52, 60, 74))
    # documents stack
    for i in range(3):
        cv.rect(w - 62 + i * 4, h - 66 + i * 6, 44, 22, (255, 255, 255))
        cv.rect(w - 62 + i * 4, h - 66 + i * 6, 44, 22, (255, 255, 255))
        cv.hline(w - 56 + i * 4, h - 58 + i * 6, 32, (150, 40, 36), 2)
    # red STOP stamp
    cx, cy = w // 2 - 20, h // 2 - 6
    cv.circle(cx, cy, 26, (178, 44, 36))
    cv.circle(cx, cy, 21, (244, 239, 230))
    cv.circle(cx, cy, 17, (178, 44, 36))
    return cv


def scene_parliament(w, h, seed):
    cv = Canvas(w, h, SKY)
    _grad(cv, (220, 232, 240), (250, 244, 228))
    _sun(cv, w - 24, 22, 12)
    # parliament: dome + columns
    bw = w * 3 // 4
    bx = (w - bw) // 2
    by = h - 46
    cv.rect(bx, by, bw, 46, (214, 196, 158))
    for i in range(6):
        x = bx + 8 + i * (bw - 16) // 5
        cv.rect(x, by + 6, 9, 40, (240, 230, 204))
    cv.circle(bx + bw // 2, by, 26, (190, 160, 110))
    cv.rect(bx + bw // 2 - 26, by, 52, 8, (190, 160, 110))
    cv.rect(bx + bw // 2 - 26, by + 1, 52, 25, (214, 196, 158))
    # Indian flag
    _flagpole(cv, 16, 10, h - 46, [(255, 153, 51), (255, 255, 255),
                                   (19, 136, 8)])
    cv.circle(16 + 19, 17, 4, (20, 60, 140))
    # ballot box
    cv.rect(w - 52, h - 40, 38, 26, (70, 90, 140))
    cv.rect(w - 56, h - 46, 46, 7, (52, 70, 110))
    cv.rect(w - 38, h - 56, 10, 12, (250, 246, 238))
    # crowd dots
    rng = random.Random(seed)
    for _ in range(24):
        cv.circle(rng.randint(8, w - 8), h - 12 - rng.randint(0, 8),
                  2, (60, 60, 70))
    return cv


def scene_nato(w, h, seed):
    cv = Canvas(w, h, (210, 224, 238))
    _grad(cv, (200, 216, 236), (244, 239, 230))
    # EU-style star circle
    cx, cy = w // 2, 30
    cv.circle(cx, cy, 24, (30, 60, 130))
    for k in range(12):
        a = -math.pi / 2 + k * math.pi / 6
        cv.circle(int(cx + 17 * math.cos(a)), int(cy + 17 * math.sin(a)),
                  2, (250, 220, 60))
    # flags row
    cols = [(30, 60, 130), (178, 44, 36), (255, 255, 255), (19, 136, 8),
            (232, 176, 64)]
    for i, c in enumerate(cols):
        x = 12 + i * ((w - 24) // 5)
        cv.rect(x, 62, (w - 24) // 5 - 6, 14, c)
        cv.vline(x + 2, 62, 14, (60, 60, 60), 1)
    # long table + microphones
    cv.rect(8, h - 34, w - 16, 12, (90, 60, 40))
    cv.rect(8, h - 22, w - 16, 22, (120, 84, 52))
    for i in range(5):
        x = 24 + i * (w - 48) // 4
        cv.vline(x, h - 44, 12, (40, 40, 44), 2)
        cv.circle(x, h - 46, 3, (40, 40, 44))
    return cv


def scene_clinic(w, h, seed):
    cv = Canvas(w, h, SKY)
    _grad(cv, (218, 232, 240), (250, 246, 238))
    _cloud(cv, 30, 18, 14)
    _cloud(cv, w - 40, 14, 11)
    # clinic building
    cv.rect(14, h - 58, w - 28, 58, (255, 255, 255))
    cv.rect(14, h - 58, w - 28, 6, (178, 44, 36))
    cv.rect(w // 2 - 14, h - 58, 28, 28, (255, 255, 255))
    cv.rect(w // 2 - 14, h - 58, 28, 28, (200, 40, 40))
    cv.rect(w // 2 - 3, h - 54, 6, 20, (255, 255, 255))
    cv.rect(w // 2 - 10, h - 47, 20, 6, (255, 255, 255))
    for i in range(3):
        cv.rect(24 + i * 22, h - 34, 14, 16, (150, 190, 210))
    # ambulance
    cv.rect(w - 78, h - 30, 62, 20, (255, 255, 255))
    cv.rect(w - 78, h - 30, 62, 20, (200, 40, 40))
    cv.rect(w - 78, h - 30, 62, 4, (200, 40, 40))
    cv.circle(w - 64, h - 8, 5, (30, 30, 34))
    cv.circle(w - 30, h - 8, 5, (30, 30, 34))
    # palm
    cv.line(10, h - 10, 16, h - 44, (90, 70, 40), 3)
    for a in (-50, -20, 10, 40):
        r = math.radians(a - 90)
        cv.line(16, h - 44, int(16 + 20 * math.cos(r)),
                int(h - 44 + 20 * math.sin(r)), (46, 134, 78), 2)
    return cv


def scene_street(w, h, seed):
    cv = Canvas(w, h, (232, 222, 200))
    _grad(cv, (226, 232, 240), (240, 228, 200))
    # buildings both sides
    for i, bh in enumerate([52, 70, 58, 76]):
        x = 6 + i * (w // 4)
        cv.rect(x, h - bh - 26, w // 4 - 8, bh, (150 + i * 12, 140, 120))
        for wy in range(3):
            cv.rect(x + 6, h - bh - 18 + wy * 16, 10, 10, (250, 240, 200))
    # road
    cv.rect(0, h - 26, w, 26, (90, 90, 96))
    cv.hline(0, h - 13, w, (250, 220, 60), 2)
    # motorbike + rider
    mx, my = w // 2 - 10, h - 40
    cv.circle(mx, my, 8, (30, 30, 34))
    cv.circle(mx + 30, my, 8, (30, 30, 34))
    cv.line(mx, my, mx + 14, my - 12, (178, 44, 36), 3)
    cv.line(mx + 14, my - 12, mx + 30, my, (178, 44, 36), 3)
    cv.circle(mx + 12, my - 22, 6, (52, 44, 38))
    cv.rect(mx + 6, my - 16, 12, 10, (30, 60, 130))
    # motion lines
    for i in range(3):
        cv.hline(8 + i * 6, my - 26 + i * 8, 26, (255, 255, 255), 2)
    return cv


def scene_bus(w, h, seed):
    cv = Canvas(w, h, SKY)
    _grad(cv, (214, 230, 240), (240, 236, 214))
    _sun(cv, w - 24, 20, 12)
    _cloud(cv, 34, 18, 14)
    # hills
    cv.circle(20, h + 10, 60, (120, 170, 100))
    cv.circle(w - 10, h + 16, 70, (100, 150, 90))
    # road
    cv.rect(0, h - 24, w, 24, (96, 96, 100))
    cv.hline(0, h - 12, w, (250, 246, 238), 2)
    # bus
    bx, by = w // 2 - 52, h - 58
    cv.rect(bx, by, 104, 34, (232, 176, 40))
    cv.rect(bx, by, 104, 8, (200, 140, 20))
    for i in range(4):
        cv.rect(bx + 8 + i * 24, by + 12, 18, 12, (180, 220, 235))
    cv.circle(bx + 20, by + 34, 6, (30, 30, 34))
    cv.circle(bx + 84, by + 34, 6, (30, 30, 34))
    # trees
    for tx in (14, w - 20):
        cv.line(tx, h - 24, tx, h - 44, (90, 70, 40), 3)
        cv.circle(tx, h - 48, 10, (46, 134, 78))
    return cv


def scene_tennis(w, h, seed):
    cv = Canvas(w, h, (196, 222, 190))
    _grad(cv, (214, 230, 240), (220, 232, 200))
    # court
    cv.rect(10, h - 52, w - 20, 52, (70, 140, 110))
    cv.rect(10, h - 52, w - 20, 4, (250, 246, 238))
    cv.vline(w // 2, h - 52, 52, (250, 246, 238), 2)
    cv.rect(w // 2 - 30, h - 40, 60, 28, (70, 140, 110))
    cv.rect(w // 2 - 30, h - 40, 60, 28, (250, 246, 238))
    # net
    cv.rect(8, h - 78, w - 16, 4, (40, 40, 44))
    for x in range(12, w - 8, 10):
        cv.vline(x, h - 78, 26, (200, 200, 200), 1)
    # racket + ball
    cv.circle(w - 34, 26, 12, (240, 240, 240))
    cv.circle(w - 34, 26, 12, (60, 60, 70))
    cv.circle(w - 34, 26, 8, (240, 240, 240))
    cv.line(w - 30, 36, w - 18, 52, (120, 80, 40), 3)
    cv.circle(34, 30, 9, (220, 230, 60))
    cv.circle(34, 30, 9, (255, 255, 255))
    return cv


def scene_color(w, h, seed):
    cv = Canvas(w, h, CREAM)
    # aqua splash blobs
    cv.circle(w // 2, h // 2 - 6, 34, (94, 200, 205))
    cv.circle(w // 2 - 30, h // 2 + 10, 20, (120, 210, 215))
    cv.circle(w // 2 + 32, h // 2 + 8, 18, (70, 180, 190))
    cv.circle(w // 2 + 8, h // 2 - 28, 12, (150, 220, 225))
    # swatch strips
    sw = [(232, 90, 60), (232, 176, 64), (120, 200, 90), (94, 200, 205),
          (70, 110, 200), (150, 90, 180)]
    for i, c in enumerate(sw):
        cv.rect(10 + i * ((w - 20) // 6), h - 26, (w - 20) // 6 - 4, 18, c)
    # paint dots
    rng = random.Random(seed)
    for _ in range(20):
        cv.circle(rng.randint(6, w - 6), rng.randint(6, h - 34), 2,
                  sw[rng.randrange(len(sw))])
    return cv


def scene_plane(w, h, seed):
    cv = Canvas(w, h, SKY)
    _grad(cv, (206, 226, 240), (244, 239, 230))
    _sun(cv, 26, 22, 12)
    _cloud(cv, w - 44, 20, 15)
    _cloud(cv, w // 2 - 10, 12, 10)
    # airplane
    cx, cy = w // 2, h // 2 - 4
    cv.circle(cx - 34, cy, 12, (200, 40, 40))
    cv.rect(cx - 34, cy - 12, 68, 24, (235, 235, 240))
    cv.rect(cx - 34, cy - 12, 68, 24, (200, 40, 40))
    cv.rect(cx + 30, cy - 6, 12, 12, (200, 40, 40))
    cv.line(cx - 6, cy - 10, cx + 6, cy - 34, (200, 40, 40), 5)
    cv.line(cx - 6, cy + 10, cx + 6, cy + 30, (200, 40, 40), 5)
    cv.line(cx - 40, cy - 8, cx - 52, cy - 26, (200, 40, 40), 4)
    for i in range(4):
        cv.rect(cx - 22 + i * 14, cy - 6, 9, 7, (150, 190, 210))
    # runway
    cv.rect(0, h - 16, w, 16, (90, 90, 96))
    for i in range(6):
        cv.rect(8 + i * (w // 6), h - 9, 14, 3, (250, 246, 238))
    return cv


def scene_oil(w, h, seed):
    cv = Canvas(w, h, (238, 226, 196))
    _grad(cv, (232, 226, 200), (244, 238, 214))
    _sun(cv, w - 26, 22, 13)
    # derrick
    dx = w // 2 - 30
    cv.line(dx, h - 20, dx + 26, 12, (60, 50, 40), 4)
    cv.line(dx + 52, h - 20, dx + 26, 12, (60, 50, 40), 4)
    cv.line(dx + 8, h - 20, dx + 44, h - 20, (60, 50, 40), 3)
    cv.line(dx + 14, h - 40, dx + 38, h - 40, (60, 50, 40), 3)
    cv.line(dx + 20, h - 58, dx + 32, h - 58, (60, 50, 40), 3)
    # flame
    cv.circle(dx + 26, 8, 7, (232, 120, 30))
    cv.circle(dx + 26, 10, 4, (250, 220, 60))
    # barrels
    for i, c in enumerate([(178, 44, 36), (30, 80, 160), (60, 120, 60)]):
        bx = 12 + i * 26
        cv.rect(bx, h - 34, 22, 24, c)
        cv.rect(bx, h - 34, 22, 4, (255, 255, 255))
    # price arrow
    pts = [(w - 66, h - 30), (w - 50, h - 44), (w - 36, h - 38),
           (w - 20, h - 56)]
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], (178, 44, 36), 3)
    cv.line(w - 26, h - 56, w - 18, h - 56, (178, 44, 36), 3)
    cv.line(w - 20, h - 62, w - 20, h - 54, (178, 44, 36), 3)
    return cv


def scene_storm(w, h, seed):
    cv = Canvas(w, h, (224, 230, 236))
    _grad(cv, (210, 222, 234), (240, 238, 230))
    # heavy clouds
    for (cx, cy, s) in [(40, 22, 26), (w // 2, 16, 30), (w - 36, 24, 24)]:
        cv.circle(cx, cy, s, (120, 132, 150))
        cv.circle(cx + s // 2, cy + 4, s * 3 // 4, (120, 132, 150))
        cv.circle(cx - s // 2, cy + 4, s * 2 // 3, (120, 132, 150))
    # rain
    for i in range(14):
        x = 10 + i * ((w - 20) // 14)
        cv.line(x, 48, x - 6, 66, (90, 120, 160), 2)
    # bent palm
    cv.line(16, h - 10, 26, h - 46, (90, 70, 40), 3)
    for a in (-70, -40, -10):
        r = math.radians(a - 90)
        cv.line(26, h - 46, int(26 + 22 * math.cos(r)),
                int(h - 46 + 22 * math.sin(r)), (46, 134, 78), 2)
    # waves
    for i in range(5):
        x = w - 90 + i * 18
        cv.circle(x, h - 14, 8, (70, 130, 180))
    cv.rect(0, h - 10, w, 10, (70, 130, 180))
    return cv


def scene_cyber(w, h, seed):
    cv = Canvas(w, h, (232, 236, 240))
    _grad(cv, (226, 232, 240), (244, 246, 250))
    # circuit traces
    for i in range(5):
        y = 14 + i * 12
        cv.hline(8, y, w - 16, (120, 150, 190), 2)
        cv.circle(8 + i * 16, y, 3, (40, 80, 140))
    for i in range(4):
        x = 30 + i * 24
        cv.vline(x, 10, 54, (120, 150, 190), 2)
    # screen with lock
    sx, sy = w // 2 - 34, h - 62
    cv.rect(sx, sy, 68, 44, (30, 50, 80))
    cv.rect(sx + 4, sy + 4, 60, 36, (200, 225, 240))
    cv.circle(sx + 34, sy + 22, 8, (178, 44, 36))
    cv.rect(sx + 28, sy + 22, 12, 12, (178, 44, 36))
    cv.circle(sx + 34, sy + 26, 2, (255, 255, 255))
    # binary dots
    rng = random.Random(seed)
    for _ in range(16):
        cv.circle(rng.randint(8, w - 8), rng.randint(h - 16, h - 4), 1,
                  (90, 110, 140))
    return cv


SCENES = {
    "summit": scene_summit, "freeze": scene_freeze,
    "parliament": scene_parliament, "nato": scene_nato,
    "clinic": scene_clinic, "street": scene_street,
    "bus": scene_bus, "tennis": scene_tennis,
    "color": scene_color, "plane": scene_plane,
    "oil": scene_oil, "storm": scene_storm,
    "cyber": scene_cyber,
}


# ---------------------------------------------------------------- map
def point_in_poly(lon, lat, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > lat) != (y2 > lat):
            xin = (x2 - x1) * (lat - y1) / (y2 - y1) + x1
            if lon < xin:
                inside = not inside
    return inside


def on_land(lon, lat):
    return any(point_in_poly(lon, lat, p) for p in data.LAND)


PINS = []  # (n, true_x, true_y, bx, by, region)


def draw_map(cv, x0, y0, w, h):
    # dot-matrix land
    for gy in range(y0 + 2, y0 + h - 1, 5):
        lat = 90 - (gy - y0) / h * 180
        for gx in range(x0 + 2, x0 + w - 1, 5):
            lon = (gx - x0) / w * 360 - 180
            if on_land(lon, lat):
                cv.rect(gx, gy, 2, 2, NAVY)
    # pins for stories 1-13
    pts = []
    for s in data.STORIES[:13]:
        px = x0 + (s["lon"] + 180) / 360 * w
        py = y0 + (90 - s["lat"]) / 180 * h
        pts.append([s["n"], px, py, px, py, s["region"]])
    for _ in range(60):
        moved = False
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dx = pts[j][3] - pts[i][3]
                dy = pts[j][4] - pts[i][4]
                d = math.hypot(dx, dy)
                if d < 16 and d > 0:
                    push = (16 - d) / 2
                    ux, uy = dx / d, dy / d
                    pts[i][3] -= ux * push
                    pts[i][4] -= uy * push
                    pts[j][3] += ux * push
                    pts[j][4] += uy * push
                    moved = True
        if not moved:
            break
    for (n, tx, ty, bx, by, region) in pts:
        bx = max(x0 + 9, min(x0 + w - 9, bx))
        by = max(y0 + 9, min(y0 + h - 9, by))
        PINS.append((n, tx, ty, bx, by, region))
        if math.hypot(bx - tx, by - ty) > 4:
            cv.line(int(tx), int(ty), int(bx), int(by), GREY, 1)
            cv.circle(int(tx), int(ty), 2, RED)
        col = data.REGION_COLORS.get(region, NAVY)
        cv.circle(int(bx), int(by), 8, (255, 255, 255))
        cv.circle(int(bx), int(by), 7, col)
        num = str(n)
        nw = text_w(num, 8, True)
        draw_text(cv, num, bx - nw / 2, by + 3, 8, (255, 255, 255), True)


# ---------------------------------------------------------------- layout
def counts():
    regions = {}
    fields = set()
    sources = set()
    tags = {}
    for s in data.STORIES:
        regions[s["region"]] = regions.get(s["region"], 0) + 1
        fields.add(s["field"])
        for src in s["sources"]:
            sources.add(src)
        tags[s["tag"]] = tags.get(s["tag"], 0) + 1
    return regions, fields, sources, tags


def tag_badge(tag):
    return {"CONFIRMED": "C", "OFFICIAL": "O", "REPORTED": "R",
            "CLAIM": "CL", "SCHEDULED": "S"}.get(tag, "R")


def panel_frame(cv, x, y, w, h):
    cv.rect(x, y, w, h, CREAM)
    cv.rect(x, y, w, 1, NAVY)
    cv.rect(x, y + h - 1, w, 1, NAVY)
    cv.rect(x, y, 1, h, NAVY)
    cv.rect(x + w - 1, y, 1, h, NAVY)


def draw_panel(cv, s, x, y, w, h, lead):
    panel_frame(cv, x, y, w, h)
    if lead:
        hs, fs, bs, ss = 13, 9, 8, 10
        badge_r, scene_h = 9, 88
        head_lh, body_lh = 16, 12
        head0, body0, src0 = 16, 44, 68
    else:
        hs, fs, bs, ss = 11, 9, 8, 9
        badge_r, scene_h = 8, 48
        head_lh, body_lh = 13, 11
        head0, body0, src0 = 13, 40, 62
    # header: number badge + field + time
    cy = y + 11 if lead else y + 10
    cv.circle(x + 12, cy, badge_r, RED)
    num = str(s["n"])
    nw = text_w(num, 9 if lead else 8, True)
    draw_text(cv, num, x + 12 - nw / 2, cy + 3, 9 if lead else 8,
              (255, 255, 255), True)
    fx = x + 24
    draw_text(cv, s["field"].upper(), fx, cy + 3, 8, GREY, True, "panel")
    tw = text_w(s["time"], 8, True)
    draw_text(cv, s["time"], x + w - 6 - tw, cy + 3, 8, GREY, True, "panel")
    # scene
    sy = y + (20 if lead else 18)
    scene = SCENES[s["scene"]](w, scene_h, s["n"] * 7 + 3)
    cv.blit(scene, x, sy, clip=(x, sy, x + w, sy + scene_h))
    # stat badge inside scene, top right
    stat = s["stat"]
    sw = text_w(stat, ss, True) + 12
    bx = x + w - sw - 4
    by = sy + 4
    cv.rect(bx, by, sw, 18, CREAM)
    cv.rect(bx, by, sw, 1, RED)
    cv.rect(bx, by + 17, sw, 1, RED)
    cv.rect(bx, by, 1, 18, RED)
    cv.rect(bx + sw - 1, by, 1, 18, RED)
    draw_text(cv, stat, bx + 6, by + 13, ss, RED, True, "panel")
    # headline + body + source (fixed slots, no overlap by construction)
    hx = x + 8
    hw = w - 16
    hy = sy + scene_h
    lines = fit_lines(s["headline"], hs, True, hw, 2)
    for i, ln in enumerate(lines):
        draw_text(cv, ln, hx, hy + head0 + i * head_lh, hs, INK, True,
                  "lead" if lead else "grid")
    blines = fit_lines(s["body"], bs, False, hw, 2)
    for i, ln in enumerate(blines):
        draw_text(cv, ln, hx, hy + body0 + i * body_lh, bs, INK, False,
                  "lead" if lead else "grid")
    src = s["sources"][0]
    tag = s["tag"]
    sy2 = hy + src0
    draw_text(cv, "SOURCE: " + src.upper(), hx, sy2, 8, GREY, True, "panel")
    pill = tag
    pw = text_w(pill, 8, True) + 10
    px = x + w - pw - 6
    py = sy2 - 10
    cv.rect(px, py, pw, 13, NAVY)
    draw_text(cv, pill, px + 5, py + 10, 8, (255, 255, 255), True)


def render():
    global TEXT_BOXES
    TEXT_BOXES = []
    PINS.clear()
    cv = Canvas(W, H, PAPER)
    regions, fields, sources, tags = counts()
    n_stories = len(data.STORIES)
    n_regions = len(regions)
    n_sources = len(sources)
    n_fields = len(fields)

    # ---- top bar
    cv.rect(0, 0, W, 24, NAVY)
    draw_text(cv, "FINAL EDITION: OUTCOMES, NOT PREVIEWS", 10, 16, 9,
              (255, 255, 255), True, "topbar")
    pt = "PRESS TIME " + data.PRESS_TIME
    draw_text(cv, pt, W - 10 - text_w(pt, 9, True), 16, 9,
              (255, 255, 255), True, "topbar")

    # ---- masthead
    draw_centered(cv, "THE WORLD IN ONE DAY", W // 2, 68, 40, INK, True,
                  "masthead")
    draw_centered(cv, data.EDITION, W // 2, 90, 13, NAVY, True, "masthead")
    kicker = ("%d STORIES · %d REGIONS · %d SOURCES · %d FIELDS · "
              "EVERY ONE FROM THIS THURSDAY" %
              (n_stories, n_regions, n_sources, n_fields))
    draw_centered(cv, kicker, W // 2, 108, 10, INK, False, "masthead")
    sf = " · ".join(data.STANDFIRST)
    draw_centered(cv, sf, W // 2, 126, 10, GREY, False, "masthead")
    # region bar (thin, no text)
    bx = 8
    for r in data.REGION_ORDER:
        c = regions.get(r, 0)
        if c == 0:
            continue
        seg = int(1008 * c / n_stories)
        cv.rect(bx, 132, seg, 4, data.REGION_COLORS[r])
        bx += seg

    # ---- BY THE NUMBERS
    cv.hline(8, 136, 1008, NAVY, 1)
    colw = 1008 / 6
    for i, (num, label) in enumerate(data.BY_NUMBERS):
        cx = 8 + colw * i + colw / 2
        draw_centered(cv, num, cx, 172, 26, RED if i % 2 == 0 else NAVY,
                      True, "numbers")
        draw_centered(cv, label, cx, 188, 8, GREY, True, "numbers")
        if i:
            cv.vline(int(8 + colw * i), 146, 44, GREY, 1)
    cv.hline(8, 199, 1008, NAVY, 1)

    # ---- UTC strip
    for i, (t, label) in enumerate(data.UTC_STRIP):
        cx = 8 + colw * i + colw / 2
        item = t + "  " + label
        draw_centered(cv, item, cx, 218, 10, INK, False, "utc")
    cv.hline(8, 225, 1008, NAVY, 1)

    # ---- leads (3) + grids (10)
    for i, s in enumerate(data.STORIES[:3]):
        draw_panel(cv, s, 15 + i * 334, 226, 326, 180, True)
    for i, s in enumerate(data.STORIES[3:8]):
        draw_panel(cv, s, 6 + i * 204, 406, 196, 132, False)
    for i, s in enumerate(data.STORIES[8:13]):
        draw_panel(cv, s, 6 + i * 204, 538, 196, 132, False)

    # ---- bottom band: map + AND ALSO
    draw_text(cv, "WHERE IT HAPPENED — PINS 1–13", 12, 688, 10, INK, True,
              "map")
    draw_map(cv, 12, 692, 332, 180)
    leg1 = "N. America %d · S. America %d · Europe %d · Mid East %d" % (
        regions.get("North America", 0), regions.get("South America", 0),
        regions.get("Europe", 0), regions.get("Middle East", 0))
    leg2 = ("Africa %d · S. Asia %d · E. Asia %d · SE Asia %d · "
            "Oceania %d · World %d" % (
        regions.get("Africa", 0), regions.get("South Asia", 0),
        regions.get("East Asia", 0), regions.get("Southeast Asia", 0),
        regions.get("Oceania", 0), regions.get("World", 0)))
    draw_text(cv, leg1, 12, 884, 8, GREY, False, "map")
    draw_text(cv, leg2, 12, 895, 8, GREY, False, "map")

    draw_text(cv, "AND ALSO — STORIES 14–36", 356, 688, 10, INK, True)
    also = data.STORIES[13:]
    for ci in range(3):
        col = also[ci * 8:(ci + 1) * 8]
        cx = 356 + ci * 223
        for ri, s in enumerate(col):
            y0 = 696 + ri * 25
            head = "%d. %s" % (s["n"], s["headline"])
            head = one_line(head, 11, True, 214)
            draw_text(cv, head, cx, y0 + 12, 11, INK, True, "also")
            src = "%s · %s" % (s["sources"][0], tag_badge(s["tag"]))
            draw_text(cv, src, cx, y0 + 23, 8, GREY, False, "also_src")

    # ---- DATE CHECK strip
    cv.hline(8, 898, 1008, RED, 2)
    draw_text(cv, "DATE CHECK — THESE ARE NOT 3 DECEMBER", 8, 914, 10, RED,
              True, "datecheck")
    ex = "NOT 3 DECEMBER: " + " · ".join(
        "× %s (%s)" % (t, d) for (t, d) in data.DATE_EXCLUDED)
    draw_text(cv, ex, 8, 929, 9, INK, False, "datecheck")
    ny = "NOT YET: " + " · ".join(data.DATE_NOT_YET)
    draw_text(cv, ny, 8, 944, 9, INK, False, "datecheck")
    nt = "NEW TODAY: " + " · ".join(data.DATE_NEW_TODAY)
    draw_text(cv, nt, 8, 959, 9, INK, False, "datecheck")

    # ---- footer
    cv.hline(8, 962, 1008, NAVY, 1)
    draw_text(cv, "HOW SURE: OFFICIAL = government/institution · "
              "CONFIRMED = 2+ sources · REPORTED = 1 source · "
              "CLAIM = one side · SCHEDULED = set for today",
              8, 978, 8, GREY, False, "footer")
    hs = " · ".join("%s %d" % (t, tags.get(t, 0)) for t in
                    ["OFFICIAL", "CONFIRMED", "REPORTED", "SCHEDULED"])
    draw_text(cv, hs + " — every story verified.", 8, 994, 9, INK, True,
              "footer")
    draw_text(cv, "Scenes are original drawings, drawn in code. Every story "
              "here happened or was first reported on Thursday 3 December "
              "2026. Sources are named on each story. Full list in FACTS.md.",
              8, 1010, 9, GREY, False, "footer")

    # sparse deterministic paper fibre (light texture, no noise clutter)
    rng = random.Random(20261203)
    for _ in range(1600):
        x = rng.randrange(W)
        y = rng.randrange(H)
        v = rng.randrange(-8, 9)
        r, g, b = cv.get(x, y)
        cv.set(x, y, (max(0, min(255, r + v)), max(0, min(255, g + v)),
                      max(0, min(255, b + v))))

    # best effort: text-box audit trail (fails silently on read-only /bot)
    try:
        with open(os.path.join(HERE, "text_boxes.json"), "w") as fh:
            json.dump({"boxes": TEXT_BOXES,
                       "pins": PINS,
                       "counts": {"stories": n_stories, "regions": regions,
                                  "fields": sorted(fields),
                                  "sources": sorted(sources), "tags": tags}},
                      fh)
    except OSError:
        pass
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    cv = render()
    blob = png_bytes(cv)
    out = os.path.join(outdir, "entry.png")
    with open(out, "wb") as fh:
        fh.write(blob)
    os.chmod(out, 0o644)
    try:
        with open(os.path.join(HERE, "entry.png"), "wb") as fh:
            fh.write(blob)
    except OSError:
        pass
    print("wrote %s (%d bytes)" % (out, len(blob)))


if __name__ == "__main__":
    main()
