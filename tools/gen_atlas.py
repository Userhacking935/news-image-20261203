#!/usr/bin/env python3
"""Generate a binary glyph atlas (GLYF1) from a system serif font.

Runs on the builder's machine only (uses PIL); the atlas .bin files it
writes are shipped in the repo and read at grade time by main.py, which
is pure stdlib. Glyphs are rasterized at 72pt with 2px padding on all
four sides, so no capital is ever clipped at the top or bottom.

Atlas layout (all little-endian):
  header: magic b"GLYF1", u8 version=1, u16 count, u16 atlas_w,
          u16 atlas_h, u16 pt_size, u16 ascent, u16 descent
  per glyph: u32 codepoint, f32 advance, i16 dx, i16 dy,
             u16 w, u16 h, u16 x, u16 y
  then atlas_w * atlas_h raw grayscale bytes (row-major).

Stamp math (renderer side): with scale = size_pt / 72,
  bitmap_left = pen_x + dx * scale
  bitmap_top  = baseline_y - ascent * scale + dy * scale
where dx/dy are the 72pt offsets from the pen position / ascender line
to the padded bitmap's top-left corner.
"""
import os
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

PT = 72
PAD = 2
ATLAS_W = 1024

CHARS = list(range(32, 127)) + [0xB7, 0x2013, 0x2014, 0xD7, 0x2026]


def build(font_path, out_path):
    font = ImageFont.truetype(font_path, PT)
    ascent, descent = font.getmetrics()
    glyphs = []
    for cp in CHARS:
        ch = chr(cp)
        if ch == " ":
            adv = font.getlength(ch)
            glyphs.append((cp, adv, 0, 0, 0, 0, 0, 0))
            continue
        # Render the glyph alone on a temp canvas, anchor left-ascender.
        tmp = Image.new("L", (PT * 2, ascent + descent + PT), 0)
        d = ImageDraw.Draw(tmp)
        d.text((0, 0), ch, font=font, fill=255, anchor="la")
        bbox = tmp.getbbox()
        if bbox is None:
            glyphs.append((cp, font.getlength(ch), 0, 0, 0, 0, 0, 0))
            continue
        left, top, right, bottom = bbox
        x0 = max(0, left - PAD)
        y0 = max(0, top - PAD)
        x1 = min(tmp.width, right + PAD)
        y1 = min(tmp.height, bottom + PAD)
        bmp = tmp.crop((x0, y0, x1, y1))
        glyphs.append(
            (cp, font.getlength(ch), x0, y0, bmp.width, bmp.height, 0, 0, bmp)
        )
    # Pack rows.
    atlas_h = 0
    packed = []
    x = 0
    y = 0
    row_h = 0
    for g in glyphs:
        if len(g) == 9:
            cp, adv, dx, dy, w, h, _, _, bmp = g
        else:
            cp, adv, dx, dy, w, h, _, _ = g
            bmp = None
        if w == 0:
            packed.append((cp, adv, dx, dy, 0, 0, 0, 0))
            continue
        if x + w > ATLAS_W:
            y += row_h
            x = 0
            row_h = 0
        packed.append((cp, adv, dx, dy, w, h, x, y, bmp))
        x += w
        row_h = max(row_h, h)
    atlas_h = y + row_h
    atlas = Image.new("L", (ATLAS_W, atlas_h), 0)
    for g in packed:
        if len(g) == 9:
            _, _, _, _, _, _, gx, gy, bmp = g
            atlas.paste(bmp, (gx, gy))
    header = struct.pack(
        "<5sBHHHHHH", b"GLYF1", 1, len(packed), ATLAS_W, atlas_h, PT, ascent, descent
    )
    body = b"".join(
        struct.pack("<IfhhhhHH", cp, adv, dx, dy, w, h, gx, gy)
        for (cp, adv, dx, dy, w, h, gx, gy, *_) in packed
    )
    with open(out_path, "wb") as fh:
        fh.write(header)
        fh.write(body)
        fh.write(atlas.tobytes())
    print(f"{out_path}: {len(packed)} glyphs, {ATLAS_W}x{atlas_h}, "
          f"{os.path.getsize(out_path)} bytes")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    serif = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
    serif_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
    build(serif, os.path.join(root, "atlas_regular.bin"))
    build(serif_bold, os.path.join(root, "atlas_bold.bin"))
