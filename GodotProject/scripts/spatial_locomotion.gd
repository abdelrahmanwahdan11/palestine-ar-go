class_name SpatialLocomotion
extends Node
## Dual Spatial Locomotion for the Walk-In AR Heritage Pavilion:
##   A) Real-world walking inside the room via Android Gyroscope (360° look)
##      + Accelerometer Pedometer step detector (moves player gently forward).
##   B) Smooth translucent on-screen VirtualJoystick + optional touch-drag look
##      (plus desktop WASD/Arrow keys for testing).

var camera: Camera3D
var joystick: VirtualJoystick
var movement_enabled: bool = true
var walk_speed: float = 2.65
var step_distance: float = 0.62
var eye_height: float = 1.56

var bounds_x: float = 2.5
var bounds_z_min: float = -7.0
var bounds_z_max: float = 5.6

var yaw: float = 0.0
var pitch: float = 0.0
var _vel: Vector3 = Vector3.ZERO
var _step_boost: float = 0.0
var _gravity_est: float = 9.81
var _last_step_time: float = -1.0
var _elapsed: float = 0.0
var _look_touch_id: int = -1
var _dragging_mouse_look: bool = false

func configure(cam: Camera3D, stick: VirtualJoystick) -> void:
	camera = cam
	joystick = stick
	if camera:
		camera.position = Vector3(0.0, eye_height, 3.2)
		yaw = 0.0
		pitch = -0.04
		camera.rotation = Vector3(pitch, yaw, 0.0)

func set_bounds(bx: float, bz_min: float, bz_max: float) -> void:
	bounds_x = bx
	bounds_z_min = bz_min
	bounds_z_max = bz_max

func reset_view_at(pos: Vector3, new_yaw: float = 0.0, new_pitch: float = -0.03) -> void:
	if camera:
		camera.position = Vector3(pos.x, eye_height, pos.z)
	yaw = new_yaw
	pitch = new_pitch
	_vel = Vector3.ZERO
	_step_boost = 0.0
	if camera:
		camera.rotation = Vector3(pitch, yaw, 0.0)

func handle_look_input(event: InputEvent) -> void:
	if not movement_enabled:
		return
	if event is InputEventScreenTouch:
		if event.pressed and _look_touch_id == -1:
			_look_touch_id = event.index
		elif not event.pressed and event.index == _look_touch_id:
			_look_touch_id = -1
	elif event is InputEventScreenDrag and event.index == _look_touch_id:
		yaw -= event.relative.x * 0.0042
		pitch = clampf(pitch - event.relative.y * 0.0036, -1.18, 1.18)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT:
		_dragging_mouse_look = event.pressed
	elif event is InputEventMouseMotion and _dragging_mouse_look:
		yaw -= event.relative.x * 0.0040
		pitch = clampf(pitch - event.relative.y * 0.0035, -1.18, 1.18)

func _process(delta: float) -> void:
	if not camera:
		return
	_elapsed += delta

	if not movement_enabled:
		return

	# A) Android Gyroscope 360-degree look + Accelerometer Pedometer step detector
	if OS.get_name() == "Android":
		var gyro := Input.get_gyroscope()
		if gyro.length_squared() > 0.0004:
			# Portrait handheld mapping: device Y = yaw, device X = pitch
			yaw += gyro.y * delta * 0.92
			pitch = clampf(pitch + gyro.x * delta * 0.92, -1.22, 1.22)
		var acc := Input.get_accelerometer()
		var mag := acc.length()
		if mag > 0.5:
			_gravity_est = lerpf(_gravity_est, mag, clampf(delta * 2.5, 0.0, 1.0))
			var lin := absf(mag - _gravity_est)
			# Detect natural walking footstep peak with 0.38s refractory window
			if lin > 1.75 and (_elapsed - _last_step_time) > 0.38:
				_last_step_time = _elapsed
				_step_boost = step_distance * 2.4

	camera.rotation = Vector3(pitch, yaw, 0.0)

	# B) Smooth virtual joystick + desktop keyboard movement
	var move_2d := joystick.input_vector if joystick else Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		move_2d.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		move_2d.y += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		move_2d.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		move_2d.x += 1.0
	move_2d = move_2d.limit_length(1.0)

	var forward := Vector3(-sin(yaw), 0.0, -cos(yaw)).normalized()
	var right := Vector3(cos(yaw), 0.0, -sin(yaw)).normalized()

	var target_vel := (right * move_2d.x + forward * (-move_2d.y)) * walk_speed
	if _step_boost > 0.01:
		target_vel += forward * _step_boost
		_step_boost = move_toward(_step_boost, 0.0, delta * 3.8)

	_vel = _vel.lerp(target_vel, clampf(delta * 9.0, 0.0, 1.0))
	var next_pos := camera.position + _vel * delta
	next_pos.x = clampf(next_pos.x, -bounds_x, bounds_x)
	next_pos.z = clampf(next_pos.z, bounds_z_min, bounds_z_max)
	next_pos.y = eye_height
	camera.position = next_pos
