# Visual review

Review means **looking at the rendered pixels**. Use the host's image-viewing ability on actual files: render the SVG or raster to PNG first if needed. If the host cannot view images, every visual check is `unverified`, and no asset can be marked complete on the strength of a visual claim.

## Previews to render (into `previews/<family>/`)

| Asset | Preview |
|---|---|
| Launcher icon | Mask applied, shown at home-screen size (about 60 px and 120 px) among neutral placeholder tiles, on a light and on a dark wallpaper; plus the full-size master |
| UI icons | Each glyph at its real display size (e.g. 24 px) and at 2×, in the actual tint colors, in a row with existing app icons when the app has them |
| Transparent artwork | The same file composited on white, on the app's darkest color and on a mid-gray or checker |
| Families | All siblings side by side at one scale, on one background |
| Splash / monochrome | At the target aspect ratios with the configured background; monochrome also in pure black and pure white |

## Defects to look for

- **White or dark halos** around transparent edges (premultiplied/matte fringe). These are most visible on the opposite background.
- **Baked checkerboard** or fake transparency: a gray-white grid painted into opaque pixels. Check the alpha channel, not just the appearance.
- **Clipping** by masks, safe zones or the canvas edge. This includes shadows and glows cut off at the border.
- **Uneven optical size**: siblings that look larger or heavier than their neighbors even though their bounding boxes match.
- **Inconsistent lighting or camera** across siblings: shadow direction, highlight position, perspective.
- **Meaning that disappears at small size**: details merge, counters fill in, or two icons become indistinguishable.
- Unwanted text, warped letters, off-palette colors, gradients banding, mark not centered.

## Recording

For every master and export, record in the manifest `review.method` and in the brief: the tool or person, the preview files you actually viewed, each check above with pass/fail, and fixes made. Write fixes as specific changes, e.g. "stem stroke 2→3 px at 1024 to survive 48 px", "shift mark 3% down for optical center", "re-export with straight alpha; halo gone on #10151C". After any fix, render the previews again and look again. Mark an asset complete only after the latest render passes.
