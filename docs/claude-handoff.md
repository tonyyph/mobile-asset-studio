# Handoff for Claude

Start at `skills/mobile-asset-studio/SKILL.md` and preserve the existing art-direction references. The implemented production interface is `references/production.md`, with adapters and compatibility rules in `references/export-pipeline.md`.

The canonical directory is still the complete distributable. Contributor docs, acceptance plans, authored fixture masters and test harnesses stay outside it. No author-machine absolute paths or dependencies on this contributor repository belong in runtime code. The installer packages the canonical folder for either host; production resources resolve from the installed script directory.

Implemented:

- Static discovery of Expo-managed/Expo-native/bare React Native targets, display-name candidates, declared versions, native paths, density/SVG conventions and catalog metadata; no arbitrary app config execution.
- Agent-authored direction/semantic plan with observed/inferred/requested evidence; editable vectors and supplied/generated masters with provenance. Real host image generation is invoked by the agent; optional explicit adapters must pass an actual protocol probe.
- Expo SDK 54 launcher/adaptive/monochrome/splash profiles, RN density PNGs and SVG runtime exports when supported, native iOS slot-driven catalogs and Android resources/XML including configured roundIcon.
- Decode/dimension/alpha/visibility/canvas-edge/adaptive-safe-zone checks; real master, actual-size, light/dark/checker, mask/device-ratio and family previews.
- Staged pack writes, edit/collision detection, single-asset reruns, missing-master handoff/import resume preserving approved siblings, accurate pending/completed manifests, INTEGRATION.md, and explicit opt-in integration.

Run the README setup/tests and acceptance runner. Actual commands, results, generated artifact paths and review findings are in `docs/acceptance-results.md`. The full suite's review attestations are intentionally synthetic; only separately documented image-viewer inspection counts as actual visual review. No native build/device/store acceptance has been claimed. Both installed-directory paths were exercised; running the independent Claude host itself remains a separate behavioral acceptance step.

Next useful work:

1. Add authentic device/simulator captures for the source-only fixtures and compare source inference with rendered appearance.
2. Add appearance-specific iOS icon masters and the actual bare splash strategies needed by real apps; do not invent universal storyboard/Android theme patches.
3. Extend Expo support using versioned official configuration/plugin evidence. SDKs other than 54 require explicit compatibility_evidence today.
4. Exercise real consuming repositories' SVG component/transformer and density conventions, custom flavors, adaptive safe zones and existing native metadata merges.

Keep completed asset paths gated on actual visual inspection. The `review` command records an attestation; it cannot prove a person/agent viewed an image. Pixel checks cannot universally detect semantic defects, already-cropped source artwork or textured alpha fringes. Integration refuses differing existing destinations rather than overwriting unrelated work; native metadata replacements need a reviewed manual merge. Directory transactions recover ordinary failures, not all power-loss cases; source installer updates must not run concurrently with pack production.
