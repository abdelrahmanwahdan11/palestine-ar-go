extends Node
## Global progression & persistent save state for the Palestine AR Go Heritage Pavilion.
## All booth definitions live exclusively in BoothRegistry / booths_config.json.

signal progression_changed

const SAVE_PATH := "user://palestine_ar_go_save.json"

var xp: int = 0
var gold_medals: int = 0
var discovered_ids: Array[String] = []
var quiz_mastered_ids: Array[String] = []

func _ready() -> void:
	load_progress()

func get_rank_title_ar() -> String:
	if xp >= 700:
		return "حارس الهوية والذاكرة"
	if xp >= 400:
		return "راوي التراث"
	if xp >= 150:
		return "رحالة فلسطيني"
	return "مستكشف مبتدئ"

func is_discovered(booth_id: String) -> bool:
	return booth_id in discovered_ids

func is_quiz_mastered(booth_id: String) -> bool:
	return booth_id in quiz_mastered_ids

func get_discovered_booth_count() -> int:
	var count := 0
	for b in BoothRegistry.get_booths():
		if str(b.get("id", "")) in discovered_ids:
			count += 1
	return count

func record_discovery(booth_id: String, reward: int = 50) -> bool:
	var is_new := not (booth_id in discovered_ids)
	if is_new:
		discovered_ids.append(booth_id)
		xp += reward
		save_progress()
		progression_changed.emit()
	return is_new

func record_quiz_bonus(booth_id: String, bonus: int = 100) -> bool:
	if booth_id in quiz_mastered_ids:
		return false
	quiz_mastered_ids.append(booth_id)
	if not (booth_id in discovered_ids):
		discovered_ids.append(booth_id)
	gold_medals += 1
	xp += bonus
	save_progress()
	progression_changed.emit()
	return true

func save_progress() -> void:
	var data := {
		"xp": xp,
		"gold_medals": gold_medals,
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
	discovered_ids.clear()
	for id in parsed.get("discovered_ids", []):
		discovered_ids.append(str(id))
	quiz_mastered_ids.clear()
	for id in parsed.get("quiz_mastered_ids", []):
		quiz_mastered_ids.append(str(id))
