extends Node
## Global state, curated database of 9 Palestinian cities & 6 heritage icons,
## and persistent JSON save storage (user://palestine_ar_go_save.json).

signal progression_changed

const SAVE_PATH := "user://palestine_ar_go_save.json"

var active_city_id: String = "jerusalem"
var active_character_id: String = "hakawati"
var use_indoor_joystick: bool = true

var xp: int = 0
var gold_medals: int = 0
var beacon_claims: int = 0
var discovered_ids: Array[String] = []
var quiz_mastered_ids: Array[String] = []

const CITIES: Array[Dictionary] = [
	{
		"id": "jerusalem", "name_ar": "القدس", "name_en": "Jerusalem",
		"lat": 31.7780, "lon": 35.2354,
		"tagline_ar": "زهرة المدائن وقبة الصخرة المشرفة",
		"ground_color": Color(0.14, 0.21, 0.16), "accent_color": Color(0.94, 0.75, 0.24),
		"sky_color": Color(0.08, 0.13, 0.12)
	},
	{
		"id": "ramallah", "name_ar": "رام الله", "name_en": "Ramallah",
		"lat": 31.9038, "lon": 35.2034,
		"tagline_ar": "تلال فلسطين النابضة بالثقافة والفن",
		"ground_color": Color(0.15, 0.24, 0.17), "accent_color": Color(0.86, 0.72, 0.28),
		"sky_color": Color(0.10, 0.16, 0.14)
	},
	{
		"id": "nablus", "name_ar": "نابلس", "name_en": "Nablus",
		"lat": 32.2211, "lon": 35.2544,
		"tagline_ar": "جبل النار وبلدتها القديمة العريقة",
		"ground_color": Color(0.18, 0.22, 0.15), "accent_color": Color(0.90, 0.56, 0.22),
		"sky_color": Color(0.12, 0.14, 0.12)
	},
	{
		"id": "hebron", "name_ar": "الخليل", "name_en": "Hebron",
		"lat": 31.5326, "lon": 35.0998,
		"tagline_ar": "مدينة الزجاج والخزف والحرم الإبراهيمي",
		"ground_color": Color(0.19, 0.20, 0.15), "accent_color": Color(0.86, 0.66, 0.30),
		"sky_color": Color(0.11, 0.12, 0.11)
	},
	{
		"id": "jaffa", "name_ar": "يافا", "name_en": "Jaffa",
		"lat": 32.0524, "lon": 34.7518,
		"tagline_ar": "عروس البحر وبيارات البرتقال الذهبي",
		"ground_color": Color(0.11, 0.22, 0.25), "accent_color": Color(0.96, 0.64, 0.20),
		"sky_color": Color(0.07, 0.15, 0.20)
	},
	{
		"id": "haifa", "name_ar": "حيفا", "name_en": "Haifa",
		"lat": 32.7940, "lon": 34.9896,
		"tagline_ar": "إطلالة الكرمل على أمواج المتوسط",
		"ground_color": Color(0.12, 0.24, 0.22), "accent_color": Color(0.76, 0.82, 0.42),
		"sky_color": Color(0.08, 0.16, 0.17)
	},
	{
		"id": "gaza", "name_ar": "غزة", "name_en": "Gaza",
		"lat": 31.5017, "lon": 34.4668,
		"tagline_ar": "بوابة الساحل وتاريخ العنقاء الخالد",
		"ground_color": Color(0.14, 0.21, 0.23), "accent_color": Color(0.92, 0.70, 0.26),
		"sky_color": Color(0.09, 0.14, 0.17)
	},
	{
		"id": "bethlehem", "name_ar": "بيت لحم", "name_en": "Bethlehem",
		"lat": 31.7054, "lon": 35.2024,
		"tagline_ar": "مهد السلام والتراث المعماري الأصيل",
		"ground_color": Color(0.18, 0.23, 0.17), "accent_color": Color(0.94, 0.80, 0.36),
		"sky_color": Color(0.10, 0.14, 0.13)
	},
	{
		"id": "acre", "name_ar": "عكا", "name_en": "Acre",
		"lat": 32.9278, "lon": 35.0818,
		"tagline_ar": "أسوار الصمود ومرفأ التاريخ البحري",
		"ground_color": Color(0.13, 0.21, 0.25), "accent_color": Color(0.88, 0.72, 0.34),
		"sky_color": Color(0.08, 0.14, 0.19)
	}
]

const CHARACTERS: Array[Dictionary] = [
	{
		"id": "hakawati", "model": "Hakawati",
		"name_ar": "الحكواتي الفلسطيني", "title_ar": "راوي الذاكرة والحكايات",
		"city_id": "jerusalem", "city_name_ar": "القدس",
		"era_ar": "التراث الشعبي العثماني والحديث",
		"story_ar": "كان الحكواتي يجوب مقاهي القدس ونابلس ويافا حاملاً كتاب الحكايات الذهبي وعصاه الخشبية، يجمع الكبار والصغار ليروي لهم قصص الشجاعة والكرم والتراث الشفوي الذي أدرجته اليونسكو ضمن التراث الإنساني.",
		"quiz_q": "ماذا يمثل فن الحكاية الشعبية الفلسطينية؟",
		"quiz_opts": ["التراث الشفوي والذاكرة الجماعية", "فن صناعة السفن فقط", "العمارة الحديثة"],
		"correct_idx": 0, "xp": 100, "is_landmark": false,
		"bearing_deg": 20.0, "dist_m": 28.0, "accent": Color(0.86, 0.22, 0.22)
	},
	{
		"id": "farmer_olive", "model": "Farmer_Olive",
		"name_ar": "حارس الأرض والمزارع", "title_ar": "رفيق الزيتون المعمّر",
		"city_id": "ramallah", "city_name_ar": "رام الله",
		"era_ar": "إرث زراعي منذ أكثر من 5000 عام",
		"story_ar": "يرتدي الفلاح الفلسطيني الكوفية البيضاء والسوداء التي ترمز نقوشها إلى شباك الصيد وأوراق الزيتون والتلاحم. يعيش شجر الزيتون في جبال فلسطين آلاف السنين، وموسم القطاف يسمى العونة حيث تتعاون العائلات بفرح.",
		"quiz_q": "ماذا يسمى موسم التعاون الجماعي لقطف الزيتون في فلسطين؟",
		"quiz_opts": ["العونة", "المرساة", "البرواز"],
		"correct_idx": 0, "xp": 100, "is_landmark": false,
		"bearing_deg": 110.0, "dist_m": 32.0, "accent": Color(0.42, 0.72, 0.34)
	},
	{
		"id": "poet_adib", "model": "Poet_Adib",
		"name_ar": "الشاعر والأديب الفلسطيني", "title_ar": "صوت القصيدة والهوية",
		"city_id": "haifa", "city_name_ar": "حيفا",
		"era_ar": "الأدب العربي المعاصر",
		"story_ar": "حملت القصيدة الفلسطينية ملامح الأرض والبرتقال والذاكرة إلى كل أنحاء العالم. كتب الشعراء والأدباء عن الأمل والجمال والكرامة الإنسانية لتبقى الكلمة العربية جسراً يربط الأجيال.",
		"quiz_q": "أي من الرموز التالية يتكرر في الأدب الفلسطيني؟",
		"quiz_opts": ["الزيتون وبرتقال يافا", "القطب المتجمد", "جبال الألب"],
		"correct_idx": 0, "xp": 100, "is_landmark": false,
		"bearing_deg": 200.0, "dist_m": 44.0, "accent": Color(0.28, 0.56, 0.88)
	},
	{
		"id": "artist_tatreez", "model": "Artist_Tatreez",
		"name_ar": "سيدة التطريز الفلسطيني", "title_ar": "حافظة فن التطريز اليدوي",
		"city_id": "bethlehem", "city_name_ar": "بيت لحم",
		"era_ar": "تراث عالمي - اليونسكو 2021",
		"story_ar": "يعد الثوب الفلسطيني المطرز بغرزة الفلاح وثيقة ثقافية ناطقة، فلكل مدينة نقوشها وألوانها من نجمة رام الله إلى أشجار السرو وقبة الصخرة. أدرج فن التطريز في فلسطين على قائمة اليونسكو للتراث الثقافي عام 2021.",
		"quiz_q": "في أي عام أدرج التطريز الفلسطيني في قائمة اليونسكو للتراث؟",
		"quiz_opts": ["2021", "1995", "2010"],
		"correct_idx": 0, "xp": 100, "is_landmark": false,
		"bearing_deg": 285.0, "dist_m": 36.0, "accent": Color(0.88, 0.20, 0.30)
	},
	{
		"id": "historian_quds", "model": "Historian_Quds",
		"name_ar": "المؤرخ والرحالة المقدسي", "title_ar": "حامل فانوس المعرفة والخرائط",
		"city_id": "acre", "city_name_ar": "عكا",
		"era_ar": "العصور الإسلامية والرحلات التاريخية",
		"story_ar": "يوثق المؤرخون والرحالة أسواق القدس وعكا ونابلس وخاناتها ومآذنها منذ قرون. بفانوس النحاس والخريطة المخطوطة، يرشدنا هذا الرحالة لاكتشاف الطبقات الحضارية المتعاقبة في كل مدينة فلسطينية.",
		"quiz_q": "أي أداة يستخدمها الرحالة لتحديد المواقع على الخرائط القديمة؟",
		"quiz_opts": ["البوصلة والخريطة", "السماعة الطبية", "المطرقة"],
		"correct_idx": 0, "xp": 100, "is_landmark": false,
		"bearing_deg": 338.0, "dist_m": 54.0, "accent": Color(0.92, 0.72, 0.24)
	},
	{
		"id": "landmark_aqsa", "model": "Landmark_AqsaDome",
		"name_ar": "منارة قبة الصخرة المشرفة", "title_ar": "محطة المعرفة التراثية",
		"city_id": "jerusalem", "city_name_ar": "القدس",
		"era_ar": "691 ميلادي - 72 هجري",
		"story_ar": "تعد قبة الصخرة المشرفة من أروع تحف العمارة الإسلامية في العالم؛ شيدت عام 691 ميلادي بتصميم ثماني الأضلاع مزين بفسيفساء زرقاء وفيروزية وقبة ذهبية لامعة تتلألأ فوق هضبة الحرم القدسي الشريف.",
		"quiz_q": "ما هو الشكل الهندسي لمبنى قبة الصخرة المشرفة؟",
		"quiz_opts": ["ثماني الأضلاع", "مثلث", "مخروطي"],
		"correct_idx": 0, "xp": 50, "is_landmark": true,
		"bearing_deg": 0.0, "dist_m": 64.0, "accent": Color(0.98, 0.80, 0.20)
	}
]

func _ready() -> void:
	load_progress()

func get_city(city_id: String) -> Dictionary:
	for c in CITIES:
		if c["id"] == city_id:
			return c
	return CITIES[0]

func get_character(char_id: String) -> Dictionary:
	for ch in CHARACTERS:
		if ch["id"] == char_id:
			return ch
	return CHARACTERS[0]

func get_active_character() -> Dictionary:
	return get_character(active_character_id)

func get_rank_title_ar() -> String:
	if xp >= 700:
		return "حارس الهوية والذاكرة"
	if xp >= 400:
		return "راوي التراث"
	if xp >= 150:
		return "رحالة فلسطيني"
	return "مستكشف مبتدئ"

func is_discovered(char_id: String) -> bool:
	return char_id in discovered_ids

func record_discovery(char_id: String, reward: int) -> bool:
	var is_new := not (char_id in discovered_ids)
	if is_new:
		discovered_ids.append(char_id)
		xp += reward
	else:
		xp += maxi(15, reward / 4)
	save_progress()
	progression_changed.emit()
	return is_new

func record_quiz_bonus(char_id: String, bonus: int = 100) -> bool:
	if char_id in quiz_mastered_ids:
		return false
	quiz_mastered_ids.append(char_id)
	gold_medals += 1
	xp += bonus
	save_progress()
	progression_changed.emit()
	return true

func claim_beacon(char_id: String, reward: int = 50) -> void:
	beacon_claims += 1
	if not (char_id in discovered_ids):
		discovered_ids.append(char_id)
	xp += reward
	save_progress()
	progression_changed.emit()

func set_last_city(city_id: String) -> void:
	active_city_id = city_id
	save_progress()

func save_progress() -> void:
	var data := {
		"xp": xp,
		"gold_medals": gold_medals,
		"beacon_claims": beacon_claims,
		"last_city_id": active_city_id,
		"discovered_ids": discovered_ids,
		"quiz_mastered_ids": quiz_mastered_ids,
	}
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(data, "\t"))
		f.close()

func load_progress() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if not f:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return
	xp = int(parsed.get("xp", 0))
	gold_medals = int(parsed.get("gold_medals", 0))
	beacon_claims = int(parsed.get("beacon_claims", 0))
	active_city_id = str(parsed.get("last_city_id", "jerusalem"))
	discovered_ids.clear()
	for id in parsed.get("discovered_ids", []):
		discovered_ids.append(str(id))
	quiz_mastered_ids.clear()
	for id in parsed.get("quiz_mastered_ids", []):
		quiz_mastered_ids.append(str(id))
