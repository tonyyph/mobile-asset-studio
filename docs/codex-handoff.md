# Handoff for Codex

Implementation update: the production/export work below is now implemented. See [acceptance results](acceptance-results.md) and [the current Claude handoff](claude-handoff.md). The original guidance below records the visual-layer handoff and its rationale.

Start at `skills/mobile-asset-studio/SKILL.md`. Step 3 now links to the visual-analysis and art-direction layer. These are agent instructions only, with no new scripts. The installer, `pack.py`, the manifest schema and manifest rules are unchanged.

New references in `skills/mobile-asset-studio/references/`:

- `ui-tracing.md`: entry → navigation → imports → themes/variants → shipped imagery; how to weigh evidence; screenshot conflicts; how to label inferences honestly.
- `design-brief.md`: brief fields (purpose, motif, shape, weight, palette roles, edges, material, light, depth, negative space, invariants), departures and logo fidelity, production plan.
- `asset-families.md`: launcher (simple mark vs. rich artwork from one identity), transparent UI icons, illustration/reward sets, splash/monochrome only when required.
- `art-direction.md`: choose one direction unless the identity is genuinely in question; three distinct production methods; master → inspect → carry-forward values → siblings.
- `visual-review.md`: required previews, defect list, how to record fixes, re-render loop.
- `worked-examples.md`: Vườn Nhỏ (dark rounded sprout on cream) vs. NORTH / LINE (light rectilinear route lines plus one yellow signal on near-black).

`tests/test_art_direction.py` checks the SKILL links, that every path and line cited in the examples exists in the fixtures, that cited hexes are active theme colors, that legacy tokens stay unused, and that the two examples have opposite grayscale polarity.

Next, in order:

1. Run both fixture briefs from `docs/acceptance.md` in Codex against an installed copy in a disposable path containing spaces. Compare `design-brief.md` with the worked examples on evidence and decisions, not wording. Record where Codex diverges.
2. Build the export adapters behind `references/export-pipeline.md`. Their previews must produce the sets `visual-review.md` requires (masked small launcher, light/dark composites, side-by-side siblings). Add an alpha-fringe and checkerboard check that measures pixels.
3. Add a validated rendered fixture harness with real captures, so screenshot-vs-source conflicts in `ui-tracing.md` can be exercised.

Constraints: keep runtime links inside the skill folder; no provider mandates; never record a prompt or an unviewed render as a completed asset.
