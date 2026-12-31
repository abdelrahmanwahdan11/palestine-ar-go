extends Node3D
## MainMap scene controller: 3D Heritage Map & Live GeoRadar, pulsing beacons (20m-120m),
## Indoor Virtual Joystick, 9-City Quick-Travel selector, Codex modal, and AR Encounter transition.

var _world_env: WorldEnvironment
var _ground_mesh: MeshInstance3D
var _ground_mat: StandardMaterial3D
var _camera: Camera3D
var _player_root: Node3D
var _compass_arrow: Node3D
var _markers_root: Node3D
var _spawned: Array[Dictionary] = []

var _city_title_lbl: Label
var _city_tag_lbl: Label
var _rank_lbl: Label
var _status_lbl: Label
var _indoor_btn: Button
var _city_opt: OptionButton
var _joystick: VirtualJoystick
var _cta_btn: Button
var _codex: CodexViewer
var _nearest_char: Dictionary = {}
var _time: float = 0.0

func _ready() -> void:
	_build_3d_world()
	_build_hud()
	_apply_city_theme(GameState.get_city(GameState.active_city_id))
	_spawn_markers()
	_refresh_hud()
	GeoLocation.city_changed.connect(_on_city_changed)
	GameState.progression_changed.connect(_refresh_hud)

func _build_3d_world() -> void:
	_world_env = WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.08, 0.13, 0.12)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.95, 0.90, 0.78)
	env.ambient_light_energy = 0.85
	env.fog_enabled = true
	env.fog_density = 0.0085
	env.fog_light_color = Color(0.08, 0.13, 0.12)
	_world_env.environment = env
	add_child(_world_env)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -32, 0)
	sun.light_color = Color(1.0, 0.94, 0.80)
	sun.light_energy = 1.45
	add_child(sun)

	# Stylized Palestinian Heritage Grid Ground Plane
	_ground_mesh = MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(420, 420)
	_ground_mesh.mesh = plane
	_ground_mat = StandardMaterial3D.new()
	var grid_tex: Texture2D = load("res://assets/textures/tex_heritage_grid.png")
	if grid_tex:
		_ground_mat.albedo_texture = grid_tex
		_ground_mat.uv1_scale = Vector3(28, 28, 1)
	_ground_mat.albedo_color = Color(0.85, 0.92, 0.85)
	_ground_mat.roughness = 0.85
	_ground_mesh.material_override = _ground_mat
	add_child(_ground_mesh)

	# Radar concentric distance rings around origin
	for radius in [30.0, 60.0, 90.0]:
		var ring := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.inner_radius = radius - 0.18
		torus.outer_radius = radius + 0.18
		ring.mesh = torus
		ring.position.y = 0.04
		var rmat := StandardMaterial3D.new()
		rmat.albedo_color = Color(0.94, 0.75, 0.24, 0.45)
		rmat.emission_enabled = true
		rmat.emission = Color(0.94, 0.75, 0.24)
		rmat.emission_energy_multiplier = 0.6
		ring.material_override = rmat
		add_child(ring)

	# Player avatar + crimson directional compass pointer
	_player_root = Node3D.new()
	add_child(_player_root)
	var body := MeshInstance3D.new()
	var cap := CapsuleMesh.new()
	cap.radius = 0.65
	cap.height = 2.0
	body.mesh = cap
	body.position.y = 1.0
	var pmat := StandardMaterial3D.new()
	pmat.albedo_color = UIFactory.GOLD
	pmat.metallic = 0.55
	pmat.roughness = 0.25
	pmat.emission_enabled = true
	pmat.emission = UIFactory.GOLD * 0.4
	body.material_override = pmat
	_player_root.add_child(body)

	_compass_arrow = Node3D.new()
	_player_root.add_child(_compass_arrow)
	var arrow := MeshInstance3D.new()
	var prism := PrismMesh.new()
	prism.size = Vector3(1.2, 1.8, 0.35)
	arrow.mesh = prism
	arrow.rotation_degrees = Vector3(-90, 0, 0)
	arrow.position = Vector3(0, 0.22, -2.4)
	var amat := StandardMaterial3D.new()
	amat.albedo_color = UIFactory.CRIMSON_BTN
	amat.emission_enabled = true
	amat.emission = UIFactory.CRIMSON_BTN * 0.7
	arrow.material_override = amat
	_compass_arrow.add_child(arrow)

	_markers_root = Node3D.new()
	add_child(_markers_root)

	_camera = Camera3D.new()
	_camera.fov = 52.0
	_camera.position = Vector3(0, 22, 26)
	add_child(_camera)
	_camera.look_at(Vector3.ZERO, Vector3.UP)

func _build_hud() -> void:
	var canvas := CanvasLayer.new()
	add_child(canvas)

	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.add_child(root)

	# Top Luxury Header Banner
	var top_vbox := VBoxContainer.new()
	top_vbox.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top_vbox.offset_left = 26
	top_vbox.offset_right = -26
	top_vbox.offset_top = 42
	top_vbox.add_theme_constant_override("separation", 12)
	root.add_child(top_vbox)

	var header := UIFactory.make_panel()
	top_vbox.add_child(header)
	var hbox := VBoxContainer.new()
	hbox.add_theme_constant_override("separation", 6)
	header.add_child(hbox)

	_city_title_lbl = UIFactory.make_rtl_label("فلسطين جو • القدس", 40, UIFactory.GOLD, true)
	hbox.add_child(_city_title_lbl)
	_city_tag_lbl = UIFactory.make_rtl_label("زهرة المدائن وقبة الصخرة المشرفة", 24, UIFactory.IVORY)
	hbox.add_child(_city_tag_lbl)
	_rank_lbl = UIFactory.make_rtl_label("مستكشف مبتدئ | 0 XP | 0/6", 24, UIFactory.EMERALD_OK, true)
	hbox.add_child(_rank_lbl)

	var status_panel := UIFactory.make_panel(Color(0.05, 0.10, 0.08, 0.80), Color(0.94, 0.75, 0.24, 0.45), 16)
	top_vbox.add_child(status_panel)
	_status_lbl = UIFactory.make_rtl_label("وضع التجول الحر مفعّل", 22, UIFactory.MUTED_IVORY)
	status_panel.add_child(_status_lbl)

	# City Selector + Codex Button Row
	var action_row := HBoxContainer.new()
	action_row.add_theme_constant_override("separation", 14)
	top_vbox.add_child(action_row)

	_city_opt = OptionButton.new()
	_city_opt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_city_opt.custom_minimum_size = Vector2(0, 74)
	_city_opt.text_direction = Control.TEXT_DIRECTION_RTL
	_city_opt.add_theme_font_override("font", UIFactory.font_bold())
	_city_opt.add_theme_font_size_override("font_size", 26)
	_city_opt.add_theme_stylebox_override("normal", UIFactory.make_panel_style(UIFactory.DARK_GLASS, UIFactory.GOLD, 18, 2))
	var sel_idx := 0
	for i in range(GameState.CITIES.size()):
		var c := GameState.CITIES[i]
		_city_opt.add_item("📍 " + c["name_ar"], i)
		if c["id"] == GameState.active_city_id:
			sel_idx = i
	_city_opt.selected = sel_idx
	_city_opt.item_selected.connect(_on_city_selected)
	action_row.add_child(_city_opt)

	var codex_btn := UIFactory.make_button("الموسوعة", UIFactory.OLIVE_BTN, UIFactory.IVORY, 26)
	codex_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	codex_btn.pressed.connect(func(): _codex.open_codex())
	action_row.add_child(codex_btn)

	# Bottom Encounter Prompt CTA + Joystick & Indoor Toggle
	_cta_btn = UIFactory.make_button("استكشف بالواقع المعزز!", UIFactory.CRIMSON_BTN, UIFactory.IVORY, 28)
	_cta_btn.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_cta_btn.offset_left = 40
	_cta_btn.offset_right = -40
	_cta_btn.offset_bottom = -280
	_cta_btn.offset_top = -366
	_cta_btn.pressed.connect(_on_cta_pressed)
	root.add_child(_cta_btn)

	_joystick = VirtualJoystick.new()
	_joystick.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_joystick.offset_left = 38
	_joystick.offset_right = 258
	_joystick.offset_top = -255
	_joystick.offset_bottom = -35
	root.add_child(_joystick)

	_indoor_btn = UIFactory.make_button("وضع التجول الحر: مفعّل", UIFactory.OLIVE_BTN, UIFactory.IVORY, 24)
	_indoor_btn.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_indoor_btn.offset_left = -520
	_indoor_btn.offset_right = -32
	_indoor_btn.offset_top = -175
	_indoor_btn.offset_bottom = -85
	_indoor_btn.pressed.connect(_toggle_indoor_mode)
	root.add_child(_indoor_btn)

	# Codex 3D Modal Overlay
	_codex = CodexViewer.new()
	_codex.set_anchors_preset(Control.PRESET_FULL_RECT)
	_codex.offset_left = 34
	_codex.offset_right = -34
	_codex.offset_top = 120
	_codex.offset_bottom = -90
	root.add_child(_codex)

func _apply_city_theme(city: Dictionary) -> void:
	_world_env.environment.background_color = city["sky_color"]
	_world_env.environment.fog_light_color = city["sky_color"]
	_ground_mat.albedo_color = city["ground_color"].lightened(0.65)
	_city_title_lbl.text = "فلسطين جو • " + city["name_ar"]
	_city_tag_lbl.text = city["tagline_ar"]

func _spawn_markers() -> void:
	for child in _markers_root.get_children():
		child.queue_free()
	_spawned.clear()

	var shift_deg := float(abs(GameState.active_city_id.hash()) % 360) * 0.35
	for ch in GameState.CHARACTERS:
		var ang := deg_to_rad(float(ch["bearing_deg"]) + shift_deg)
		var dist := float(ch["dist_m"])
		var pos := Vector3(sin(ang) * dist, 0.0, -cos(ang) * dist)

		var holder := Node3D.new()
		holder.position = pos
		_markers_root.add_child(holder)

		var packed: PackedScene = load("res://assets/models/%s.glb" % ch["model"])
		if packed:
			var model := packed.instantiate()
			var sc := 1.65 if ch["is_landmark"] else 2.15
			model.scale = Vector3.ONE * sc
			holder.add_child(model)
			CodexViewer._play_first_anim(model, "float" if ch["is_landmark"] else "idle")

		# Pulsing glowing radar base ring
		var ring := MeshInstance3D.new()
		var torus := TorusMesh.new()
		torus.inner_radius = 2.0
		torus.outer_radius = 2.45
		ring.mesh = torus
		ring.position.y = 0.08
		var rmat := StandardMaterial3D.new()
		rmat.albedo_color = ch["accent"]
		rmat.emission_enabled = true
		rmat.emission = ch["accent"]
		rmat.emission_energy_multiplier = 1.2
		ring.material_override = rmat
		holder.add_child(ring)

		# Native Arabic RTL floating 3D distance badge
		var lbl3d := Label3D.new()
		lbl3d.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lbl3d.position = Vector3(0.0, 5.2, 0.0)
		lbl3d.font = UIFactory.font_bold()
		lbl3d.font_size = 56
		lbl3d.pixel_size = 0.025
		lbl3d.modulate = UIFactory.GOLD if ch["is_landmark"] else UIFactory.IVORY
		lbl3d.outline_modulate = Color.BLACK
		lbl3d.outline_size = 12
		lbl3d.text = ch["name_ar"]
		holder.add_child(lbl3d)

		_spawned.append({
			"data": ch, "holder": holder, "ring": ring, "label": lbl3d, "pos2d": Vector2(pos.x, pos.z)
		})

func _process(delta: float) -> void:
	_time += delta
	if _joystick and GeoLocation.indoor_mode and not _codex.visible:
		GeoLocation.apply_joystick_step(_joystick.input_vector, delta)

	var p2 := GeoLocation.smoothed_offset
	_player_root.position = Vector3(p2.x, 0.0, p2.y)
	_compass_arrow.rotation_degrees = Vector3(0, -GeoLocation.player_heading_deg, 0)

	var desired_cam := Vector3(p2.x, 22.0, p2.y + 26.0)
	_camera.position = _camera.position.lerp(desired_cam, clampf(delta * 5.0, 0.0, 1.0))
	_camera.look_at(Vector3(p2.x, 0.6, p2.y - 4.0), Vector3.UP)

	var best_d := 99999.0
	var best_ch: Dictionary = {}
	for i in range(_spawned.size()):
		var e := _spawned[i]
		var d := p2.distance_to(e["pos2d"])
		var pulse := 1.0 + sin(_time * 3.0 + float(i)) * 0.16
		(e["ring"] as Node3D).scale = Vector3(pulse, 1.0, pulse)
		(e["holder"] as Node3D).rotate_y(delta * (0.45 if e["data"]["is_landmark"] else 0.25))
		(e["label"] as Label3D).text = "%s\n%d م" % [e["data"]["name_ar"], int(round(d))]
		if d < best_d:
			best_d = d
			best_ch = e["data"]

	_nearest_char = best_ch
	if not best_ch.is_empty():
		var in_range := best_d <= 35.0
		if best_ch["is_landmark"]:
			_cta_btn.text = "زيارة %s (+50 XP)" % best_ch["name_ar"] if in_range else "%s • %d م (انقر للزيارة)" % [best_ch["name_ar"], int(round(best_d))]
		else:
			_cta_btn.text = "استكشف %s بالواقع المعزز!" % best_ch["name_ar"] if in_range else "اقترب من %s (%d م) أو انقر للتجربة" % [best_ch["name_ar"], int(round(best_d))]

	_status_lbl.text = GeoLocation.status_text_ar

func _unhandled_input(event: InputEvent) -> void:
	if _codex.visible:
		return
	var tap_pos := Vector2.ZERO
	var tapped := false
	if event is InputEventScreenTouch and event.pressed:
		tap_pos = event.position
		tapped = true
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		tap_pos = event.position
		tapped = true
	if not tapped:
		return
	# Screen-space proximity tap check against spawned 3D markers (zero physics body overhead)
	var best_px := 115.0
	var picked: Dictionary = {}
	for e in _spawned:
		var world_p: Vector3 = (e["holder"] as Node3D).global_position + Vector3(0, 2.0, 0)
		if not _camera.is_position_behind(world_p):
			var sp := _camera.unproject_position(world_p)
			var dist_px := sp.distance_to(tap_pos)
			if dist_px < best_px:
				best_px = dist_px
				picked = e["data"]
	if not picked.is_empty():
		_launch_encounter(picked)

func _on_city_selected(idx: int) -> void:
	if idx < 0 or idx >= GameState.CITIES.size():
		return
	AudioManager.play_tap()
	GeoLocation.teleport_to_city(GameState.CITIES[idx]["id"])

func _on_city_changed(city: Dictionary) -> void:
	_apply_city_theme(city)
	_spawn_markers()

func _toggle_indoor_mode() -> void:
	AudioManager.play_tap()
	GeoLocation.set_indoor_mode(not GeoLocation.indoor_mode)
	_joystick.visible = GeoLocation.indoor_mode
	_city_opt.visible = GeoLocation.indoor_mode
	_indoor_btn.text = "وضع التجول الحر: مفعّل" if GeoLocation.indoor_mode else "وضع GPS الحقيقي: مفعّل"

func _on_cta_pressed() -> void:
	if not _nearest_char.is_empty():
		_launch_encounter(_nearest_char)

func _launch_encounter(ch: Dictionary) -> void:
	AudioManager.play_discover()
	GameState.active_character_id = ch["id"]
	if ch["is_landmark"]:
		GameState.claim_beacon(ch["id"], int(ch["xp"]))
	get_tree().change_scene_to_file("res://scenes/AREncounter.tscn")

func _refresh_hud() -> void:
	_rank_lbl.text = "%s  |  %d XP  |  %d/%d" % [
		GameState.get_rank_title_ar(),
		GameState.xp,
		GameState.discovered_ids.size(),
		GameState.CHARACTERS.size()
	]
