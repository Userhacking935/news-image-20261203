#!/usr/bin/env python3
"""Pre-submit auditor for the news-image-20261203 entry (stdlib only).

Reads entry.png + text_boxes.json produced by main.py and fails loudly
(exit 1 + rule name) on any violation. Run from the entry directory:
    python3 audit.py
Checks (standard points 11/12/26/27/32/33/44 + grader skill):
  R1  output is a whole PNG, 1024x1024, 100KB <= size <= 1MiB
  R2  36 stories numbered 1..36; regions/fields/sources/tags reconcile
  R3  UTC strip sorted ascending, HH:MM format
  R4  weekday masthead is THURSDAY (2026-12-03 verified by calendar)
  R5  0 text-box overlap in ALSO and DATE CHECK (1px tolerance);
      min font ALSO 11 / DATE CHECK 9; no box past x=1008
  R6  all 13 panel headlines render whole (no ellipsis truncation)
  R7  pin geometry: min badge distance >= 14, max offset <= 40,
      no leader-line crossings, pins numbered 1..13 once each
  R8  ink test: strings LEFT OUT / STORIES 14-36 / 2 SHARES /
      STILL OPEN render with no clipped ink at 9/10/11pt
  R9  downscale 300px: light palette (dark fraction < 40%) and
      masthead still carries ink (> 4% of its pixels)
  R10 determinism: two render() calls give identical bytes
  R11 OCR density: skipped here (no tesseract on this machine);
      the text-box audit above is the programmatic substitute.
"""
import json
import math
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import data  # noqa: E402
import main as entry  # noqa: E402

FAILURES = []


def fail(rule, msg):
    FAILURES.append((rule, msg))
    print("FAIL %s: %s" % (rule, msg))


def ok(rule, msg):
    print("ok   %s: %s" % (rule, msg))


def decode_png(path):
    with open(path, "rb") as fh:
        raw = fh.read()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    idat = b""
    w = h = None
    while pos < len(raw):
        ln, tag = struct.unpack_from(">I4s", raw, pos)
        payload = raw[pos + 8:pos + 8 + ln]
        if tag == b"IHDR":
            w, h, depth, ctype = struct.unpack_from(">IIBB", payload, 0)
            assert depth == 8 and ctype == 2, "need 8-bit RGB PNG"
        elif tag == b"IDAT":
            idat += payload
        elif tag == b"IEND":
            break
        pos += 12 + ln
    px = zlib.decompress(idat)
    stride = w * 3
    rows = []
    prev = bytearray(stride)
    p = 0
    for _ in range(h):
        f = px[p]
        p += 1
        row = bytearray(px[p:p + stride])
        p += stride
        if f == 0:
            pass
        elif f == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        else:
            raise AssertionError("unsupported PNG filter %d" % f)
        rows.append(bytes(row))
        prev = row
    return w, h, rows


def main():
    # ---- R1: file
    out = os.path.join(HERE, "entry.png")
    if not os.path.exists(out):
        fail("R1", "entry.png missing - run main.py first")
        return 1
    size = os.path.getsize(out)
    w, h, rows = decode_png(out)
    if (w, h) != (1024, 1024):
        fail("R1", "dimensions %dx%d, want 1024x1024" % (w, h))
    elif not (100 * 1024 <= size <= 1024 * 1024):
        fail("R1", "size %d bytes outside 100KB..1MiB" % size)
    else:
        ok("R1", "PNG 1024x1024, %d bytes" % size)

    # ---- R2: counts
    stories = data.STORIES
    if len(stories) != 36 or [s["n"] for s in stories] != list(range(1, 37)):
        fail("R2", "stories not 1..36")
    else:
        regions, fields, sources, tags = entry.counts()
        if sum(regions.values()) != 36:
            fail("R2", "regions sum %d != 36" % sum(regions.values()))
        elif not (15 <= len(fields) <= 20):
            fail("R2", "%d fields, want 15..20" % len(fields))
        elif sum(tags.values()) != 36:
            fail("R2", "tags sum %d != 36" % sum(tags.values()))
        else:
            ok("R2", "36 stories; %d regions %s; %d fields; %d sources; "
               "tags %s" % (len(regions), dict(regions), len(fields),
                            len(sources), dict(tags)))

    # ---- R3: UTC strip sorted
    times = [t for (t, _) in data.UTC_STRIP]
    mins = [int(t[:2]) * 60 + int(t[3:]) for t in times]
    if mins != sorted(mins) or len(times) != 6:
        fail("R3", "UTC strip not sorted/6 items: %s" % times)
    else:
        ok("R3", "UTC strip sorted: %s" % " ".join(times))

    # ---- R4: weekday
    import datetime
    if datetime.date(2026, 12, 3).strftime("%A").upper() != "THURSDAY":
        fail("R4", "2026-12-03 is not Thursday?!")
    elif "THURSDAY 3 DECEMBER 2026" not in data.EDITION:
        fail("R4", "masthead date wrong: %s" % data.EDITION)
    else:
        ok("R4", "weekday THURSDAY verified by calendar")

    # ---- R5: text boxes
    with open(os.path.join(HERE, "text_boxes.json")) as fh:
        tb = json.load(fh)
    boxes = tb["boxes"]
    r5_fail0 = len(FAILURES)
    # overlap: ALSO headlines + ALSO source lines share the same grid
    also_all = [b for b in boxes if b[5] in ("also", "also_src")]
    for i in range(len(also_all)):
        for j in range(i + 1, len(also_all)):
            a, c = also_all[i], also_all[j]
            ox = min(a[2], c[2]) - max(a[0], c[0])
            oy = min(a[3], c[3]) - max(a[1], c[1])
            if ox > 1 and oy > 1:
                fail("R5", "also overlap %s vs %s" % (a, c))
    for b in [b for b in boxes if b[5] == "also"]:
        if b[4] < 11:
            fail("R5", "also headline font %s < 11: %s" % (b[4], b))
        if b[2] > 1008:
            fail("R5", "also box past right margin x1=%d" % b[2])
    dc = [b for b in boxes if b[5] == "datecheck"]
    for b in dc:
        if b[4] < 9:
            fail("R5", "datecheck font %s < 9: %s" % (b[4], b))
        if b[2] > 1008:
            fail("R5", "datecheck box past right margin x1=%d" % b[2])
    for i in range(len(dc)):
        for j in range(i + 1, len(dc)):
            a, c = dc[i], dc[j]
            ox = min(a[2], c[2]) - max(a[0], c[0])
            oy = min(a[3], c[3]) - max(a[1], c[1])
            if ox > 1 and oy > 1:
                fail("R5", "datecheck overlap %s vs %s" % (a, c))
    # every box inside the page
    for b in boxes:
        if b[0] < 0 or b[1] < 0 or b[2] > 1024 or b[3] > 1024:
            fail("R5", "box outside page: %s" % (b,))
    if len(FAILURES) == r5_fail0:
        ok("R5", "%d text boxes checked (also/datecheck 0-overlap, "
           "min fonts, right margin)" % len(boxes))

    # ---- R6: headlines whole
    for s in stories[:13]:
        lead = s["n"] <= 3
        hs = 13 if lead else 11
        hw = 326 - 16 if lead else 196 - 16
        lines = entry.fit_lines(s["headline"], hs, True, hw, 2)
        if any("…" in ln for ln in lines):
            fail("R6", "headline #%d truncated: %s" % (s["n"], lines))
    for s in stories[13:]:
        ln = entry.one_line("%d. %s" % (s["n"], s["headline"]), 11, True, 214)
        if "…" in ln:
            fail("R6", "ALSO #%d truncated: %s" % (s["n"], ln))
    else:
        ok("R6", "13 panel headlines + 23 ALSO headlines whole")

    # ---- R7: pin geometry
    pins = tb["pins"]
    nums = sorted(p[0] for p in pins)
    if nums != list(range(1, 14)):
        fail("R7", "pins not 1..13: %s" % nums)
    else:
        mind = 1e9
        maxoff = 0
        for i in range(len(pins)):
            for j in range(i + 1, len(pins)):
                d = math.hypot(pins[i][3] - pins[j][3],
                               pins[i][4] - pins[j][4])
                mind = min(mind, d)
        for p in pins:
            maxoff = max(maxoff, math.hypot(p[3] - p[1], p[4] - p[2]))

        def seg_int(a, b, c, d):
            def o(p, q, r):
                v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
                return 0 if v == 0 else (1 if v > 0 else -1)
            return (o(a, b, c) * o(a, b, d) < 0
                    and o(c, d, a) * o(c, d, b) < 0)

        leaders = [((p[1], p[2]), (p[3], p[4])) for p in pins
                   if math.hypot(p[3] - p[1], p[4] - p[2]) > 4]
        cross = 0
        for i in range(len(leaders)):
            for j in range(i + 1, len(leaders)):
                if seg_int(leaders[i][0], leaders[i][1],
                           leaders[j][0], leaders[j][1]):
                    cross += 1
        if mind < 14:
            fail("R7", "min pin distance %.1f < 14" % mind)
        elif maxoff > 40:
            fail("R7", "max pin offset %.1f > 40" % maxoff)
        elif cross:
            fail("R7", "%d leader-line crossings" % cross)
        else:
            ok("R7", "pins 1..13, min dist %.1f, max offset %.1f, "
               "0 crossings" % (mind, maxoff))

    # ---- R8: ink test (4 strings at smallest sizes)
    cv = entry.Canvas(600, 60, (244, 239, 230))
    tests = [("LEFT OUT", 11), ("STORIES 14-36", 10),
             ("2 SHARES", 9), ("STILL OPEN", 9)]
    clipped = []
    for (t, sz) in tests:
        test_cv = entry.Canvas(600, 40, (244, 239, 230))
        entry.draw_text(test_cv, t, 4, 30, sz, (20, 20, 20), True)
        # ink must not touch the top or bottom row of the test strip
        top_ink = any(test_cv.px[i] < 200 for i in range(0, 600 * 3, 3))
        # check first and last pixel rows for ink
        row0 = any(test_cv.px[i] < 200
                   for i in range(0, 600 * 3, 3))
        row_last = any(test_cv.px[(39 * 600 + x) * 3] < 200
                       for x in range(600))
        # simpler: measure ink bounding box rows
        ink_rows = [y for y in range(40)
                    if any(test_cv.px[(y * 600 + x) * 3] < 200
                           for x in range(600))]
        if ink_rows and (ink_rows[0] <= 0 or ink_rows[-1] >= 39):
            clipped.append(t)
    if clipped:
        fail("R8", "ink clipped at strip edge: %s" % clipped)
    else:
        ok("R8", "ink test passed for %s" %
           ", ".join(t for (t, _) in tests))

    # ---- R9: downscale 300px lightness
    sw, sh = 300, 300
    dark = 0
    total = sw * sh
    mast_ink = 0
    mast_total = 0
    for ty in range(sh):
        for tx in range(sw):
            sr = 0
            sg = 0
            sb = 0
            cnt = 0
            for sy in range(ty * h // sh, (ty + 1) * h // sh or 1):
                row = rows[sy]
                for sx in range(tx * w // sw, (tx + 1) * w // sw or 1):
                    i = sx * 3
                    sr += row[i]
                    sg += row[i + 1]
                    sb += row[i + 2]
                    cnt += 1
            lum = (sr + sg + sb) / (3 * max(1, cnt))
            if lum < 128:
                dark += 1
            if ty < 42:  # masthead band at 300px
                mast_total += 1
                if lum < 128:
                    mast_ink += 1
    dark_frac = dark / total
    mast_frac = mast_ink / max(1, mast_total)
    if dark_frac > 0.40:
        fail("R9", "300px downscale %.1f%% dark (want < 40%%)" % (dark_frac * 100))
    elif mast_frac < 0.04:
        fail("R9", "masthead ink %.1f%% at 300px (want > 4%%)" % (mast_frac * 100))
    else:
        ok("R9", "300px: %.1f%% dark, masthead ink %.1f%%" %
           (dark_frac * 100, mast_frac * 100))

    # ---- R10: determinism (two in-process renders)
    b1 = entry.png_bytes(entry.render())
    b2 = entry.png_bytes(entry.render())
    import hashlib
    h1 = hashlib.sha256(b1).hexdigest()
    h2 = hashlib.sha256(b2).hexdigest()
    if h1 != h2:
        fail("R10", "renders differ: %s vs %s" % (h1[:12], h2[:12]))
    else:
        ok("R10", "deterministic render sha256 %s" % h1[:16])

    print("R11: OCR density check SKIPPED (no tesseract on this machine)")
    if FAILURES:
        print("\n%d FAILURES" % len(FAILURES))
        return 1
    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
