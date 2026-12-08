# Style kits

A style kit is a construction that `scripts/compose.py` builds. You pick the kit and fill its palette roles. You never draw its geometry by hand. **Read [the quality bar](_QUALITY_BAR.md) first**, then the kit you picked, and apply the whole kit to every item in a set.

| Slug | Kinds | Required palette roles | Use when |
|---|---|---|---|
| [`line`](line.md) | glyph, launcher | `glyph` (+ `ground` for launcher) | In-app action icons, tab bars, settings rows. A flat launcher with one bold glyph on a solid ground (utility and productivity apps). |
| [`flat`](flat.md) | badge, launcher | `plate`, `glyph` (+ `ground`) | Category chips, filters, achievements in calm or utility UIs that use flat fills and no shadows. |
| [`keycap`](keycap.md) | badge, launcher | `face`, `edge`, `outline`, `glyph` (+ optional `face_light`, `ground`) | Games and playful apps whose UI uses raised buttons, depth, outlines or top-left light. Rewards, missions, power-ups. |
| [`sticker`](sticker.md) | badge, launcher | `plate`, `glyph` (+ optional `rim`, `shadow`, `ground`) | Social, kids or casual apps with stickers, white die-cut borders and bright plates. Collectibles, reactions, streaks. |

**Launchers:** default to `line` (one glyph or the brand SVG on a full-bleed `ground`). A plate style on a launcher puts a rounded shape inside the OS's rounded mask, an "icon in an icon"; use it only when that plate is already the app's brand mark (for example a keycap game whose logo is a key). Compose warns otherwise.

Shapes (`shape`): `circle`, `squircle` (default), `hexagon`, `shield`. Use one shape per set. Only change the shape between sets when the shape itself carries meaning (for example `shield` for security achievements).

## Picking a kit from evidence

Pick from what the app already renders, not from taste:

| App evidence (traced from active UI) | Kit |
|---|---|
| Icon library with outline/stroke glyphs (`@expo/vector-icons` Feather/Ionicons-outline, Lucide, SF Symbols-like) | `line` for UI icons |
| Buttons with a darker bottom band, an outline stroke, gradients lighter at the top | `keycap` |
| Flat fills, no shadows, rounded chips | `flat` |
| White borders around images or stickers, playful drop shadows, saturated plates | `sticker` |
| The app already ships its own icon set (PNG or SVG) for the needed meanings | **None.** Reuse the app's set; compose only the meanings it lacks |

When the user names a kit or describes one ("giống nút bấm 3D", "phẳng", "sticker"), that request overrides the evidence table. Record it as `requested` evidence.

Palette roles must come from active theme values with `path:line` evidence. Do not invent hues. When a role has no source value, derive it from a sourced one (darker or lighter step of the same hue) and record that as `inferred`.
