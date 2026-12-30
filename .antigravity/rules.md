# Palestine AR Go — Architecture Rules & Governance

## 1. Project Overview
- **Product Name:** Palestine AR Go (فلسطين جو)
- **Company:** Mazaj Studio
- **Bundle Identifier:** `com.mazaj.palestineargo`
- **Engine Target:** Unity 6 (`6000.0.x` LTS) with AR Foundation + ARCore XR Plugin
- **Asset Pipeline:** Automated Blender 4.2+ Python generation (`scripts/generate_palestine_assets.py`) & procedural WAV audio (`scripts/generate_palestine_audio.py`)
- **Output Artifact:** `releases/PalestineARGo.apk` (target size 25MB–85MB, strictly under GitHub's 100MB single-file limit)

## 2. Repository Structure
```text
/
├── .antigravity/
│   ├── mcp_config.json         # Unity & Blender MCP definitions (do not commit secrets)
│   └── rules.md                # This governance file
├── .github/workflows/
│   └── build-android.yml       # Optional CI build workflow using Unity GameCI + GitHub Secrets
├── scripts/
│   ├── generate_palestine_assets.py  # Blender 4.2+ procedural FBX + PBR + animation generator
│   └── generate_palestine_audio.py   # Procedural Maqam Hijaz/Bayati & SFX WAV generator
├── UnityProject/
│   ├── Assets/
│   │   ├── Art/Models/         # 7 animated heritage FBX models + embedded PBR textures
│   │   ├── Audio/              # Procedural WAV music & SFX
│   │   ├── Editor/             # SceneBuilder, AutomatedAndroidBuilder, CompileChecker
│   │   ├── Plugins/Android/    # AndroidManifest.xml (ARCore optional + permissions)
│   │   ├── Resources/          # Runtime-loaded fonts/icons/configs if needed
│   │   ├── Scenes/             # MainMapScene.unity, AREncounterScene.unity
│   │   └── Scripts/            # Core C# runtime modules
│   ├── Packages/manifest.json
│   └── ProjectSettings/
└── releases/
    └── PalestineARGo.apk
```

## 3. Mandatory Engineering Standards
1. **Zero-GUI Blocking:** Invoke Unity, Blender, and Gradle headlessly (`-batchmode -nographics -quit` / `--background --python`).
2. **Mandatory Arabic RTL Support:** Every Arabic string rendered in `TextMeshProUGUI` (or legacy UI `Text`) MUST pass through `ArabicTextFixer.Fix(...)` which performs contextual Arabic shaping (Isolated, Initial, Medial, Final, Lam-Alef ligatures) and visual RTL reversal while preserving Latin tokens and digits.
3. **Self-Healing Compile Loop:** After any C# script changes, verify compilation with zero `error CS` messages in `Editor.log` (or CI build log) before advancing phases.
4. **GitHub 100MB Limit & Mobile Optimization:**
   - Texture compression: ASTC 6x6 on Android.
   - Scripting Backend: IL2CPP, ARM64 only, `Strip Engine Code = true`, `Managed Stripping Level = Low/Medium` (preserving `AndroidJavaObject`, `TextMeshPro`, and `ARFoundation` reflection types).
   - Keep meshes clean and low-to-mid poly suitable for mobile AR at 60 FPS.
5. **100% Self-Contained Assets:** All textures, audio, app icons, prefabs, scenes, and materials are generated procedurally or wired via `Assets/Editor/SceneBuilder.cs` so there are zero missing references.
6. **Credential & Secret Hygiene:**
   - Never commit Unity licenses (`*.ulf`, `*.alf`), Android release keystores (`*.keystore`, `*.jks`), passwords, API keys, or tokens.
   - Use environment variables or GitHub Actions Secrets (`UNITY_LICENSE`, `UNITY_EMAIL`, `UNITY_PASSWORD`, `UNITY_SERIAL`) in automated builds.
   - Development builds may generate a local untracked debug keystore or use Unity's built-in Android debug signing.
7. **AR Resilience:** Always configure `com.google.ar.core` as `optional` in `AndroidManifest.xml`, and provide a 2.5-second instant fallback ("Place in Front" / وضع أمامي مباشرة) with gyroscopic stabilization so the encounter works on all Android devices and low-light environments.
