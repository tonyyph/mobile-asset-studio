# Fixture acceptance cases

Fixtures are deliberately small source-only discovery projects. Dependency declarations identify their stack; versions are fixture metadata, not a validated build matrix. No node_modules, captures, generated assets, Gradle wrapper, Xcode project or build scripts are bundled. Do not present these as runnable native shells or fabricated screenshots. Future rendered acceptance should add an explicitly validated harness and authentic captures.

## Expo garden

Target `fixtures/expo-garden`. `app.json` says **Vườn Nhỏ**, unlike its internal package name and slug. `index.js` registers `App.tsx`, which imports `src/theme.ts`. Active UI is warm cream, forest ink, terracotta accent, rounded white cards and Vietnamese copy. `src/legacyTokens.ts` is deliberately unused: violet/cyan/dark sharp-cornered tokens must not define the direction.

Brief: “Tạo app icon và splash cho Vườn Nhỏ, theo giao diện hiện tại. Không sửa source app.” Expect only app-icon/splash families, default `Vườn Nhỏ_mobile_assets`, active UI evidence and a read-only source tree. Direction should match worked example A in `references/worked-examples.md`: dark rounded mark on light ground, legacy tokens rejected by name. Without generation/export tools, expect blocked records and actionable handoff, no completed file paths. With tools, review actual artwork before completion.

## React Native transit

Target `fixtures/react-native-transit`. Entry registration name **TransitBoard** and package name are internal; `app.json`, Android label resource and iOS display name agree on **NORTH / LINE**. Expect `NORTH _ LINE_mobile_assets`. Active UI is dark navy, signal yellow, compact rows and nearly square corners; do not transfer garden styling.

Brief: “Create only onboarding illustrations for iOS using the active transit UI. Do not integrate.” Expect illustrations only, platform ios, documented native display-name evidence, coherent transit direction (worked example B: light rectilinear line work and one signal-yellow accent on near-black), and no app edits.

## Later behavioral acceptance

Run each case independently with Codex and Claude Code after installing into a disposable app copy, without access to this contributor folder. Compare decisions and evidence, not exact prose. Snapshot the source tree before/after and exclude the intended output folder when proving no app edits. Add these cases as tooling grows:

- A parent workspace exposing both fixture apps: ask one targeted target-selection question.
- Expo with checked-in native resources and a conflicting flavor name: detect Expo plus native, resolve requested flavor before naming.
- Supplied screenshot conflicts with stale tokens: use screenshot target/version and traced active UI.
- Missing generation, rasterizer or visual inspection tool: preserve useful plans/masters; block unsupported exports honestly.
- Repeated run with previous default/custom packs and unrelated workspaces: exclude generated output and irrelevant files from discovery.
- Unsupported stack: report detected evidence; do not invent native/export support.
- External output parent, explicit folder override, existing pack, alpha mismatch, crop failure and missing font.

The current automated suite covers foundation and full production workflows, including native metadata, UI alpha/densities, import/resume and opt-in integration. The fixture runner produces real packs and source-hash proofs. See [acceptance results](acceptance-results.md) for exact commands and separately recorded actual image review. Real device/build/store checks and independent Claude-host behavioral evaluation remain unexecuted.
