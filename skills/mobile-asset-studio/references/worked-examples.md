# Worked examples

Two small apps, each with an asset brief. Paths are relative to each app root. Neither app comes with screenshots, so every judgment about how the app looks is labeled `inferred`.

## A. Vườn Nhỏ (Expo): app icon and splash

Brief: "Tạo app icon và splash cho Vườn Nhỏ, theo giao diện hiện tại. Không sửa source app."

**Evidence path**
- `observed: app.json:3` name **Vườn Nhỏ**; `app.json:7` `userInterfaceStyle: light` (single theme).
- `observed: index.js:3 → App.tsx:3 → src/theme.ts` — ground `#F5F0E5`, ink `#173C32`, accent `#D6814E`, card `#FFFFFF`, radius 24.
- `observed: App.tsx:8-12` copy about planting one small thing each day, slow living.
- `observed:` no icon library, font loading or shipped images; system type at weight 700.
- `rejected: src/legacyTokens.ts` — nothing imports it; violet/cyan/navy, radius 0.
- `inferred (medium, no capture):` calm, warm, soft-cornered UI.

**Design choice**
- Motif: one sprout rising from a seed. This shows "gieo một điều nhỏ" better than a generic leaf.
- Launcher: solid forest-ink `#173C32` sprout on a cream `#F5F0E5` ground. Rounded terminals echo radius 24. A small terracotta `#D6814E` seed is the only accent. Flat, no gloss, ≈ 18% margin, centered by visual mass, so the stem sits slightly low.
- Terracotta on cream is only ≈ 2.6:1 contrast, so the seed must never carry recognition. The ink silhouette alone has to read at 48 px.
- Splash: the same sprout mark, simplified (seed merged into the silhouette), centered on `#F5F0E5`, with no wordmark.
- Method: composer, `line` launcher with the Lucide `sprout` glyph, `glyph` #173C32 on `ground` #F5F0E5 (the seed accent is dropped: no accent may carry recognition). Splash keeps the same master. Grayscale reading: **dark rounded mark on a light ground.**

**Wrong for this app:** a dark tile with neon violet/cyan and sharp corners (from the unused `src/legacyTokens.ts`). Equally wrong: borrowing the transit app's yellow-on-navy signal look.

## B. NORTH / LINE (bare React Native): onboarding illustrations, iOS

Brief: "Create only onboarding illustrations for iOS using the active transit UI. Do not integrate."

**Evidence path**
- `observed: ios/TransitBoard/Info.plist:5` `CFBundleDisplayName` **NORTH / LINE**. It matches `app.json:1` and `android/app/src/main/res/values/strings.xml:1`. `TransitBoard` is the internal registration name.
- `observed: index.js:4 → App.tsx:3 → src/theme.ts` — ground `#10151C`, panel `#1B2531`, ink `#EDF4FC`, signal `#F8C546`, radius 4.
- `observed: App.tsx:8-14` — uppercase, tracked weight-800 title; "LIVE DEPARTURES"; one dense route row "N4 · Central Station · 3 min".
- `observed:` no icon library, fonts or shipped imagery; no onboarding screen exists yet, so screen count is `inferred`.
- `inferred (medium, no capture):` a utilitarian, signage-like UI for night viewing.

**Design choice**
- Motif: a route line with station nodes and a single live-signal pulse, taken from the route badge and departure row.
- Flat, orthographic front view. Strokes and nodes in light ink `#EDF4FC` on `#10151C` / `#1B2531` panels, square-cornered (radius 4 equivalent). Signal yellow `#F8C546` appears in one element per scene: the "now" or "live" moment.
- No gradients, no perspective, no lighting model. Margins and stroke width are fixed across scenes. No text is baked into the artwork; copy stays in the UI.
- Method: deterministic vector construction (grid-snapped SVG). Master first: the "live departure" scene. Siblings follow its stroke, node size and margin.
- Grayscale reading: **light, thin rectilinear lines and one bright mark on a near-black ground.**

**Wrong for this app:** soft, rounded, pastel illustrations on a cream ground (the garden direction). Also wrong: a many-colored isometric 3D city. Both drop the signal-yellow-on-navy hierarchy and the near-square shape language.

## Why they stay distinct

Garden: high-luminance ground with a low-luminance mass and round silhouettes. Transit: low-luminance ground with high-luminance thin lines and right angles. The opposite polarity and shape language keep them distinguishable even with color removed.
