extends Node
## Central Data Registry for Palestine AR Go Walk-In Heritage Pavilion.
## Reads res://data/booths_config.json dynamically with zero hardcoded booth scenes.
## Adding a 6th or 7th booth entry to booths_config.json automatically builds the
## new arched bay, lighting, signage, dialogue, and trivia quiz inside the pavilion.

signal registry_loaded

const CONFIG_PATH := "res://data/booths_config.json"

var pavilion_config: Dictionary = {}
var booths: Array[Dictionary] = []
var codex_extras: Array[Dictionary] = []

func _ready() -> void:
	load_config()

func load_config() -> void:
	booths.clear()
	codex_extras.clear()
	if not FileAccess.file_exists(CONFIG_PATH):
		push_error("[BoothRegistry] Missing config file: " + CONFIG_PATH)
		return
	var f := FileAccess.open(CONFIG_PATH, FileAccess.READ)
	if not f:
		push_error("[BoothRegistry] Unable to open config file: " + CONFIG_PATH)
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("[BoothRegistry] Invalid JSON structure in " + CONFIG_PATH)
		return

	pavilion_config = parsed.get("pavilion", {})
	for item in parsed.get("booths", []):
		if typeof(item) == TYPE_DICTIONARY:
			booths.append(_normalize_booth(item))
	for extra in parsed.get("codex_extras", []):
		if typeof(extra) == TYPE_DICTIONARY:
			codex_extras.append(extra)
	registry_loaded.emit()

func _normalize_booth(raw: Dictionary) -> Dictionary:
	var b := raw.duplicate(true)
	var offset_arr: Array = raw.get("character_offset", [0.0, 0.08, 0.06])
	b["character_offset_vec"] = Vector3(
		float(offset_arr[0]) if offset_arr.size() > 0 else 0.0,
		float(offset_arr[1]) if offset_arr.size() > 1 else 0.08,
		float(offset_arr[2]) if offset_arr.size() > 2 else 0.06
	)
	b["accent"] = Color.from_string(str(raw.get("accent_color", "#EAB83D")), Color(0.92, 0.72, 0.24))
	return b

func get_booths() -> Array[Dictionary]:
	return booths

func get_booth_count() -> int:
	return booths.size()

func get_booth(booth_id: String) -> Dictionary:
	for b in booths:
		if str(b.get("id", "")) == booth_id:
			return b
	return booths[0] if booths.size() > 0 else {}

func get_pavilion_config() -> Dictionary:
	return pavilion_config

func get_all_codex_entries() -> Array[Dictionary]:
	var entries: Array[Dictionary] = []
	for b in booths:
		entries.append(b)
	for extra in codex_extras:
		entries.append(extra)
	return entries
