# scene-kit × Spring Boot

A backend for the back-office editor and for the apps. Tested on **Spring Boot 4.1** and **3.5**, Java 17+.

```
BACK OFFICE (SceneEditor)             SPRING BOOT                          APPS (RN / web)
onUpload(file) ── POST /api/scene-assets ─▶ file check → assets/
               ◀── { url } ───────────────
onSave(scene)  ── PUT  /api/scenes/{id} ──▶ validation → scenes/{id}.json
initialScene   ◀─ GET  /api/scenes/{id}
                                            GET /public/scenes/{id} ◀──────── fetch → parseScene → <SceneView/>
                                            GET /public/scene-assets/{file} ◀─ the images in the scene
```

## What to copy into your backend

1. The `io.github.chiko111.scenekit` package (without `SceneKitApplication` if you already have an application). Add `@ConfigurationPropertiesScan` or `@EnableConfigurationProperties(SceneKitProperties.class)`.
2. `src/main/resources/scene-kit/scene.schema.json`.
3. The dependency:
   ```xml
   <dependency>
     <groupId>com.networknt</groupId>
     <artifactId>json-schema-validator</artifactId>
     <version>3.0.8</version>
   </dependency>
   ```
4. The settings from `application.yml` (`scene-kit.*` and `spring.servlet.multipart.*`).

`scene.schema.json` is generated from the same schema the apps use and ships in the npm package (`@chiko111/scene-kit-core/scene.schema.json`). When you update the scene-kit packages, also update this file with the version from the same release.

## Endpoints

| Method | Path | Purpose | Access |
|---|---|---|---|
| POST | `/api/scene-assets` | Image upload (multipart `file`) → `{ "url": "https://…" }` | back office |
| PUT | `/api/scenes/{id}` | Save a scene (JSON) → 204 | back office |
| GET | `/api/scenes/{id}` | Load into the editor | back office |
| GET | `/api/scenes` | List of ids | back office |
| GET | `/public/scenes/{id}` | The scene for the apps (ETag + 60 s cache) | public |
| GET | `/public/scene-assets/{file}` | The images (immutable cache, 1 year) | public |

Errors are always `{"error": "...", "details": [...]}`. The editor shows `error`.

### What is checked
- **Images**: the type is detected from the content (magic bytes), not from the name or Content-Type. Only WebP/PNG/JPEG/GIF are allowed. The name is the SHA-256 of the content, so the URL never changes and can be cached forever.
- **Scenes**: JSON Schema + unique ids + one effect per type + up to 10 parameters. Duplicate JSON keys and unknown fields are rejected. 256 KB limit.
- **Paths**: ids and file names go through a whitelist regex before they reach the disk (no path traversal).
- **History**: every save keeps a copy in `scenes/_history/{id}/{timestamp}.json` (audit and rollback).

## Securing `/api/**` (required)

Put the endpoints behind the same security as the rest of your back office. Example with Spring Security:

```java
@Bean
SecurityFilterChain sceneKitSecurity(HttpSecurity http) throws Exception {
  return http
      .securityMatcher("/api/scene-assets/**", "/api/scenes/**")
      .authorizeHttpRequests(a -> a.anyRequest().hasRole("BACKOFFICE_EDITOR"))
      .cors(Customizer.withDefaults())
      .csrf(Customizer.withDefaults())   // if the back office uses a cookie session
      .build();
}
```

If the back office is on another domain, set `scene-kit.backoffice-origins`. `/public/**` is public by design.

## How the apps get the scene

A scene is plain JSON at a fixed address. The simplest model is **id = slot in the app**: `home_banner`, `casino_top`, `promo_welcome`. You edit the `home_banner` scene in the back office, and the app always shows the last saved version, within 60 seconds after Save.

```tsx
// React Native — <Suspense fallback={null}><SceneSlot id="home_banner" /></Suspense>
import { use } from 'react';
import { parseScene, type Scene } from '@chiko111/scene-kit-core';
import { SceneView } from '@chiko111/scene-kit-native';

const API = 'https://api.example.com';
const cache = new Map<string, Promise<Scene | null>>();

function loadScene(id: string): Promise<Scene | null> {
  const hit = cache.get(id);
  if (hit) return hit;
  const promise = fetch(`${API}/public/scenes/${encodeURIComponent(id)}`)
    .then((res) => (res.ok ? res.text() : null))
    .then((text) => {
      if (text === null) return null;
      const result = parseScene(text);
      return result.ok ? result.scene : null;
    })
    .catch(() => {
      cache.delete(id);
      return null;
    });
  cache.set(id, promise);
  return promise;
}

export function SceneSlot({ id }: { id: string }) {
  const scene = use(loadScene(id));
  if (!scene) return null; // no scene or an invalid one → the slot just stays empty
  return <SceneView scene={scene} palette={palette} onAction={handleAction} />;
}
```

On web it is the same, only with `@chiko111/scene-kit-web`.

## Production notes

- **`public-base-url` must be https.** The schema accepts only `https://` images. In dev use HTTPS (or a CDN address), otherwise the editor will reject the uploaded image.
- **Several backend instances**: `storage-dir` must be shared (NFS/volume), or replace `FileSystemSceneStorage` with an S3/R2/GCS implementation of `SceneStorage`.
- **CDN/nginx**: you can serve `storage-dir/scenes` and `storage-dir/assets` directly and remove `PublicSceneController`. Then `public-base-url` is the CDN address.

## Tests

```bash
mvn test
```

`SceneValidatorTest` runs through the same fixtures (`valid-*` / `invalid-*`) as the JS tests in `@chiko111/scene-kit-core`, so Java and JS accept and reject the same things. To update the copies in the repo: `npm run sync:java`.
