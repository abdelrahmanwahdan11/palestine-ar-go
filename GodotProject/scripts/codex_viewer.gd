class_name CodexViewer
extends PanelContainer
## Interactive 360-degree Heritage Codex (preserved asset viewer) driven by BoothRegistry.

var _viewport: SubViewport
var _pivot: Node3D
var _current_model: Node3D
var _name_lbl: Label
var _meta_lbl: Label
var _status_lbl: Label
var _story_lbl: Label
var _idx: int = 0
var _dragging: bool = false
var _entries: Array[Dictionary] = []

func _ready() -> void:
	visible = false
	add_theme_stylebox_override("panel", UIFactory.make_panel_style(Color(0.04, 0.08, 0.07, 0.92), UIFactory.GOLD, 28, 2, 18))
	_build_ui()

func _build_ui() -> void:
	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 12)
	add_child(vbox)

	vbox.add_child(UIFactory.make_rtl_label("موسوعة التراث الفلسطيني — مجموعتي", 32, UIFactory.GOLD, true))

	var svc := SubViewportContainer.new()
	svc.stretch = true
	svc.custom_minimum_size = Vector2(0, 460)
	svc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	svc.gui_input.connect(_on_stage_input)
	vbox.add_child(svc)

	_viewport = SubViewport.new()
	_viewport.own_world_3d = true
	_viewport.size = Vector2i(640, 480)
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	svc.add_child(_viewport)

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.06, 0.11, 0.09)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.95, 0.92, 0.85)
	env.ambient_light_energy = 1.0
	var we := WorldEnvironment.new()
	we.environment = env
	_viewport.add_child(we)

	var cam := Camera3D.new()
	cam.position = Vector3(0.0, 1.32, 3.35)
	_viewport.add_child(cam)
	cam.look_at(Vector3(0.0, 0.92, 0.0), Vector3.UP)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, 35, 0)
	sun.light_energy = 1.65
	sun.light_color = Color(1.0, 0.94, 0.80)
	_viewport.add_child(sun)

	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-15, -135, 0)
	fill.light_energy = 0.65
	fill.light_color = Color(0.75, 0.90, 1.0)
	_viewport.add_child(fill)

	_pivot = Node3D.new()
	_viewport.add_child(_pivot)

	vbox.add_child(UIFactory.make_rtl_label("اسحب لتدوير المجسم 360°", 20, UIFactory.MUTED_IVORY))

	_name_lbl = UIFactory.make_rtl_label("", 32, UIFactory.GOLD, true)
	vbox.add_child(_name_lbl)
	_meta_lbl = UIFactory.make_rtl_label("", 22, UIFactory.MUTED_IVORY)
	vbox.add_child(_meta_lbl)
	_status_lbl = UIFactory.make_rtl_label("", 22, UIFactory.EMERALD_OK, true)
	vbox.add_child(_status_lbl)

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(0, 140)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)
	_story_lbl = UIFactory.make_rtl_label("", 24, UIFactory.IVORY, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_story_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_story_lbl)

	var btns := HBoxContainer.new()
	btns.add_theme_constant_override("separation", 10)
	vbox.add_child(btns)

	var close_btn := UIFactory.make_button("إغلاق", UIFactory.CRIMSON_BTN, UIFactory.IVORY, 22)
	close_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	close_btn.pressed.connect(close_codex)
	btns.add_child(close_btn)

	var listen_btn := UIFactory.make_button("استمع", UIFactory.GOLD, Color(0.08, 0.08, 0.08), 22)
	listen_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	listen_btn.pressed.connect(_replay_story)
	btns.add_child(listen_btn)

	var prev_btn := UIFactory.make_button("السابق", UIFactory.OLIVE_BTN, UIFactory.IVORY, 22)
	prev_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	prev_btn.pressed.connect(func():
		AudioManager.play_tap()
		if _entries.size() > 0:
			_idx = (_idx - 1 + _entries.size()) % _entries.size()
			_show_current())
	btns.add_child(prev_btn)

	var next_btn := UIFactory.make_button("التالي", UIFactory.OLIVE_BTN, UIFactory.IVORY, 22)
	next_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	next_btn.pressed.connect(func():
		AudioManager.play_tap()
		if _entries.size() > 0:
			_idx = (_idx + 1) % _entries.size()
			_show_current())
	btns.add_child(next_btn)

func open_codex() -> void:
	AudioManager.play_tap()
	_entries = BoothRegistry.get_all_codex_entries()
	if _entries.is_empty():
		return
	_idx = clampi(_idx, 0, _entries.size() - 1)
	visible = true
	_show_current()

func close_codex() -> void:
	AudioManager.play_tap()
	ArabicTTS.stop()
	visible = false

func _replay_story() -> void:
	if _entries.is_empty():
		return
	var ch := _entries[_idx]
	ArabicTTS.speak(str(ch.get("character_name_ar", "")) + ". " + str(ch.get("story_ar", "")))

func _on_stage_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
	elif event is InputEventScreenTouch:
		_dragging = event.pressed
	elif event is InputEventScreenDrag or (event is InputEventMouseMotion and _dragging):
		if _pivot:
			_pivot.rotate_y(event.relative.x * 0.014)

func _process(delta: float) -> void:
	if visible and _pivot and not _dragging:
		_pivot.rotate_y(delta * 0.35)

func _show_current() -> void:
	if _entries.is_empty():
		return
	var ch := _entries[_idx]
	var id := str(ch.get("id", ""))
	var is_landmark := bool(ch.get("is_landmark", false))
	var discovered := GameState.is_discovered(id) or is_landmark

	if _current_model:
		_current_model.queue_free()
		_current_model = null

	var model_path := str(ch.get("character_model", ""))
	if ResourceLoader.exists(model_path):
		var packed: PackedScene = load(model_path)
		if packed:
			_current_model = packed.instantiate()
			_pivot.rotation = Vector3.ZERO
			_pivot.add_child(_current_model)
			_current_model.scale = Vector3.ONE * float(ch.get("character_scale", 0.98))
			play_animation(_current_model, "float" if is_landmark else "idle", true)

	_name_lbl.text = str(ch.get("character_name_ar", ""))
	_meta_lbl.text = "%s • %s" % [str(ch.get("city_ar", "")), str(ch.get("era_ar", ""))]
	if is_landmark:
		_status_lbl.text = "✦ رمز تراثي محفوظ"
		_status_lbl.add_theme_color_override("font_color", UIFactory.GOLD)
	elif discovered:
		_status_lbl.text = "✓ تم اكتشاف الجناح"
		_status_lbl.add_theme_color_override("font_color", UIFactory.EMERALD_OK)
	else:
		_status_lbl.text = "○ لم يُكتشف بعد داخل المعرض"
		_status_lbl.add_theme_color_override("font_color", UIFactory.GOLD)
	_story_lbl.text = str(ch.get("story_ar", ""))

static func play_animation(node: Node, keyword: String, loop_anim: bool = true) -> float:
	var best_len := 0.0
	if node is AnimationPlayer:
		var ap := node as AnimationPlayer
		var list := ap.get_animation_list()
		var chosen := ""
		for a in list:
			if keyword.to_lower() in a.to_lower():
				chosen = a
				break
		if chosen.is_empty() and list.size() > 0:
			chosen = list[0]
		if not chosen.is_empty():
			var anim := ap.get_animation(chosen)
			if anim:
				anim.loop_mode = Animation.LOOP_LINEAR if loop_anim else Animation.LOOP_NONE
				best_len = anim.length
			ap.play(chosen)
			return best_len
	for child in node.get_children():
		var l := play_animation(child, keyword, loop_anim)
		if l > best_len:
			best_len = l
	return best_len
