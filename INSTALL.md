# scene-kit — installation and setup

Animated banners and blocks that marketing arranges in the back office and the application (React Native and web) shows without a new release.

```
Back office (editor) ──save──▶ Backend (2 endpoints) ◀──load── Application (RN / web)
```

---

## 1. What is needed from the backend

**Only two endpoints.** The backend does not validate or understand the content. It stores JSON and returns it.

| Endpoint | What it does | Protection |
|---|---|---|
| `PUT /scenes/{id}` | stores the request body (JSON) under this `id` | **signed-in back-office users only** |
| `GET /scenes/{id}` | returns the stored JSON (or 404) | public |

- `id` is `A–Z a–z 0–9 _ -`, up to 64 characters. Reject everything else (protection against path traversal).
- Recommended: `Cache-Control: max-age=60` on the GET. Changes reach the applications within 1 minute.
- Save error: a non-2xx status and optionally `{"error": "text"}`, which the editor shows.

**Optional third endpoint for uploading images** from the editor:
`POST /scene-assets` (multipart, field `file`) → `{"url": "https://…"}`. Without it, images are added by pasting a URL from your CDN.

> If the backend is Spring Boot and you want ready code with validation, version history and upload: `examples/spring-boot`.

---

## 2. Back office (React web)

```bash
npm i @chiko111/scene-kit-editor @chiko111/scene-kit-web @chiko111/scene-kit-core
```

Requires React 19.2+.

```tsx
// sceneApi.ts — one place for the URLs
import { createSceneClient } from '@chiko111/scene-kit-core';

export const sceneApi = createSceneClient({
  loadUrl: (id) => `https://api.example.com/scenes/${id}`,
  saveUrl: (id) => `https://api.example.com/scenes/${id}`,
  uploadUrl: 'https://api.example.com/scene-assets', // optional
  headers: async () => ({ Authorization: `Bearer ${await getToken()}` }), // or credentials: 'include'
});
```

```tsx
// ScenePage.tsx — back-office page: /scenes/:id
import { Suspense, use } from 'react';
import { SceneEditor } from '@chiko111/scene-kit-editor';
import { sceneApi } from './sceneApi';
import { palette, fonts, FONT } from './sceneTheme';

function Editor({ id }: { id: string }) {
  const existing = use(sceneApi.loadScene(id)); // null → a new empty scene
  return (
    <div style={{ height: '100vh' }}>
      <SceneEditor
        key={id}
        initialScene={existing ?? undefined}
        palette={palette}
        fonts={fonts}
        fontFamily={FONT}
        routes={['Home', 'Casino', 'LiveCasino', 'Sport', 'Promotions']}
        onSave={sceneApi.saveScene}
        onUpload={sceneApi.uploadAsset}
      />
    </div>
  );
}

export function ScenePage({ id }: { id: string }) {
  return (
    <Suspense fallback={null}>
      <Editor id={id} />
    </Suspense>
  );
}
```

**New scene:** in Properties, when nothing is selected → the **Scene id** field → e.g. `home_1` → **Save** (JSON tab).

---

## 3. Theme: colors and fonts (shared by everyone)

Scenes do not store hex colors or font names, they store **keys**. Each application passes its own values, so it is best to keep them in one shared file.

```ts
// sceneTheme.ts
import type { FontMap, Palette } from '@chiko111/scene-kit-core';
import { Colors } from '@/constants/Colors';

export const palette: Palette = {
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

// key (stored in the scene) → font.
// RN: the name of the bundled font. Web/back office: CSS font-family (loaded on the page).
export const fonts: FontMap = {
  heading: 'Montserrat-Bold',
  body: 'Inter-Regular',
};

export const FONT = 'Inter-Regular'; // default font
```

An unknown key falls back to the default font, without an error.

---

## 4. React Native application

```bash
npm i @chiko111/scene-kit-native @chiko111/scene-kit-core react-native-reanimated react-native-worklets expo-image
npx install-expo-modules@latest   # only in a bare project without Expo modules
cd ios && pod install
```

- React Native 0.81+ with **New Architecture**.
- `babel.config.js` → the `'react-native-worklets/plugin'` plugin (last in the list).

```tsx
// SceneSlot.tsx
import { use } from 'react';
import { SceneView } from '@chiko111/scene-kit-native';
import type { SceneAction } from '@chiko111/scene-kit-core';
import { sceneApi } from './sceneApi'; // the application only needs loadUrl
import { palette, fonts, FONT } from './sceneTheme';

type Props = { id: string; active?: boolean; maxHeight?: number };

export function SceneSlot({ id, active, maxHeight }: Props) {
  const scene = use(sceneApi.loadScene(id));
  if (!scene) return null; // no scene / invalid → the place stays empty

  const handleAction = (action: SceneAction) => {
    switch (action.type) {
      case 'navigate':
        navigateTo(action.route, action.params); // your external navigation function
        return;
      case 'openPromo':
        navigateTo('Promo', { id: action.promoId });
        return;
      case 'openGame':
        navigateTo('Game', { id: action.gameId });
        return;
    }
  };

  return (
    <SceneView
      scene={scene}
      palette={palette}
      fonts={fonts}
      fontFamily={FONT}
      active={active}
      maxHeight={maxHeight}
      onAction={handleAction}
    />
  );
}
```

```tsx
// On the screen: each slot remembers its own id
<Suspense fallback={null}><SceneSlot id="home_1" /></Suspense>
<Suspense fallback={null}><SceneSlot id="home_2" maxHeight={200} /></Suspense>
```

In a FlatList, pass `active` from `onViewableItemsChanged` so that animations stop off screen. They stop automatically when the app goes to the background.

---

## 5. Web application

```bash
npm i @chiko111/scene-kit-web @chiko111/scene-kit-core
```

The same as RN, only `import { SceneView } from '@chiko111/scene-kit-web'`. Animations stop automatically off screen.

**Buttons on web:** if *Web path* is filled in in the back office, use it directly, otherwise translate the screen to a URL:

```ts
const ROUTE_TO_PATH: Record<string, string> = { Home: '/', Casino: '/casino', Sport: '/sport', Promotions: '/promotions' };

const handleAction = (action: SceneAction) => {
  switch (action.type) {
    case 'navigate': {
      const path = action.webPath ?? ROUTE_TO_PATH[action.route];
      if (path) router.push(path); // or window.location.assign(path)
      return;
    }
    case 'openPromo':
      router.push(`/promotions/${action.promoId}`);
      return;
    case 'openGame':
      router.push(`/casino/game/${action.gameId}`);
      return;
  }
};
```

`webPath` is always a relative path within your own site (`/…`). External `https://` addresses, `//other-site` and `javascript:` are rejected both on save and on load.

---

## 6. Scene size

| Prop | Result |
|---|---|
| *(none)* | the full width of the slot, height by aspect ratio |
| `maxWidth={600}` | no wider than 600, centred |
| `maxHeight={180}` | no taller than 180, the width shrinks proportionally |
| `fit="contain"` | fits inside a slot with a fixed width and height |

A scene is never distorted. Its format (16:9, 1:1…) is chosen in the back office and should match the slot.

---

## 7. What the editor can do

- **Layers:** image (incl. animated WebP/GIF), text (font, size, weight, color, alignment), button, shape.
- **Effects** (all let you pick the colors to alternate between):
  - Pulse: the element pulses;
  - Pulsing outline: a wave around the element;
  - Glow: a glow that blends between the colors (on text it shines around the letters);
  - Blinking edge: the border blinks or blends between the colors;
  - Running border light: lights run around the border, one per color;
  - Contour glow (for images): the "Follow image outline" checkbox. The glow follows the shape of a transparent PNG/WebP (e.g. a cut-out person), with no rectangle;
  - Blur (for images): "Focus in" (blurred → sharp on appearance), "Sharp ↔ blurred" (loop) or permanently blurred;
  - Float: floats up and down;
  - Fade in: smooth appearance.
- **Shadow** with a color, buttons with allowed actions, undo/redo, JSON import/export.

All animations use only opacity/transform (they are light), stop off screen and respect the device's "Reduce motion" setting.

Every effect looks the same on web, iOS and Android. Effects that cannot be made to look the same (blur on text/buttons, "frosted glass" behind an element) are deliberately not included.

---

## 7.1 Why it is lighter than a WebView with HTML animations

| | WebView with HTML | scene-kit |
|---|---|---|
| What gets started | a whole browser engine for every WebView (separate renderer process, JS engine, layout, compositor) | ordinary native View/Image/Text, like any other screen in the application |
| Memory | tens of MB for every WebView even before the content | a few Views per scene; images are cached by expo-image |
| Where animations run | in the browser's JS/rendering inside the WebView | on the UI thread (Reanimated), without going through JS |
| Off screen / in the background | keep running unless you stop them yourself | stop automatically |
| Startup | loads HTML, CSS and JS on every display | a few KB of JSON, cached |

**Where there is still a cost:**
- **Animated WebP/GIF** are decoded frame by frame. Contour glow and Blur make a copy of the image, so an animated image with these effects is decoded 2–5 times. One or two of these per screen is perfectly fine. Ten at once on one screen is not a good idea. Static images (PNG/WebP) cost almost nothing extra.
- **Glow with many colors** = one copy of the layer per color (up to 4). Only opacity is animated, so it is cheap, but 4 colors are heavier than 1.

Even with all effects on, a scene stays a few dozen native Views, not a browser. If you want numbers for your devices, compare memory and FPS in a release build of the same screen with 3 WebViews and with 3 scenes.

---

## 8. Updating

All `@chiko111/scene-kit-*` packages have **one and the same version**. Update them together everywhere:

```bash
npm i @chiko111/scene-kit-core@latest @chiko111/scene-kit-native@latest   # etc.
```

New fields in scenes are always optional. Old applications show new scenes without the unknown effects instead of breaking.
