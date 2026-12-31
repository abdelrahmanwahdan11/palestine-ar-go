class_name ModularPavilionGenerator
extends RefCounted
## Dynamic Modular Walk-In Heritage Pavilion Generator.
## Reads BoothRegistry dynamically so ANY number of booths (5, 6, 7, 8...)
## automatically expands the Jerusalem stone arch bays, floor, carpet runner,
## pergola roof beams, hanging brass lanterns, dome placement, and spotlights.

const WALL_H := 3.50
const BAY_SPAN := 3.00

static func build_pavilion(parent: Node3D) -> Dictionary:
	var cfg := BoothRegistry.get_pavilion_config()
	var booths := BoothRegistry.get_booths()
	var n := booths.size()

	var bay_spacing := float(cfg.get("bay_spacing", 3.0))
	var wall_x := float(cfg.get("wall_offset_x", 3.55))
	var booth_x := float(cfg.get("booth_center_x", 2.65))

	var has_apse := (n % 2 == 1)
	var side_count := n - (1 if has_apse else 0)
	var side_pairs := maxi(1, int(ceil(float(side_count) / 2.0)))
	var side_total_len := 0.28 + float(side_pairs) * bay_spacing
	var apse_extra := 2.08 if has_apse else 0.24
	var hall_len := side_total_len + apse_extra

	var root := Node3D.new()
	root.name = "HeritagePavilionRoot"
	parent.add_child(root)

	# Load shared architectural textures
	var tex_stone: Texture2D = _safe_load_tex(str(cfg.get("limestone_texture", "")))
	var tex_carpet: Texture2D = _safe_load_tex(str(cfg.get("carpet_texture", "")))
	var tex_tile: Texture2D = _safe_load_tex(str(cfg.get("aqsa_tile_texture", "")))
	var tex_tatreez: Texture2D = _safe_load_tex(str(cfg.get("tatreez_texture", "")))

	var mat_stone := _make_textured_mat(tex_stone, Color(0.84, 0.76, 0.62), 0.80, 0.0, Vector3(0.45, 0.45, 0.45), true)
	var mat_marble := _make_solid_mat(Color(0.72, 0.66, 0.56), 0.38, 0.04)
	var mat_gold := _make_solid_mat(Color(0.92, 0.71, 0.20), 0.24, 0.86)
	var mat_walnut := _make_solid_mat(Color(0.24, 0.13, 0.06), 0.58, 0.04)
	var mat_carpet := _make_textured_mat(tex_carpet, Color(0.48, 0.09, 0.10), 0.90, 0.0, Vector3(1.0, 1.0, 1.0), false)
	var mat_tile := _make_textured_mat(tex_tile, Color(0.08, 0.34, 0.48), 0.36, 0.05, Vector3(0.85, 0.85, 0.85), true)
	var mat_tatreez := _make_textured_mat(tex_tatreez, Color(0.58, 0.10, 0.14), 0.82, 0.0, Vector3(1.10, 1.10, 1.10), true)

	# 1. Interior Marble Hall Floor + Crimson-Gold Palestinian Carpet Runner
	var hall_w := wall_x * 2.0 + 0.42
	_add_box(root, "PavilionMarbleFloor", Vector3(hall_w, 0.06, hall_len + 0.85),
		Vector3(0.0, 0.01, -hall_len * 0.5 + 0.18), mat_marble)

	var runner_len := hall_len - (1.50 if has_apse else 0.55)
	var runner_mat := mat_carpet.duplicate() as StandardMaterial3D
	runner_mat.uv1_scale = Vector3(1.0, maxf(1.0, runner_len / 2.6), 1.0)
	_add_box(root, "CentralCarpetRunner", Vector3(2.25, 0.018, runner_len),
		Vector3(0.0, 0.048, -runner_len * 0.5 + 0.25), runner_mat)
	# Gold carpet edge borders
	for sx in [-1.14, 1.14]:
		_add_box(root, "CarpetGoldTrim", Vector3(0.06, 0.022, runner_len),
			Vector3(sx, 0.050, -runner_len * 0.5 + 0.25), mat_gold)

	# 2. Grand Entrance Portal (z = 0.0, facing +Z toward the player outside!)
	var portal_path := str(cfg.get("portal_model", ""))
	var portal := _instantiate_glb(portal_path)
	if portal:
		portal.name = "EntrancePortal"
		portal.scale = Vector3(1.12, 1.0, 1.0)
		root.add_child(portal)
		var portal_sign := _make_arabic_label3d(
			str(cfg.get("title_ar", "معرض فلسطين التراثي")), 52, 0.0040, Color(0.98, 0.82, 0.32))
		portal_sign.position = Vector3(0.0, 3.66, 0.37)
		root.add_child(portal_sign)
		var portal_sub := _make_arabic_label3d(
			str(cfg.get("subtitle_ar", "بوابة الواقع المعزز المكانية")), 28, 0.0033, Color(0.97, 0.94, 0.84))
		portal_sub.position = Vector3(0.0, 3.16, 0.34)
		root.add_child(portal_sub)

	# 3. Four structural corner stone piers sealing wall joints seamlessly
	for sx in [-wall_x, wall_x]:
		for sz in [0.0, -hall_len]:
			_add_box(root, "CornerPier", Vector3(0.56, WALL_H + 0.14, 0.56),
				Vector3(sx, (WALL_H + 0.14) * 0.5, sz), mat_stone)
			_add_box(root, "CornerCap", Vector3(0.66, 0.16, 0.66),
				Vector3(sx, WALL_H + 0.12, sz), mat_gold)

	# 4. Dynamic Modular Side Arch Bays (Left & Right walls stretch automatically!)
	var bay_path := str(cfg.get("arch_bay_model", ""))
	for r in range(side_pairs):
		var z_bay := -(0.28 + (float(r) + 0.5) * bay_spacing)
		for side in [-1, 1]:
			var bay := _instantiate_glb(bay_path)
			if bay:
				bay.name = "ArchBay_%d_%s" % [r, "L" if side < 0 else "R"]
				bay.position = Vector3(side * wall_x, 0.0, z_bay)
				bay.rotation.y = PI * 0.5 if side < 0 else -PI * 0.5
				root.add_child(bay)

	# Solid limestone side connector walls framing the apse if odd booth count
	if has_apse:
		var apse_len := apse_extra
		var apse_z := -(side_total_len + apse_len * 0.5)
		for side in [-1, 1]:
			_add_box(root, "ApseSideWall", Vector3(0.36, WALL_H, apse_len + 0.1),
				Vector3(side * wall_x, WALL_H * 0.5, apse_z), mat_stone)
			_add_box(root, "ApseSideDado", Vector3(0.40, 0.85, apse_len),
				Vector3(side * wall_x, 0.44, apse_z), mat_tile)
			_add_box(root, "ApseSideFrieze", Vector3(0.40, 0.24, apse_len),
				Vector3(side * wall_x, WALL_H - 0.22, apse_z), mat_tatreez)
			_add_box(root, "ApseSideGold", Vector3(0.46, 0.08, apse_len + 0.12),
				Vector3(side * wall_x, WALL_H + 0.02, apse_z), mat_gold)

	# 5. Grand Back Wall sealing the far end of the hall
	_add_box(root, "BackGrandWall", Vector3(hall_w, WALL_H + 0.12, 0.36),
		Vector3(0.0, (WALL_H + 0.12) * 0.5, -hall_len), mat_stone)
	_add_box(root, "BackGrandDado", Vector3(hall_w - 0.4, 0.88, 0.42),
		Vector3(0.0, 0.44, -hall_len), mat_tile)
	_add_box(root, "BackGrandFrieze", Vector3(hall_w - 0.4, 0.24, 0.42),
		Vector3(0.0, WALL_H - 0.20, -hall_len), mat_tatreez)
	_add_box(root, "BackGrandGold", Vector3(hall_w + 0.08, 0.10, 0.46),
		Vector3(0.0, WALL_H + 0.08, -hall_len), mat_gold)

	# 6. Open-Air Pergola Rafters + Soaring Central Golden Dome (Dome of the Rock motif!)
	var dome_z := -hall_len * 0.48
	var dome_r := 2.25
	var dome_path := str(cfg.get("dome_model", ""))
	var dome := _instantiate_glb(dome_path)
	if dome:
		dome.name = "CentralGoldenDome"
		dome.position = Vector3(0.0, WALL_H, dome_z)
		root.add_child(dome)
	# Four structural stone cornice support lintels framing the octagonal dome opening
	for sz in [-dome_r, dome_r]:
		_add_box(root, "DomeSupportBeamX", Vector3(hall_w - 0.1, 0.22, 0.28),
			Vector3(0.0, WALL_H - 0.06, dome_z + sz), mat_stone)
	for sx in [-dome_r, dome_r]:
		_add_box(root, "DomeSupportBeamZ", Vector3(0.28, 0.22, hall_len - 0.2),
			Vector3(sx, WALL_H - 0.06, -hall_len * 0.5), mat_stone)
	# Warm walnut pergola beams spanning outside the dome oculus
	var z_cursor := -0.85
	while z_cursor > -hall_len + 0.65:
		if absf(z_cursor - dome_z) > dome_r * 0.92:
			_add_box(root, "PergolaRafter", Vector3(hall_w - 0.4, 0.14, 0.16),
				Vector3(0.0, WALL_H - 0.12, z_cursor), mat_walnut)
		z_cursor -= 1.05

	# 7. Hanging Brass Lanterns down the corridor centerline (high enough for comfortable walk-under!)
	var lantern_path := str(cfg.get("lantern_model", ""))
	for r in range(side_pairs + (1 if has_apse else 0)):
		var lz := -(1.45 + float(r) * (bay_spacing * 0.92))
		if lz > -hall_len + 1.0:
			var lantern := _instantiate_glb(lantern_path)
			if lantern:
				lantern.name = "HallLantern_%d" % r
				lantern.position = Vector3(0.0, 2.95, lz)
				lantern.scale = Vector3.ONE * 0.92
				root.add_child(lantern)

	# Soft warm entrance & central courtyard fills (budgeted cleanly for mobile GLES3!)
	var center_light := OmniLight3D.new()
	center_light.position = Vector3(0.0, 3.05, dome_z)
	center_light.light_color = Color(1.0, 0.85, 0.58)
	center_light.light_energy = 1.25
	center_light.omni_range = 10.0
	center_light.omni_attenuation = 1.35
	root.add_child(center_light)

	var entry_light := OmniLight3D.new()
	entry_light.position = Vector3(0.0, 2.60, 0.85)
	entry_light.light_color = Color(1.0, 0.86, 0.60)
	entry_light.light_energy = 0.72
	entry_light.omni_range = 6.0
	root.add_child(entry_light)

	# 8. Dynamically Spawn Every Registered Booth + Character + Signage + SpotLight + Collider
	var actors: Array[HeritageBoothActor] = []
	for i in range(side_count):
		var row := int(floor(float(i) / 2.0))
		var is_right := (i % 2 == 1)
		var b_pos := Vector3(booth_x if is_right else -booth_x, 0.0, -(0.28 + (float(row) + 0.5) * bay_spacing))
		var b_yaw := -PI * 0.5 if is_right else PI * 0.5
		var actor := _spawn_booth(root, booths[i], b_pos, b_yaw, mat_gold)
		actors.append(actor)

	if has_apse and n > 0:
		var apse_booth := booths[n - 1]
		var apse_pos := Vector3(0.0, 0.0, -hall_len + 0.96)
		var actor := _spawn_booth(root, apse_booth, apse_pos, 0.0, mat_gold)
		actors.append(actor)

	return {
		"root": root,
		"actors": actors,
		"hall_length": hall_len,
		"wall_offset_x": wall_x,
		"bounds_x": wall_x - 1.05,
		"bounds_z_min": -hall_len + 1.85,
		"bounds_z_max": 5.4,
	}

static func _spawn_booth(parent: Node3D, data: Dictionary, pos: Vector3, yaw: float, mat_gold: StandardMaterial3D) -> HeritageBoothActor:
	var actor := HeritageBoothActor.new()
	actor.name = "BoothActor_" + str(data.get("id", "unknown"))
	actor.position = pos
	actor.rotation.y = yaw
	parent.add_child(actor)

	# Booth decor GLB from BoothRegistry
	var booth_node := _instantiate_glb(str(data.get("booth_model", "")))
	if booth_node:
		booth_node.name = "BoothDecor"
		actor.add_child(booth_node)

	# Character pivot standing on the raised marble plinth inside the booth
	var pivot := Node3D.new()
	pivot.name = "CharacterPivot"
	pivot.position = data.get("character_offset_vec", Vector3(0.0, 0.08, 0.06))
	actor.add_child(pivot)

	var char_node := _instantiate_glb(str(data.get("character_model", "")))
	if char_node:
		char_node.name = "CharacterModel"
		char_node.scale = Vector3.ONE * float(data.get("character_scale", 0.96))
		pivot.add_child(char_node)

	# 3D Arabic Booth Signboard mounted flush inside the dark-emerald header plaque
	var sign_lbl := _make_arabic_label3d(str(data.get("booth_title_ar", "")), 46, 0.00255, Color(0.99, 0.84, 0.34))
	sign_lbl.position = Vector3(0.0, 2.90, 0.895)
	actor.add_child(sign_lbl)

	# Compact discovery/medal badge directly under header plaque
	var badge_lbl := _make_arabic_label3d("", 28, 0.0028, Color(0.50, 0.94, 0.56))
	badge_lbl.position = Vector3(0.0, 2.50, 0.86)
	badge_lbl.visible = false
	actor.add_child(badge_lbl)

	# Dedicated warm SpotLight aimed from high front-inside straight onto character & props
	var spot := SpotLight3D.new()
	spot.position = Vector3(0.0, 2.48, 1.05)
	spot.light_color = Color(1.0, 0.87, 0.62)
	spot.light_energy = 1.65
	spot.spot_range = 4.6
	spot.spot_angle = 52.0
	spot.spot_attenuation = 1.15
	actor.add_child(spot)
	spot.look_at_from_position(actor.to_global(spot.position), actor.to_global(pivot.position + Vector3(0, 1.15, 0)), Vector3.UP)

	# Glowing floor interaction ring inviting the player to stand & tap
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.36
	torus.outer_radius = 0.43
	ring.mesh = torus
	ring.position = Vector3(0.0, 0.06, 1.30)
	var rmat := mat_gold.duplicate() as StandardMaterial3D
	rmat.emission_enabled = true
	rmat.emission = Color.from_string(str(data.get("accent_color", "#EAB83D")), Color(0.95, 0.77, 0.27))
	rmat.emission_energy_multiplier = 0.95
	ring.material_override = rmat
	actor.add_child(ring)

	# Clickable/tappable StaticBody3D collider enveloping the character & front booth opening
	var body := StaticBody3D.new()
	body.set_meta("booth_actor", actor)
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.62
	cap.height = 2.05
	col.shape = cap
	col.position = Vector3(pivot.position.x, 1.05, pivot.position.z + 0.10)
	body.add_child(col)
	actor.add_child(body)

	actor.setup(data, char_node, pivot, ring, badge_lbl, spot)
	return actor

static func _make_arabic_label3d(txt: String, fsize: int, px_size: float, color: Color) -> Label3D:
	var lbl := Label3D.new()
	lbl.text = txt
	lbl.text_direction = TextServer.DIRECTION_RTL
	lbl.language = "ar"
	lbl.font = UIFactory.font_bold()
	lbl.font_size = fsize
	lbl.pixel_size = px_size
	lbl.modulate = color
	lbl.outline_modulate = Color(0.03, 0.06, 0.05, 0.96)
	lbl.outline_size = 7
	lbl.shaded = false
	lbl.double_sided = true
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	return lbl

static func _instantiate_glb(path: String) -> Node3D:
	if path.is_empty() or not ResourceLoader.exists(path):
		push_warning("[ModularPavilion] Model not found: " + path)
		return null
	var packed: PackedScene = load(path)
	return packed.instantiate() if packed else null

static func _safe_load_tex(path: String) -> Texture2D:
	if not path.is_empty() and ResourceLoader.exists(path):
		return load(path) as Texture2D
	return null

static func _make_solid_mat(col: Color, rough: float, metal: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col
	m.roughness = rough
	m.metallic = metal
	return m

static func _make_textured_mat(tex: Texture2D, fallback_col: Color, rough: float, metal: float, uv_scale: Vector3, triplanar: bool = false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	if tex:
		m.albedo_texture = tex
		m.uv1_scale = uv_scale
		m.uv1_triplanar = triplanar
	else:
		m.albedo_color = fallback_col
	m.roughness = rough
	m.metallic = metal
	return m

static func _add_box(parent: Node3D, node_name: String, sz: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var bm := BoxMesh.new()
	bm.size = sz
	mi.mesh = bm
	mi.position = pos
	mi.material_override = mat
	parent.add_child(mi)
	return mi
