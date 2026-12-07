# Design brief that drives generation

Fill the `Inferences and direction` section of the pack's `design-brief.md` with the fields below. Keep each field to one or two lines. Cite a short repo-relative path for every consequential choice, such as a palette role, shape language or a reused mark. Mark choices that have no evidence as `inferred` or `requested`.

| Field | Decide | Example wording |
|---|---|---|
| Product purpose | What the app helps someone do, in one sentence from UI copy or config | "Daily plant-care habit, gentle tone (`App.tsx:11-12`)" |
| Motif | One recognizable product-specific object or sign, not a generic category symbol | "a single sprout from a seed", not "a leaf" |
| Shape language | Corners, curvature, stroke vs. solid, symmetry | "soft, radius-led; matches card radius 24 (`src/theme.ts:6`)" |
| Optical weight | How heavy the mark is relative to its tile, and how thick the strokes are at the smallest size | "solid mass ≈ 55–60% of tile; no hairlines" |
| Palette roles | Background, primary mark, accent, optional shadow tone, each with a source line | "ground #F5F0E5, mark #173C32, accent #D6814E" |
| Edge treatment | Crisp, softened, outlined, or inset | "crisp vector edges, no outline" |
| Material | Flat, paper, matte, enamel, glass, metal | "flat matte; no gloss" |
| Light direction | Fixed for the family, or none for flat art | "none (flat); illustrations: soft top-left" |
| Depth | Flat, one shadow layer, or modeled 3D | "one soft contact shadow max" |
| Negative space | Margin and whether counter-shapes carry meaning | "≥ 18% clear margin; seed counter-shape readable" |
| Family invariants | Rules every sibling must keep | "same accent, same stroke 2px@24, same margin" |
| Departure | What the user asked to change from the current brand, and what stays | see below |

## Departures and fidelity

- **Restate the request as a change list.** For example: "requested: brighter, more playful" becomes "raise accent saturation; round the corners further; keep the forest ink and the sprout motif." Things the user did not ask to change stay as they are.
- **"Keep the logo" / supplied logo / fidelity brief:** treat the logo geometry as fixed. Copy the source into `sources/`, trace or rebuild it as vectors without redrawing it, and allow only spacing, scale, background and platform simplification. Note any simplification as a deviation that needs approval.
- **"New look" without a logo:** you can propose a new motif, but it must still reflect product purpose and the active UI palette unless the user rejects that palette.
- If the departure would replace the core identity (motif, dominant color or silhouette), say so in the brief before generating anything.

## Production plan

After the fields, list each requested family × platform with: master type (vector/raster), production method (see art direction), background policy, intended display size and which invariants apply. Families that were not requested do not appear.
