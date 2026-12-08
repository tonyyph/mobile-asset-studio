# Export pipeline

The implemented CLI is [production tooling](production.md). Artwork direction remains agent-led. Export profiles consume an explicit plan and statically discovered facts; they do not share one universal launcher template.

## Profiles

Every export specifies `profile` and `platform`. Unrecognized/unsupported specifications fail before replacing a valid pack. Paths are canonical relative paths, checked for traversal, symlink escapes and case-insensitive name/destination collisions. Destination defaults are proposed `assets/mobile-asset-studio/<id>/<platform>`; use the consuming app's actual convention in the plan.

| Profile | Required evidence/options | Output |
|---|---|---|
| `expo-launcher` | Expo target/version, platform ios or android; optional `monochrome: true`, `adaptive_padding` | iOS opaque 1024 PNG and ios.icon proposal; Android legacy icon, separately transparent adaptive foreground and backgroundColor proposal; optional true single-color monochrome alpha layer |
| `expo-splash` | Expo version/plugin path, `image_width` (logical size), optional pixel `size` | Transparent centered source PNG and per-requested-platform expo-splash-screen plugin proposal; no baked preview background |
| `rn-image` | Logical display_size; `scales` from actual conventions, or documented proposed 1/2/3 default; `destination`, optional `name` | Real PNG / @2x / @3x bitmaps with correct measured density sizes. Keep transparent UI glyphs alpha-preserving. |
| `svg` | Existing react-native-svg support | True vector SVG export with target intrinsic width/height and preserved viewBox geometry. Use the app's component/SvgXml/transformer integration; no raster wrappers. |
| `ios-appicon` | Existing `catalog` path with Contents.json, or explicitly evidenced `catalog_contents` | Only the selected catalog slots, sized from idiom/size/scale metadata; updated Contents.json. No universal slot set is imposed. Appearance-specific slots require a separate artwork plan and are currently refused. |
| `android-launcher` | Selected existing `manifest`, its actual @mipmap icon resource, literal discovered or agent-resolved `compile_sdk` >=26; >=33 for requested monochrome | Legacy density resources, separate 108dp adaptive foreground layers, color resource, v26 adaptive XML, optional v33 monochrome layers/XML. Configured roundIcon gets its circular legacy resource and matching adaptive XML aliases. |

Expo SDKs 54–58 are verified against their versioned config types and splash plugin sources (launcher keys and splash props unchanged; checked 2026-12-08). Other SDKs require `compatibility_evidence` in the export after agent verification against official versioned docs. Expo projects with checked-in native directories require native profiles, or explicit `native_sync_evidence` explaining how app config updates the selected native project. A dependency on Expo alone never proves config-generated resources are consumed. For arbitrary bare splash implementations, preserve their detected storyboard/theme/plugin strategy; this release does not invent a universal bare splash adapter. Use existing native consumers or report a specific unsupported export.

Monochrome is produced only when requested/configured. It is a single-color silhouette derived from source alpha; if that loses required identity, author a dedicated monochrome master instead. Foreground layers require genuine alpha and must fit the 66dp circular safe region within the 108dp adaptive canvas. Padding includes the master's intrinsic margins; inspect optical size after masking. Opaque source art cannot be converted into transparent adaptive layers by relabeling it.

## File checks and review

Pillow decodes/verifies every PNG; resvg/rsvg renders standalone SVG geometry. Check measured dimensions, alpha policy, nonzero visible pixels, uniform empty canvases, transparent art touching edges, adaptive safe-zone clipping and monochrome color count. Circular legacy Android canvases intentionally touch their declared mask boundary. Fully opaque “transparent” artwork (including a baked checkerboard) and fully invisible files fail. Previews use actual export files, not mock assets. Contact sheets show 1x/2x logical examples, light/dark/checker placement, 60px/120px launcher masks among neutral neighbors and splash ratio examples; family sheets show siblings side by side. Full-size master renders are separate.

Automated checks cannot universally establish semantic quality, an existing crop in the master, matte fringes in textured artwork, unwanted text or optical balance. Inspect actual pixels using the host viewer, including full-size master and latest sheets, then record the specific visual checks in `review`. A prompt, successful renderer invocation or valid schema alone never completes an asset.

## Transactions and status

`prepare` makes the brief/plan first. `build` stages the pack and candidate files; absent illustration sources are blocked while feasible siblings render. Candidates have null manifest deliverable paths until visually reviewed. Completion records source master, exact platform export, dimensions, alpha expectation, requirement evidence and review. Metadata lives alongside its native images and is listed in the integration map only when all of its source asset's outputs are complete.

The ownership inventory detects edits/addition collisions/deletions; staging preserves unrelated user files and last valid pack on failure. Import resumes a single asset; default build skips completed siblings. Failed generation/render/decode never publishes a partial replacement. Validation checks every completed path and rendered candidate, including hashes; device/build/store validation is still unverified until actually performed.

## Requirement sources

- [Expo SDK 54 config types](https://github.com/expo/expo/blob/sdk-54/packages/@expo/config-types/src/ExpoConfig.ts)
- [Expo SDK 54 splash plugin](https://github.com/expo/expo/blob/sdk-54/packages/expo-splash-screen/plugin/src/withSplashScreen.ts)
- [Expo SDK 58 config types](https://github.com/expo/expo/blob/sdk-58/packages/@expo/config-types/src/ExpoConfig.ts) and [splash plugin props](https://github.com/expo/expo/blob/sdk-58/packages/expo-splash-screen/plugin/src/types.ts) (55–57 use the same paths with their own branch)
- [Android adaptive icons](https://developer.android.com/develop/ui/views/launch/icon_design_adaptive)
- [Apple icon catalogs](https://developer.apple.com/documentation/xcode/configuring-your-app-icon)
- [React Native 0.81 images and densities](https://reactnative.dev/docs/0.81/images)

Check the selected target/version again when these assumptions are uncertain. A web documentation page redirecting to the latest SDK is not evidence for an older SDK; use the versioned source when necessary.
