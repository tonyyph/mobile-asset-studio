# Production tooling

The agent traces architecture and active UI and fills the spec; `compose` generates masters for glyphs, badges and launchers. Scripts collect static facts, copy masters, rasterize, expand explicit export profiles, check pixels, stage changes and assemble handoff files. They do not infer a brand from token frequency. Read the visual guidance before authoring a plan.

## Setup and capability detection

All paths below are placeholders for the selected app and **installed** skill, independent of this source repository. Python 3.10+ is required. `pack.py` remains dependency-free; production uses Pillow and either the resvg-py wheel or an already installed `rsvg-convert`. The requirements file installs just two wheels, with no Node package or Cairo dependency.

```sh
python3 -m venv "/path/to/tooling/mobile-assets-venv"
"/path/to/tooling/mobile-assets-venv/bin/python" -m pip install -r "/path/to/app/.agents/skills/mobile-asset-studio/scripts/requirements.txt"
"/path/to/tooling/mobile-assets-venv/bin/python" "/path/to/app/.agents/skills/mobile-asset-studio/scripts/studio.py" capabilities
"/path/to/tooling/mobile-assets-venv/bin/python" "/path/to/app/.agents/skills/mobile-asset-studio/scripts/studio.py" discover --app-root "/path/to/app"
```

Use `.claude` instead of `.agents` for a Claude installation. Keep the environment outside the canonical skill folder so the installer never distributes dependencies. `capabilities` checks imports and installed executables, never the agent's name. It cannot introspect a host's tool registry: the agent must inspect that registry and invoke a real available image tool itself, then import its saved output. An absent image tool blocks only the missing artwork, not feasible vector siblings. No API credential or provider SDK is required by the pipeline.

Discovery does not execute app config or build files. It returns declared dependency versions, config keys, native directories, manifests, catalog slots, density filenames and relevant literal build settings. Dependency ranges are not proof of installed versions: the agent should inspect the selected lockfile when exact versions affect compatibility. Dynamic configs, substitutions, flavors or conflicting identities require source inspection and an explicit target/name decision. Unknown stacks may use explicitly specified generic bitmap outputs; native/Expo profiles require evidence.

## Plan before artwork

Save `plan.json` outside the pack and supply paths to masters relative to **the plan file** (absolute paths also work). App-root and pack CLI paths resolve from the shell's cwd. Output-parent resolves from the selected app root. Installed script resources resolve from `__file__`, never the app's cwd. Nothing reads this contributor repository after installation.

Plan version 1 fields:

- `brief`: verbatim Vietnamese/English request; `platforms`: explicit unique subset of ios/android/web/shared (use `shared` for React Native bundle images consumed by both platforms through one `require`: one `rn-image` export with platform `shared`, not separate ios/android exports to the same destination); optional `display_name` after agent resolution if static discovery cannot resolve it.
- `evidence`: entries with `kind` observed/inferred/requested and `value`. Observed entries require a discovered target `location` (optional line suffix); inferred entries require `confidence`. Write the active entry/import chain and reject unused tokens explicitly. Cross-workspace architectural reasoning stays with the agent; copy the relevant findings into the brief with provenance.
- `palette`: RGB hex `background` and `dark`; `direction`: motif, construction, palette roles, material, lighting, margins, optical weight, invariants, fidelity constraints and any departure from current styling.
- `assets`: semantic records with unique kebab-case `id`, requested `family`, semantic `role`, `purpose`, `display_size: [width,height]` in logical pixels, `method` vector/supplied/image-generation, `master` path or null, and `exports` profiles. Missing masters require a ready-to-run `art_brief`. Optional `background` opaque/transparent/mixed, `background_color`, fractional artboard `padding` (<0.5), and `references`: supplied logos/silhouettes/screenshots (paths relative to the plan). References are copied with hashes into `sources/<family>/<id>/references/` and listed in the design brief and any art brief, so a pack reopened without chat history still carries the identity it must preserve.

This is the plan shape `compose` writes. Hand-write a plan only for illustrations or supplied art; for a UI glyph like the one below, write a spec instead:

```json
{
  "version": 1,
  "platforms": ["ios"],
  "brief": "Create a transparent completion glyph for iOS; do not integrate.",
  "palette": {"background": "#F5F0E5", "dark": "#173C32"},
  "evidence": [
    {"kind": "observed", "location": "App.tsx:3", "value": "Entry imports active theme"},
    {"kind": "inferred", "confidence": "medium", "value": "24px filled glyph suits current rows; no capture"}
  ],
  "direction": "Use the existing ink and round terminals. 24x24 artboard, 2px safe margin. Flat single-color geometry, no lighting. Preserve supplied geometry if present.",
  "assets": [{
    "id": "completion", "family": "in-app", "role": "completion status",
    "purpose": "Mark a completed habit", "display_size": [24, 24],
    "method": "vector", "master": "masters/check.svg", "background": "transparent",
    "exports": [{"profile": "rn-image", "platform": "ios", "scales": [1,2,3], "destination": "src/assets/icons", "name": "completion"}]
  }]
}
```

For glyphs, badges and launcher marks, masters come from `compose` (see [the spec format](spec.md)); do not hand-author them. Other vector masters (supplied logos, custom marks) must follow these rules. SVG masters must be standalone true geometry with fonts outlined. Embedded raster, text, script, stylesheet and external-resource SVGs are rejected rather than mislabeled as editable vector artwork. Sources are copied byte-for-byte; their SHA256 and origin are recorded. Bitmap rendering scales/places them without redrawing supplied geometry. Do not choose a different mark to bypass fidelity constraints.

## Commands

For brevity these commands assume the skill script's directory is the cwd; absolute installed paths work identically:

```sh
python studio.py prepare --app-root "/path/to/app" --plan "/path/to/production/plan.json"
python studio.py build --pack "/path/to/app/App Name_mobile_assets"
python studio.py validate --pack "/path/to/app/App Name_mobile_assets"
```

`prepare` writes design-brief.md before copying artwork, a compact asset-plan.json, discovery facts and planned manifest records. Optional `--folder-name` overrides the whole sanitized name; `--output-parent` changes its parent. Existing packs are refused. `build` exports into a staged copy, creates full-size master PNGs, per-asset contact sheets and family sheets, and records pixel checks. Exports remain planned with null deliverable paths until actual visual review. Inspect the actual files, then attest only what you viewed:

```sh
python studio.py review --pack "/path/to/app/App Name_mobile_assets" --asset completion \
  --reviewer "agent image viewer or human" --notes "Viewed latest master and contact sheet; alpha edges, small-size meaning, light/dark placement and sibling weight pass."
python studio.py validate --pack "/path/to/app/App Name_mobile_assets"
```

`--asset all` reviews available candidates together, skipping blocked assets. This records a reviewer's attestation; the CLI cannot establish that someone actually viewed an image. Without an image viewer, leave the exports planned. The manifest, INTEGRATION.md and integration map list only completed deliverables.

Rebuild only one asset, invalidating only its previous visual approval:

```sh
python studio.py build --pack "/path/to/app/App Name_mobile_assets" --asset completion
```

Default build skips complete assets. Unrelated files remain intact. The pack owns only the files listed by hash in `.studio-state.json`; edited/deleted generated files block replacement. Do not edit that receipt to bypass detection. For intentional master changes, import an external revision rather than modifying the owned master in place. A sibling staging directory and writer lock preserve the last pack on export failure; stale locks require confirming no writer is active before removal. This guards ordinary failures, not sudden power loss during directory renames.

## Missing illustration and resume

When no source is available, build the feasible siblings and create `handoff/<id>-art-brief.md`, with the actual prompt and an exact import command for the current installed script. Missing artwork is blocked with no deliverable path. Invoke a real available host image-generation tool (or ask for a supplied master); save its output to disk and inspect it. Import it into the same pack:

```sh
python studio.py import-master --pack "/path/to/app/App Name_mobile_assets" --asset illustrated-reward \
  --source "/path/to/real master.png" --provenance "Actual tool/provider, prompt and supplied-reference details"
```

Import validates the source, records its hash/provenance, exports only that semantic asset, and preserves approved siblings. Review its new previews, then run `review --asset illustrated-reward`. No prompt is treated as an image. No raster is wrapped in SVG. Upscaling a raster master is refused; supply enough pixels for the highest requested density.

An optional provider adapter can be passed explicitly as JSON argv:

```sh
python studio.py capabilities --generator '["/absolute/path/to/adapter"]'
python studio.py build --pack "/path/to/app/App Name_mobile_assets" --asset illustrated-reward \
  --generator '["/absolute/path/to/adapter"]'
```

Protocol 1: `adapter --capabilities` must actually run and return JSON with `protocol: 1` and `image_generation: true`. For generation the script invokes `adapter --request request.json --output master.png` (no shell). The request contains the semantic asset, direction and palette; the adapter must invoke its real authorized provider and save a decodable sufficient-resolution raster. The pipeline inspects the returned file and requires visual review. Existing masters bypass generation. Provider credentials, consent, transport and errors belong to the explicit adapter; unavailable/failed adapters never trigger a fake substitute. A failed call rolls back the staged build. Host-tool import is the simplest provider-independent path.

## Integration

INTEGRATION.md includes exact sources/destinations, Expo proposal, density usage, pending work and local checks. Default commands never modify app source. Only this explicit command requests copying reviewed resources and merging supported static Expo config:

```sh
python studio.py integrate --pack "/path/to/app/App Name_mobile_assets"
```

It requires all planned exports complete, preflights every destination, refuses differing existing files, and rolls back copied bytes on ordinary write errors. Existing native metadata that needs replacement must be reviewed/merged manually; the guide provides exact files. Static Expo config merges preserve unrelated fields and plugin options. Dynamic config is never executed or automatically rewritten. Native membership, actual builds, device visuals and store acceptance remain separate checks. No dependencies, prebuilds, builds, commits or uploads are run by integration.
