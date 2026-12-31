class_name VirtualJoystick
extends Control
## Smooth touch/mouse analog thumbstick for Indoor Exploration Mode.

var input_vector: Vector2 = Vector2.ZERO
var _dragging: bool = false
var _bg_radius: float = 95.0
var _knob_radius: float = 40.0

func _ready() -> void:
	custom_minimum_size = Vector2(210, 210)
	mouse_filter = Control.MOUSE_FILTER_STOP

func _gui_input(event: InputEvent) -> void:
	var center := size * 0.5
	if event is InputEventScreenTouch:
		if event.pressed:
			_dragging = true
			_update_vec(event.position, center)
		else:
			_release()
		accept_event()
	elif event is InputEventScreenDrag and _dragging:
		_update_vec(event.position, center)
		accept_event()
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			_dragging = true
			_update_vec(event.position, center)
		else:
			_release()
		accept_event()
	elif event is InputEventMouseMotion and _dragging:
		_update_vec(event.position, center)
		accept_event()

func _update_vec(pos: Vector2, center: Vector2) -> void:
	var offset := pos - center
	input_vector = (offset / maxf(24.0, _bg_radius)).limit_length(1.0)
	queue_redraw()

func _release() -> void:
	_dragging = false
	input_vector = Vector2.ZERO
	queue_redraw()

func _draw() -> void:
	var center := size * 0.5
	_bg_radius = minf(size.x, size.y) * 0.44
	_knob_radius = _bg_radius * 0.42
	# Outer olive glass ring
	draw_circle(center, _bg_radius, Color(0.06, 0.12, 0.09, 0.65))
	draw_arc(center, _bg_radius, 0.0, TAU, 48, Color(0.94, 0.75, 0.24, 0.85), 5.0, true)
	draw_arc(center, _bg_radius * 0.55, 0.0, TAU, 32, Color(0.94, 0.75, 0.24, 0.25), 2.0, true)
	# Thumbstick knob
	var knob_pos := center + input_vector * (_bg_radius * 0.58)
	draw_circle(knob_pos, _knob_radius, Color(0.94, 0.75, 0.24, 0.90))
	draw_arc(knob_pos, _knob_radius, 0.0, TAU, 32, Color(0.98, 0.92, 0.70, 1.0), 3.0, true)
