# Palestine AR Go — Architecture Rules & Governance (v2.0)

## 1. Product Vision
- **Product Name:** Palestine AR Go (فلسطين جو)
- **Company:** Mazaj Studio
- **Bundle Identifier:** `com.mazaj.palestineargo`
- **Experience Concept:** **AR Walk-In Heritage Pavilion / Spatial Portal** (NOT a street map / Pokémon GO clone!). The player launches directly into the live rear camera view, places a monumental 3.5m Jerusalem stone Heritage Pavilion in their room/home, walks through the entrance portal via real footsteps/gyroscope or translucent virtual joystick, visits interactive heritage booths, speaks face-to-face with animated Palestinian characters (Arabic TTS + RTL Glassmorphism dialogue), answers trivia (+100 XP & gold medal), and takes souvenir AR photos.
- **Primary Engine:** Godot `4.5.2-stable` (`GL Compatibility`, ARM64) — open-source headless Android APK exporter (`scripts/build_godot_apk.sh`).
- **Asset Pipeline:** Modular Blender `4.2+` Python (`scripts/generate_palestine_assets.py` -> FBX, `scripts/export_godot_glb.py` -> GLB) with unified `DETAIL_QUALITY_TIER`, `MaterialLibrary`, `BaseCharacterBuilder`, and `BaseBoothBuilder`.
- **Output Artifact:** `releases/PalestineARGo.apk` (strictly under GitHub's 100 MB single-file limit).

## 2. Mandatory Engineering Standards
1. **No Hardcoded Booths:** All pavilion layout parameters, booth metadata, character/booth model paths, dialogue, stories, audio cues, and trivia quizzes live exclusively in `GodotProject/data/booths_config.json` loaded dynamically by `BoothRegistry` (`booth_registry.gd`).
2. **Dynamic Modular Hall Generation:** `ModularPavilionGenerator` (`modular_pavilion_generator.gd`) calculates arched bay rows, back apse placement, floor carpet length, hanging lanterns, and central golden dome positioning automatically for ANY booth count `N`.
3. **Live Camera AR First + Graceful Fallback:** Immediately activates `CameraServer`/`CameraFeed.FEED_BACK` (`Environment.BG_CANVAS`). Falls back to the warm golden-hour 3D Jerusalem courtyard only if camera permission is denied or no camera feed exists.
4. **Native Arabic RTL:** Every 2D `Label`/`Button` and 3D `Label3D` sets `text_direction = RTL`, `language = "ar"`, and uses `ArabicSans.ttf` / `ArabicSans-Bold.ttf` shaped by Godot's native HarfBuzz/BiDi engine.
5. **Android Mobile Performance:** Keep textures compact (`512x512` at `STANDARD` tier), avoid exceeding GLES3 per-object light limits (use 1 `SpotLight3D` per booth + emissive lantern cores), and ship ARM64 only (`arm64-v8a`).
6. **Secret Hygiene:** Never commit keystores (`*.keystore`, `*.jks`), Unity licenses (`*.ulf`, `*.alf`), API keys, or tokens.
7. **Visual QA Before Release:** Always verify rendered screenshots from exterior portal, interior corridor, dome upward view, individual booths, and active dialogue panel before committing `releases/PalestineARGo.apk`.

See [`ARCHITECTURE_UPGRADES.md`](../ARCHITECTURE_UPGRADES.md) for adding new booths (e.g., Palestinian Kitchen) and running quality upgrade waves.
