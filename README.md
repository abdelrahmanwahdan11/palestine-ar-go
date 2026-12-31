# فلسطين جو | Palestine AR Go

<div align="center">

<img src="GodotProject/assets/ui/AppIcon.png" alt="Palestine AR Go Icon" width="140" />

**لعبة واقع معزز جغرافية لإحياء التراث، المدن، والشخصيات التاريخية الفلسطينية**

*A location-based Augmented Reality heritage game built with Godot 4.5.2 (open-source, MIT) — with the original Unity 6 project preserved alongside it.*

[![Download APK](https://img.shields.io/badge/Download-PalestineARGo.apk%20(29.62%20MB)-1E5631?style=for-the-badge&logo=android)](https://github.com/abdelrahmanwahdan11/palestine-ar-go/raw/main/releases/PalestineARGo.apk)
![Godot 4.5.2](https://img.shields.io/badge/Godot-4.5.2%20LTS%20(ARM64)-478CBF?style=for-the-badge&logo=godotengine)
![Blender 4.2](https://img.shields.io/badge/Blender-4.2.23%20LTS-E87D0D?style=for-the-badge&logo=blender)
![Unity 6 Preserved](https://img.shields.io/badge/Unity%206-Source%20Preserved-000000?style=for-the-badge&logo=unity)

</div>

---

## 📥 تحميل وتثبيت ملف الـ APK الجاهز (Direct Android APK)

- **رابط التحميل المباشر:** [`releases/PalestineARGo.apk`](https://github.com/abdelrahmanwahdan11/palestine-ar-go/raw/main/releases/PalestineARGo.apk)
- **الحجم:** `29.62 MB` (`31,061,869 bytes`) — موقّع بـ Debug Keystore ومضبوط على `ARM64` (`arm64-v8a`)
- **معرّف الحزمة (Package ID):** `com.mazaj.palestineargo` (`v1.0.0`, `minSdkVersion 24` / Android 7.0+, `targetSdkVersion 35` / Android 15)
- **المحرك المصدّر:** Godot `4.5.2-stable` (مفتوح المصدر بدون أي رخصة أو تسجيل دخول، `GL Compatibility`)
- **الصلاحيات المضمّنة في `AndroidManifest.xml`:** `CAMERA`, `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION`, `VIBRATE`, `INTERNET`

### طريقة التثبيت على هاتف أندرويد
1. حمّل ملف [`PalestineARGo.apk`](https://github.com/abdelrahmanwahdan11/palestine-ar-go/raw/main/releases/PalestineARGo.apk) على هاتفك (Android 7.0 أو أحدث، معمارية 64-bit).
2. فعّل خيار «التثبيت من مصادر غير معروفة» عند الطلب.
3. ثبّت التطبيق وامنحه صلاحيات الكاميرا والموقع عند التشغيل الأول.

---

## 🌟 المميزات الرئيسية (العربية)

- **خريطة تراثية ثلاثية الأبعاد ورادار حي (`MainMap.tscn`):** شبكة أرضية مضيئة بألوان التراث الفلسطيني (أخضر زيتوني، ذهبي، عاجي، أحمر قاني) وحلقات نبضية ومسافات عربية حية (`Label3D`) حول الشخصيات والمنارات ضمن نطاق 20–120 متراً.
- **عصا التحكم الافتراضية وبوابة المدن الفلسطينية (9 مدن حقيقية):** تنقّل سلس من داخل الغرفة + قائمة انتقال فوري بإحداثيات حقيقية إلى: **القدس، رام الله، نابلس، الخليل، يافا، حيفا، غزة، بيت لحم، عكا** مع تغيير طابع الخريطة ومعلومات المدينة (كما يتكامل `GeoLocation` مع البوصلة المغناطيسية وصلاحيات Android وجاهز لربط إضافة GPS أصلية عند توفرها).
- **طور الاكتشاف بالواقع المعزز (`AREncounter.tscn`):** بث كاميرا الهاتف الخلفية الحي عبر `CameraServer`/`CameraFeed` (`Environment.BG_CANVAS`) مع خلفية بديلة أنيقة تلقائياً، وتتبع جيروسكوبي، وزر **«وضع أمامي مباشرة»** بعد 2.5 ثانية لثبات التجربة على جميع الهواتف.
- **غصن الزيتون الذهبي (`OliveToken.glb`):** اسحب الغصن للأعلى (أو استخدم زر الإلقاء السريع) لرميه نحو حلقة التوهج مع جزيئات ذهبية (`CPUParticles3D`)، حركة تحية `Greeting_Celebration`، تكبير سينمائي، واهتزاز هاتف (`Input.vibrate_handheld`).
- **دعم عربي RTL أصلي 100% + ناطق صوتي عربي:** تشكيل وحروف متصلة تلقائية عبر محرك HarfBuzz/BiDi المدمج في Godot 4 باستخدام خط `ArabicSans.ttf` / `ArabicSans-Bold.ttf`، مع نطق صوتي عربي أصلي عبر `DisplayServer.tts_speak()` (`android.speech.tts.TextToSpeech`) وموسيقى بديلة آمنة عند غياب حزمة الصوت العربي.
- **بطاقة الهوية التاريخية، التحدي الثقافي (+100 XP)، والموسوعة (My Collection):** اختبار سريع من 3 خيارات يمنح وساماً ذهبياً وحفظ دائم عبر `user://palestine_ar_go_save.json`، وموسوعة ثلاثية الأبعاد بـ `SubViewport` لتدوير المجسمات **360 درجة** وإعادة سماع القصص.

---

## ✨ Key Features (English)

- **Self-Contained Godot 4.5.2 Build (`GodotProject/`):** Zero license barriers, headless export via `scripts/build_godot_apk.sh`, native HarfBuzz Arabic RTL rendering, and universal Android `GL Compatibility` rendering.
- **Preserved Unity 6 Source (`UnityProject/`):** All original C# scripts (`ArabicTextFixer.cs`, `SceneBuilder.cs`, `AutomatedAndroidBuilder.cs`), FBX models, `AndroidManifest.xml`, and `.github/workflows/build-android.yml` remain intact if you later want a Unity 6 + ARCore build.
- **All 7 Procedural Blender 4.2 Animated Heritage Models (`.glb` + `.fbx`):**

| # | الملف (`Godot` / `Unity`) | الاسم | المدينة | الحركات |
|---|---|---|---|---|
| 1 | `Hakawati.glb` / `.fbx` | الحكواتي الفلسطيني | القدس | `Idle_Breathing`, `Greeting_Celebration` |
| 2 | `Farmer_Olive.glb` / `.fbx` | حارس الأرض والمزارع (مع شجرة زيتون معمّرة) | رام الله | `Idle_Breathing`, `Greeting_Celebration` |
| 3 | `Poet_Adib.glb` / `.fbx` | الشاعر والأديب الفلسطيني | حيفا | `Idle_Breathing`, `Greeting_Celebration` |
| 4 | `Artist_Tatreez.glb` / `.fbx` | سيدة التطريز الفلسطيني | بيت لحم | `Idle_Breathing`, `Greeting_Celebration` |
| 5 | `Historian_Quds.glb` / `.fbx` | المؤرخ والرحالة المقدسي | عكا | `Idle_Breathing`, `Greeting_Celebration` |
| 6 | `Landmark_AqsaDome.glb` / `.fbx` | منارة قبة الصخرة المشرفة (Beacon) | القدس | `Float_Rotate` |
| 7 | `OliveToken.glb` / `.fbx` | غصن الزيتون المضيء | — | `Float_Rotate` |

---

## 🛠️ إعادة توليد الأصول وبناء الـ APK (Reproducing the Build)

```bash
# 1. توليد الصوتيات والأيقونة ونماذج Blender (FBX + GLB)
python3 scripts/generate_palestine_audio.py
python3 scripts/generate_ui_assets.py
blender --background --python-exit-code 1 --python scripts/generate_palestine_assets.py
blender --background --python-exit-code 1 --python scripts/export_godot_glb.py

# 2. تصدير ملف releases/PalestineARGo.apk عبر Godot 4.5.2 (مفتوح المصدر)
./scripts/build_godot_apk.sh
```

> **بناء Unity 6 الاختياري:** `./scripts/build_apk.sh` أو تشغيل مسار GitHub Actions (`.github/workflows/build-android.yml`) عند إضافة رخصة Unity في أسرار المستودع.

---

<div align="center">
<b>Mazaj Studio</b> • <code>com.mazaj.palestineargo</code> • Godot 4.5.2 LTS (ARM64) &amp; Unity 6 Ready
</div>
