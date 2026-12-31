class_name HeritageBoothActor
extends Node3D
## Represents one interactive Heritage Booth inside the Walk-In Pavilion.
## Handles idle/greeting animation, smooth Y-axis Look-At Player, golden burst
## particles, glowing proximity floor ring, and raycast tap collision.

var booth_data: Dictionary = {}
var character_pivot: Node3D
var character_model: Node3D
var interact_ring: MeshInstance3D
var discovered_badge: Label3D
var spot_light: SpotLight3D
var _particles: CPUParticles3D
var _base_yaw: float = 0.0
var _target_yaw: float = 0.0
var _looking_at_player: bool = false
var _greeting_timer: float = 0.0
var _pulse_time: float = 0.0
var _is_focused: bool = false

func setup(data: Dictionary, char_node: Node3D, pivot: Node3D, ring: MeshInstance3D, badge: Label3D, spot: SpotLight3D) -> void:
	booth_data = data
	character_pivot = pivot
	character_model = char_node
	interact_ring = ring
	discovered_badge = badge
	spot_light = spot
	_base_yaw = character_pivot.rotation.y
	_target_yaw = _base_yaw
	_setup_particles()
	refresh_discovered_badge()
	if character_model:
		CodexViewer.play_animation(character_model, "idle", true)

func _setup_particles() -> void:
	_particles = CPUParticles3D.new()
	_particles.one_shot = true
	_particles.emitting = false
	_particles.amount = 34
	_particles.lifetime = 1.4
	_particles.explosiveness = 0.85
	_particles.direction = Vector3.UP
	_particles.spread = 85.0
	_particles.initial_velocity_min = 0.9
	_particles.initial_velocity_max = 2.4
	_particles.gravity = Vector3(0.0, -1.6, 0.0)
	var sp := SphereMesh.new()
	sp.radius = 0.018
	sp.height = 0.036
	_particles.mesh = sp
	var bmat := StandardMaterial3D.new()
	bmat.albedo_color = Color(1.0, 0.84, 0.30)
	bmat.emission_enabled = true
	bmat.emission = Color(1.0, 0.78, 0.22)
	bmat.emission_energy_multiplier = 2.2
	_particles.material_override = bmat
	_particles.position = Vector3(0.0, 1.25, 0.10)
	character_pivot.add_child(_particles)

func _process(delta: float) -> void:
	_pulse_time += delta
	# Smoothly rotate character toward player when speaking, or gently back to front pose
	character_pivot.rotation.y = lerp_angle(character_pivot.rotation.y, _target_yaw, clampf(delta * 4.5, 0.0, 1.0))

	if _greeting_timer > 0.0:
		_greeting_timer -= delta
		if _greeting_timer <= 0.0 and character_model:
			CodexViewer.play_animation(character_model, "idle", true)

	if interact_ring:
		var amp := 0.14 if _is_focused else 0.06
		var speed := 4.4 if _is_focused else 2.2
		var sc := 1.0 + sin(_pulse_time * speed) * amp
		interact_ring.scale = Vector3(sc, 1.0, sc)

func set_focused(focused: bool) -> void:
	_is_focused = focused
	if interact_ring and interact_ring.material_override is StandardMaterial3D:
		var mat := interact_ring.material_override as StandardMaterial3D
		mat.emission_energy_multiplier = 2.6 if focused else 1.15

func trigger_greeting(player_world_pos: Vector3) -> void:
	_looking_at_player = true
	look_toward(player_world_pos)
	if character_model:
		var dur := CodexViewer.play_animation(character_model, "greeting", false)
		_greeting_timer = maxf(1.8, dur)
	if _particles:
		_particles.restart()
		_particles.emitting = true

func trigger_celebration() -> void:
	if character_model:
		var dur := CodexViewer.play_animation(character_model, "greeting", false)
		_greeting_timer = maxf(1.9, dur)
	if _particles:
		_particles.restart()
		_particles.emitting = true

func look_toward(world_pos: Vector3) -> void:
	if not _looking_at_player:
		return
	var local_target := to_local(world_pos)
	var delta_pos := local_target - character_pivot.position
	if delta_pos.length_squared() > 0.001:
		# Character model forward is local +Z
		_target_yaw = clampf(atan2(delta_pos.x, delta_pos.z), _base_yaw - 1.25, _base_yaw + 1.25)

func end_dialogue() -> void:
	_looking_at_player = false
	_target_yaw = _base_yaw

func refresh_discovered_badge() -> void:
	if not discovered_badge:
		return
	var id := str(booth_data.get("id", ""))
	if GameState.is_quiz_mastered(id):
		discovered_badge.text = "★ وسام الجناح"
		discovered_badge.modulate = Color(1.0, 0.86, 0.30)
		discovered_badge.visible = true
	elif GameState.is_discovered(id):
		discovered_badge.text = "✓ تم الاستكشاف"
		discovered_badge.modulate = Color(0.50, 0.94, 0.56)
		discovered_badge.visible = true
	else:
		discovered_badge.visible = false

func get_interaction_point_world() -> Vector3:
	return to_global(Vector3(0.0, 0.0, 1.35))

func get_booth_id() -> String:
	return str(booth_data.get("id", ""))
