# Asset spec (input to `studio.py compose`)

Save it as `spec.json` in a work folder **outside** the app source tree, or next to the pack. It is the only file you write by hand for composer-supported kinds (`glyph`, `badge`, `launcher`). `compose` turns it into `masters/*.svg`, `plan.json`, `compose-report.json` and `compose-preview.png` in the same folder.

```json
{
  "version": 1,
  "brief": "Verbatim user request, original language",
  "platforms": ["shared"],
  "display_name": "Optional; only if discover cannot resolve it",
  "evidence": [
    {"kind": "observed", "location": "src/theme/skins.ts:42", "value": "Primary button gradient #FFD25A -> #F5A623"},
    {"kind": "inferred", "confidence": "medium", "value": "Reward badges belong on the dark mission sheet"},
    {"kind": "requested", "value": "giữ đúng style hiện tại"}
  ],
  "palette": {
    "background": "#F2F4FA", "dark": "#111D31",
    "face": "#F5A623", "face_light": "#FFD25A", "edge": "#B86E00", "outline": "#0B0F2E", "glyph": "#3A1E00"
  },
  "style": "keycap",
  "shape": "squircle",
  "direction_notes": "Optional extra sentence for the design brief",
  "sets": [
    {
      "family": "rewards", "kind": "badge", "display_size": [48, 48],
      "exports": [{"profile": "rn-image", "platform": "shared", "scales": [1, 2, 3], "destination": "assets/rewards"}],
      "items": [
        {"id": "reward-score", "glyph": "trophy", "role": "Score mission", "purpose": "Badge for completing a score mission",
         "evidence": "src/engine/missions.ts:8"}
      ]
    }
  ]
}
```

## Fields

| Field | Rule |
|---|---|
| `palette.background`, `palette.dark` | Required. The app's light and dark surfaces where the assets appear. They are used for previews and separation checks. |
| `palette.<role>` | Every role the kit needs (see [style kits](../styles/README.md)), as `#RRGGBB`. Launchers also need `ground`. UI glyphs may set `surface` (the surface they sit on; defaults to `background`). |
| `style`, `shape` | Global defaults. Any set may override `style`, `shape`, `palette` (merged) and `weight`. |
| `sets[].kind` | `glyph` (transparent UI icon), `badge` (transparent plate + glyph) or `launcher` (mark on a solid `ground`). |
| `sets[].family` | Pack family folder: `in-app`, `rewards`, `app-icon`, … |
| `sets[].display_size` | Square logical size where it is shown, read from the consuming component. Launchers: the size is only used for previews; the profiles own export sizes. |
| `sets[].exports` | Export profiles exactly as in [production tooling](production.md), applied to every item in the set. For `rn-image`, the file name defaults to the item id. Launcher profiles (`expo-launcher`, `ios-appicon`, `android-launcher`) need the evidence those profiles demand. |
| `sets[].padding` | Launchers only: override the kit's tile padding (0–0.49). |
| `items[].glyph` | A name from the vendored Lucide library. Find one with `studio.py glyphs --search <English or Vietnamese words>`. |
| `items[].glyph_svg` | Instead of `glyph`: one of the app's own SVG icons or its brand mark (path relative to the spec). Its viewBox is trimmed to the drawn content. `glyph_mode`: `tint` (default; recolor to the `glyph` role) or `original` (keep brand colors; contrast is checked using the SVG's own hex colors). |
| `items[].glyph_png` | Instead of `glyph`: one of the app's own transparent PNG icons (≥ 96 px; use the largest density). It is tinted with the `glyph` role and gives a 1024 px PNG master. Badges and launchers only; plain UI icons should reuse the app PNG directly. |
| `sets[].consumer` | File that will `require` these images (e.g. `src/components/missions.tsx`). INTEGRATION.md then prints the exact relative path. |
| `themes` + `sets[].themes` | `themes` maps names to palette overrides (e.g. one per app skin, including that skin's `background`/`dark`). A set listing `themes: ["arcade","sunset"]` is built once per theme, with ids `<id>-<theme>`. |
| `sets[].allow_mixed_glyphs` | Leave unset. Compose refuses a set that mixes Lucide strokes with app icons, because they never look like one family. |
| `items[].evidence` | `path:line` where that meaning exists in the app. It becomes observed evidence and is validated by `prepare`. |

## Third-party glyphs

When any Lucide glyph is used, compose copies `LICENSE.lucide` next to the plan and lists it in `plan.third_party`. `prepare` copies it into the pack's `licenses/`, and the brief and INTEGRATION.md tell the user to keep the notice. The app's own icons carry the app's existing license.

## Revising after `prepare`

`prepare` copies masters into the pack. To change a master later, edit the spec, run `compose` into the same work folder, then run `import-master --asset <id> --source <work>/masters/<id>.svg --provenance "compose.py from spec.json"` for each changed id. Then view and `review` again. Do not edit pack masters in place.

## Kinds the composer does not build

A simple splash (the launcher mark centered on a color) is composed: add an `expo-splash` export to the launcher set, or make a second launcher set with the splash export and its own `ground`. Illustrations, mascots, photographic or painterly art, splash scenes and raster logos still go through `plan.json` directly (`method` `supplied` or `image-generation`; see [production tooling](production.md)). You may merge composer output and such assets into one plan before `prepare`.
