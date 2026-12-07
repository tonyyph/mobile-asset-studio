# Trace the active UI

Goal: find out what the selected app actually renders, not which colors are most common in the repository. Write each finding as an evidence entry (`observed`, `inferred`, `requested`) with a short repo-relative path.

## Path to follow

1. **Entry point.** Start from the selected target's entry: `package.json` `main`, `index.js` `registerRootComponent`/`AppRegistry.registerComponent`, the Expo Router `app/` directory or `expo-router/entry`. When a build variant was requested, start from the config or flavor that selects it (`app.config.*` profile, `eas.json`, Android `productFlavors`, iOS scheme or xcconfig).
2. **Navigation.** From the root component, find the navigator or router and the first screens a user sees: launch or onboarding, home, and one main list or detail screen. Three or four screens are usually enough. Note which screens are behind feature flags or are never routed.
3. **Follow imports.** In each sampled screen, follow imports into components, `ThemeProvider` and context values, token or theme modules, `useColorScheme` branches, font loading (`useFonts`, `expo-font`, native font resources), icon libraries (`@expo/vector-icons`, `react-native-vector-icons`, SVG components, icon sprites), and imagery (`require('./assets/…')`, `Image` sources, native `res/drawable*` and `Assets.xcassets`).
4. **Themes and variants.** Record which theme is selected and how: `userInterfaceStyle` in Expo config, `Appearance`/`useColorScheme` branches, a persisted user setting, or a hard-coded theme. If both light and dark render, record both palettes as one paired system. For brand or white-label variants, trace only the requested variant and name it in the brief.
5. **Shipped imagery.** Existing launcher icons, splash images, logos and illustrations are the strongest identity evidence after explicit user direction. Look at them (see the review guidance) before proposing anything new.

## Weighing evidence

- Evidence reached by a traced import from a routed screen outweighs a file that merely exists. A token file with no live import path is a **rejected clue**. Name it once in the brief so nobody revives it later.
- How often a color appears says nothing about whether it is used. Legacy themes, storybook stories, tests and generated code can outnumber live styles.
- A value is only "active" when you can name the path that leads to it, for example `index.js → App.tsx → src/theme.ts`.
- Conflicts between platforms, variants or themes are facts to record, not noise to average away.

## Screenshots

When screenshots are supplied or can be captured, inspect them as images. Record origin (supplied/captured), platform, screen, theme and app version if known. Compare them with the traced source: matching colors, corner radii, type weight, icon style. If they disagree, say which one you followed and why. Usually the screenshot wins for the version it shows, and the source wins for the current branch. Ask only if the difference changes identity.

Without screenshots, label every visual conclusion drawn from code as `inferred` and give a confidence level, e.g. `inferred: dense rows read as utilitarian (medium; no rendered capture)`. Never describe how something "looks" as observed when you only read style values.

## Minimum record before direction

- Selected target, variant and theme(s) with the path chain that proves them.
- Palette with roles (background, surface, ink, accent/signal) and source lines.
- Shape cues: corner radius, stroke vs. fill, density, spacing.
- Type cues: family if loaded, weight and case habits (e.g. uppercase tracking).
- Existing icon family and shipped imagery, or an explicit "none found".
- When UI icons are requested: the actions or controls each sampled screen exposes (label, `path:line`), or "none found".
- Rejected clues and unresolved questions.
