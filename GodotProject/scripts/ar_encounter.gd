extends Node3D
## AR Encounter Controller:
## - Live Android CameraServer/CameraFeed passthrough background (using Environment.BG_CANVAS)
##   with stylized twilight Jerusalem backdrop fallback if camera is unavailable
## - Gyroscope tracking + 2.5s Instant "وضع أمامي مباشرة" placement fallback (2.2m ahead)
## - Swipe-to-Throw Olive Branch (OliveToken.glb) physics toward glowing ring
## - Cinematic scale-up, Greeting celebration animation, golden CPUParticles3D burst, vibration
## - Luxurious Arabic RTL Heritage Card + Native Android TTS + 3-Choice Trivia Quiz (+100 XP)

var _char_data: Dictionary
var _camera: Camera3D
var _bg_tex_rect: TextureRect
var _bg_fallback: ColorRect
var _cam_feed: CameraFeed
var _cam_tex: CameraTexture
var _container: Node3D
var _spawned_model: Node3D
var _target_ring: MeshInstance3D
var _olive_token: Node3D
var _burst: CPUParticles3D

var _inst_lbl: Label
var _place_btn: Button
var _throw_btn: Button
var _card_panel: PanelContainer
var _quiz_panel: PanelContainer
var _quiz_feedback_lbl: Label
var _quiz_finish_btn: Button
var _quiz_opt_btns: Array[Button] = []

var _placed: bool = false
var _caught: bool = false
var _search_timer: float = 0.0
var _gyro_rot: Vector2 = Vector2.ZERO

var _dragging_throw: bool = false
var _drag_start: Vector2 = Vector2.ZERO
var _token_flying: bool = false
var _token_vel: Vector3 = Vector3.ZERO
var _token_time: float = 0.0
var _t: float = 0.0

func _ready() -> void:
	_char_data = GameState.get_active_character()
	if OS.get_name() == "Android":
		OS.request_permissions()
	_build_ar_background_layer()
	_build_3d_stage()
	_build_hud()
	_setup_live_camera_feed()

func _build_ar_background_layer() -> void:
	# Layer -1 sits natively BEHIND the 3D scene when Environment.BG_CANVAS is used
	var bg_layer := CanvasLayer.new()
	bg_layer.layer = -1
	add_child(bg_layer)

	_bg_fallback = ColorRect.new()
	_bg_fallback.set_anchors_preset(Control.PRESET_FULL_RECT)
	var city := GameState.get_city(GameState.active_city_id)
	_bg_fallback.color = city["sky_color"].lightened(0.08)
	bg_layer.add_child(_bg_fallback)

	_bg_tex_rect = TextureRect.new()
	_bg_tex_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bg_tex_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_bg_tex_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_bg_tex_rect.visible = false
	bg_layer.add_child(_bg_tex_rect)

func _setup_live_camera_feed() -> void:
	if OS.get_name() != "Android" and OS.get_name() != "Linux":
		return
	CameraServer.monitoring_feeds = true
	if not CameraServer.camera_feed_added.is_connected(_on_camera_feed_added):
		CameraServer.camera_feed_added.connect(_on_camera_feed_added)
	if CameraServer.get_feed_count() > 0:
		_bind_feed(CameraServer.get_feed(0))

func _on_camera_feed_added(feed_id: int) -> void:
	if _cam_feed != null:
		return
	for i in range(CameraServer.get_feed_count()):
		var f := CameraServer.get_feed(i)
		if f and f.get_id() == feed_id:
			_bind_feed(f)
			return

func _bind_feed(feed: CameraFeed) -> void:
	if feed == null:
		return
	# Prefer rear camera on mobile phones
	for i in range(CameraServer.get_feed_count()):
		var cand := CameraServer.get_feed(i)
		if cand and cand.get_position() == CameraFeed.FEED_BACK:
			feed = cand
			break
	_cam_feed = feed
	_cam_feed.feed_is_active = true
	_cam_tex = CameraTexture.new()
	_cam_tex.camera_feed_id = _cam_feed.get_id()
	_cam_tex.which_feed = CameraServer.FEED_RGBA_IMAGE
	_bg_tex_rect.texture = _cam_tex
	_bg_tex_rect.visible = true

func _build_3d_stage() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_CANVAS
	env.background_canvas_max_layer = -1
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1.0, 0.96, 0.88)
	env.ambient_light_energy = 0.92
	we.environment = env
	add_child(we)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-40, 28, 0)
	sun.light_energy = 1.65
	sun.light_color = Color(1.0, 0.94, 0.82)
	add_child(sun)

	_camera = Camera3D.new()
	_camera.fov = 58.0
	_camera.position = Vector3(0.0, 1.35, 0.0)
	add_child(_camera)

	_container = Node3D.new()
	_container.position = Vector3(0.0, 0.0, -2.5)
	_container.visible = false
	add_child(_container)

	_target_ring = MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.62
	torus.outer_radius = 0.72
	_target_ring.mesh = torus
	_target_ring.rotation_degrees = Vector3(90, 0, 0)
	_target_ring.position = Vector3(0.0, 1.05, 0.0)
	var rmat := StandardMaterial3D.new()
	rmat.albedo_color = UIFactory.GOLD
	rmat.emission_enabled = true
	rmat.emission = UIFactory.GOLD
	rmat.emission_energy_multiplier = 1.9
	_target_ring.material_override = rmat
	_container.add_child(_target_ring)

	# Golden celebratory particle burst
	_burst = CPUParticles3D.new()
	_burst.one_shot = true
	_burst.emitting = false
	_burst.amount = 48
	_burst.lifetime = 1.25
	_burst.explosiveness = 0.92
	_burst.direction = Vector3.UP
	_burst.spread = 110.0
	_burst.initial_velocity_min = 2.0
	_burst.initial_velocity_max = 4.6
	_burst.gravity = Vector3(0, -3.5, 0)
	var sp := SphereMesh.new()
	sp.radius = 0.06
	sp.height = 0.12
	_burst.mesh = sp
	var bmat := StandardMaterial3D.new()
	bmat.albedo_color = UIFactory.GOLD
	bmat.emission_enabled = true
	bmat.emission = UIFactory.GOLD
	bmat.emission_energy_multiplier = 2.2
	_burst.material_override = bmat
	_burst.position = Vector3(0, 1.0, 0)
	_container.add_child(_burst)

	# Olive Branch glowing discovery token
	var token_packed: PackedScene = load("res://assets/models/OliveToken.glb")
	if token_packed:
		_olive_token = token_packed.instantiate()
		_olive_token.scale = Vector3.ONE * 0.44
	else:
		_olive_token = Node3D.new()
	_olive_token.visible = false
	add_child(_olive_token)

func _build_hud() -> void:
	var hud := CanvasLayer.new()
	add_child(hud)
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(root)

	# Back to Map button
	var back_btn := UIFactory.make_button("← العودة للخريطة", UIFactory.DARK_GLASS, UIFactory.IVORY, 24)
	back_btn.set_anchors_preset(Control.PRESET_TOP_LEFT)
	back_btn.offset_left = 28
	back_btn.offset_right = 380
	back_btn.offset_top = 46
	back_btn.offset_bottom = 122
	back_btn.pressed.connect(_return_to_map)
	root.add_child(back_btn)

	# Instruction banner
	var inst_panel := UIFactory.make_panel()
	inst_panel.set_anchors_preset(Control.PRESET_TOP_WIDE)
	inst_panel.offset_left = 28
	inst_panel.offset_right = -28
	inst_panel.offset_top = 142
	inst_panel.offset_bottom = 262
	root.add_child(inst_panel)
	_inst_lbl = UIFactory.make_rtl_label(
		"حرّك الكاميرا لاكتشاف المكان أمامك لظهور " + _char_data["name_ar"], 26, UIFactory.IVORY, true)
	inst_panel.add_child(_inst_lbl)

	# Instant Place in Front fallback button (revealed after 2.5s)
	_place_btn = UIFactory.make_button("وضع أمامي مباشرة (Place in Front)", UIFactory.GOLD, Color.BLACK, 28)
	_place_btn.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_place_btn.offset_left = 72
	_place_btn.offset_right = -72
	_place_btn.offset_top = -220
	_place_btn.offset_bottom = -126
	_place_btn.visible = false
	_place_btn.pressed.connect(_place_in_front)
	root.add_child(_place_btn)

	# Quick Throw button (accessible alternative to swipe upward)
	_throw_btn = UIFactory.make_button("🌿 إلقاء غصن الزيتون الذهبي", UIFactory.OLIVE_BTN, UIFactory.IVORY, 28)
	_throw_btn.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_throw_btn.offset_left = 86
	_throw_btn.offset_right = -86
	_throw_btn.offset_top = -185
	_throw_btn.offset_bottom = -95
	_throw_btn.visible = false
	_throw_btn.pressed.connect(_launch_token_quick)
	root.add_child(_throw_btn)

	# Luxurious RTL Heritage Identity Card
	_card_panel = UIFactory.make_panel(Color(0.05, 0.09, 0.08, 0.96), UIFactory.GOLD, 28)
	_card_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_card_panel.offset_left = 42
	_card_panel.offset_right = -42
	_card_panel.offset_top = 340
	_card_panel.offset_bottom = -200
	_card_panel.visible = false
	root.add_child(_card_panel)

	var cv := VBoxContainer.new()
	cv.add_theme_constant_override("separation", 18)
	_card_panel.add_child(cv)
	cv.add_child(UIFactory.make_rtl_label("%s  •  +%d XP" % [_char_data["name_ar"], int(_char_data["xp"])], 36, UIFactory.GOLD, true))
	cv.add_child(UIFactory.make_rtl_label("%s  |  %s  |  %s" % [_char_data["title_ar"], _char_data["city_name_ar"], _char_data["era_ar"]], 22, UIFactory.MUTED_IVORY))
	var story_scroll := ScrollContainer.new()
	story_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cv.add_child(story_scroll)
	var st_lbl := UIFactory.make_rtl_label(_char_data["story_ar"], 27, UIFactory.IVORY, false, HORIZONTAL_ALIGNMENT_RIGHT)
	st_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	story_scroll.add_child(st_lbl)

	var tts_row := HBoxContainer.new()
	tts_row.add_theme_constant_override("separation", 14)
	cv.add_child(tts_row)
	var replay_btn := UIFactory.make_button("إعادة الاستماع", UIFactory.OLIVE_BTN, UIFactory.IVORY, 24)
	replay_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	replay_btn.pressed.connect(func():
		AudioManager.play_tap()
		ArabicTTS.speak(_char_data["name_ar"] + ". " + _char_data["story_ar"]))
	tts_row.add_child(replay_btn)
	var stop_btn := UIFactory.make_button("إيقاف الصوت", UIFactory.DARK_GLASS, UIFactory.IVORY, 24)
	stop_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stop_btn.pressed.connect(func():
		AudioManager.play_tap()
		ArabicTTS.stop())
	tts_row.add_child(stop_btn)

	var open_quiz_btn := UIFactory.make_button("تحدي المعرفة الثقافي (+100 XP)", UIFactory.CRIMSON_BTN, UIFactory.IVORY, 28)
	open_quiz_btn.pressed.connect(_open_quiz)
	cv.add_child(open_quiz_btn)

	# 3-Choice Heritage Trivia Quiz Panel
	_quiz_panel = UIFactory.make_panel(Color(0.05, 0.09, 0.08, 0.97), UIFactory.GOLD, 28)
	_quiz_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	_quiz_panel.offset_left = 42
	_quiz_panel.offset_right = -42
	_quiz_panel.offset_top = 340
	_quiz_panel.offset_bottom = -200
	_quiz_panel.visible = false
	root.add_child(_quiz_panel)

	var qv := VBoxContainer.new()
	qv.add_theme_constant_override("separation", 20)
	_quiz_panel.add_child(qv)
	qv.add_child(UIFactory.make_rtl_label("سؤال التحدي الثقافي", 32, UIFactory.GOLD, true))
	qv.add_child(UIFactory.make_rtl_label(_char_data["quiz_q"], 30, UIFactory.IVORY, true))

	var opts: Array = _char_data["quiz_opts"]
	for i in range(opts.size()):
		var opt_btn := UIFactory.make_button(str(opts[i]), UIFactory.OLIVE_BTN, UIFactory.IVORY, 26)
		var captured := i
		opt_btn.pressed.connect(func(): _on_quiz_answer(captured))
		qv.add_child(opt_btn)
		_quiz_opt_btns.append(opt_btn)

	_quiz_feedback_lbl = UIFactory.make_rtl_label("اختر الإجابة الصحيحة لمضاعفة الخبرة (+100 XP) ونيل الوسام الذهبي!", 24, UIFactory.MUTED_IVORY, true)
	qv.add_child(_quiz_feedback_lbl)

	_quiz_finish_btn = UIFactory.make_button("العودة لاستكشاف المدن", UIFactory.GOLD, Color.BLACK, 28)
	_quiz_finish_btn.visible = false
	_quiz_finish_btn.pressed.connect(_return_to_map)
	qv.add_child(_quiz_finish_btn)

func _process(delta: float) -> void:
	_t += delta
	if not _placed:
		_search_timer += delta
		if _search_timer >= 2.5 and not _place_btn.visible:
			_place_btn.visible = true
			_inst_lbl.text = "اضغط «وضع أمامي مباشرة» لتثبيت %s أمامك فوراً" % _char_data["name_ar"]

	# Smooth gyroscope tracking for natural handheld AR parallax
	if OS.get_name() == "Android":
		var gyro := Input.get_gyroscope()
		_gyro_rot.x = clampf(_gyro_rot.x + gyro.x * delta * 0.6, -0.32, 0.32)
		_gyro_rot.y = clampf(_gyro_rot.y + gyro.y * delta * 0.6, -0.45, 0.45)
		_camera.rotation = Vector3(_gyro_rot.x, _gyro_rot.y, 0.0)

	if _placed and not _caught:
		var pulse := 1.0 + sin(_t * 4.0) * 0.10
		_target_ring.scale = Vector3(pulse, 1.0, pulse)
		if not _token_flying:
			_olive_token.position = _camera.global_position + (-_camera.global_transform.basis.z * 0.95) + Vector3(0.0, -0.32 + sin(_t * 3.0) * 0.03, 0.0)
			_olive_token.rotate_y(delta * 1.4)
		else:
			_update_token_flight(delta)

func _place_in_front() -> void:
	if _placed:
		return
	AudioManager.play_tap()
	_placed = true
	_place_btn.visible = false
	_container.visible = true
	_container.global_position = _camera.global_position + (-_camera.global_transform.basis.z * 2.4) + Vector3(0.0, -0.95, 0.0)
	_container.look_at(Vector3(_camera.global_position.x, _container.global_position.y, _camera.global_position.z), Vector3.UP)
	_container.rotate_y(PI)

	var packed: PackedScene = load("res://assets/models/%s.glb" % _char_data["model"])
	if packed:
		_spawned_model = packed.instantiate()
		_container.add_child(_spawned_model)
		var sc := 0.56 if _char_data["is_landmark"] else 0.90
		_spawned_model.scale = Vector3.ONE * sc
		CodexViewer._play_first_anim(_spawned_model, "float" if _char_data["is_landmark"] else "idle")

	_olive_token.visible = true
	_throw_btn.visible = true
	_inst_lbl.text = "اسحب غصن الزيتون الذهبي للأعلى نحو الحلقة المضيئة لاكتشاف %s!" % _char_data["name_ar"]

func _unhandled_input(event: InputEvent) -> void:
	if not _placed or _caught or _token_flying:
		return
	if event is InputEventScreenTouch:
		if event.pressed:
			_dragging_throw = true
			_drag_start = event.position
		elif _dragging_throw:
			_dragging_throw = false
			var delta_v: Vector2 = event.position - _drag_start
			if delta_v.y < -50.0:
				_launch_token(delta_v)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_dragging_throw = true
			_drag_start = event.position
		elif _dragging_throw:
			_dragging_throw = false
			var delta_v: Vector2 = event.position - _drag_start
			if delta_v.y < -50.0:
				_launch_token(delta_v)

func _launch_token_quick() -> void:
	_launch_token(Vector2(0, -320))

func _launch_token(swipe: Vector2) -> void:
	if _token_flying or _caught:
		return
	AudioManager.play_throw()
	_token_flying = true
	_token_time = 0.0
	var aim := _container.global_position + Vector3(0.0, 1.0, 0.0)
	var dir := (aim - _olive_token.global_position).normalized()
	_token_vel = (dir + Vector3(swipe.x * 0.0005, 0.28, 0.0)).normalized() * 5.2

func _update_token_flight(delta: float) -> void:
	_token_time += delta
	_token_vel += Vector3(0.0, -4.0, 0.0) * delta
	_olive_token.global_position += _token_vel * delta
	_olive_token.rotate_x(delta * 8.0)

	var aim := _container.global_position + Vector3(0.0, 1.0, 0.0)
	if _olive_token.global_position.distance_to(aim) <= 0.85:
		_on_token_hit()
		return
	if _token_time > 2.2:
		_token_flying = false

func _on_token_hit() -> void:
	_caught = true
	_token_flying = false
	_olive_token.visible = false
	_throw_btn.visible = false
	_target_ring.visible = false
	AudioManager.play_victory()
	if OS.get_name() == "Android":
		Input.vibrate_handheld(180)
	_burst.restart()
	_burst.emitting = true

	if _spawned_model:
		CodexViewer._play_first_anim(_spawned_model, "greeting")
		var tw := create_tween()
		tw.tween_property(_spawned_model, "scale", _spawned_model.scale * 1.24, 0.55).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

	GameState.record_discovery(_char_data["id"], int(_char_data["xp"]))
	await get_tree().create_timer(0.85).timeout
	_show_heritage_card()

func _show_heritage_card() -> void:
	_inst_lbl.get_parent().visible = false
	_card_panel.visible = true
	ArabicTTS.speak(_char_data["name_ar"] + ". " + _char_data["story_ar"])

func _open_quiz() -> void:
	AudioManager.play_tap()
	_card_panel.visible = false
	_quiz_panel.visible = true

func _on_quiz_answer(idx: int) -> void:
	for b in _quiz_opt_btns:
		b.disabled = true
	if idx == int(_char_data["correct_idx"]):
		AudioManager.play_victory()
		var first := GameState.record_quiz_bonus(_char_data["id"], 100)
		_quiz_feedback_lbl.text = "أحسنت! إجابة صحيحة — ربحت +100 XP ووساماً ذهبياً!" if first else "إجابة صحيحة رائعة! واصل استكشاف تراث فلسطين."
		_quiz_feedback_lbl.add_theme_color_override("font_color", UIFactory.EMERALD_OK)
	else:
		AudioManager.play_tap()
		_quiz_feedback_lbl.text = "إجابة قريبة! الصحيح هو: " + str(_char_data["quiz_opts"][int(_char_data["correct_idx"])])
		_quiz_feedback_lbl.add_theme_color_override("font_color", UIFactory.GOLD)
	_quiz_finish_btn.visible = true

func _return_to_map() -> void:
	AudioManager.play_tap()
	ArabicTTS.stop()
	if _cam_feed:
		_cam_feed.feed_is_active = false
	get_tree().change_scene_to_file("res://scenes/MainMap.tscn")
