# Kit: line

> Read [the quality bar](_QUALITY_BAR.md) first.

Single-color Lucide stroke glyphs with round caps and joins, on a transparent background. As a launcher, it is one bold glyph centered on a solid ground.

## Construction (owned by compose.py)

- **glyph kind:** a 24-unit artboard. The glyph fills the 24 grid, and Lucide's 2-unit inner padding is the safe margin. Masters are 24×24 SVG.
- **launcher kind:** a 1024 artboard with the glyph at 84%. The plan padding is 0.16, so the glyph covers about 57% of the tile. The ground is a solid `ground` color.
- **Weight:** default 2.0 grid units; allowed 1.25–3. Use 1.5 only when the app's icon library is visibly light and the display size is ≥ 24. Launchers usually use 2.25–2.5.

## Rules

- One color per glyph (`glyph`). Tint at runtime when the app themes its icons (`tintColor`). Never bake two colors into a UI glyph.
- Display size must match the app's existing icon size (read it from the icon component's `size` prop). Typical values are 20, 24 and 28.
- If the app's icon library is filled rather than outlined, this kit is a misfit. Reuse the app's library instead, and record that decision.
- Launcher: the ground comes from the brand's primary or background color. The glyph is its strongest contrasting ink. Do not use gradients.
