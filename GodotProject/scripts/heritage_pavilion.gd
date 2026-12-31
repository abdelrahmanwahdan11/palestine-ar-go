extends Node3D
## Main Scene Controller for Palestine AR Go — Spatial AR Walk-In Heritage Pavilion.
## Launches straight into Live Rear Camera AR Passthrough (with 3D Jerusalem courtyard
## fallback ONLY if camera permission is denied or unavailable).

var _camera: Camera3D
var _locomotion: SpatialLocomotion
var _world_env: WorldEnvironment
var _sun: DirectionalLight3D

# Live camera background layer (CanvasLayer -1)
var _bg_layer: CanvasLayer
var _cam_feed: CameraFeed
var _cam_tex: CameraTexture
var _bg_tex_rect: TextureRect
var _bg_fallback_rect: ColorRect
var _live_camera_active: bool = false

# 3D Jerusalem Courtyard fallback environment (hidden whenever live camera is active)
var _courtyard_fallback: Node3D

# Placement & pavilion state
var _anchor_reticle: Node3D
var _pavilion_root: Node3D
var _pavilion_meta: Dictionary = {}
var _booths: Array[HeritageBoothActor] = []
var _placed: bool = false
var _active_booth: HeritageBoothActor = null
var _nearest_booth: HeritageBoothActor = null
var _photo_mode: bool = false
var _t: float = 0.0
var _touch_start_pos: Vector2 = Vector2.ZERO
var _touch_moved: bool = false

# HUD elements (Modern Glassmorphism)
var _hud_layer: CanvasLayer
var _hud_root: Control
var _top_bar: PanelContainer
var _progress_lbl: Label
var _xp_lbl: Label
var _music_btn: Button
var _recenter_btn: Button
var _codex_btn: Button
var _place_overlay: VBoxContainer
var _joystick_wrap: Control
var _joystick: VirtualJoystick
var _interact_prompt_btn: Button
var _status_toast: PanelContainer
var _status_toast_lbl: Label

# Cinematic Dialogue Panel
var _dialogue_panel: PanelContainer
var _dlg_badge_lbl: Label
var _dlg_name_lbl: Label
var _dlg_meta_lbl: Label
var _dlg_body_lbl: Label
var _dlg_voice_lbl: Label
var _dlg_actions_box: VBoxContainer
var _dlg_quiz_box: VBoxContainer
var _dlg_quiz_q_lbl: Label
var _dlg_quiz_opts_box: VBoxContainer
var _dlg_quiz_feedback: Label

# Photo mode overlay (minimal translucent shutter + exit)
var _photo_hud: HBoxContainer
var _codex_viewer: CodexViewer

func _ready() -> void:
	if OS.get_name() == "Android":
		get_tree().on_request_permissions_result.connect(_on_permissions_result)
		OS.request_permissions()
	_build_camera_background_layer()
	_build_3d_world()
	_build_fallback_courtyard()
	_build_anchor_reticle()
	_build_hud()
	_setup_locomotion()
	_setup_live_camera_feed()

	GameState.progression_changed.connect(_refresh_top_hud)
	ArabicTTS.speaking_changed.connect(_on_speaking_changed)
	AudioManager.music_mute_changed.connect(_refresh_music_button)
	_refresh_top_hud()
	_refresh_music_button(AudioManager.is_music_muted)

	# Automated visual verification suite support (used during headless rendering QA)
	var args := OS.get_cmdline_user_args()
	var idx := args.find("--shot-suite")
	if idx >= 0 and idx + 1 < args.size():
		_run_shot_suite(args[idx + 1])

func _on_permissions_result(permission: String, granted: bool) -> void:
	if "CAMERA" in permission.to_upper():
		if granted:
			_setup_live_camera_feed()
		else:
			_set_camera_mode(false)
			_show_toast("تم تفعيل الفناء المقدسي البديل لعدم منح إذن الكاميرا")

func _build_camera_background_layer() -> void:
	_bg_layer = CanvasLayer.new()
	_bg_layer.layer = -1
	add_child(_bg_layer)

	_bg_fallback_rect = ColorRect.new()
	_bg_fallback_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bg_fallback_rect.color = Color(0.11, 0.16, 0.18, 1.0)
	_bg_layer.add_child(_bg_fallback_rect)

	_bg_tex_rect = TextureRect.new()
	_bg_tex_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bg_tex_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_bg_tex_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_bg_tex_rect.visible = false
	_bg_layer.add_child(_bg_tex_rect)

func _setup_live_camera_feed() -> void:
	# Only attempt CameraServer on Android real devices (keeps Linux fallback courtyard deterministic)
	if OS.get_name() != "Android":
		_set_camera_mode(false)
		return
	CameraServer.monitoring_feeds = true
	if not CameraServer.camera_feed_added.is_connected(_on_camera_feed_added):
		CameraServer.camera_feed_added.connect(_on_camera_feed_added)
	if CameraServer.get_feed_count() > 0:
		_bind_feed(CameraServer.get_feed(0))
	else:
		_set_camera_mode(false)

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
	_set_camera_mode(true)

func _set_camera_mode(live_ar: bool) -> void:
	_live_camera_active = live_ar
	if _bg_layer:
		_bg_layer.visible = live_ar
	if _bg_tex_rect:
		_bg_tex_rect.visible = live_ar
	if _bg_fallback_rect:
		_bg_fallback_rect.visible = false
	if _courtyard_fallback:
		_courtyard_fallback.visible = not live_ar
	if _world_env and _world_env.environment:
		if live_ar:
			_world_env.environment.background_mode = Environment.BG_CANVAS
			_world_env.environment.background_canvas_max_layer = -1
		else:
			_world_env.environment.background_mode = Environment.BG_SKY

func _build_3d_world() -> void:
	_world_env = WorldEnvironment.new()
	var env := Environment.new()
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color(0.24, 0.44, 0.68)
	sky_mat.sky_horizon_color = Color(0.95, 0.80, 0.56)
	sky_mat.ground_horizon_color = Color(0.84, 0.72, 0.52)
	sky_mat.ground_bottom_color = Color(0.32, 0.27, 0.20)
	sky_mat.sun_angle_max = 26.0
	sky.sky_material = sky_mat
	env.sky = sky
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(1.0, 0.92, 0.80)
	env.ambient_light_energy = 0.36
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 0.78
	_world_env.environment = env
	add_child(_world_env)

	_sun = DirectionalLight3D.new()
	_sun.rotation_degrees = Vector3(-42.0, 32.0, 0.0)
	_sun.light_color = Color(1.0, 0.90, 0.74)
	_sun.light_energy = 0.88
	add_child(_sun)

	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-22.0, -142.0, 0.0)
	rim.light_color = Color(0.76, 0.88, 1.0)
	rim.light_energy = 0.24
	add_child(rim)

	_camera = Camera3D.new()
	_camera.fov = 60.0
	_camera.near = 0.08
	_camera.far = 140.0
	_camera.position = Vector3(0.0, 1.56, 3.2)
	_camera.current = true
	add_child(_camera)

func _build_fallback_courtyard() -> void:
	## Warm golden-hour Jerusalem stone courtyard used ONLY when live camera is unavailable/denied.
	_courtyard_fallback = Node3D.new()
	_courtyard_fallback.name = "JerusalemCourtyardFallback"
	add_child(_courtyard_fallback)

	var ground := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(90.0, 90.0)
	ground.mesh = pm
	ground.position = Vector3(0.0, -0.02, 0.0)
	var gmat := StandardMaterial3D.new()
	var tex_stone_path := "res://assets/textures/tex_limestone.png"
	if ResourceLoader.exists(tex_stone_path):
		gmat.albedo_texture = load(tex_stone_path)
		gmat.albedo_color = Color(0.62, 0.54, 0.43)
		gmat.uv1_scale = Vector3(22.0, 22.0, 1.0)
	else:
		gmat.albedo_color = Color(0.56, 0.49, 0.39)
	gmat.roughness = 0.90
	ground.material_override = gmat
	_courtyard_fallback.add_child(ground)

	# Stylized distant Jerusalem stone terrace wall + golden-lit olive tree silhouettes
	var wall_mat := StandardMaterial3D.new()
	wall_mat.albedo_color = Color(0.82, 0.75, 0.61)
	wall_mat.roughness = 0.88
	var trunk_mat := StandardMaterial3D.new()
	trunk_mat.albedo_color = Color(0.32, 0.25, 0.18)
	var leaf_mat := StandardMaterial3D.new()
	leaf_mat.albedo_color = Color(0.33, 0.44, 0.30)
	var ring_pos := [
		Vector3(-9.5, 0.0, -2.5), Vector3(9.5, 0.0, -3.5),
		Vector3(-11.0, 0.0, -11.0), Vector3(11.0, 0.0, -10.0),
		Vector3(-7.0, 0.0, 8.0), Vector3(7.0, 0.0, 8.5),
	]
	for p in ring_pos:
		var tr := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.bottom_radius = 0.28
		cm.top_radius = 0.18
		cm.height = 2.4
		tr.mesh = cm
		tr.position = p + Vector3(0.0, 1.2, 0.0)
		tr.material_override = trunk_mat
		_courtyard_fallback.add_child(tr)

		var cr := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 1.45
		sm.height = 1.9
		cr.mesh = sm
		cr.position = p + Vector3(0.0, 2.9, 0.0)
		cr.material_override = leaf_mat
		_courtyard_fallback.add_child(cr)

	for i in range(12):
		var ang := (float(i) / 12.0) * TAU
		var wall := MeshInstance3D.new()
		var bm := BoxMesh.new()
		bm.size = Vector3(11.5, 1.15, 0.8)
		wall.mesh = bm
		wall.position = Vector3(cos(ang) * 21.0, 0.57, sin(ang) * 21.0)
		wall.rotation.y = -ang + PI * 0.5
		wall.material_override = wall_mat
		_courtyard_fallback.add_child(wall)

func _build_anchor_reticle() -> void:
	_anchor_reticle = Node3D.new()
	_anchor_reticle.position = Vector3(0.0, 0.05, -0.2)
	add_child(_anchor_reticle)

	var outer := MeshInstance3D.new()
	var t1 := TorusMesh.new()
	t1.inner_radius = 0.92
	t1.outer_radius = 1.02
	outer.mesh = t1
	var rmat := StandardMaterial3D.new()
	rmat.albedo_color = UIFactory.GOLD
	rmat.emission_enabled = true
	rmat.emission = UIFactory.GOLD
	rmat.emission_energy_multiplier = 0.75
	outer.material_override = rmat
	_anchor_reticle.add_child(outer)

	var inner := MeshInstance3D.new()
	var t2 := TorusMesh.new()
	t2.inner_radius = 0.42
	t2.outer_radius = 0.48
	inner.mesh = t2
	inner.material_override = rmat
	_anchor_reticle.add_child(inner)

func _setup_locomotion() -> void:
	_locomotion = SpatialLocomotion.new()
	add_child(_locomotion)
	_locomotion.configure(_camera, _joystick)
	_locomotion.movement_enabled = false

func _build_hud() -> void:
	_hud_layer = CanvasLayer.new()
	_hud_layer.layer = 1
	add_child(_hud_layer)

	_hud_root = Control.new()
	_hud_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_hud_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_layer.add_child(_hud_root)

	# --- 1. Slim Modern Glassmorphism Top Bar ---
	_top_bar = UIFactory.make_panel(UIFactory.GLASS_PILL, UIFactory.GOLD_SOFT, 26, 10)
	_top_bar.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_top_bar.offset_left = 20
	_top_bar.offset_right = -20
	_top_bar.offset_top = 34
	_top_bar.offset_bottom = 122
	_hud_root.add_child(_top_bar)

	var top_row := HBoxContainer.new()
	top_row.add_theme_constant_override("separation", 10)
	top_row.alignment = BoxContainer.ALIGNMENT_CENTER
	_top_bar.add_child(top_row)

	_music_btn = UIFactory.make_button("♪ تشغيل", UIFactory.GLASS_BTN, UIFactory.GOLD, 19, UIFactory.GOLD_SOFT, 52, 16)
	_music_btn.custom_minimum_size = Vector2(126, 52)
	_music_btn.pressed.connect(func():
		AudioManager.play_tap()
		AudioManager.toggle_music())
	top_row.add_child(_music_btn)

	_recenter_btn = UIFactory.make_button("إعادة ضبط", UIFactory.GLASS_BTN, UIFactory.IVORY, 19, UIFactory.GOLD_SOFT, 52, 16)
	_recenter_btn.custom_minimum_size = Vector2(138, 52)
	_recenter_btn.visible = false
	_recenter_btn.pressed.connect(_recenter_pavilion)
	top_row.add_child(_recenter_btn)

	_codex_btn = UIFactory.make_button("الموسوعة", UIFactory.GLASS_BTN, UIFactory.IVORY, 19, UIFactory.GOLD_SOFT, 52, 16)
	_codex_btn.custom_minimum_size = Vector2(128, 52)
	_codex_btn.pressed.connect(func():
		if _codex_viewer:
			_codex_viewer.open_codex())
	top_row.add_child(_codex_btn)

	var stats_box := VBoxContainer.new()
	stats_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stats_box.add_theme_constant_override("separation", 1)
	top_row.add_child(stats_box)

	_progress_lbl = UIFactory.make_rtl_label("0/5 أجنحة", 22, UIFactory.GOLD, true, HORIZONTAL_ALIGNMENT_RIGHT)
	stats_box.add_child(_progress_lbl)
	_xp_lbl = UIFactory.make_rtl_label("0 XP • مستكشف مبتدئ", 18, UIFactory.MUTED_IVORY, false, HORIZONTAL_ALIGNMENT_RIGHT)
	stats_box.add_child(_xp_lbl)

	# --- 2. Initial AR Placement Call-to-Action ---
	_place_overlay = VBoxContainer.new()
	_place_overlay.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_place_overlay.offset_left = 44
	_place_overlay.offset_right = -44
	_place_overlay.offset_top = -310
	_place_overlay.offset_bottom = -96
	_place_overlay.add_theme_constant_override("separation", 16)
	_place_overlay.alignment = BoxContainer.ALIGNMENT_END
	_hud_root.add_child(_place_overlay)

	var hint_card := UIFactory.make_panel(UIFactory.GLASS_DARK, UIFactory.GOLD_SOFT, 22, 14)
	_place_overlay.add_child(hint_card)
	hint_card.add_child(UIFactory.make_rtl_label(
		"وجّه الكاميرا نحو مساحة مفتوحة في غرفتك ثم ضع بوابة المعرض التراثي أمامك وتجوّل بداخلها", 22, UIFactory.IVORY, true))

	var place_btn := UIFactory.make_button("ضع المعرض أمامي الآن", UIFactory.GOLD, Color(0.08, 0.08, 0.06), 28, UIFactory.IVORY, 84, 24)
	place_btn.pressed.connect(_place_pavilion_now)
	_place_overlay.add_child(place_btn)

	# --- 3. Bottom Translucent Glassmorphism Walk Joystick ---
	_joystick_wrap = Control.new()
	_joystick_wrap.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_joystick_wrap.offset_left = 36
	_joystick_wrap.offset_right = 248
	_joystick_wrap.offset_top = -270
	_joystick_wrap.offset_bottom = -58
	_joystick_wrap.visible = false
	_joystick_wrap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud_root.add_child(_joystick_wrap)

	_joystick = VirtualJoystick.new()
	_joystick.set_anchors_preset(Control.PRESET_FULL_RECT)
	_joystick_wrap.add_child(_joystick)

	var stick_lbl := UIFactory.make_rtl_label("تحرك", 18, UIFactory.MUTED_IVORY, true)
	stick_lbl.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	stick_lbl.offset_top = 4
	stick_lbl.offset_bottom = 34
	_joystick_wrap.add_child(stick_lbl)

	# --- 4. Floating Proximity Interact Prompt Button ---
	_interact_prompt_btn = UIFactory.make_button("اضغط للتحدث", UIFactory.OLIVE_BTN, UIFactory.GOLD, 24, UIFactory.GOLD, 68, 24)
	_interact_prompt_btn.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_interact_prompt_btn.offset_left = 264
	_interact_prompt_btn.offset_right = -36
	_interact_prompt_btn.offset_top = -170
	_interact_prompt_btn.offset_bottom = -96
	_interact_prompt_btn.visible = false
	_interact_prompt_btn.pressed.connect(func():
		if _nearest_booth:
			_open_dialogue(_nearest_booth))
	_hud_root.add_child(_interact_prompt_btn)

	# --- 5. Cinematic Transparent Glassmorphism RTL Dialogue Panel ---
	_dialogue_panel = UIFactory.make_panel(UIFactory.GLASS_DIALOG, UIFactory.GOLD, 28, 16)
	_dialogue_panel.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_dialogue_panel.offset_left = 26
	_dialogue_panel.offset_right = -26
	_dialogue_panel.offset_top = -530
	_dialogue_panel.offset_bottom = -36
	_dialogue_panel.visible = false
	_hud_root.add_child(_dialogue_panel)

	var dv := VBoxContainer.new()
	dv.add_theme_constant_override("separation", 10)
	_dialogue_panel.add_child(dv)

	var hdr_row := HBoxContainer.new()
	hdr_row.add_theme_constant_override("separation", 10)
	dv.add_child(hdr_row)

	var close_dlg_btn := UIFactory.make_button("✕", UIFactory.GLASS_BTN, UIFactory.IVORY, 22, UIFactory.GOLD_SOFT, 46, 16)
	close_dlg_btn.custom_minimum_size = Vector2(52, 46)
	close_dlg_btn.pressed.connect(_close_dialogue)
	hdr_row.add_child(close_dlg_btn)

	var replay_btn := UIFactory.make_button("استماع", UIFactory.GLASS_BTN, UIFactory.GOLD, 19, UIFactory.GOLD_SOFT, 46, 16)
	replay_btn.custom_minimum_size = Vector2(110, 46)
	replay_btn.pressed.connect(func():
		AudioManager.play_tap()
		ArabicTTS.replay())
	hdr_row.add_child(replay_btn)

	var stop_btn := UIFactory.make_button("إيقاف", UIFactory.GLASS_BTN, UIFactory.IVORY, 19, UIFactory.GOLD_SOFT, 46, 16)
	stop_btn.custom_minimum_size = Vector2(92, 46)
	stop_btn.pressed.connect(func():
		AudioManager.play_tap()
		ArabicTTS.stop())
	hdr_row.add_child(stop_btn)

	var title_stack := VBoxContainer.new()
	title_stack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_stack.add_theme_constant_override("separation", 0)
	hdr_row.add_child(title_stack)

	_dlg_badge_lbl = UIFactory.make_rtl_label("", 18, UIFactory.GOLD, true, HORIZONTAL_ALIGNMENT_RIGHT)
	title_stack.add_child(_dlg_badge_lbl)
	_dlg_name_lbl = UIFactory.make_rtl_label("", 28, UIFactory.IVORY, true, HORIZONTAL_ALIGNMENT_RIGHT)
	title_stack.add_child(_dlg_name_lbl)

	_dlg_meta_lbl = UIFactory.make_rtl_label("", 18, UIFactory.MUTED_IVORY, false, HORIZONTAL_ALIGNMENT_RIGHT)
	dv.add_child(_dlg_meta_lbl)

	_dlg_voice_lbl = UIFactory.make_rtl_label("● يتحدث الآن بصوت عربي...", 17, UIFactory.EMERALD_OK, true, HORIZONTAL_ALIGNMENT_RIGHT)
	_dlg_voice_lbl.visible = false
	dv.add_child(_dlg_voice_lbl)

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(0, 96)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	dv.add_child(scroll)
	_dlg_body_lbl = UIFactory.make_rtl_label("", 22, UIFactory.IVORY, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_dlg_body_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_dlg_body_lbl)

	# 3 Interactive Dialogue Buttons
	_dlg_actions_box = VBoxContainer.new()
	_dlg_actions_box.add_theme_constant_override("separation", 8)
	dv.add_child(_dlg_actions_box)

	var story_btn := UIFactory.make_button("حدثني عن قصتك وتراثك", UIFactory.OLIVE_BTN, UIFactory.IVORY, 22, UIFactory.GOLD, 56, 18)
	story_btn.pressed.connect(_on_story_requested)
	_dlg_actions_box.add_child(story_btn)

	var quiz_btn := UIFactory.make_button("اسألني سؤالاً ثقافياً  (\u200e+100 XP\u200e)", UIFactory.CRIMSON_BTN, UIFactory.IVORY, 22, UIFactory.GOLD, 56, 18)
	quiz_btn.pressed.connect(_on_quiz_requested)
	_dlg_actions_box.add_child(quiz_btn)

	var photo_btn := UIFactory.make_button("التقط صورة تذكارية", UIFactory.GLASS_BTN, UIFactory.GOLD, 22, UIFactory.GOLD_SOFT, 56, 18)
	photo_btn.pressed.connect(_enter_photo_mode)
	_dlg_actions_box.add_child(photo_btn)

	# Inline 3-Choice Cultural Trivia Quiz View
	_dlg_quiz_box = VBoxContainer.new()
	_dlg_quiz_box.add_theme_constant_override("separation", 10)
	_dlg_quiz_box.visible = false
	dv.add_child(_dlg_quiz_box)

	_dlg_quiz_q_lbl = UIFactory.make_rtl_label("", 24, UIFactory.GOLD, true, HORIZONTAL_ALIGNMENT_RIGHT)
	_dlg_quiz_box.add_child(_dlg_quiz_q_lbl)
	_dlg_quiz_opts_box = VBoxContainer.new()
	_dlg_quiz_opts_box.add_theme_constant_override("separation", 8)
	_dlg_quiz_box.add_child(_dlg_quiz_opts_box)
	_dlg_quiz_feedback = UIFactory.make_rtl_label("", 22, UIFactory.EMERALD_OK, true, HORIZONTAL_ALIGNMENT_CENTER)
	_dlg_quiz_box.add_child(_dlg_quiz_feedback)

	var back_to_dlg_btn := UIFactory.make_button("العودة للحوار", UIFactory.GLASS_BTN, UIFactory.IVORY, 21, UIFactory.GOLD_SOFT, 54, 16)
	back_to_dlg_btn.pressed.connect(func():
		_dlg_quiz_box.visible = false
		_dlg_actions_box.visible = true)
	_dlg_quiz_box.add_child(back_to_dlg_btn)

	# --- 6. Status Toast ---
	_status_toast = UIFactory.make_panel(UIFactory.GLASS_DIALOG, UIFactory.GOLD, 20, 12)
	_status_toast.set_anchors_preset(Control.PRESET_TOP_WIDE)
	_status_toast.offset_left = 100
	_status_toast.offset_right = -100
	_status_toast.offset_top = 138
	_status_toast.offset_bottom = 204
	_status_toast.visible = false
	_hud_root.add_child(_status_toast)
	_status_toast_lbl = UIFactory.make_rtl_label("", 22, UIFactory.GOLD, true)
	_status_toast.add_child(_status_toast_lbl)

	# --- 7. Minimal Souvenir Photo Mode Overlay ---
	_photo_hud = HBoxContainer.new()
	_photo_hud.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_photo_hud.offset_left = 120
	_photo_hud.offset_right = -120
	_photo_hud.offset_top = -132
	_photo_hud.offset_bottom = -46
	_photo_hud.alignment = BoxContainer.ALIGNMENT_CENTER
	_photo_hud.add_theme_constant_override("separation", 18)
	_photo_hud.visible = false
	_hud_layer.add_child(_photo_hud)

	var snap_btn := UIFactory.make_button("التقاط", UIFactory.GOLD, Color(0.08, 0.08, 0.06), 24, UIFactory.IVORY, 68, 34)
	snap_btn.custom_minimum_size = Vector2(200, 68)
	snap_btn.pressed.connect(_capture_souvenir_photo)
	_photo_hud.add_child(snap_btn)

	var exit_photo_btn := UIFactory.make_button("عودة للواجهة", UIFactory.GLASS_DIALOG, UIFactory.IVORY, 22, UIFactory.GOLD_SOFT, 68, 34)
	exit_photo_btn.custom_minimum_size = Vector2(200, 68)
	exit_photo_btn.pressed.connect(_exit_photo_mode)
	_photo_hud.add_child(exit_photo_btn)

	# --- 8. Preserved 360-degree Heritage Codex Modal ---
	_codex_viewer = CodexViewer.new()
	_codex_viewer.set_anchors_preset(Control.PRESET_FULL_RECT)
	_codex_viewer.offset_left = 30
	_codex_viewer.offset_right = -30
	_codex_viewer.offset_top = 126
	_codex_viewer.offset_bottom = -64
	_hud_root.add_child(_codex_viewer)

func _place_pavilion_now() -> void:
	AudioManager.play_discover()
	_place_overlay.visible = false
	_anchor_reticle.visible = false
	_recenter_btn.visible = true
	_joystick_wrap.visible = true

	if _pavilion_root == null:
		_pavilion_meta = ModularPavilionGenerator.build_pavilion(self)
		_pavilion_root = _pavilion_meta["root"]
		_booths.clear()
		for a in _pavilion_meta["actors"]:
			_booths.append(a)
		_locomotion.set_bounds(
			float(_pavilion_meta["bounds_x"]),
			float(_pavilion_meta["bounds_z_min"]),
			float(_pavilion_meta["bounds_z_max"])
		)

	_pavilion_root.position = Vector3.ZERO
	_pavilion_root.rotation = Vector3.ZERO
	_pavilion_root.scale = Vector3.ONE * 0.12
	var tw := create_tween()
	tw.tween_property(_pavilion_root, "scale", Vector3.ONE, 0.72).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

	# Place player standing outside the grand entrance portal looking straight inside!
	_locomotion.reset_view_at(Vector3(0.0, _locomotion.eye_height, 4.45), 0.0, -0.02)
	_locomotion.movement_enabled = true
	_show_toast("تقدّم داخل البوابة لاستكشاف الأجنحة الفلسطينية")

func _recenter_pavilion() -> void:
	AudioManager.play_tap()
	_close_dialogue()
	_locomotion.reset_view_at(Vector3(0.0, _locomotion.eye_height, 4.45), 0.0, -0.02)
	_show_toast("تمت إعادة ضبط موقع المعرض أمامك")

func _process(delta: float) -> void:
	_t += delta
	if _anchor_reticle and _anchor_reticle.visible:
		var pulse := 1.0 + sin(_t * 3.0) * 0.08
		_anchor_reticle.scale = Vector3(pulse, 1.0, pulse)
		_anchor_reticle.rotate_y(delta * 0.55)

	if not _placed and _pavilion_root != null:
		_placed = true

	if _pavilion_root == null or _photo_mode:
		return

	if _active_booth != null:
		_active_booth.look_toward(_camera.global_position)
		return

	# Find nearest booth biased toward player's camera forward gaze
	var best: HeritageBoothActor = null
	var best_score := 999.0
	var cam_fwd := -_camera.global_transform.basis.z.normalized()
	for b in _booths:
		var target_pt := b.to_global(Vector3(0.0, 1.35, 0.25))
		var to_b := target_pt - _camera.global_position
		var d := to_b.length()
		var facing := cam_fwd.dot(to_b.normalized())
		var in_range := d < 2.95 and facing > 0.25
		if in_range:
			var score := d - facing * 1.15
			if score < best_score:
				best_score = score
				best = b
	for b in _booths:
		b.set_focused(b == best)
	_nearest_booth = best
	if _nearest_booth and not _dialogue_panel.visible and not _codex_viewer.visible:
		_interact_prompt_btn.text = "تحدث مع " + str(_nearest_booth.booth_data.get("character_name_ar", ""))
		_interact_prompt_btn.visible = true
	else:
		_interact_prompt_btn.visible = false

func _unhandled_input(event: InputEvent) -> void:
	if _photo_mode:
		return
	if _dialogue_panel.visible or _codex_viewer.visible:
		return
	if _locomotion:
		_locomotion.handle_look_input(event)

	# Detect clean tap (without drag) to raycast onto any booth/character
	if event is InputEventScreenTouch:
		if event.pressed:
			_touch_start_pos = event.position
			_touch_moved = false
		elif not _touch_moved:
			_try_raycast_booth(event.position)
	elif event is InputEventScreenDrag:
		if event.position.distance_to(_touch_start_pos) > 18.0:
			_touch_moved = true
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_touch_start_pos = event.position
			_touch_moved = false
		elif not _touch_moved:
			_try_raycast_booth(event.position)

func _try_raycast_booth(screen_pos: Vector2) -> void:
	if _pavilion_root == null or not _camera:
		return
	var origin := _camera.project_ray_origin(screen_pos)
	var dir := _camera.project_ray_normal(screen_pos)
	var query := PhysicsRayQueryParameters3D.create(origin, origin + dir * 16.0)
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if hit.has("collider"):
		var col: Object = hit["collider"]
		if col and col.has_meta("booth_actor"):
			var actor := col.get_meta("booth_actor") as HeritageBoothActor
			if actor:
				_open_dialogue(actor)

func _open_dialogue(actor: HeritageBoothActor) -> void:
	_active_booth = actor
	_interact_prompt_btn.visible = false
	_joystick_wrap.visible = false
	_locomotion.movement_enabled = false

	var data := actor.booth_data
	AudioManager.play_cue(str(data.get("audio_cue", "sfx_discover")))
	actor.trigger_greeting(_camera.global_position)

	_dlg_badge_lbl.text = str(data.get("booth_title_ar", ""))
	_dlg_name_lbl.text = str(data.get("character_name_ar", ""))
	_dlg_meta_lbl.text = "%s  •  %s  •  %s" % [
		str(data.get("character_title_ar", "")),
		str(data.get("city_ar", "")),
		str(data.get("era_ar", "")),
	]
	var greet := str(data.get("greeting_ar", ""))
	_dlg_body_lbl.text = greet
	_dlg_actions_box.visible = true
	_dlg_quiz_box.visible = false
	_dialogue_panel.visible = true

	ArabicTTS.speak(greet)

func _on_story_requested() -> void:
	if _active_booth == null:
		return
	AudioManager.play_tap()
	var data := _active_booth.booth_data
	var story := str(data.get("story_ar", ""))
	_dlg_body_lbl.text = story
	_active_booth.trigger_celebration()
	var is_new := GameState.record_discovery(str(data.get("id", "")), int(data.get("xp_discover", 50)))
	_active_booth.refresh_discovered_badge()
	if is_new:
		_show_toast("تم اكتشاف %s • +%d XP" % [str(data.get("booth_title_ar", "")), int(data.get("xp_discover", 50))])
	ArabicTTS.speak(story)

func _on_quiz_requested() -> void:
	if _active_booth == null:
		return
	AudioManager.play_tap()
	var data := _active_booth.booth_data
	var quiz: Dictionary = data.get("quiz", {})
	var q_text := str(quiz.get("question_ar", ""))
	var opts: Array = quiz.get("options_ar", [])
	var correct_idx := int(quiz.get("correct_index", 0))
	var reward := int(quiz.get("xp_reward", 100))

	for child in _dlg_quiz_opts_box.get_children():
		child.queue_free()

	_dlg_quiz_q_lbl.text = q_text
	_dlg_quiz_feedback.text = "اختر الإجابة الصحيحة لنيل +%d XP ووسام الجناح" % reward
	_dlg_quiz_feedback.add_theme_color_override("font_color", UIFactory.MUTED_IVORY)

	for i in range(opts.size()):
		var btn := UIFactory.make_button(str(opts[i]), UIFactory.OLIVE_BTN, UIFactory.IVORY, 22, UIFactory.GOLD_SOFT, 56, 16)
		var captured := i
		btn.pressed.connect(func():
			for c in _dlg_quiz_opts_box.get_children():
				if c is Button:
					(c as Button).disabled = true
			if captured == correct_idx:
				AudioManager.play_victory()
				if OS.get_name() == "Android":
					Input.vibrate_handheld(160)
				_active_booth.trigger_celebration()
				var first := GameState.record_quiz_bonus(str(data.get("id", "")), reward)
				_active_booth.refresh_discovered_badge()
				_dlg_quiz_feedback.text = ("أحسنت! ربحت +%d XP ووسام الجناح الذهبي ★" % reward) if first else "إجابة صحيحة رائعة! واصل استكشاف بقية الأجنحة."
				_dlg_quiz_feedback.add_theme_color_override("font_color", UIFactory.EMERALD_OK)
			else:
				AudioManager.play_tap()
				_dlg_quiz_feedback.text = "إجابة قريبة! الصحيح هو: " + str(opts[correct_idx])
				_dlg_quiz_feedback.add_theme_color_override("font_color", UIFactory.GOLD))
		_dlg_quiz_opts_box.add_child(btn)

	_dlg_actions_box.visible = false
	_dlg_quiz_box.visible = true
	ArabicTTS.speak(q_text)

func _close_dialogue() -> void:
	ArabicTTS.stop()
	_dialogue_panel.visible = false
	if _active_booth:
		_active_booth.end_dialogue()
		_active_booth = null
	if _pavilion_root != null:
		_joystick_wrap.visible = true
		_locomotion.movement_enabled = true

func _enter_photo_mode() -> void:
	AudioManager.play_tap()
	_photo_mode = true
	_hud_root.visible = false
	_photo_hud.visible = true

func _capture_souvenir_photo() -> void:
	_photo_hud.visible = false
	await get_tree().process_frame
	await get_tree().process_frame
	var img := get_viewport().get_texture().get_image()
	var save_path := "user://palestine_ar_photo_%d.png" % Time.get_unix_time_from_system()
	if img:
		img.save_png(save_path)
	AudioManager.play_victory()
	_exit_photo_mode()
	_show_toast("تم حفظ الصورة التذكارية بنجاح!")

func _exit_photo_mode() -> void:
	_photo_mode = false
	_photo_hud.visible = false
	_hud_root.visible = true

func _refresh_top_hud() -> void:
	if _progress_lbl:
		_progress_lbl.text = "%d/%d أجنحة" % [GameState.get_discovered_booth_count(), BoothRegistry.get_booth_count()]
	if _xp_lbl:
		var medals_txt := ("  ★%d" % GameState.gold_medals) if GameState.gold_medals > 0 else ""
		_xp_lbl.text = "%d XP • %s%s" % [GameState.xp, GameState.get_rank_title_ar(), medals_txt]

func _refresh_music_button(muted: bool) -> void:
	if _music_btn:
		_music_btn.text = "♪ مكتوم" if muted else "♪ موسيقى"

func _on_speaking_changed(speaking: bool) -> void:
	if _dlg_voice_lbl:
		_dlg_voice_lbl.visible = speaking and _dialogue_panel.visible

func _show_toast(msg: String) -> void:
	if not _status_toast:
		return
	_status_toast_lbl.text = msg
	_status_toast.visible = true
	var my_t := _t
	get_tree().create_timer(3.2).timeout.connect(func():
		if _t - my_t >= 3.0:
			_status_toast.visible = false)

# ---------------------------------------------------------------------------
# Headless Visual Verification Screenshot Suite (-- --shot-suite <out_dir>)
# ---------------------------------------------------------------------------

func _run_shot_suite(out_dir: String) -> void:
	DirAccess.make_dir_recursive_absolute(out_dir)
	_set_camera_mode(false)
	await _wait_frames(6)
	# Initial placement call-to-action shot
	_save_shot(out_dir.path_join("00_launch_place_ar.png"))

	# Build pavilion immediately at full scale
	_place_overlay.visible = false
	_anchor_reticle.visible = false
	_recenter_btn.visible = true
	_joystick_wrap.visible = true
	_pavilion_meta = ModularPavilionGenerator.build_pavilion(self)
	_pavilion_root = _pavilion_meta["root"]
	_booths.clear()
	for a in _pavilion_meta["actors"]:
		_booths.append(a)
	await _wait_frames(8)

	# 1. Outside Entrance Portal (showing full 3.5m arch, dome, Arabic sign)
	_set_shot_cam(Vector3(0.0, 1.95, 7.6), Vector3(0.0, 2.35, -1.5))
	await _wait_frames(8)
	_save_shot(out_dir.path_join("01_exterior_portal.png"))

	# 2. Inside Central Corridor looking straight toward Booth 5 & dome
	_set_shot_cam(Vector3(0.0, 1.62, -0.3), Vector3(0.0, 1.65, -7.8))
	await _wait_frames(8)
	_save_shot(out_dir.path_join("02_interior_corridor.png"))

	# 3. Looking upward at open-air Golden Ribbed Dome & lanterns
	_set_shot_cam(Vector3(0.0, 1.55, -0.8), Vector3(0.0, 5.2, -4.2))
	await _wait_frames(8)
	_save_shot(out_dir.path_join("09_dome_upward.png"))

	# 4..8 Close-up face-to-face shot of every booth (verifies props, characters, Arabic signage)
	for i in range(_booths.size()):
		var b := _booths[i]
		var cam_p := b.to_global(Vector3(0.0, 1.56, 3.85))
		var look_p := b.to_global(Vector3(0.0, 1.88, -0.15))
		_set_shot_cam(cam_p, look_p)
		await _wait_frames(8)
		_save_shot(out_dir.path_join("0%d_booth_%s.png" % [i + 3, b.get_booth_id()]))

	# 9. Active Face-to-Face Dialogue Panel with Booth 1 (Hakawati)
	if _booths.size() > 0:
		var hk := _booths[0]
		_set_shot_cam(hk.to_global(Vector3(0.0, 1.56, 3.15)), hk.to_global(Vector3(0.0, 1.05, 0.0)))
		_open_dialogue(hk)
		await _wait_frames(16)
		_save_shot(out_dir.path_join("08_dialogue_hud.png"))

	print("[SHOT_SUITE] Complete -> " + out_dir)
	get_tree().quit(0)

func _set_shot_cam(pos: Vector3, target: Vector3) -> void:
	_locomotion.movement_enabled = false
	_camera.global_position = pos
	_camera.look_at(target, Vector3.UP)

func _wait_frames(n: int) -> void:
	for _i in range(n):
		await get_tree().process_frame

func _save_shot(path: String) -> void:
	var img := get_viewport().get_texture().get_image()
	if img:
		img.save_png(path)
		print("[SHOT_SAVED] " + path)
