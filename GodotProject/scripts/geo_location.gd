extends Node
## Dual-mode location manager supporting Android permission prompts, optional native GPS plugin,
## smooth Lerp Indoor Virtual Joystick walking, and instant teleport across 9 Palestinian cities.

signal city_changed(city_data: Dictionary)

var indoor_mode: bool = true
var walk_speed_m_per_s: float = 11.0
var smoothed_offset: Vector2 = Vector2.ZERO
var target_offset: Vector2 = Vector2.ZERO
var player_heading_deg: float = 0.0
var status_text_ar: String = "وضع التجول الحر مفعّل"
var gps_available: bool = false

const EARTH_RADIUS_M := 6378137.0

var anchor_lat: float = 31.7780
var anchor_lon: float = 35.2354

func _ready() -> void:
	var city := GameState.get_city(GameState.active_city_id)
	anchor_lat = city["lat"]
	anchor_lon = city["lon"]
	if OS.get_name() == "Android":
		OS.request_permissions()
	_check_native_gps()

func _check_native_gps() -> void:
	if Engine.has_singleton("GodotLocation") or Engine.has_singleton("LocationPlugin"):
		gps_available = true
		status_text_ar = "التجول الحر مفعّل (GPS جاهز)"
	else:
		gps_available = false
		indoor_mode = true
		status_text_ar = "وضع التجول الحر مفعّل"

func set_indoor_mode(enabled: bool) -> void:
	indoor_mode = enabled
	GameState.use_indoor_joystick = enabled
	if enabled:
		status_text_ar = "وضع التجول الحر مفعّل"
	elif gps_available:
		status_text_ar = "تتبع GPS الحقيقي مفعّل"
	else:
		status_text_ar = "تم الرجوع لوضع التجول الحر (حساس GPS يتطلب إضافة أصلية)"

func teleport_to_city(city_id: String) -> void:
	var city := GameState.get_city(city_id)
	anchor_lat = city["lat"]
	anchor_lon = city["lon"]
	target_offset = Vector2.ZERO
	smoothed_offset = Vector2.ZERO
	GameState.set_last_city(city_id)
	status_text_ar = "المدينة الحالية: " + city["name_ar"]
	city_changed.emit(city)

func apply_joystick_step(vec: Vector2, delta: float) -> void:
	if not indoor_mode or vec.length_squared() < 0.004:
		return
	# Map screen stick (x=right, y=down) to world XZ (east, south)
	target_offset += Vector2(vec.x, vec.y) * (walk_speed_m_per_s * delta)
	target_offset = target_offset.limit_length(155.0)
	player_heading_deg = rad_to_deg(atan2(vec.x, -vec.y))

func _process(delta: float) -> void:
	# Gentle compass heading from magnetometer when real GPS mode is active
	if not indoor_mode and OS.get_name() == "Android":
		var mag := Input.get_magnetometer()
		if mag.length() > 0.1:
			var h := rad_to_deg(atan2(mag.x, mag.y))
			player_heading_deg = lerp_angle(deg_to_rad(player_heading_deg), deg_to_rad(h), delta * 4.0)
			player_heading_deg = rad_to_deg(player_heading_deg)
	smoothed_offset = smoothed_offset.lerp(target_offset, clampf(delta * 7.5, 0.0, 1.0))

static func haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
	var r1 := deg_to_rad(lat1)
	var r2 := deg_to_rad(lat2)
	var dlat := deg_to_rad(lat2 - lat1)
	var dlon := deg_to_rad(lon2 - lon1)
	var a := sin(dlat * 0.5) * sin(dlat * 0.5) + cos(r1) * cos(r2) * sin(dlon * 0.5) * sin(dlon * 0.5)
	return EARTH_RADIUS_M * 2.0 * atan2(sqrt(a), sqrt(maxf(0.0, 1.0 - a)))
