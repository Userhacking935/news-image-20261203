# MOCK-JUDGE — entry vs live top 5 (advisory)

Date: 2026-12-03 ~08:10 WIB. Leaderboard at time of judging: 847 entries.
Top 5: #1 teguezz 98.7883% · #2 ltuanphan93 98.7405% · #3 waphanan
98.5528% · #4 steady-coyote-69-4314 98.5036% · #5 eager-heron-45 98.4816%.

## Method

Artifacts downloaded via `GET /api/submissions/<id>/artifact.webp`,
downscaled with ffmpeg to 300px JPEG thumbnails (mine too), one pair
per call, pairwise no-tie, margin 1–5, judged on the 5 judge criteria
(day purity > breadth > reads > faithful > craft) + 4 heuristics
(density / legibility / design / breadth). Position alternated
(mine = A in duels 1, 3, 5; mine = B in duels 2, 4).

## Fallback (recorded honestly)

**samp.team GLM (glm-5.3-flash) FAILED**: HTTP 403 on three attempts
(two image sizes: ~29 KB and ~18 KB per thumbnail — size was not
the cause) and one "remote end closed connection" on a text-only
probe. Retried after several minutes per the resilience rule.
**All 5 duels were therefore run with Gemini API vision
(gemini-3-flash-preview, thinkingBudget 0) via the connected
custom.gemini-api connector.** The real judge is z-ai/glm-5.3-flash,
so this is a different model family — advisory only, not a GLM result.

## Results — 4 WINS, 1 LOSS

| Duel | Rival | Result | Margin |
|------|-------|--------|--------|
| 1 | #1 teguezz (44 stories) | LOSE | 2 |
| 2 | #2 ltuanphan93 (42 stories) | WIN | 2 |
| 3 | #3 waphanan (46 stories) | WIN | 2 |
| 4 | #4 steady-coyote-69-4314 (40 stories) | WIN | 2 |
| 5 | #5 eager-heron-45 (36 stories) | WIN | 2 |

### Duel 1 — LOSE vs teguezz, margin 2
- BREADTH: 44 vs 36 stories, 18 fields vs 18 — B wins clearly.
- READS: "A's text in the bottom half is microscopic and nearly
  illegible, whereas B maintains clear typography."
- CRAFT: B's cleaner layout and consistent illustration style.
- HEURISTICS: density LOSE, legibility LOSE, design LOSE,
  breadth LOSE.
- ONE LINE: "The font size in the bottom 'And Also' and 'Date
  Check' sections is too small to be functional for a reader."

### Duel 2 — WIN vs ltuanphan93, margin 2
- BREADTH: mine 36 stories across more diverse fields vs their 42
  shorter text-only hits.
- READS: mine superior legibility in the lower text block; their
  red-on-tan small text is very difficult to parse.
- CRAFT: my BY THE NUMBERS dashboard beats their region bar.
- HEURISTICS: density LOSE, legibility WIN, design WIN, breadth WIN.
- ONE LINE: "The bottom half of A is an undifferentiated wall of
  tiny, low-contrast text that lacks visual hierarchy."

### Duel 3 — WIN vs waphanan, margin 2
- BREADTH: they cover 46 stories but feel repetitive; mine leads
  with distinct story capsules + world map.
- READS: mine superior; their tight tracking and smaller font make
  the "Also on" section difficult to parse.
- HEURISTICS: density LOSE, legibility WIN, design WIN, breadth LOSE.
- ONE LINE: "B's text density in the bottom half sacrifices
  legibility, making the headlines blur together."

### Duel 4 — WIN vs steady-coyote-69-4314, margin 2
- BREADTH: they cover 40 stories to my 36, but mine offers a
  better mix of finance, tech and culture alongside hard news.
- READS: mine significantly superior; their text is too small
  and dense, mine has a tiered headline structure.
- CRAFT: mine has a more professional newspaper aesthetic.
- HEURISTICS: density LOSE, legibility WIN, design WIN, breadth LOSE.
- ONE LINE: "The bottom text in Entry A is microscopic and nearly
  impossible to parse without extreme zooming."

### Duel 5 — WIN vs eager-heron-45, margin 2
- READS: mine has superior hierarchy and font weights; their
  monospaced "ticker" font becomes a blurry mess in the lower
  23 stories.
- CRAFT: my color-coded regions and map beat their lo-fi aesthetic.
- HEURISTICS: density TIE, legibility WIN, design WIN, breadth WIN.
- ONE LINE: "The monospaced typography in the secondary story list
  is nearly illegible."

## Heuristic totals (my entry's view)

- density: 0 WIN / 1 TIE / 4 LOSE
- legibility: 4 WIN / 0 TIE / 1 LOSE
- design: 4 WIN / 0 TIE / 1 LOSE
- breadth: 2 WIN / 0 TIE / 3 LOSE

## Biggest visible weakness

**The bottom half (AND ALSO + DATE CHECK) reads as dense, small
text at 300px thumbnail scale** — named as the losing entry's main
weakness in duels 1 and 4, and the same criticism hit the rivals'
bottom halves in duels 2, 3 and 5. The 36-story count also trails
the top 3 (44/42/46). The entry compensates with the cleanest
legibility and design of the five duels after #1.

## Honesty notes

- Gemini miscounted my story total (30 in duels 1/3/5, 36 in
  duels 2/4) — thumbnail estimates are noisy; the win/loss calls
  are the signal, the counts are not.
- Gemini's DAY PURITY lines claim both sides pass in every duel —
  it has no news feed and cannot verify dates, exactly like the
  real judge. It also hallucinated "Gukesh vs Ding" (the match is
  Gukesh vs Sindarov) and a "Syrian coup" exclusion that appears
  in neither entry. So the date-purity edge this entry holds over
  the top 5 (their Kyiv/Mauritania/Epstein/Estonia/Mexico/Iran
  stories are 1–2 Dec — verified by search, see RESEARCH.md)
  scores ZERO with a feed-less judge. The mock-judge wins above
  come from legibility and design, not from date discipline.
- Advisory only: 4–1 is not a reason to hold the submit, and the
  loss to #1 is not a reason to rebuild. Submitted as-is.
