class_name CodexViewer
extends PanelContainer
## Interactive 360-degree Heritage Codex (My Collection) modal with isolated SubViewport 3D stage.

var _viewport: SubViewport
var _pivot: Node3D
var _current_model: Node3D
var _name_lbl: Label
var _meta_lbl: Label
var _status_lbl: Label
var _story_lbl: Label
var _idx: int = 0
var _dragging: bool = false

func _ready() -> void:
	visible = false
	add_theme_stylebox_override("panel", UIFactory.make_panel_style(Color(0.04, 0.08, 0.07, 0.97), UIFactory.GOLD, 28, 4))
	_build_ui()

func _build_ui() -> void:
	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 14)
	add_child(vbox)

	var header := UIFactory.make_rtl_label("موسوعة التراث الفلسطيني — مجموعتي", 34, UIFactory.GOLD, true)
	vbox.add_child(header)

	# 3D 360-degree SubViewport Container
	var svc := SubViewportContainer.new()
	svc.stretch = true
	svc.custom_minimum_size = Vector2(0, 520)
	svc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	svc.gui_input.connect(_on_stage_input)
	vbox.add_child(svc)

	_viewport = SubViewport.new()
	_viewport.own_world_3d = true
	_viewport.size = Vector2i(640, 520)
	_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	svc.add_child(_viewport)

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.07, 0.13, 0.10)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.95, 0.92, 0.85)
	env.ambient_light_energy = 0.95
	var we := WorldEnvironment.new()
	we.environment = env
	_viewport.add_child(we)

	var cam := Camera3D.new()
	cam.position = Vector3(0.0, 1.35, 3.6)
	_viewport.add_child(cam)
	cam.look_at(Vector3(0.0, 0.95, 0.0), Vector3.UP)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, 35, 0)
	sun.light_energy = 1.6
	sun.light_color = Color(1.0, 0.94, 0.80)
	_viewport.add_child(sun)

	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-15, -135, 0)
	fill.light_energy = 0.65
	fill.light_color = Color(0.75, 0.90, 1.0)
	_viewport.add_child(fill)

	_pivot = Node3D.new()
	_viewport.add_child(_pivot)

	var drag_hint := UIFactory.make_rtl_label("اسحب لتدوير المجسم 360°", 20, UIFactory.MUTED_IVORY)
	vbox.add_child(drag_hint)

	_name_lbl = UIFactory.make_rtl_label("", 34, UIFactory.GOLD, true)
	vbox.add_child(_name_lbl)
	_meta_lbl = UIFactory.make_rtl_label("", 22, UIFactory.MUTED_IVORY)
	vbox.add_child(_meta_lbl)
	_status_lbl = UIFactory.make_rtl_label("", 24, UIFactory.EMERALD_OK, true)
	vbox.add_child(_status_lbl)

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(0, 180)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)
	_story_lbl = UIFactory.make_rtl_label("", 24, UIFactory.IVORY, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_story_lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	scroll.add_child(_story_lbl)

	var btns := HBoxContainer.new()
	btns.add_theme_constant_override("separation", 12)
	vbox.add_child(btns)

	var close_btn := UIFactory.make_button("إغلاق", UIFactory.CRIMSON_BTN, UIFactory.IVORY, 24)
	close_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	close_btn.pressed.connect(close_codex)
	btns.add_child(close_btn)

	var listen_btn := UIFactory.make_button("استمع", UIFactory.GOLD, Color.BLACK, 24)
	listen_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	listen_btn.pressed.connect(_replay_story)
	btns.add_child(listen_btn)

	var prev_btn := UIFactory.make_button("السابق", UIFactory.OLIVE_BTN, UIFactory.IVORY, 24)
	prev_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	prev_btn.pressed.connect(func():
		AudioManager.play_tap()
		_idx = (_idx - 1 + GameState.CHARACTERS.size()) % GameState.CHARACTERS.size()
		_show_current())
	btns.add_child(prev_btn)

	var next_btn := UIFactory.make_button("التالي", UIFactory.OLIVE_BTN, UIFactory.IVORY, 24)
	next_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	next_btn.pressed.connect(func():
		AudioManager.play_tap()
		_idx = (_idx + 1) % GameState.CHARACTERS.size()
		_show_current())
	btns.add_child(next_btn)

func open_codex() -> void:
	AudioManager.play_tap()
	visible = true
	_show_current()

func close_codex() -> void:
	AudioManager.play_tap()
	ArabicTTS.stop()
	visible = false

func _replay_story() -> void:
	var ch := GameState.CHARACTERS[_idx]
	ArabicTTS.speak(ch["name_ar"] + ". " + ch["story_ar"])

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
	var ch := GameState.CHARACTERS[_idx]
	var discovered := GameState.is_discovered(ch["id"])

	if _current_model:
		_current_model.queue_free()
		_current_model = null

	var packed: PackedScene = load("res://assets/models/%s.glb" % ch["model"])
	if packed:
		_current_model = packed.instantiate()
		_pivot.rotation = Vector3.ZERO
		_pivot.add_child(_current_model)
		var sc := 0.62 if ch["is_landmark"] else 0.98
		_current_model.scale = Vector3.ONE * sc
		_play_first_anim(_current_model, "float" if ch["is_landmark"] else "idle")

	_name_lbl.text = ch["name_ar"]
	_meta_lbl.text = ch["city_name_ar"] + " • " + ch["era_ar"]
	_status_lbl.text = "✓ تم الاكتشاف وحفظه في الموسوعة" if discovered else "🔒 اكتشف الشخصية في طور الواقع المعزز لفتح قصتها"
	_status_lbl.add_theme_color_override("font_color", UIFactory.EMERALD_OK if discovered else UIFactory.GOLD)
	_story_lbl.text = ch["story_ar"] if discovered else "اكتشف " + ch["name_ar"] + " في الواقع المعزز أو اضغط «استمع» لسماع نبذة تراثية عنه."

static func _play_first_anim(node: Node, keyword: String) -> void:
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
				anim.loop_mode = Animation.LOOP_LINEAR
			ap.play(chosen)
	for child in node.get_children():
		_play_first_anim(child, keyword)
