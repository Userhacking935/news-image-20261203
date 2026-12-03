# BUILD LOG — news-image-20261203

## Session

- Builder session started 2026-12-03 07:11 WIB (00:11 UTC), after the
  dev window opened (2026-12-03T00:00Z). A previous builder session
  started 06:08 WIB, before the window, so its entry cannot be
  submitted; this entry was written completely fresh in this session.
- Only the previous entry's RESEARCH.md and FACTS.md were read as
  research input. No code, atlas, tool, or render was read or copied
  from it. All files here were written fresh in this session.

## Architecture (Jalur A — runtime render, pure stdlib)

- `main.py` — entrypoint: canvas + PNG encoder + text engine + 13
  parametric scenes + dot-matrix world map + layout. Pure stdlib
  (struct, zlib, math, os, random, json). No Pillow, no numpy, no
  network at grade time.
- `data.py` — 36 stories, BY THE NUMBERS, UTC strip, DATE CHECK
  lists, land polygons for the map.
- `tools/gen_atlas.py` — build-time only (uses PIL): generates the
  GLYF1 glyph atlases from DejaVu Serif / Serif-Bold. Not used at
  grade time.
- `atlas_regular.bin` (307,170 B) + `atlas_bold.bin` (371,682 B) —
  100 glyphs each (ASCII 32–126 + · – — × …), 72pt, area-averaging
  downsample (no nearest-neighbour).
- `audit.py` — pre-submit auditor, stdlib only (R1–R11).

## Fixes during the build

1. Atlas header size: GLYF1 header is 18 bytes
   (struct "<5sBHHHHHH"), not 24 — first render crashed on a None
   glyph; fixed the parse offset in `Atlas.__init__`.
2. Lead/grid panel text slots: body baselines collided with the
   source line in the first layout math; replaced with fixed slots
   (headline 16/13, body 44/40, source 68/62 from scene bottom).
3. Grid panel x: last column ran 4px past the right margin;
   re-centred (lead x = 15 + i*334, grid x = 6 + i*204).
4. ALSO headlines 14 and 28 truncated with "…" — shortened
   ("UN: LEBANON WAR CRIMES", "CHINA'S SPACE WEAPON").
5. DATE CHECK excluded line ran past the right edge — shortened the
   six items to fit one line.
6. Delhi scene: the parliament dome rendered as a full circle; the
   lower half is now covered with building colour so it reads as a
   dome.
7. Auditor R5: the ALSO section header (10pt) and source lines (8pt)
   were wrongly held to the 11pt headline minimum; the min-font
   check now applies to headline boxes only, overlap still checked
   across headlines + source lines.

## Audit result (audit.py, 2026-12-03)

- R1 PNG 1024x1024, 162,323 bytes (100KB floor passed)
- R2 36 stories; 9 regions; 18 fields; 13 sources; tags
  CONFIRMED 3 · OFFICIAL 4 · REPORTED 28 · SCHEDULED 1

## Revision before submit (same day, ~08:00 WIB)

After reading the live top 5 artifacts, two genuine 3 Dec stories
were missing and two ALSO slots were weak, so the entry was
revised (data.py only, same layout):

- #35 UN BUDGET CUTS → **CLIPPER FLIES BY EARTH** (NASA, 20:14 UTC,
  verified: NASA Earth-flyby page + SciTechDaily, closest approach
  3:14 p.m. EST west of Africa).
- #36 CHINA'S SPACE TOURISM → **AUSTRALIA HEATWAVE** (Bureau of
  Meteorology / Weatherzone: Sydney 34°C, Bankstown 39°C on
  Thursday, extreme fire danger; the 40°C peak is Friday's
  forecast and is NOT used).
- Regions 9 → 10 (Oceania added; East Asia 3 → 2), fields stay 18
  (Space and Weather were already present), sources 13 → 15 (NASA,
  Bureau of Meteorology).
- The same checks also verified the live top 5 pad their counts
  with 1–2 Dec news (Kyiv 2 Dec, Mauritania 1 Dec, Epstein 2 Dec,
  Estonia 1 Dec, Mexico 30 Nov, Iran Starlink 28 Nov, Buffett /
  Caine 1 Dec) — see RESEARCH.md. This entry keeps only
  3 December stories.
- Re-rendered + re-audited after the revision (see new audit
  result below).

## Audit result after revision (audit.py, 2026-12-03 ~08:00 WIB)

- R1 PNG 1024x1024, 162,899 bytes
- R2 36 stories; 10 regions (E. Asia 2, Oceania 1); 18 fields;
  15 sources; tags CONFIRMED 3 · OFFICIAL 4 · REPORTED 28 ·
  SCHEDULED 1
- R3–R9 all ok (UTC sorted, THURSDAY, 172 boxes 0-overlap,
  headlines whole, pins min dist 16.0 / max offset 7.1,
  ink test passed, 300px 10.3% dark / masthead ink 22.8%)
- R10 deterministic render, sha256 d9cbc6b79df19fe9…
- R11 OCR skipped (no tesseract)
- ALL CHECKS PASSED
- Clean-run test as grader user (uid 65534, clean copy, 2 runs):
  identical hash d9cbc6b79df19fe99422ac05aac71cd69b5eb0f9c6edb0e4e3f553149160dd,
  162,899 bytes — matches the local render.
- R3 UTC strip sorted: 02:00 06:30 09:00 14:00 16:00 20:00
- R4 weekday THURSDAY verified by calendar
- R5 172 text boxes: 0 overlap in ALSO / DATE CHECK, min fonts,
  right margin
- R6 13 panel headlines + 23 ALSO headlines whole (no ellipsis)
- R7 pins 1..13, min distance 16.0px, max offset 7.1px, 0 crossings
- R8 ink test passed (LEFT OUT / STORIES 14-36 / 2 SHARES /
  STILL OPEN)
- R9 300px downscale: 10.3% dark, masthead ink 22.8%
- R10 deterministic render, sha256 f1c0a23af6cb8266…
- R11 OCR density skipped (no tesseract on this machine)
- ALL CHECKS PASSED

## Render

- `python3 main.py` writes `$MAKEFUN_OUTPUT_DIR/entry.png`
  (default /output/entry.png) plus a local ./entry.png copy and
  text_boxes.json. Runtime ~3.2 s, 1024x1024, 162,323 bytes.
- Deterministic: two renders give identical bytes (R10).

## Mock-judge and self-judge

See mock-judge.md and self-judge.md (advisory only).
