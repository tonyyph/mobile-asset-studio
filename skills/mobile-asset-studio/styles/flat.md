# Kit: flat

> Read [the quality bar](_QUALITY_BAR.md) first.

A solid plate with a stroke glyph on it. No light, no depth, no outline.

## Construction (owned by compose.py)

- 512 artboard. The plate is 88% of the artboard, centered. The glyph box is 56–58% of the plate, or 52% for hexagon and shield. Shield glyphs sit 4% higher.
- **Weight:** default 2.25; allowed 1.25–3.

## Rules

- `plate` comes from the app's accent or chip color. `glyph` is its on-color (white, or the app's ink).
- Tiers (bronze, silver, gold) are separate sets that share the shape and glyphs and change only `plate`. Every tier still passes contrast.
- Do not mix flat badges with keycap buttons in the same UI. If the UI has depth, use `keycap`.
