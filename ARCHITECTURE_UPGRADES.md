# دليل المعمارية وموجات التطوير المستقبلية — Palestine AR Go

يعتمد الإصدار 2.0 من لعبة **فلسطين جو (Palestine AR Go)** على معمارية معيارية قابلة للتوسع (**Modular & Wave-Upgradeable Spatial Pavilion**)، بحيث يمكن إضافة أجنحة وشخصيات جديدة (مثل **جناح المطبخ الفلسطيني**) أو ترقية جودة جميع المجسمات لاحقاً دون تعديل كود المشهد الأساسي.

---

## 1. طبقات المعمارية الرئيسية

| الطبقة | الملف | الدور |
|---|---|---|
| سجل البيانات المركزي | [`GodotProject/data/booths_config.json`](GodotProject/data/booths_config.json) | مصدر الحقيقة الوحيد لإعدادات القاعة وجميع الأجنحة (الاسم، المجسمات، الحوار، القصة، الصوت، سؤال التحدي، الـ XP). |
| محمّل السجل (Autoload) | [`GodotProject/scripts/booth_registry.gd`](GodotProject/scripts/booth_registry.gd) | يقرأ ملف JSON ديناميكياً وقت التشغيل ويعرض `get_booths()` و`get_pavilion_config()` بدون أي بيانات صلبة داخل المشاهد. |
| مولّد القاعة الديناميكي | [`GodotProject/scripts/modular_pavilion_generator.gd`](GodotProject/scripts/modular_pavilion_generator.gd) | يحسب عدد الأجنحة `N` ويولّد الأقواس الحجرية الجانبية، الجدار الخلفي، البوابة، السجادة، العوارض الخشبية، القبة الذهبية المركزية، الفوانيس، وإضاءة كل بوث تلقائياً. |
| ممثّل البوث الحي | [`GodotProject/scripts/heritage_booth_actor.gd`](GodotProject/scripts/heritage_booth_actor.gd) | يدير الحركات (`Idle_Breathing` / `Greeting_Celebration`)، التوجه السلس نحو اللاعب (`Smooth Look-At`)، الجزيئات الذهبية، وحلقة التفاعل. |
| الحركة المكانية المزدوجة | [`GodotProject/scripts/spatial_locomotion.gd`](GodotProject/scripts/spatial_locomotion.gd) | يجمع بين مستشعرات الهاتف (الجيروسكوب + عدّاد الخطوات) وعصا التحكم الشفافة مع السحب الاختياري للالتفات. |
| خط إنتاج Blender الموحد | [`scripts/generate_palestine_assets.py`](scripts/generate_palestine_assets.py) | يضم `DETAIL_QUALITY_TIER` و`MaterialLibrary` و`BaseCharacterBuilder` و`BaseBoothBuilder` لتوليد FBX وGLB (عبر `export_godot_glb.py`). |

---

## 2. إضافة جناح جديد (مثال: جناح المطبخ الفلسطيني) في خطوة واحدة

### أ) في Godot — إضافة البيانات فقط (دون لمس `heritage_pavilion.gd`)
أضف كائناً جديداً داخل مصفوفة `"booths"` في `GodotProject/data/booths_config.json`:

```json
{
  "id": "palestinian_kitchen",
  "booth_title_ar": "جناح المطبخ الفلسطيني",
  "character_name_ar": "سيدة المطبخ التراثي",
  "character_title_ar": "حافظة نكهات الأرض والمواسم",
  "city_ar": "نابلس",
  "era_ar": "مطبخ شامي فلسطيني أصيل",
  "character_fbx": "Chef_Heritage.fbx",
  "character_model": "res://assets/models/Chef_Heritage.glb",
  "booth_fbx": "Booth_Kitchen.fbx",
  "booth_model": "res://assets/models/Booth_Kitchen.glb",
  "character_scale": 0.96,
  "character_offset": [0.0, 0.08, 0.06],
  "accent_color": "#D97724",
  "audio_cue": "sfx_discover",
  "greeting_ar": "أهلاً بك في جناح المطبخ الفلسطيني! رائحة الزعتر والمسخن وزيت الزيتون ترحب بك.",
  "story_ar": "تتنوع أطباق فلسطين بين المسخن، المقلوبة، الكنافة النابلسية، والمفتول بزيت الزيتون البكر.",
  "xp_discover": 50,
  "quiz": {
    "question_ar": "ما المكون الرئيسي الذي يميز المسخن الفلسطيني؟",
    "options_ar": ["السماق وزيت الزيتون والبصل", "الأناناس فقط", "الفلفل الأخضر فقط"],
    "correct_index": 0,
    "xp_reward": 100
  }
}
```

بمجرد حفظ الملف وإعادة تشغيل اللعبة:
- إذا أصبح عدد الأجنحة **6 (زوجياً)**، يمدّد `ModularPavilionGenerator` القاعة تلقائياً إلى **3 صفوف متناظرة** يميناً ويساراً.
- إذا أصبح عدد الأجنحة **7 (فردياً)**، يمدّد الصفوف الجانبية ويضع الجناح السابع في المحراب المحوري المواجه للمدخل، ويعيد حساب طول السجادة، عدد الفوانيس، وموضع القبة الذهبية تلقائياً.
- يتحدث عدّاد الواجهة العلوية تلقائياً إلى `0/6 أجنحة` أو `0/7 أجنحة`.

### ب) في Blender — توليد المجسمين بنفس القالب والجودة
داخل `scripts/generate_palestine_assets.py` أضف دالتين تعتمدان على القوالب المركزية:

```python
def build_chef_heritage(tex):
    clear_scene()
    mats = MaterialLibrary(tex)
    ch = BaseCharacterBuilder("Chef_Heritage", mats)
    ch.build_body(mats.skin_warm(), mats.tatreez(), mats.gold(), mats.walnut(), female=True)
    # أضف هنا فقط الإكسسوارات الخاصة بالشخصية (غطاء الرأس، صينية، ملعقة خشبية...)
    ch.finish()

def build_booth_kitchen(tex):
    clear_scene()
    mats = MaterialLibrary(tex)
    b = BaseBoothBuilder("Booth_Kitchen", mats)
    # أضف هنا فقط ديكور الجناح (طاولة فرن طابون، جرار زيت، سلال زعتر وسماق...)
    b.finish()
```

---

## 3. تنفيذ موجات ترقية جودة الشخصيات والأجنحة (Quality Upgrade Waves)

1. **رفع دقة التوليد فوراً عبر متغير واحد (`DETAIL_QUALITY_TIER`):**
   - `DRAFT`: خامات `256px` وتقطيع خفيف للاختبار السريع.
   - `STANDARD`: خامات `512px` وتوازن مثالي للهواتف وحجم APK صغير.
   - `HIGH`: خامات `1024px` وتقطيع عالٍ وتنعيم حواف (`bevel`) وتفاصيل وجه متقدمة.

   ```bash
   PALESTINE_QUALITY_TIER=HIGH blender --background --python-exit-code 1 --python scripts/generate_palestine_assets.py
   PALESTINE_QUALITY_TIER=HIGH blender --background --python-exit-code 1 --python scripts/export_godot_glb.py
   ```

2. **ترقية التشريح أو الإضاءة مركزياً:**
   - أي تطوير على ملامح الوجه، اليدين، الحذاء، القاعدة الرخامية، أو حركات الهيكل العظمي داخل `BaseCharacterBuilder` يورَث تلقائياً لجميع الشخصيات الحالية والمستقبلية.
   - أي تطوير على خامات الحجر المقدسي، خرائط الـ Normal، الفسيفساء، أو إفريز التطريز داخل `MaterialLibrary` و`BaseBoothBuilder` ينعكس فوراً على جميع الأجنحة.

3. **إعادة التصدير النهائي للـ APK:**
   ```bash
   ./scripts/build_godot_apk.sh
   ```
