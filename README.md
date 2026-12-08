# mobile-asset-studio

A reusable skill for Codex or Claude Code working independently in an existing mobile app repository. The canonical distributable is **`skills/mobile-asset-studio/`**.

**The composer draws; the agent decides.** For app icons, in-app action icons and reward badges, the agent traces the real app, asks only for inputs the repo cannot answer, and fills a small `spec.json`: a style kit, palette roles cited from theme files, and one named glyph per real meaning. `studio.py compose` then generates every SVG master deterministically, from a vendored Lucide subset (ISC) placed in fixed style-kit constructions (`line`, `flat`, `keycap`, `sticker`). It also measures QA: stroke at display size, WCAG contrast and silhouette distinctness. The same spec always produces the same bytes. Glyphs can also be the app's own SVG/PNG icons or its brand SVG (margins trimmed, colors kept or tinted). One spec can declare per-skin `themes`. Third-party license texts travel into the pack's `licenses/`, and INTEGRATION.md prints `require` paths relative to the consuming file. The production CLI then exports platform variants, builds review sheets, validates files and supports resumable delivery. Illustrations and supplied art still use the plan/import path. No provider or host name is assumed.

What the agent follows: [`SKILL.md`](skills/mobile-asset-studio/SKILL.md) (step-by-step playbook), [`styles/`](skills/mobile-asset-studio/styles/README.md) (kits + measurable quality bar) and [`references/spec.md`](skills/mobile-asset-studio/references/spec.md) (spec format).

### Install with the skills CLI

```sh
npx skills add tonyyph/mobile-asset-studio -a claude-code   # or -a codex; repo layout is skills/<name>/SKILL.md
```

The local installer below does the same with a SHA256 receipt.

## Setup and installation

Python 3.10+ is required. Basic installation and pack metadata need only the standard library. Production uses Pillow and resvg-py (two wheels, no Node/Cairo dependency); an installed `rsvg-convert` can replace resvg-py.

From this repository:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r skills/mobile-asset-studio/scripts/requirements.txt
python3 scripts/install.py --project "/path/to/My Mobile App" --target codex
python3 scripts/install.py --project "/path/to/My Mobile App" --target claude
python3 scripts/install.py --project "/path/to/My Mobile App" --target both
```

From elsewhere, use the installer's absolute path:

```sh
python3 "/path/to/mobile-asset-studio/scripts/install.py" --project "/path/to/My Mobile App" --target both
```

Codex destination: `.agents/skills/mobile-asset-studio/`. Claude destination: `.claude/skills/mobile-asset-studio/`. The installer copies the complete canonical directory and adds a SHA256 receipt. Repeat the same command to update an unchanged installation. Edited, added or deleted installed files block replacement before either requested target is changed. Preserve/move the modified copy or restore your edits before reinstalling; there is no force option. Differing unmanaged copies are preserved; identical copies can be adopted. Symlink contents and destinations outside the project are rejected.

Both targets are preflighted first; replacement is staged per target with rollback if its rename fails. There is no cross-target transaction or protection against concurrent edits to the canonical folder. Receipts detect accidental changes, not malicious tampering. Keep virtual environments and generated output outside the canonical directory.

An installed skill needs no access to this authoring repository. Set up tooling separately:

```sh
python3 -m venv "/path/to/tooling/mobile-assets-venv"
"/path/to/tooling/mobile-assets-venv/bin/python" -m pip install -r "/path/to/My Mobile App/.agents/skills/mobile-asset-studio/scripts/requirements.txt"
```

## Invoke inside an app

Ask either agent to use `mobile-asset-studio`:

> Tạo app icon và splash cho app này, giữ tên Vườn Nhỏ và màu UI đang dùng. Target iOS và Android. Chưa tích hợp vào app.

The agent inspects entry/import/theme/config paths and supplied images, asks one batch of questions for missing required inputs, writes `spec.json`, runs `compose` until its QA passes, views the preview, and then runs `prepare`/`build`/`review`/`validate`. For illustrations it writes a plan and invokes a real available image tool. See the [production commands and plan format](skills/mobile-asset-studio/references/production.md). Capability probes, source inspection and planned platform constraints come before artwork. Never execute arbitrary app config for a display name.

Exact installed commands (substitute `.claude` for `.agents` when appropriate):

```sh
"/path/to/tooling/mobile-assets-venv/bin/python" "/path/to/My Mobile App/.agents/skills/mobile-asset-studio/scripts/studio.py" capabilities
"/path/to/tooling/mobile-assets-venv/bin/python" "/path/to/My Mobile App/.agents/skills/mobile-asset-studio/scripts/studio.py" discover --app-root "/path/to/My Mobile App"
"/path/to/tooling/mobile-assets-venv/bin/python" "/path/to/My Mobile App/.agents/skills/mobile-asset-studio/scripts/studio.py" prepare --app-root "/path/to/My Mobile App" --plan "/path/to/art direction/plan.json"
"/path/to/tooling/mobile-assets-venv/bin/python" "/path/to/My Mobile App/.agents/skills/mobile-asset-studio/scripts/studio.py" build --pack "/path/to/My Mobile App/Vườn Nhỏ_mobile_assets"
```

`prepare` accepts `--output-parent` (relative to app root or absolute) and `--folder-name` (whole sanitized folder override). Master paths are relative to the plan file, not the cwd or installed skill. Only requested families are produced. Existing packs are refused by prepare; reruns use build/import. App source stays unchanged unless `integrate` is explicitly invoked.

Inspect the generated masters, individual sheets and family sheets before recording review:

```sh
"/path/to/tooling/mobile-assets-venv/bin/python" "/path/to/My Mobile App/.agents/skills/mobile-asset-studio/scripts/studio.py" review --pack "/path/to/My Mobile App/Vườn Nhỏ_mobile_assets" --asset all --reviewer "actual viewer/person" --notes "Actual visual checks performed and fixes verified"
"/path/to/tooling/mobile-assets-venv/bin/python" "/path/to/My Mobile App/.agents/skills/mobile-asset-studio/scripts/studio.py" validate --pack "/path/to/My Mobile App/Vườn Nhỏ_mobile_assets"
```

Only reviewed assets receive completed deliverable paths. Missing illustration generation leaves feasible vectors usable and writes a production brief plus an exact `import-master` resume command. Import exports that asset in the same pack without rebuilding approved siblings. Rerun one asset with `build --asset <id>`; generated-file edits/deletions and collisions are detected before replacement. Unrelated files are preserved. The [export profiles](skills/mobile-asset-studio/references/export-pipeline.md) distinguish Expo config assets, native catalog/resource layouts, adaptive/monochrome layers and alpha-preserving UI bitmaps. The pack's **INTEGRATION.md** contains actual paths, config proposals, usage and local verification commands.

## Checks and fixture acceptance

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -v
python3 scripts/check_repository.py
.venv/bin/python scripts/run_acceptance.py --output "acceptance-output/fresh run"
```

The acceptance runner needs Git and initializes fresh fixture repositories in paths containing spaces, then installs, exercises the Codex and Claude installed directories from an unrelated cwd, builds both fixture plans, checks source hashes and reruns one asset. It saves exact commands, results and real output trees. The requested output directory must not already exist; use a new name for a fresh acceptance run.

To exercise missing generation followed by a real master import:

```sh
.venv/bin/python scripts/run_acceptance.py --output "acceptance-output/import run" --master "/path/to/generated or supplied reward.png" --master-provenance "/path/to/generation details.json"
```

Use the ready-to-run art brief in `tests/acceptance-inputs/resume-plan.json` or the pending pack handoff. Source masters must be large enough for 720px exports; the pipeline refuses raster upscaling. Without `--master` the reward stays blocked. The runner never fabricates visual approval; inspect its resulting previews and then invoke review. The unit suite uses clearly labeled synthetic review attestations to test status transitions; those are not claimed as actual visual inspection.

See [acceptance results](docs/acceptance-results.md), [fixture contracts](docs/acceptance.md), and [Claude handoff](docs/claude-handoff.md). Fixtures remain source-only discovery samples, not validated native shells. Local file checks and actual artifact review do not prove native builds, device behavior or store acceptance.
