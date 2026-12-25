# scene-kit

> **Step-by-step installation and setup: [INSTALL.md](INSTALL.md)**

A visual back-office editor → JSON → an animated component in React Native and React DOM.

```
Back office (SceneEditor)  ──save──▶  JSON + assets (CDN)  ──fetch──▶  parseScene()  ──▶  <SceneView />
                                                                                            ├─ @chiko111/scene-kit-native (iOS/Android)
                                                                                            └─ @chiko111/scene-kit-web    (web, mobile web)
```

| Package | What it is | Dependencies |
|---|---|---|
| `@chiko111/scene-kit-core` | zod schema, `parseScene`, types, helpers | `zod@4` |
| `@chiko111/scene-kit-web` | `SceneView` for React DOM, CSS animations | `react@19.2+` |
| `@chiko111/scene-kit-native` | `SceneView` for RN, Reanimated + expo-image | RN 0.81+ (New Arch), Reanimated 4, expo-image |
| `@chiko111/scene-kit-editor` | Back-office editor (React DOM) | `react@19.2+`, `@chiko111/scene-kit-web` |

## Installation

```bash
# Back office
npm i @chiko111/scene-kit-editor @chiko111/scene-kit-web @chiko111/scene-kit-core

# Web site
npm i @chiko111/scene-kit-web @chiko111/scene-kit-core

# React Native
npm i @chiko111/scene-kit-native @chiko111/scene-kit-core react-native-reanimated react-native-worklets expo-image

# Backend (validation before saving)
npm i @chiko111/scene-kit-core
```

The packages are ESM + `.d.ts`. `web` and `editor` are precompiled with React Compiler (auto-memoization even without the compiler in your project). All `@chiko111/scene-kit-*` packages share one version, so use the same version everywhere.

## Model

- **Layers**: `image` (static, animated WebP/GIF), `text`, `button`, `shape`. The order in `nodes` is the z-order.
- **Effects** (up to 4 per layer, each type once): `pulse`, `outlinePulse`, `float`, `fadeIn`. Plus `shadow`.
- **Actions** (whitelist, never code or a URL): `navigate { route, params? }`, `openPromo { promoId }`, `openGame { gameId }`.
- **Units**: `frame` is in % of the scene; everything else (font, radius, shadow, outline, float) is in `u` = 1% of the scene **width**. That is why it looks the same on every screen.
- **Colors**: theme tokens only (`primary`, `gold`…), no hex in the JSON. Each platform passes its own `palette` from `Colors.*`.

## React Native

```tsx
// PromoBanner.tsx — rendered inside <Suspense fallback={...}>
import { use } from 'react';
import { StyleSheet, View } from 'react-native';
import { useIsFocused, useNavigation } from '@react-navigation/native';
import { parseScene, type Palette, type Scene, type SceneAction } from '@chiko111/scene-kit-core';
import { SceneView } from '@chiko111/scene-kit-native';
import { Colors } from '@/constants/Colors';

const palette: Palette = {
  primary: Colors.primary,
  onPrimary: Colors.onPrimary,
  secondary: Colors.secondary,
  onSecondary: Colors.onSecondary,
  accent: Colors.accent,
  gold: Colors.gold,
  success: Colors.success,
  danger: Colors.danger,
  surface: Colors.surface,
  onSurface: Colors.onSurface,
  background: Colors.background,
  white: Colors.white,
  black: Colors.black,
};

const ALLOWED_ROUTES = new Set(['Home', 'Casino', 'LiveCasino', 'Sport', 'Promotions']);

// use() needs a stable promise → cached by URL. In production: your data layer (React Query etc.).
const sceneCache = new Map<string, Promise<Scene | null>>();

function loadScene(url: string): Promise<Scene | null> {
  const cached = sceneCache.get(url);
  if (cached) return cached;
  const promise = fetch(url)
    .then((res) => (res.ok ? res.text() : Promise.reject(new Error(`HTTP ${res.status}`))))
    .then((text) => {
      const result = parseScene(text);
      return result.ok ? result.scene : null; // invalid scene → nothing (or your fallback)
    })
    .catch(() => {
      sceneCache.delete(url); // allows a retry on the next mount
      return null;
    });
  sceneCache.set(url, promise);
  return promise;
}

type Props = { sceneUrl: string };

export function PromoBanner({ sceneUrl }: Props) {
  const scene = use(loadScene(sceneUrl));
  const isFocused = useIsFocused();
  const navigation = useNavigation();

  const handleAction = (action: SceneAction) => {
    switch (action.type) {
      case 'navigate':
        if (ALLOWED_ROUTES.has(action.route)) navigation.navigate(action.route, action.params);
        return;
      case 'openPromo':
        navigation.navigate('Promo', { id: action.promoId });
        return;
      case 'openGame':
        navigation.navigate('Game', { id: action.gameId });
        return;
    }
  };

  if (!scene) return null;

  return (
    <View style={styles.container}>
      <SceneView scene={scene} palette={palette} active={isFocused} onAction={handleAction} />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { marginHorizontal: 16 },
});
```

> `navigation.navigate(action.route, …)` depends on how your navigation is typed: map each route to a typed screen.

In a FlatList/FlashList, pass `active` from `onViewableItemsChanged` so that animations stop off screen. App background is handled internally (`AppState`).

**Requirements**
- New Architecture + RN 0.76+ (`boxShadow`, `borderRadius: '50%'`). Type-tested with RN 0.87.
- Reanimated 4 + `react-native-worklets` (the `react-native-worklets/plugin` Babel plugin).
- `expo-image` → in a bare workflow: `npx install-expo-modules@latest`.
- Shared values are accessed with `.get()/.set()`, which is compatible with React Compiler.

## Scene size in the frontend

A scene is never stretched or cropped: its proportions come from the back office (`aspectRatio`), and the frontend only sets the bounds. Everything inside (fonts, radii, shadows) is relative, so it looks the same at any size, only bigger or smaller.

| Prop | What it does |
|---|---|
| *(none)* | takes the full width of the slot, the height follows the aspect ratio |
| `maxWidth={600}` | no wider than 600, centred (for tablet/desktop) |
| `maxHeight={180}` | no taller than 180, the width shrinks proportionally |
| `fit="contain"` | fits entirely inside a slot with a fixed width **and** height, centred |

```tsx
// full-width banner, but at most 200 tall
<SceneView scene={scene} palette={palette} maxHeight={200} />

// fixed-size slot (RN: the height comes from the slot style)
<SceneView scene={scene} palette={palette} fit="contain" style={styles.slot} />
```

Rule for the back office: **the scene format should match the slot** (16:9 for a banner, 1:1 for a tile). With `contain`, a scene in a different format leaves empty bands on the sides or at the top and bottom. This is intentional, instead of distorting it.

## Web (React DOM)

```tsx
import { SceneView } from '@chiko111/scene-kit-web';

<SceneView scene={scene} palette={palette} fontFamily="Inter, sans-serif" onAction={handleAction} />
```

- CSS is injected once through React 19 `<style href precedence>`; there is no separate CSS file.
- Sizes use `cqw` (container query units) → all modern browsers.
- Automatic pause off screen (IntersectionObserver) and `prefers-reduced-motion`.

## Back-office editor

```tsx
import { parseScene, type Scene } from '@chiko111/scene-kit-core';
import { SceneEditor } from '@chiko111/scene-kit-editor';

<div style={{ height: '100vh' }}>
  <SceneEditor
    initialScene={existing /* already passed through parseScene */}
    palette={palette}
    fontFamily="Inter, sans-serif"
    routes={['Home', 'Casino', 'LiveCasino', 'Sport', 'Promotions']}
    maxUploadBytes={2 * 1024 * 1024}
    onUpload={async (file) => {
      const body = new FormData();
      body.append('file', file);
      const res = await fetch('/api/scene-assets', { method: 'POST', body });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const { url } = (await res.json()) as { url: string };
      return url; // https://cdn…
    }}
    onSave={async (scene: Scene) => {
      const res = await fetch(`/api/scenes/${scene.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(scene),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
    }}
  />
</div>
```

- The preview in the editor is **the same** `@chiko111/scene-kit-web` renderer → WYSIWYG.
- Drag to move, corners to resize (Shift keeps the proportions), arrows to nudge (Shift = 1%).
- Undo/redo (Ctrl/Cmd+Z, Ctrl/Cmd+Shift+Z): one drag or one typing session in a field = one step.
- Delete, Ctrl/Cmd+D (duplicate), Esc (deselect).
- Invalid values never get into the scene; Save validates again.
- The editor theme is changed through the `--ske-*` CSS variables.

**The server must validate too**: `parseScene(body)` in the API before saving. Client-side validation is not protection.

## Backend (Spring Boot / Java)

A ready example with endpoints, validation, storage and tests: [`examples/spring-boot`](examples/spring-boot). Java validates against `scene.schema.json`, which is generated from the same schema and ships in `@chiko111/scene-kit-core`. For a Node backend, use `validateScene()` from core.

## Why it is safe for the App Store / Google Play

The JSON is declarative data (positions, texts, tokens, whitelisted actions), not executable code. There is no `eval`, no expressions, no HTML and no arbitrary URLs. Images are `https://` only. Unknown effects/layers are skipped, and an unknown `version` returns `ok: false` → you show a fallback.

## Limitations (deliberate)

- Resizing by the corners ignores rotation (a rotated layer is sized in unrotated space). Rotation is set from its field.
- An animated GIF/WebP in the browser cannot be paused through `<img>`; only the effects pause. In RN, `expo-image` pauses it (`autoplay`).
- An image shadow is rectangular (box-shadow) on both platforms, so that they look the same. For a PNG/WebP with transparency, "bake" the shadow into the asset itself.
- The font is passed with `fontFamily` in every place: use the same one in the editor, web and app, otherwise text wraps differently.

## Development

```bash
npm install
npm run typecheck   # all four packages
npm test            # unit tests
npm run build       # tsup → packages/*/dist
npm run check       # all of the above at once (same as CI)
npm run demo        # https://localhost:5173 — editor + "app preview" (uses src/, no build)
npm run e2e         # Playwright test against the running demo
```

Inside the monorepo, packages resolve to `src/` through the `scene-kit-source` export condition (tsconfig `customConditions`, Vite/Vitest `resolve.conditions`). Published packages contain only `dist/`.

## Release

1. For every change: `npm run changeset` → choose patch/minor/major and write a description.
2. Push to `main` → a GitHub Action opens a **"chore: version packages"** PR (versions + CHANGELOG).
3. Merge that PR → the Action builds and publishes to npm with provenance.

One-time setup (already done):
- **Trusted publishing** for each package in npm: package → Settings → Trusted Publisher → GitHub Actions, user `chiko111`, repo `scene-kit`, workflow `release.yml`. No tokens, nothing to leak.
- GitHub repo → Settings → Actions → General → Workflow permissions: **Read and write** + **Allow GitHub Actions to create and approve pull requests**.

Published versions stay in npm forever; trusted publishing is only needed to publish new versions.
