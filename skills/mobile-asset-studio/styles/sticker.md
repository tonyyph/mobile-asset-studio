# Kit: sticker

> Read [the quality bar](_QUALITY_BAR.md) first.

A die-cut sticker: a bright plate, a thick rim (white by default), and a crisp offset shadow with no blur.

## Construction (owned by compose.py)

- 512 artboard. The plate is 76% of the artboard. The rim is 7% of the plate on every side. The shadow is the rim shape offset 5% down, `shadow` color at 22% opacity.
- The glyph box is 56–58% of the plate, or 52% for hexagon and shield.
- **Weight:** default 2.25; allowed 1.25–3.

## Rules

- `rim` defaults to `#FFFFFF`. On white app surfaces the rim alone disappears and only the shadow separates the sticker. Compose warns about this. If the app is mostly white, set `rim` to the app's ink, or pick `flat`.
- Plates can vary by item only when color already carries meaning in the app (for example category colors). Cite the mapping. Otherwise use one plate per set.
