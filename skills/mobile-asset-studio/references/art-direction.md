# Choosing and executing an art direction

## Choose

- **Clear brief:** choose one direction that fits the brief and the active UI. State it in one sentence in the design brief and continue. Do not present a menu of styles out of habit.
- **Offer alternatives only** when the user asks for options, or when two plausible directions would change the core identity (different motif, dominant color or silhouette). In that case give two at most, each with the evidence for it and what it would change. Ask one question and wait for the answer.
- Write a rejected direction in the brief as one line, e.g. "rejected: neon cyan, from unused `legacyTokens.ts`". This stops later siblings from drifting toward it.

## Production methods

Choose one method per master and record it in the manifest notes and brief. These methods are not interchangeable.

**UI icons, badges and launcher marks always use `studio.py compose`** ([spec format](spec.md)): Lucide glyphs, or the app's own SVG/PNG icons and brand SVG, inside a style kit. Do not hand-write SVG for them. The two vector rows below apply only to what the composer cannot express: custom organic marks with no library glyph, characters, and illustration scenes.

| Method | Use when | Output |
|---|---|---|
| **Composer** (`studio.py compose`) | UI icons, badges, rewards, launcher marks, including ones built from the app's own icons or brand SVG | Generated SVG/PNG master plus spec provenance |
| **Deterministic vector construction** (scripted geometry) | Illustration scenes and logo rebuilds that need exact grids or repeated geometry the composer cannot express | Editable SVG master in `sources/` |
| **Hand-drawn geometry** (paths authored point by point, by a person or by the agent in a vector editor or SVG) | Organic marks that must stay crisp and editable: sprouts, characters, custom glyphs | Editable vector master |
| **Image generation** (a provider or tool available in the current host) | Rich illustration, material, lighting, game key art, scenes | Raster master plus the prompt/provenance in `sources/` |

Generated rasters are not vectors. Do not auto-trace them and call the result a logo rebuild. If a generated concept has to become an icon, rebuild it with one of the vector methods and keep the generated image as reference. Check that a tool is actually available before you plan around it. If it is not, block the affected assets as the workflow describes.

## Execute a family

1. **Representative master first.** Make the single item that is hardest to get right: the launcher mark for an icon set, the most complex object in an illustration set, the glyph with the most detail in a UI set.
2. **Inspect it** following the review guidance. Fix it before making anything else.
3. **Write down the carry-forward traits** from the approved master as concrete values: stroke width, corner radius, margin %, camera angle, light direction, shadow offset/opacity, palette hexes per role, texture amount. Put them in the brief's family invariants.
4. **Make the siblings** against those values. Reuse construction (shared SVG symbols, base shapes, the same generation settings and reference image) wherever the method allows.
5. **Review the siblings side by side.** Fix any sibling that breaks an invariant; do not loosen the invariant to fit it.
