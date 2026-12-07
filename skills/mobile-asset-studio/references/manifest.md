# Manifest v1

`manifest.schema.json` is the JSON Schema (2020-12) interface for future consumers. `scripts/pack.py validate` enforces its structural rules plus file containment, existence, source/export directories, unique IDs/export paths and requested scope using Python alone. It does not decode images or prove the truth of a visual review. The production `studio.py validate` also checks decoded candidates/exports, pixel constraints and ownership hashes. Visual review is an explicit attestation after viewing actual previews; generated candidates remain planned with null file_path until then.

Root keys: `schema_version: 1`, `app` (display_name, selected target path/identifier, platforms), `requested_families` and `assets`. The selected target is provenance, not a runtime dependency of the pack. Record one asset per intended export, even if blocked. Native Contents.json/XML metadata also has records, with null dimensions and not-applicable background; parse checks and the corresponding source-art review gate completion. Initialization leaves assets empty; add the actual plan after discovery. An empty valid manifest is a scaffold, never a completed pack.

Every asset has:

- `id`: unique stable identifier; `family`: requested family ID; `purpose`: user-facing use; `platform`: one selected app platform (`ios`, `android`, `web`, or `shared`). Include shared in app platforms if planning shared assets.
- `file_path`: canonical pack-relative export path for **complete** assets only; otherwise null. No absolute paths, backslashes, `..`, or symlink escapes. File paths must be unique, exist, and start with `exports/`.
- `dimensions`: `{ "width": 1024, "height": 1024, "unit": "px" }` where applicable; null if no dimensions apply or a planned variant's dimensions are unresolved. Completed dimensional images must have measured values; the current structural validator cannot detect whether a file is an image.
- `background`: `opaque`, `transparent`, `mixed` (alpha and opaque regions), or `not-applicable`. Actual background color and alpha checks belong in notes/review.
- `source_master`: pack-relative existing file under `sources/`, required on completion; null allowed before a source exists. Preserve original editable artwork or authentic capture as appropriate.
- `status`: `planned`, `blocked`, or `complete`. Blocked requires a nonempty reason in notes. Complete requires an actual export and passed visual review. Non-complete records have null file_path and review. Failed exports are blocked, never complete.
- `review`: null until complete, then `{ "method": "tool/person and actual visual checks performed", "result": "passed" }`.
- `notes`: string for requirement evidence, background color, provenance, tool/version, unsupported checks and blockers. Detailed evidence can point to the brief or handoff.

Example planned record (dimensions illustrative, not a platform prescription):

```json
{
  "id": "icon-ios", "family": "app-icon", "purpose": "Home screen icon",
  "platform": "ios", "file_path": null,
  "dimensions": {"width": 1024, "height": 1024, "unit": "px"},
  "background": "opaque", "source_master": null,
  "status": "planned", "review": null, "notes": "Verify target icon requirements before exporting."
}
```
