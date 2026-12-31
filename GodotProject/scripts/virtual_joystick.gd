class_name VirtualJoystick
extends Control
## Sleek translucent Glassmorphism analog joystick for smooth indoor pavilion exploration.

var input_vector: Vector2 = Vector2.ZERO
var _dragging: bool = false
var _bg_radius: float = 86.0
var _knob_radius: float = 34.0

func _ready() -> void:
	custom_minimum_size = Vector2(196, 196)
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
	_knob_radius = _bg_radius * 0.40
	# Frosted translucent glass base ring
	draw_circle(center, _bg_radius, Color(0.05, 0.09, 0.08, 0.42))
	draw_arc(center, _bg_radius, 0.0, TAU, 48, Color(0.95, 0.77, 0.27, 0.58), 3.0, true)
	draw_arc(center, _bg_radius * 0.56, 0.0, TAU, 36, Color(1.0, 1.0, 1.0, 0.16), 1.5, true)
	# Subtle directional ticks
	for dir: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
		var p1: Vector2 = center + dir * (_bg_radius * 0.72)
		var p2: Vector2 = center + dir * (_bg_radius * 0.86)
		draw_line(p1, p2, Color(0.95, 0.77, 0.27, 0.55), 2.5, true)
	# Translucent gold glass thumb knob
	var knob_pos := center + input_vector * (_bg_radius * 0.58)
	draw_circle(knob_pos, _knob_radius, Color(0.95, 0.77, 0.27, 0.62 if _dragging else 0.48))
	draw_arc(knob_pos, _knob_radius, 0.0, TAU, 32, Color(1.0, 0.96, 0.84, 0.90), 2.5, true)
