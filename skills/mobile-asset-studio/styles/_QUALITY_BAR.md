# Universal quality bar (read before any style kit)

These rules apply to every kit. An asset that fails any of them is **not done**. Rules marked **[auto]** are measured by `studio.py compose` or `studio.py build`, which print FAIL and exit non-zero. Rules marked **[eye]** need you to view the image and report what you saw.

## 1. Meaning

- **[eye]** One glyph = one meaning. Each item maps to one real thing in the app (an action, mission kind, category or screen), cited with `path:line` in the item's `evidence`. Do not invent meanings to fill a requested count. Report the real count and ask.
- **[auto]** No glyph repeats inside a set.
- **[auto]** Glyph silhouettes are distinct at display size: pairwise overlap ≤ 0.60 fails above, and 0.45–0.60 warns. Calibrated on 18 known-confusable Lucide pairs (0.44–0.95, e.g. calendar vs calendar-check, lock vs lock-open) against 10 distinct pairs (max 0.40). Filled app icons are compared by contour.
- **[eye]** At 1x display size, a person who has not seen the brief can name each meaning. If you would need the label to tell two items apart, change the glyph (`studio.py glyphs --search …`). Don't add detail.

## 2. Small-size survival

- **[auto]** Glyph stroke ≥ 1.5 px at 1x display size. For launchers it is measured at a 60 pt home-screen tile.
- **[eye]** No closed counter (the hole inside a ring, a calendar cell) fills in at 1x. If one does, pick a simpler glyph.

## 3. Contrast

- **[auto]** Glyph vs. whatever it sits on is ≥ 3:1 (WCAG non-text contrast). On keycap that means both gradient ends.
- **[auto]** Launcher: the strongest edge of the mark vs. the ground is ≥ 3:1.
- **[auto, warn]** Transparent badges: the outer edge separates from both app surfaces (`palette.background`, `palette.dark`) by ≥ 1.5:1. UI glyphs that vanish on the other theme are flagged. Tint them at runtime or make a second set.

## 4. Set consistency

- One kit, one shape, one glyph weight, one glyph construction (all Lucide strokes or all app icons) and one light direction per set. **[auto]**: the composer enforces this per set.
- **[eye]** In the preview row, the items look like they come from one shelf. No item looks heavier or emptier than the others. If one does, swap its glyph for a denser or lighter one. Do not change the weight for a single item.

## 5. Platform output

- **[auto]** Exports decode at the exact measured size. Transparent targets have real alpha. Adaptive foregrounds stay inside the safe circle. The `build` command checks these.
- **[eye]** Launcher mask previews at 60/120 px read as the same mark as the 1024 master.

## 6. Auto-reject list (run before `review`)

Any "yes" means: change the spec, recompose, and view again.

- [ ] Any FAIL line from `compose` or `build`?
- [ ] Any item whose meaning you could not name at 1x without its label?
- [ ] Any glyph chosen for its looks rather than a traced meaning?
- [ ] Any palette role without observed or inferred evidence?
- [ ] Any hand-edited master for a kind the composer supports?
- [ ] Any preview you did not actually open and look at?
