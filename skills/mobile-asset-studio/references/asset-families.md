# Production rules by asset family

Every family inherits the brief's invariants. The rules below add constraints specific to each family. Derive exact pixel sizes, masks and safe zones from the selected platform configuration or current platform documentation (see the export contract), not from this file.

## Launcher icon (`app-icon`)

- **One dominant silhouette.** The motif must be recognizable from its outline alone. Allow at most one secondary element, and only if it reinforces the motif. Do not put wordmarks or app names in the icon unless the existing brand already does.
- **Hierarchy.** Order is ground → mark → one accent. If removing the accent destroys recognition, the mark is too weak.
- **Optical centering.** Center by visual mass, not by bounding box. Triangles, sprouts and arrows usually sit slightly below or toward their heavy side. Keep the mark inside the most restrictive mask that will be applied (rounded square, circle, adaptive-icon safe zone).
- **Small-size recognition.** Judge it at home-screen size (about 48–64 pt/dp on screen), not at 1024 px. Strokes and gaps must survive that size. Avoid thin lines, fine texture and details under ~1/24 of the tile.
- **Two outputs from one identity.** Build a *source identity* first: motif geometry, palette roles and light direction.
  - *Launcher mark*: flat or lightly modeled, single silhouette, solid ground, maximum contrast. This is the default for utility and product apps.
  - *Rich game/key artwork*: same silhouette and palette roles, plus material, lighting, depth and environment. Use it for game launchers or store artwork when requested. Check that the rich version, reduced to icon size, still reads as the same silhouette as the mark. If it does not, simplify it toward the mark.

## Transparent UI icons (`in-app` or a named UI-icon family)

- **Map every glyph to a real action.** When the brief asks for icons for "main actions" / "các hành động chính", list the actions the traced screens actually expose (label, handler or route, `path:line`) and plan exactly one glyph per listed action. If the app exposes fewer actions than requested, or none, do not invent them: report what exists and ask one question offering the found set. Record the mapping as observed evidence.
- **Reuse first.** If the app ships an icon library or SVG set, match it or extend it. Add new glyphs only for missing meanings. Put the app's own icons in the composer with `glyph_svg`/`glyph_png`. When a meaning is missing from the app set, compose it with Lucide in a separate set; never mix filled app icons and Lucide strokes in one set (compose refuses).
- **Common grid.** Fix one artboard (e.g. 24×24) with a live area (e.g. 20×20) and keyline shapes for circle, square and wide/tall glyphs so they look the same size. Adjust each glyph by eye until its optical size matches; equal bounding boxes are not enough.
- **Consistent construction.** Use one style per set: either strokes (one stroke width, e.g. 1.5–2 at 24) or fills. Use the same corner radius and terminal (round/butt/square) everywhere, matched to the app's shape language. Snap to whole or half pixels at the target size.
- **Active/inactive pairs** (only when requested or the tab bar uses them): keep the same silhouette and change only fill, weight or color. Both states must be distinguishable without color.
- **Semantics at real size.** Review each glyph at the size it will actually be displayed. If a meaning depends on a detail that disappears at that size, redesign the metaphor; do not just add detail.
- **Transparency.** Use real alpha with no background. Ship single-color glyphs to be tinted at runtime unless the app already uses multicolor icons.

## Illustrated objects, rewards, badges (`illustrations`, rewards)

- Choose a camera (e.g. front, three-quarter from 15–20° above) and keep it for the whole set. Use one perspective type.
- Use one light direction, one shadow style and one material vocabulary for all items.
- Keep margins and apparent scale the same. Objects should look as if they share one shelf, even when their real-world sizes differ. Record the bounding margin as a percentage.
- Keep the palette inside the brief's roles. Tier or rarity differences come from defined accent steps, not new hues for each item.
- Transparent backgrounds need clean anti-aliased alpha with no matte fringe. Opaque scenes need the background color from the brief.

## Splash and monochrome variants

Produce these only when requested or when the selected platform output requires them (for example a configured themed/monochrome adaptive-icon layer, or a splash already defined in app config).

- **Splash:** simplify the master for where it will actually appear: a centered mark on the app's background color, sized according to the splash configuration, with no text unless the brand mark includes it. It must still look right when cropped to the extreme aspect ratios of the target devices.
- **Monochrome/tinted:** a single-color silhouette of the launcher mark. Rely on the outline and negative space only; drop gradients, accents and secondary elements. Check that it still reads with no color at all.
