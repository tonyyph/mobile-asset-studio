# Kit: keycap

> Read [the quality bar](_QUALITY_BAR.md) first.

A raised key: a darker slab under a gradient face, one outline, a top shine, and the glyph pressed into the face. Light comes from the top.

## Construction (owned by compose.py)

- 512 artboard. The face is 80% of the artboard. The slab depth is 7.5% of the face. The outline is 2.8% of the face, drawn around both slab and face.
- The face gradient runs top to bottom, `face_light` → `face`. When `face_light` is missing, it is `face` mixed 35% toward white.
- The shine is a white pill at 38% opacity, 72% × 9% of the face, 6% from the top, clipped to the face.
- The glyph box is plate fill minus 2% (about 54% of the face for a squircle), centered on the face, not on the slab.
- **Weight:** default 2.25; allowed 1.25–3.

## Rules

- Map the roles from the app's own raised buttons:
  - `face` and `face_light`: the button gradient's stops.
  - `edge`: the button's darker bottom band or shadow color.
  - `outline`: the app's outline or ink stroke.
  - `glyph`: the button's label ink.
  Cite each one.
- One face color per set. Rarity or tier changes `face`, `face_light` and `edge` together, as a step the app already uses (for example a gold vs. a silver button), never a new hue per item.
- Best at 40–72 px display. Below 36 px the slab and shine become noise: use `flat` there.
