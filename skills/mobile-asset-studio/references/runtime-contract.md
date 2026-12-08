# Runtime contract

## Inputs and scope

Accept an app root or explicit monorepo target; a free-form Vietnamese or English brief; requested asset families; optional screenshots, logo or artwork; target platforms; and an optional output parent or folder-name override. Keep the user's brief verbatim and respond in their language. Fill every required input you can from app evidence and label inferences. Ask the missing required inputs (assets and count, meaning of each item, style kit, platforms and destinations, integrate or not) in one numbered message with proposed defaults, and create nothing until answered. See SKILL.md Step 1. Common family IDs: `app-icon`, `splash`, `illustrations`, `in-app`, `store-screenshots`, `store-artwork`. IDs are extensible; don't create all families by default.

Support React Native and Expo first, including Expo prebuild/bare projects with checked-in `ios/` and `android/`. Detect package dependencies, config entry points, runtime routes/components, asset imports, platform overrides, and native resources. A native directory does not disqualify Expo. For an unfamiliar stack, report detected files and limitations, and produce only outputs whose specifications and tooling are supported by evidence. Do not claim integration or export support from a package name alone.

## Target and display name

Treat the selected app root as the source boundary. In a monorepo, inspect workspace declarations to find candidate apps, then inspect only the selected app and shared packages it actually imports. If multiple candidates plausibly match, ask one question naming the candidates and what distinguishes them; do not choose the first package.

Resolve the user-visible app name, preserving spelling, case, accents, and internal spaces:

- Expo: inspect the selected target's `expo.name` in `app.json` or safely inspect `app.config.js/ts` and environment/profile overrides. Do not run arbitrary config code for discovery. Record unresolved dynamic values and ask if they affect identity.
- React Native: inspect `app.json` displayName, iOS `CFBundleDisplayName`/`CFBundleName` and build substitutions/localizations, and Android manifest label/string resources and flavors. `package.json.name` and native module registration names are fallback clues, not authoritative display names.
- For checked-in native projects, cross-check native display names against Expo config. An explicit user name takes precedence. If platform or flavor names differ, use the requested target's name; ask if the target is ambiguous. Record evidence and any difference.

Default folder: `<appName>_mobile_assets` under the selected app root. The helper normalizes Unicode to NFC, replaces each run of control characters or `<>:"/\\|?*` with `_`, strips leading/trailing spaces and dots, prefixes Windows reserved basenames with `_`, and then appends `_mobile_assets`. Preserve other spelling and case. Reject an empty sanitized name. `--folder-name` sets the entire folder name (no automatic suffix), using the same sanitization; it must be one component, never a path traversal. `--output-parent` is resolved relative to the app root unless absolute. The default name is never derived from the repository slug when an app display name is available.

## Output and write boundary

Create only the requested family subdirectories as needed. Use `sources/<family>/` for editable masters and provenance, `exports/<family>/<platform>/` for runtime/store deliverables, `previews/<family>/` for review sheets, and `handoff/` for supporting instructions. Root files include `design-brief.md`, `INTEGRATION.md` (with compatibility alias `integration-guide.md`), `manifest.json`, `asset-plan.json`, `discovery.json`, pixel/review logs and `.studio-state.json` ownership metadata. Empty directories do not imply completed assets. Copy supplied masters into sources if they are needed for portability; record their origin and rights as supplied, without claiming ownership verification.

App source is read-only unless integration was explicitly requested. Pack writes do not authorize app config edits, installation, commits, uploads, or publishing. When integration is requested, describe exact changes and preserve unrelated dirty work; verify appropriate local checks and distinguish them from device/store validation.

Exclude `.git`, installed skills/config, dependencies (`node_modules`, `Pods`, vendor caches), build outputs (`build`, `dist`, `.expo`, DerivedData, Gradle caches), previous generated packs (by manifest or known output path, including custom folder names), and unrelated workspaces from discovery. Never recursively scan outside the selected boundary; follow only relevant shared imports. Existing output directories are never silently overwritten. Revisions should use a new folder override or deliberate, scoped edits to an existing pack, preserving source masters and truthful statuses.
