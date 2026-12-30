# فلسطين جو | Palestine AR Go

<div align="center">

<img src="UnityProject/Assets/Resources/AppIcon.png" alt="Palestine AR Go Icon" width="140" />

**لعبة واقع معزز جغرافية (ARCore) مستوحاة من أسلوب Pokémon GO لإحياء التراث، المدن، والشخصيات التاريخية الفلسطينية**

*A location-based Augmented Reality heritage game built with Unity 6, AR Foundation, ARCore, and procedural Blender 4.2 assets.*

[![Download APK](https://img.shields.io/badge/Download-PalestineARGo.apk-1E5631?style=for-the-badge&logo=android)](https://github.com/abdelrahmanwahdan11/palestine-ar-go/raw/main/releases/PalestineARGo.apk)
![Unity 6](https://img.shields.io/badge/Unity-6000.0.85f2%20LTS-000000?style=for-the-badge&logo=unity)
![Blender 4.2](https://img.shields.io/badge/Blender-4.2.23%20LTS-E87D0D?style=for-the-badge&logo=blender)

</div>

> **ملاحظة حالة البناء / Build Status Note:** جميع الأصول ثلاثية الأبعاد (7 نماذج `.fbx` متحركة)، الخامات الإجرائية (8 خامات PBR)، الصوتيات التراثية (6 ملفات `.wav` بمقام الحجاز)، الأيقونة، وسكربتات Unity 6 كاملة ومرفوعة في المستودع. ملف `releases/PalestineARGo.apk` يتم توليده تلقائياً عبر سكربت [`scripts/build_apk.sh`](scripts/build_apk.sh) أو عبر مسار GitHub Actions (`.github/workflows/build-android.yml`) عند توفر رخصة Unity 6 مفعّلة (`UNITY_LICENSE` أو حساب Unity في أسرار المستودع).

---

## 🌟 المميزات الرئيسية (العربية)

- **خريطة ثلاثية الأبعاد ورادار حي (`GeoRadar`):** شبكة أرضية مضيئة بألوان التراث الفلسطيني (أخضر زيتوني، ذهبي، عاجي، أحمر قاني) مع بوصلة اتجاه وحلقات نبضية حول الشخصيات والمنارات ضمن نطاق 20 إلى 180 متراً.
- **وضع التجول الحر + بوابة المدن الفلسطينية (9 مدن حقيقية):** عصا تحكم افتراضية ناعمة للتجربة الكاملة من داخل الغرفة، وقائمة انتقال فوري بإحداثيات GPS حقيقية إلى: **القدس، رام الله، نابلس، الخليل، يافا، حيفا، غزة، بيت لحم، عكا**.
- **الواقع المعزز الذكي (`ARCore` + وضع بديل تلقائي خلال 2.5 ثانية):** يكتشف الأسطح الأرضية عبر `ARPlaneManager` و`ARRaycastManager`، وإذا لم يُكتشف سطح خلال 2.5 ثانية يظهر زر **«وضع أمامي مباشرة»** لتثبيت الشخصية على بُعد 2.2 متر أمام الكاميرا مع تثبيت جيروسكوبي.
- **غصن الزيتون الذهبي (بديل ثقافي راقٍ):** اسحب غصن الزيتون المضيء (`OliveToken.fbx`) وارمه نحو حلقة التوهج مع جزيئات ذهبية، حركة تحية درامية، واهتزاز هاتف.
- **دعم عربي RTL كامل + سرد صوتي (`AndroidArabicTTS`):** كلاس مدمج [`ArabicTextFixer.cs`](UnityProject/Assets/Scripts/Arabic/ArabicTextFixer.cs) يشكّل ويربط الحروف العربية (Isolated/Initial/Medial/Final + Lam-Alef) بخط موثّق يحتوي على جميع أشكال Presentation Forms-B (`125/125`)، مع جسر `android.speech.tts.TextToSpeech` باللغة العربية ومعالجة آمنة بموسيقى بديلة.
- **بطاقة الهوية التاريخية، تحدي المعرفة، والموسوعة (Codex):** سؤال ثقافي من 3 خيارات (+100 XP ووسام ذهبي)، وحفظ دائم عبر JSON محلي، وموسوعة ثلاثية الأبعاد بتدوير 360 درجة وإعادة سماع القصص.

---

## ✨ Key Features (English)

- **Dual Location Engine:** Real Android GPS (`ACCESS_FINE_LOCATION` + Lerp smoothing) + **Indoor Virtual Joystick Mode** with instant quick-travel to **9 real Palestinian cities** (Jerusalem, Ramallah, Nablus, Hebron, Jaffa, Haifa, Gaza, Bethlehem, Acre).
- **Resilient ARCore Experience:** Horizontal plane detection with a **2.5s instant "Place in Front" fallback** using gyroscopic stabilization so encounters work smoothly even in low light or on devices without ARCore (`com.google.ar.core = optional`).
- **Swipe-to-Throw Olive Branch Physics:** Cultural alternative to Pokéballs using `OliveToken.fbx`, golden burst particles, greeting animations, and haptic feedback.
- **Complete Arabic RTL Shaping & Voice TTS:** Custom [`ArabicTextFixer.cs`](UnityProject/Assets/Scripts/Arabic/ArabicTextFixer.cs) verified against `ArabicSans.ttf` (170/170 codepoints present, Lam-Alef ligatures, embedded LTR preservation), paired with native Android `TextToSpeech` (`Locale("ar")`) and graceful oud chime fallback.
- **Procedural Self-Contained Assets:** Generated headlessly via Blender 4.2.23 LTS Python (`scripts/generate_palestine_assets.py`), procedural Maqam Hijaz WAV synthesizer (`scripts/generate_palestine_audio.py`), and Pillow icon/UI generator (`scripts/generate_ui_assets.py`).

---

## 🏛️ الشخصيات والمجسمات السبعة (The 7 Animated Heritage Models)

| # | الملف (`.fbx`) | الاسم | المدينة المرتبطة | الحركات المدمجة |
|---|---|---|---|---|
| 1 | `Hakawati.fbx` | الحكواتي الفلسطيني | القدس | `Idle_Breathing`, `Greeting_Celebration` |
| 2 | `Farmer_Olive.fbx` | حارس الأرض والمزارع (مع شجرة زيتون معمّرة) | رام الله | `Idle_Breathing`, `Greeting_Celebration` |
| 3 | `Poet_Adib.fbx` | الشاعر والأديب الفلسطيني | حيفا | `Idle_Breathing`, `Greeting_Celebration` |
| 4 | `Artist_Tatreez.fbx` | سيدة التطريز الفلسطيني | بيت لحم | `Idle_Breathing`, `Greeting_Celebration` |
| 5 | `Historian_Quds.fbx` | المؤرخ والرحالة المقدسي | عكا | `Idle_Breathing`, `Greeting_Celebration` |
| 6 | `Landmark_AqsaDome.fbx` | منارة قبة الصخرة المشرفة (Beacon) | القدس | `Float_Rotate` |
| 7 | `OliveToken.fbx` | غصن الزيتون المضيء (أداة الاكتشاف) | — | `Float_Rotate` |

---

## 📦 إعادة توليد الأصول وبناء الـ APK (Reproducing Assets & APK Build)

### 1. إعادة توليد النماذج والصوتيات والأيقونة
```bash
python3 scripts/generate_palestine_audio.py
python3 scripts/generate_ui_assets.py
blender --background --python-exit-code 1 --python scripts/generate_palestine_assets.py
```

### 2. بناء ملف `releases/PalestineARGo.apk` محلياً عبر Unity 6
يتطلب تثبيت **Unity 6 (`6000.0.85f2`)** مع وحدة **Android Build Support** وتفعيل رخصة Unity:
```bash
./scripts/build_apk.sh
```
أو عبر GitHub Actions بإضافة `UNITY_LICENSE` (أو `UNITY_EMAIL`, `UNITY_PASSWORD`, `UNITY_SERIAL`) في إعدادات أسرار المستودع ثم تشغيل **Actions → Build Palestine AR Go Android APK → Run workflow**.

### 3. طريقة التثبيت على هاتف أندرويد (Android Installation)
1. حمّل `releases/PalestineARGo.apk` مباشرة على هاتفك (Android 8.0 / API 26 أو أحدث، معمارية ARM64).
2. فعّل خيار «التثبيت من مصادر غير معروفة» عند الطلب، ثم ثبّت التطبيق وامنحه صلاحيات الكاميرا والموقع.

---

<div align="center">
<b>Mazaj Studio</b> • <code>com.mazaj.palestineargo</code> • Unity 6 + AR Foundation 6.7 + ARCore
</div>
