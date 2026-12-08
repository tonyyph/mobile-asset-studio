# Production/export acceptance results

Implemented and checked on macOS with Python 3.14, Pillow 12.3.0 and resvg-py 0.5.0. The dependency metadata supports Python 3.10+, but that interpreter was not separately exercised. The renderer capability probe actually rasterizes a small SVG and the Pillow probe encodes/decodes a PNG. No image-generation capability is inferred from a host name.

## Exact setup and executed acceptance commands

Run from the repository root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r skills/mobile-asset-studio/scripts/requirements.txt
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -v
python3 scripts/check_repository.py
.venv/bin/python scripts/run_acceptance.py --output acceptance-output/final-run \
  --master acceptance-output/reward-master.png \
  --master-provenance acceptance-output/reward-generation.json
```

The real reward raster was generated using the session's actually exposed **image_gen.imagegen** tool. Its exact prompt, tool name and opacity request are saved in `acceptance-output/reward-generation.json` and copied into imported master provenance. The tool was asked for one matte paper-textured seedling in a terracotta pot on cream, with forest/terracotta palette, no text and generous margins. This was a real generated image, not a prompt file or vector substitute. A CLI subprocess cannot invoke a host tool that is not exposed to it; the agent invoked the available tool and then used the documented import command. A provider executable adapter is optional and must pass an actual capability probe.

For a fresh run, choose a new --output directory; the runner intentionally refuses to overwrite the completed evidence above. Without --master, its reward stays blocked with a ready-to-run art brief and an import command. The master is an input, not a bundled runtime dependency. Run the art brief with a real available tool, or supply a sufficiently large master, before passing that flag.

Full expanded commands (including installed paths with spaces), stdout, discovered facts and file trees are saved in:

- `acceptance-output/final-run/commands.log`
- `acceptance-output/final-run/visual-review-commands.log`
- `acceptance-output/final-run/final-refresh.log`
- `acceptance-output/final-run/tests.log`
- `acceptance-output/final-run/results.json`
- `acceptance-output/final-run/final-verification.json`
- `acceptance-output/final-run/approved-sibling-proof.json`
- `acceptance-output/final-run/external-repo-proof.json`

Generated evidence and dependencies are ignored by Git and remain outside the canonical skill.

## Automated checks actually run

**33 tests passed** in the final full suite. Repository checks passed for frontmatter, runtime reference portability, Python syntax, JSON/native fixture metadata and whitespace. The skill-creator quick validator passed in a temporary environment with PyYAML; the JSON Schema metaschema and all four real completed pack manifests passed jsonschema validation in that environment. Those validation-only packages were not added to runtime requirements.

| Case | Actual result |
|---|---|
| Expo garden, installed Codex path | 6 completed PNG exports: iOS icon, Android legacy/foreground/monochrome, iOS/Android splash sources |
| Bare React Native transit, installed Claude path | 6 completed onboarding PNGs: two scenes at 1x/2x/3x |
| Separate app paths containing spaces | Both `.agents/skills` and `.claude/skills` installed; commands executed from an unrelated directory and complete canonical files were copied |
| Read-only delivery | All 6 original Expo source files and all 8 original RN source files remain SHA256-identical in fixture copies; no source integration was invoked on the persistent acceptance apps |
| Missing illustration generation | 3 reward records blocked with null deliverable paths while feasible vector exports render |
| Real master import | Same pack resumed; 3 real raster density outputs created with imported master/provenance |
| Approved siblings during import | 6 previously visually approved outputs kept complete status; all sibling source/export SHA256 values unchanged |
| One asset rerun | Launcher rerender did not change splash exports; automated status test also verifies sibling approval is retained |
| Unrelated user files | `Resumable art/my-notes.txt` survived import and subsequent builds |
| Manual edit or output collision | Replacement refused before commit; existing bytes preserved |
| Failed/undersized import | Entire previous pack remains byte-identical after late export rejection |
| Transparent UI glyphs | True SVG source preserved; 24/48/72 PNG dimensions and alpha verified; SVG runtime export tested with declared existing support |
| Native resource profiles | Temporary native target reuses existing 120px/1024px iOS catalog slots and custom Android icon/roundIcon references; density layers and metadata parsed, decoded and validated |
| Integration | Explicit integrate is blocked before review and tested only on temporary app copies; default production commands leave source unchanged |
| Manifest deliverables | Every completed file exists, opens, matches declared dimensions/alpha and has a pack-contained master; candidate and ownership checksums match |

The fixture runner exercises each host's installed directory with Python. It is not a claim that the independent Claude host performed an autonomous acceptance session. Native adapter tests use clearly labeled synthetic reviewer attestations to test transitions, not real human/device approval. Actual artifact visual review is recorded separately below.

## External Git repository proof

A separate Git repository was initialized outside this authoring workspace, under a temporary directory named `mobile asset studio external repo .../Fixture app with spaces`. `git rev-parse --show-toplevel` confirmed its independent root. Both hosts' complete installed copies prepared and built their own packs from an unrelated cwd. The supplied production-input directory was moved away after prepare and before build; subsequent production used only copied pack-local masters. All pre-existing repo files remained byte-identical during production. Both installed copies were updated from the latest canonical folder and produced 6 completed, validated exports each; their actual files/sheets are byte-identical to the viewed fixture reference. The exact absolute paths and executed argv are retained in external-repo-proof.json. This temporary repo remains available until the OS cleans temporary storage; evidence logs remain in final-run.

## Actual visual checks

Used **view_image** on real PNG master renders, individual density contact sheets and the side-by-side transit family sheet. The reward's generated full raster and imported contact sheet were viewed before completion. The main launcher also has explicit 60px/120px circular/rounded mask studies with neutral neighbors on light/dark wallpapers, viewed after rendering. The visual-review command log records the actual reviewer and checks; completion was not granted by the renderer or schema alone.

Found and fixed before approval:

- Actual-size columns originally clipped larger transit scenes; sheets now size their columns/rows to fit full 1x and 2x logical examples.
- Mask/splash previews initially used the darkest placement color instead of the proposed background; those use configured cream now.
- Sprout leaf counters became true transparent geometry, preserving silhouette detail in monochrome; launcher/adaptive scale was adjusted for coherent optical size.

Final artifact observations: sprout reads at small masked size; cream-ground launcher and splash previews have clear margins, no canvas clipping and no baked preview background in alpha layers. Monochrome black/white examples preserve the counters. Raw forest foreground on forest has low contrast and is approved only as a layer on the configured cream background, not as standalone dark-theme UI art. Transit siblings retain the same rectilinear strokes/stations and one yellow focal element, with no baked text. The reward is a real opaque textured raster with no unwanted text or clipped pot/leaves.

Visual review does not establish native builds, simulator/device behavior, store acceptance, universal alpha-fringe detection, or rendered agreement between these source-only app fixtures and a real app capture. None of those checks were run. SDK 54 config proposals were checked against versioned official source; other SDKs require explicit compatibility evidence. The rsvg-convert fallback was not exercised here because resvg-py was available.

## Exact installed review/resume invocation

The commands below use the actual accepted fixture path. Setup/invocation for arbitrary apps is in the README and distributed production reference.

```sh
.venv/bin/python 'acceptance-output/final-run/Expo garden app/.agents/skills/mobile-asset-studio/scripts/studio.py' prepare \
  --app-root 'acceptance-output/final-run/Expo garden app' \
  --plan tests/acceptance-inputs/resume-plan.json --folder-name 'Approved sibling resume'
.venv/bin/python 'acceptance-output/final-run/Expo garden app/.agents/skills/mobile-asset-studio/scripts/studio.py' build \
  --pack 'acceptance-output/final-run/Expo garden app/Approved sibling resume'
```

At that point the reward was blocked. The actual viewer inspected the sibling sheets, then recorded their reviews using `review --asset sprout-launcher` and `review --asset sprout-splash`; complete exact argv/notes are in visual-review-commands.log. The subsequent real import was:

```sh
.venv/bin/python 'acceptance-output/final-run/Expo garden app/.agents/skills/mobile-asset-studio/scripts/studio.py' import-master \
  --pack 'acceptance-output/final-run/Expo garden app/Approved sibling resume' \
  --asset care-reward --source acceptance-output/reward-master.png \
  --provenance "Actual image_gen.imagegen tool and full prompt from reward-generation.json"
```

The executed command passed the complete JSON provenance content, not just the filename. After inspecting the new reward master/sheet, recorded `review --asset care-reward` with actual findings and validated the same pack. Final completed counts: garden 6, transit 6, resumable art 9, approved-sibling-resume 9. The latter two are separate test packs using the same reviewed sibling artwork.

## One real generated output tree

Actual tree at `acceptance-output/final-run/Native transit app/NORTH _ LINE_mobile_assets/`:

```text
NORTH _ LINE_mobile_assets/
├── exports/
│   └── illustrations/
│       ├── live-route/
│       │   └── ios/
│       │       ├── live-route.png
│       │       ├── live-route@2x.png
│       │       └── live-route@3x.png
│       └── station-map/
│           └── ios/
│               ├── station-map.png
│               ├── station-map@2x.png
│               └── station-map@3x.png
├── handoff/
│   └── integration-map.json
├── previews/
│   └── illustrations/
│       ├── family-contact-sheet.png
│       ├── live-route-contact-sheet.png
│       ├── live-route-master.png
│       ├── station-map-contact-sheet.png
│       └── station-map-master.png
├── sources/
│   └── illustrations/
│       ├── live-route/
│       │   ├── master.svg
│       │   └── provenance.json
│       └── station-map/
│           ├── master.svg
│           └── provenance.json
├── .studio-state.json
├── INTEGRATION.md
├── asset-plan.json
├── design-brief.md
├── discovery.json
├── integration-guide.md
├── manifest.json
├── pixel-checks.json
└── review-log.json
```

Both fixture trees and each resume tree were inspected; full tree text files remain in final-run. See [Claude handoff](claude-handoff.md) for remaining device/rendered-fixture and additional-platform work.

## First-user evaluation (2026-12-07, Claude Code host)

Fixture copies were cloned into temporary Git checkouts outside this repository and installed with `scripts/install.py`, following the README. Commands were run from an unrelated cwd with a separate venv.

Brief 1 (vi, app icon + 4 transparent action icons) ran on Expo garden plus a 4-action `src/ActionBar.tsx`, added only in the temp checkout. The unmodified fixture has no actions. Brief 2 (en, illustrated launcher + transparent reward badge, supplied silhouette) ran on Expo garden with an image tool deliberately treated as unavailable. On bare RN transit, native launcher profiles were correctly refused (no `.appiconset`, no `android:icon`).

Defects found and fixed in canonical source, each rerun from a fresh install:

1. Guidance did not require mapping "main action" glyphs to actions that actually exist (`asset-families.md`, `ui-tracing.md`).
2. Per-platform `rn-image` exports collided with an unhelpful error. The error now names the destination and points to `shared` (documented in `production.md`).
3. A malformed SVG master produced a raw Python traceback. It now reports a `ValueError` naming the file.
4. Preview tiles enlarged with LANCZOS painted a false halo (16/255 over ink) that is absent from the exports. Enlargement now uses nearest-neighbour.
5. **`integrate` on a pack inside a copied or moved checkout wrote into the original checkout.** The app is now located relative to the pack and identity-checked, with `--app-root` as an override. INTEGRATION.md and resume commands are refreshed to current paths.
6. Supplied references (logo/silhouette) were not carried in the pack. The new plan field `references` copies them with hashes and lists them in the design brief and art brief.
7. The art brief omitted technical requirements, so an opaque master failed with "exceeds 66dp safe zone". It now lists minimum pixels and alpha requirements, and opaque masters for transparent targets fail with the cause.

Visual checks actually performed with the host image viewer: launcher mask sheets, glyph contact and family sheets, badge sheets, and the imported launcher sheets. The resumed launcher master is a developer-supplied resvg raster, not image-generation output. Not performed: invocation by an independent Codex host (only its installed path ran, under Claude Code), real image generation, native builds, simulators or devices, store checks.

## Deterministic composer and cold-agent evaluation (2026-12-08, Claude Code host)

The skill was redesigned on the model of a template/spec skill:
- The SKILL.md playbook has a question gate.
- `compose` is a deterministic generator built on a vendored Lucide 1.88.0 subset of 271 glyphs (ISC) with Vietnamese aliases.
- There are four style kits with numeric construction and a measurable quality bar.
- QA checks stroke ≥ 1.5 px at display size, WCAG 3:1 non-text contrast and pairwise silhouette overlap ≤ 0.80.

Tests: 47 unit/integration tests pass, including compose → prepare → build → review → validate on the garden fixture and byte-identical recomposition.

Cold-agent runs used `claude -p` (Claude Code 2.1.337). The skill was freshly installed into rsync copies of the real Auryn app (Expo 58), excluding node_modules, Pods and .git. The agent had no other context.

**Run B**, brief "Làm icon cho app này":
- The skill loaded and the repo was probed correctly: existing launcher, splash and Kenney icon set were found, and 10 missions in 6 kinds with `path:line`.
- No files were created.
- One message asked 3 questions, each with a default.
- Defect: it offered numeric labels inside badges, which the composer cannot render. SKILL.md now forbids text in assets, and there is a common-mistakes row for it.

**Run A**, complete brief: 6 transparent reward badges, keep the Arcade style, pack only:
- The agent wrote `spec.json` outside the app (keycap/squircle, 6 glyphs, each citing `src/engine/missions.ts:<line>`, palette cited to `src/theme/skins.ts`).
- Compose QA passed 27/27. The agent raised the weight to 2.6 after viewing.
- prepare/build/review/validate gave PASS for 18 records.

Independent verification (by the evaluating session, not the agent):
- The app source hash list was identical before and after, excluding `.claude/` and the pack.
- All 6 pack masters are byte-identical to the composer output; no hand-drawn SVG.
- `validate` PASS.
- The family contact sheet was viewed: a consistent set, legible on light and Arcade navy.

Not verified: the Codex host, `npx skills add` from a published GitHub repo, integration, device or simulator builds.

## Completion round (2026-12-08)

Added:
- App SVG/PNG glyphs and brand SVG launchers, with viewBox trimmed to content.
- Per-skin `themes`.
- Refusal of mixed glyph constructions.
- Similarity thresholds calibrated on 18 confusable and 10 distinct Lucide pairs: fail > 0.60, warn > 0.45. Filled icons are compared by contour.
- A warning for "icon in an icon" launchers.
- Third-party licenses copied into the pack's `licenses/`.
- The spec stored in the pack as `sources/spec.json`.
- Consumer-relative `require` paths.
- Discovery skips undeclared nested packages.
- Expo SDKs 54–58 verified against versioned sources.
- Launcher ground used for the adaptive icon and splash background (bug fixed).
- Family sheet labels no longer overlap.
- Unique work folders.
- CI workflow.

Tests: 52 pass.

`npx skills add tonyyph/mobile-asset-studio -a claude-code -y` installed commit 100dd50 with all folders.

Cold-agent matrix (fresh installs, no other context). The app source was unchanged in every run (hash lists):

| Run | Host | Brief | Result |
|---|---|---|---|
| Auryn vague | Claude | "Làm icon cho app này" | Asked 4 questions with defaults; nothing created |
| Transit actions | Claude | Icons for home-screen actions | Found no tappable actions; refused to invent; asked |
| Auryn themes (partial) | Claude | Badges per skin, prefer app icons | Correctly asked: Kenney covers 3/6 meanings and mixing is refused |
| Garden ×2 | Claude | App icon + splash | Both delivered; launcher masters byte-identical across the two runs. Found the adaptive ground bug (fixed) |
| Garden | Codex | Same | Found the skill unprompted; delivered via compose; used a plate-in-tile launcher (rule + warning added) |
| Garden (after fixes) | Codex | Same | Line launcher on cream; no extra files in pack; 5/5 validate |
| Auryn themes (complete) | Claude | 6 kinds × 3 skins, Lucide, gold | 18 badges, 54 exports, validate PASS; found family-sheet label overlap (fixed) |

Visual checks by the evaluating session: the garden launcher masks (Codex) and the Auryn 18-badge family sheet regenerated with the fix.

Not verified: device or simulator builds, store submission, integration into a real app.
