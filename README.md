# فلسطين جو | Palestine AR Go (v2.0)

<div align="center">

<img src="GodotProject/assets/ui/AppIcon.png" alt="Palestine AR Go Icon" width="140" />

**معرض وبوابة واقع معزز مكانية (AR Walk-In Heritage Pavilion / Spatial Portal)**  
يفتحها اللاعب داخل منزله عبر كاميرا الهاتف ويتجول فعلياً بين الأجنحة التراثية الفلسطينية ليتحدث وجهاً لوجه مع شخصياتها التاريخية!

[![Download APK](https://img.shields.io/badge/Download-PalestineARGo.apk%20(34.77%20MB)-1E5631?style=for-the-badge&logo=android)](https://github.com/abdelrahmanwahdan11/palestine-ar-go/raw/main/releases/PalestineARGo.apk)
![Godot 4.5.2](https://img.shields.io/badge/Godot-4.5.2%20LTS%20(ARM64)-478CBF?style=for-the-badge&logo=godotengine)
![Blender 4.2](https://img.shields.io/badge/Blender-4.2.23%20LTS-E87D0D?style=for-the-badge&logo=blender)
![Modular Architecture](https://img.shields.io/badge/Architecture-Modular%20%26%20Wave--Upgradeable-EAB83D?style=for-the-badge)

</div>

---

## 📥 تحميل وتثبيت ملف الـ APK (Android ARM64)

- **رابط التحميل المباشر:** [`releases/PalestineARGo.apk`](https://github.com/abdelrahmanwahdan11/palestine-ar-go/raw/main/releases/PalestineARGo.apk)
- **الحجم:** `34.77 MB` (`36,457,584 bytes`) — موقّع بـ Debug Keystore ومضبوط على `arm64-v8a`
- **معرّف الحزمة:** `com.mazaj.palestineargo` (`v2.0.0`, `versionCode 2`, `minSdkVersion 24` / Android 7.0+, `targetSdkVersion 35` / Android 15)
- **الصلاحيات المضمّنة في `AndroidManifest.xml`:** `CAMERA`, `INTERNET`, `VIBRATE`

---

## 📸 لقطات حقيقية من المعرض المكاني

| بوابة الدخول (3.5م + القبة الذهبية) | داخل القاعة نحو جناح القدس | الحوار المباشر (Glassmorphism RTL) |
|---|---|---|
| <img src="docs/screenshots/01_exterior_portal.png" width="240" /> | <img src="docs/screenshots/02_interior_corridor.png" width="240" /> | <img src="docs/screenshots/08_dialogue_hud.png" width="240" /> |

| جناح الحكواتي | جناح الأرض والزيتون | جناح الأدب والشعر | جناح التطريز | جناح القدس والتاريخ |
|---|---|---|---|---|
| <img src="docs/screenshots/03_booth_hakawati.png" width="170" /> | <img src="docs/screenshots/04_booth_farmer_olive.png" width="170" /> | <img src="docs/screenshots/05_booth_poet_adib.png" width="170" /> | <img src="docs/screenshots/06_booth_artist_tatreez.png" width="170" /> | <img src="docs/screenshots/07_booth_historian_quds.png" width="170" /> |

---

## 🌟 المميزات الأساسية في الإصدار 2.0

- **بوابة واقع معزز حية فوراً (`HeritagePavilion.tscn`):** تفتح الكاميرا الخلفية مباشرة (`CameraServer`/`CameraFeed.FEED_BACK` عبر `Environment.BG_CANVAS`) مع فناء مقدسي ثلاثي الأبعاد كخطة بديلة فقط عند رفض إذن الكاميرا أو غيابها، وزر **«ضع المعرض أمامي الآن»**.
- **حركة مكانية مزدوجة (`SpatialLocomotion`):** دمج مستشعر الجيروسكوب للدوران 360° وعدّاد خطوات المشي (`Accelerometer`) مع عصا تحكم شفافة وأنيقة أسفل الشاشة (`VirtualJoystick`) والسحب الاختياري للالتفات.
- **معمارية معيارية قابلة للتوسع (`BoothRegistry` + `ModularPavilionGenerator`):** تُقرأ جميع الأجنحة ديناميكياً من [`GodotProject/data/booths_config.json`](GodotProject/data/booths_config.json)؛ إضافة جناح سادس أو سابع تبني الأقواس والإضاءة والسجادة واللافتة تلقائياً دون تعديل المشهد.
- **خط إنتاج Blender موحد (`DETAIL_QUALITY_TIER`):** فُصل بناء الشخصيات والأجنحة وخامات PBR داخل `BaseCharacterBuilder` و`BaseBoothBuilder` و`MaterialLibrary` في [`scripts/generate_palestine_assets.py`](scripts/generate_palestine_assets.py).
- **تفاعل حي وصوتي وجهاً لوجه:** توجه سلس نحو اللاعب (`Look-At`)، حركة تحية `Greeting_Celebration` وجزيئات ذهبية، نطق عربي أصلي (`ArabicTTS` / Android TTS)، لوحة حوار شفافة RTL بثلاثة أزرار (*حدثني عن قصتك وتراثك*، *اسألني سؤالاً ثقافياً +100 XP*، *التقط صورة تذكارية*).
- **واجهة عصرية نظيفة (Modern Glassmorphism):** شريط علوي رشيق يعرض `0/5 أجنحة` ونقاط الخبرة والرتبة والأوسمة، زر **إعادة ضبط المعرض**، زر **كتم/تشغيل الموسيقى الشرقية**، وزر **الموسوعة** ثلاثية الأبعاد (360°).

> راجع دليل التطوير والترقية: [`ARCHITECTURE_UPGRADES.md`](ARCHITECTURE_UPGRADES.md)

---

## 🛠️ إعادة توليد الأصول وبناء الـ APK

```bash
# توليد 16 مجسم FBX وGLB (يمكن تغيير المستوى: DRAFT / STANDARD / HIGH)
PALESTINE_QUALITY_TIER=STANDARD blender --background --python-exit-code 1 --python scripts/generate_palestine_assets.py
PALESTINE_QUALITY_TIER=STANDARD blender --background --python-exit-code 1 --python scripts/export_godot_glb.py

# تصدير وفحص ملف releases/PalestineARGo.apk
./scripts/build_godot_apk.sh
```

<div align="center">
<b>Mazaj Studio</b> • <code>com.mazaj.palestineargo</code> • Godot 4.5.2 LTS (ARM64) • Blender 4.2.23 LTS
</div>
