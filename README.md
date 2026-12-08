# Mobile Asset Studio

A skill for AI coding agents that creates app icons, UI icons, reward badges, splash assets, and illustrations for existing React Native and Expo apps. It reads your app's screens and themes, builds assets that fit its visual language, and delivers a reusable pack with platform exports, preview sheets, and integration instructions.

**The composer draws. The agent decides.** Design choices come from your app; repeatable generation, export, and file checks run through a Python CLI.

## What It Does

- Traces active screens, theme imports, and asset consumers before choosing colors or glyphs.
- Creates launcher marks, action icons, and badges from a small JSON spec with repeatable output.
- Ships four construction kits: Line, Flat, Keycap, and Sticker.
- Reuses your app's SVG or PNG icons and brand marks, or selects glyphs from a vendored Lucide subset.
- Generates separate asset sets for apps with multiple themes or skins.
- Exports Expo config assets, native iOS and Android launcher resources, React Native density images, and SVGs where supported.
- Builds contact sheets, launcher mask previews, and light/dark placement checks from actual exports.
- Keeps specs, source masters, provenance, review records, and file hashes together in a resumable pack.
- Resumes missing artwork or revises one asset while preserving approved siblings.
- Delivers files by default; integrates them into app source only when requested.

Illustrations, mascots, and splash scenes use supplied artwork or an available image-generation tool. The export pipeline does not require a specific provider or API credential.

## Install

### Using the skills CLI

```sh
npx skills add tonyyph/mobile-asset-studio -a claude-code
```

For Codex:

```sh
npx skills add tonyyph/mobile-asset-studio -a codex
```

The distributable skill lives in [`skills/mobile-asset-studio/`](skills/mobile-asset-studio/SKILL.md).

### Local installer

From a checkout of this repository, install into an existing app:

```sh
python3 scripts/install.py --project "/path/to/My Mobile App" --target both
```

Use `--target codex` or `--target claude` to install for one agent.

| Agent | Project destination |
| --- | --- |
| Codex | `.agents/skills/mobile-asset-studio/` |
| Claude Code | `.claude/skills/mobile-asset-studio/` |

The local installer copies the complete skill with a SHA256 receipt. Run the same command to update an unchanged installation. Locally edited installations are preserved and block replacement; there is no force option. Both requested targets are checked before installation begins.

### Production dependencies

From this checkout:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r skills/mobile-asset-studio/scripts/requirements.txt
```

For an installed skill, create a tooling environment outside its folder and install from that copy's `scripts/requirements.txt`. The installed skill works independently of this source repository.

## Usage

Open your mobile app repository and ask your coding agent to use the skill:

```text
Use mobile-asset-studio to create an app icon and splash for this app.
Keep the existing brand colors and visual style. Target iOS and Android.
Deliver the asset pack without integrating it yet.
```

The agent inspects the app first, asks for required details the repository cannot answer, and proposes a style based on the active UI. It then composes or imports artwork, exports the requested variants, inspects previews, and validates the pack.

## Example Prompts

### App icon and splash

```text
Create an app icon and a simple splash for my Expo habit tracker.
Keep the existing leaf logo, app name, and warm green palette.
Target iOS and Android. Deliver the pack without changing app source.
```

### In-app action icons

```text
Create icons for the actions on the home and settings screens.
Use mobile-asset-studio to trace the actual actions and display sizes first.
Match the current outline style and reuse our existing icons where possible.
Export shared React Native images at the densities used by this app.
```

### Reward badges across themes

```text
Create badges for the mission types implemented in this game.
Match the raised keycap buttons and use each skin's existing palette.
Show me the real mission list before composing; don't invent achievements.
Deliver one set per skin with preview sheets and usage paths.
```

### Supplied illustration

```text
Prepare this reward illustration for the app's completion screen.
Use /path/to/reward-master.png and preserve its character and colors.
Read the consuming component for display size and required densities.
Keep transparency and include light/dark previews before delivery.
```

### Vietnamese

```text
Dùng mobile-asset-studio tạo app icon và splash cho app này.
Giữ tên và màu UI hiện tại, target iOS và Android.
Chỉ xuất bộ asset, chưa tích hợp vào app.
```

## Better Prompt Tips

- Name the asset families you need: launcher, UI icons, badges, splash, or illustrations.
- Describe the real actions or achievements each icon should represent.
- Say whether to keep the current style or use a particular kit.
- Specify platforms and whether you want delivery only or integration.
- Mention every theme or skin that needs its own assets.
- Provide paths to logos, existing icons, artwork, or screenshots when available.

The agent can infer colors, sizes, and file conventions from the app. Details already present in your request or repository do not need to be repeated.

## Asset Workflow

1. **Discover the app.** Probe available tooling and inspect config without executing it.
2. **Trace the design.** Follow entry points into real screens, themes, icons, and consuming components.
3. **Confirm missing inputs.** Resolve asset scope, meanings, platforms, and integration intent.
4. **Compose or import.** Write a spec for glyphs, badges, and launcher marks; use a production plan for supplied or generated artwork.
5. **Check the composition.** Resolve measured QA failures and inspect the composition preview.
6. **Build the pack.** Export platform files and generate review sheets.
7. **Review and validate.** View the actual images before recording approval and validating deliverables.
8. **Deliver or integrate.** Follow the generated usage guide; copy resources into the app only when requested.

For command examples, plan fields, and revision instructions, see [Production Tooling](skills/mobile-asset-studio/references/production.md).

## What Gets Generated

A pack is created under the app root by default. Its name comes from the resolved app name; the output parent and folder name can be overridden.

```text
My App_mobile_assets/
├── design-brief.md          # App evidence, palette, and art direction
├── asset-plan.json          # Asset meanings and export requirements
├── discovery.json           # Static app/config findings
├── manifest.json            # Status and reviewed deliverable paths
├── sources/                 # Copied masters, provenance, and references
│   └── spec.json             # When created through the composer
├── exports/                 # Requested family/platform outputs
├── previews/                # Master renders, contact sheets, mask previews
├── licenses/                # Third-party notices when applicable
├── handoff/                 # Integration map and any pending art briefs
├── pixel-checks.json        # Automated export checks
├── review-log.json          # Recorded visual review, after approval
├── INTEGRATION.md           # Exact paths, usage, and config proposals
└── .studio-state.json       # File ownership hashes and build state
```

Only requested families are exported. Missing artwork stays blocked with a production brief and an exact resume command. Deliverable paths are published after visual review.

## Export Profiles

| Profile | Output |
| --- | --- |
| `expo-launcher` | Opaque 1024px iOS icon; Android legacy icon, transparent adaptive foreground, background-color proposal, and optional monochrome layer |
| `expo-splash` | Transparent centered source PNG and a platform-specific `expo-splash-screen` config proposal |
| `rn-image` | PNG density variants at the app's logical display size, such as 1x, 2x, and 3x |
| `svg` | Vector SVG with intrinsic dimensions for apps that already support `react-native-svg` |
| `ios-appicon` | Images and `Contents.json` for the selected native asset catalog's slots |
| `android-launcher` | Legacy density resources, adaptive foreground layers and XML, color resource, and optional monochrome resources |

Profiles are selected against the app's detected setup. Shared React Native bundle images use one `shared` export set. Native resources follow the selected catalog or manifest rather than a universal template.

Raster sources must be large enough for the requested exports; the pipeline refuses upscaling. See the [Export Contract](skills/mobile-asset-studio/references/export-pipeline.md) for compatibility requirements, alpha rules, and platform constraints.

## Styles and Glyphs

| Kit | Construction | Good for |
| --- | --- | --- |
| [Line](skills/mobile-asset-studio/styles/line.md) | Stroke glyphs; launcher mark on a full-bleed ground | Action icons, tab bars, settings, utility launchers |
| [Flat](skills/mobile-asset-studio/styles/flat.md) | Filled plate and glyph | Category chips, filters, calm achievement sets |
| [Keycap](skills/mobile-asset-studio/styles/keycap.md) | Raised face, darker edge, and outline | Games, missions, power-ups, playful rewards |
| [Sticker](skills/mobile-asset-studio/styles/sticker.md) | Bright plate with optional rim and shadow | Collectibles, reactions, streaks, casual apps |

Name a kit in your prompt, or ask the agent to match the current UI. Palette roles come from traced theme values; derived colors are recorded as inferred.

The composer supports circle, squircle, hexagon, and shield shapes. Sets can use the app's own icons or the vendored Lucide subset. Brand SVGs can retain their original colors. Assets carry a glyph or mark; labels, numbers, and level text belong in the app UI.

See [Style Kits](skills/mobile-asset-studio/styles/README.md), the [Quality Bar](skills/mobile-asset-studio/styles/_QUALITY_BAR.md), and the [Spec Format](skills/mobile-asset-studio/references/spec.md).

## Pack State and Revisions

- `spec.json` describes composer inputs; `asset-plan.json` records the pack's production requirements.
- Masters and supplied references are copied into the pack with provenance and hashes.
- `manifest.json` tracks planned, blocked, and completed work; reviewed exports appear in `INTEGRATION.md`.
- Default builds skip completed assets. `build --asset <id>` rebuilds one asset and requires a fresh visual review for it.
- `import-master` resumes or replaces one asset from an external source while preserving approved siblings.
- Edited or deleted generated files and destination collisions block replacement. Keep `.studio-state.json` with the pack.
- `integrate` copies reviewed resources and can merge supported static Expo config. Dynamic config and native metadata that need manual changes are described in the guide.

Revise the spec and import updated masters instead of editing generated files inside the pack. See [Production Tooling](skills/mobile-asset-studio/references/production.md) for exact commands.

## Design Standards

- Use glyphs that represent real actions or achievements in the app.
- Keep one visual construction and consistent optical weight within each set.
- Judge icons at their actual display size, with and without labels.
- Inspect transparency, edge quality, and placement on light and dark surfaces.
- Check launcher identity under platform masks and among neighboring icons.
- Record visual approval only after opening the latest preview images.

Automated checks measure dimensions, alpha behavior, visible pixels, safe zones, stroke, contrast, and silhouette distinctness where applicable. Device rendering, native builds, and store acceptance require separate verification.

## Tech Stack

| Component | Purpose |
| --- | --- |
| Python CLI | Static discovery, deterministic composition, pack state, and integration |
| Pillow | PNG export, density variants, previews, and pixel validation |
| resvg-py | SVG rendering; an installed `rsvg-convert` can be used instead |
| Vendored Lucide subset | Named glyphs with an ISC license notice copied into applicable packs |
| JSON specs and manifests | Reproducible inputs, provenance, and resumable delivery |

## Requirements

- Python 3.10+.
- Codex or Claude Code for app inspection and design decisions.
- Dependencies from `scripts/requirements.txt` inside the skill for production exports.
- An image viewer for visual approval.
- Supplied masters or an available image-generation tool for illustration work.

Installation and basic pack metadata use the Python standard library. Production rendering uses Pillow and an SVG renderer. Node.js is needed only if you choose the skills CLI installation route.

## Development and Verification

From this repository, after installing production dependencies:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -v
python3 scripts/check_repository.py
.venv/bin/python scripts/run_acceptance.py --output "acceptance-output/fresh run"
```

The acceptance runner requires Git and a new output directory. It installs both agent targets into fixture app repositories, exercises commands from an unrelated working directory, and records outputs and source-integrity checks. It does not fabricate visual approval.

For missing-artwork import checks, pass `--master` and `--master-provenance`; see [Fixture Acceptance](docs/acceptance.md). Existing evidence and its limits are documented in [Acceptance Results](docs/acceptance-results.md).

## Documentation

- [Agent Playbook](skills/mobile-asset-studio/SKILL.md)
- [Production Tooling](skills/mobile-asset-studio/references/production.md)
- [Spec Format](skills/mobile-asset-studio/references/spec.md)
- [Export Contract](skills/mobile-asset-studio/references/export-pipeline.md)
- [Visual Review](skills/mobile-asset-studio/references/visual-review.md)
- [Codex Handoff](docs/codex-handoff.md)
- [Claude Handoff](docs/claude-handoff.md)

## Third-Party Notices

The vendored Lucide glyph subset is covered by its [ISC license](skills/mobile-asset-studio/glyphs/LICENSE.lucide). Packs using those glyphs include the license notice in `licenses/`; retain it when distributing the assets. Supplied app artwork remains subject to its existing license.
