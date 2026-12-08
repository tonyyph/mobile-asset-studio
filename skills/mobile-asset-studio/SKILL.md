---
name: mobile-asset-studio
description: Use when making app icons, launcher icons, in-app action icons, reward/achievement badges, splash or illustration assets for an existing React Native or Expo app, matched to its current style. Triggers on app icon, launcher, adaptive icon, icon set, badge, reward, transparent icon, splash, "làm icon", "icon app", "huy hiệu", "giữ đúng style", "nền trong suốt", mobile assets.
---

# Mobile Asset Studio

## Core principle

**The composer draws. You decide.** `scripts/compose.py` owns all geometry for UI glyphs, badges and launcher marks: Lucide glyphs placed in fixed style-kit constructions, with measured QA. Your job is to find out what the app really looks like and fill a small JSON spec. Then you run the commands, look at every preview, and report honestly. **Do not hand-write SVG masters for these kinds.** Hand-drawn masters were the main source of inconsistent results.

All paths below are relative to **this skill's directory** (`<SKILL_DIR>`, the folder that holds this file), not the app. Answer in the user's language.

## Step 0: Setup and probe (no questions yet)

```bash
python3 -m venv "$HOME/.cache/mobile-asset-studio-venv"     # once; keep it outside the app
"$HOME/.cache/mobile-asset-studio-venv/bin/pip" install -q -r "<SKILL_DIR>/scripts/requirements.txt"
PY="$HOME/.cache/mobile-asset-studio-venv/bin/python"
"$PY" "<SKILL_DIR>/scripts/studio.py" capabilities
"$PY" "<SKILL_DIR>/scripts/studio.py" discover --app-root "<APP>"
ls -d "<APP>"/*_mobile_assets 2>/dev/null       # an existing pack is never overwritten
```

If `discover` lists several plausible app targets, ask which one before anything else. If a pack already exists, ask: "Revise the existing pack, or make a new one with `--folder-name`?"

Then trace the active UI ([trace the active UI](references/ui-tracing.md)): entry → navigator → 3–4 real screens → theme, colors, icon component and size, buttons. Note `path:line` for every color and every action or meaning you might turn into an asset. Look at shipped imagery: the existing launcher, `design/` and screenshots.

## Step 1: Gather input (ask only what the repo cannot answer)

You need all five before composing. Fill each from the repo when you can, citing it. Ask **one message** with only the missing ones, numbered, each with your proposed default. **Do not compose anything until the user answers.**

1. **Which assets and how many**: launcher, UI icons, badges or rewards, splash, illustrations. A vague request ("làm icon cho app") never implies all families.
2. **What each item means**: for UI icons, the real actions on the traced screens; for badges, the real categories or achievements (mission kinds, levels…). Present the found list. If the user asked for N and the app has fewer, say so and ask. Never invent.
3. **Style kit**: proposed from evidence using the [style kit table](styles/README.md). Ask only if the evidence conflicts or the user wants a change.
4. **Platforms and where the files go**: `shared` RN bundle images, Expo config, native catalogs. Read the existing asset folders.
5. **Integrate or deliver only**: the default is to deliver a pack and leave app source untouched.

Only offer what the composer can build: one glyph per item, no text, numbers or labels inside assets. Tiers or levels (256, 5K, level 3) are shown by the app's own text next to one shared badge, or by a separate tier set with another `face`/`plate`.

If the user already said "đúng style hiện tại / keep the current style", don't ask about style. Don't ask about anything that is already in the brief.

## Step 2: Write the spec

1. Read [the quality bar](styles/_QUALITY_BAR.md), then the chosen kit's page in `styles/`.
2. Map palette roles to traced theme values (`observed` evidence with `path:line`). Derive a missing role only from a sourced color and mark it `inferred`.
3. Pick one glyph per meaning:

   ```bash
   "$PY" "<SKILL_DIR>/scripts/studio.py" glyphs --search "phần thưởng hằng ngày"
   ```

   Choose the glyph whose literal picture is the meaning (`trophy` for score, `zap` for combo). **App icons first:** if the app ships icons (SVG or PNG) for the set's meanings, use `glyph_svg`/`glyph_png` with those files for every item, and the brand SVG as the launcher glyph (`glyph_mode: "original"`). Never mix app icons and Lucide in one set.
4. If the app has several themes or skins the assets appear on, declare `themes` with each skin's cited colors so every skin gets its own set.
5. Set `consumer` to the file that will display the images.
6. Write `spec.json` in a **new, uniquely named** work folder outside the app (`WORK=$(mktemp -d "${TMPDIR:-/tmp}/mobile-assets-XXXXXX")`), following [the spec format](references/spec.md). Never reuse a work folder you did not create in this session.

## Step 3: Compose until QA passes, then look

```bash
"$PY" "<SKILL_DIR>/scripts/studio.py" compose --spec "<WORK>/spec.json"
```

- Each FAIL line ends with `Fix:`. Change the **spec** (glyph, weight, palette role, display size), never the SVG. Rerun until it prints `Compose QA PASS`.
- Open `<WORK>/compose-preview.png` with your image viewer. Go through the quality bar's auto-reject list. In particular: can you name every item at 1x without its label? Does each set look like one shelf? Fix by changing the spec, and repeat.

Families the composer does not build (illustrations, splash scenes, supplied logos) follow [visual guidance](references/visual-guidance.md), [the design brief](references/design-brief.md), [family production rules](references/asset-families.md), [choosing and executing a direction](references/art-direction.md) and [the worked examples](references/worked-examples.md). Add them to `plan.json` before preparing.

## Step 4: Build the pack

```bash
"$PY" "<SKILL_DIR>/scripts/studio.py" prepare --app-root "<APP>" --plan "<WORK>/plan.json"
"$PY" "<SKILL_DIR>/scripts/studio.py" build --pack "<APP>/<Name>_mobile_assets"
```

`prepare` refuses invalid evidence locations and unsupported profiles. Fix the spec or plan and recompose; don't weaken the evidence. Export profile rules are in [production tooling](references/production.md) and [the export contract](references/export-pipeline.md).

## Step 5: Final QA gate

1. Open the pack's `previews/` sheets (family sheet, contact sheets, launcher masks) and look at them ([visual review](references/visual-review.md)).
2. Re-run the auto-reject list. If anything is a "yes", edit the spec, run `compose`, then `import-master` for the changed ids (see [the spec format](references/spec.md)) and view again.
3. Only after viewing, attest. Write in the notes what you actually saw:

   ```bash
   "$PY" "<SKILL_DIR>/scripts/studio.py" review --pack "<PACK>" --asset all --reviewer "<your image viewer>" --notes "<what you checked>"
   "$PY" "<SKILL_DIR>/scripts/studio.py" validate --pack "<PACK>"
   ```

Run `integrate` only when the user asked for integration in Step 1. Rules for the manifest and runtime are in [the manifest rules](references/manifest.md), [the runtime contract](references/runtime-contract.md) and [discovery to delivery](references/workflow.md).

## Common mistakes

| Mistake | Fix |
|---|---|
| Hand-wrote an SVG master for an icon, badge or launcher | Delete it. Express it as a spec item and run `compose` |
| Made N icons because the user said N, though the app has fewer actions | Report the real list and ask (Step 1) |
| Picked a glyph because it looks nice, not because it means the thing | Use `glyphs --search` with the meaning's words; cite the meaning's `path:line` |
| Palette from the most frequent color in the repo | Use colors reached by an import chain from a routed screen |
| Fixed a FAIL by editing the generated SVG | Change the spec and recompose; generated SVGs are outputs |
| Edited a master inside the pack | `compose` into the work folder, then `import-master` |
| Ran `review` without opening the previews | Never. Open the image first, then write what you saw in `--notes` |
| Made separate ios and android `rn-image` exports for one bundle image | One export with platform `shared` |
| Asked all five Step 1 questions when the repo answered three | Ask only the missing ones, with defaults |
| Composed before the user answered Step 1 | Stop, ask, wait |
| Mixed app icons and Lucide glyphs in one set | Use app icons for all items, or put missing meanings in their own Lucide set |
| Brand launcher looks small | Use the brand SVG as `glyph_svg` with `glyph_mode: "original"`; compose trims its built-in margins |
| One badge set for a multi-skin app | Declare `themes`, one per skin, with that skin's cited colors |
| Launcher = rounded plate inside the tile | Use `line` on a full-bleed ground; plates only when the plate is the brand mark |
| Wrote extra notes/files into the pack | Never write into the pack yourself; compose saves the spec there, and hand-off text goes in your reply |
| Promised numbers or words inside a badge | Assets carry no text; the UI renders the label beside the badge |

## Hand-off (in this order)

1. **Where the files are**: the pack path, and the exports folder per family.
2. **What was made**: a table of item → meaning → glyph → `path:line` evidence.
3. **Style decision**: the kit, shape and palette roles with their sources, plus anything inferred.
4. **QA**: compose and build checks passed (counts), and which preview images you actually viewed. List warnings verbatim.
5. **How to use it**: the exact `require(...)` or config lines from `INTEGRATION.md`, with paths relative to the consuming file.
6. **Not done / not verified**: integration, device or simulator build, store checks, any blocked asset.
7. Offer the next step, e.g. "I can integrate these into `<file>` or adjust any glyph or color."
