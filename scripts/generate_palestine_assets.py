#!/usr/bin/env python3
"""
Procedural Blender 4.2+ asset pipeline for Palestine AR Go (فلسطين جو).

Generates 7 stylized heritage 3D models with embedded procedural PBR textures
and baked animations, exported as FBX (Forward: -Z, Up: Y, Scale: FBX All)
to ./UnityProject/Assets/Art/Models/.

Usage:
    blender --background --python scripts/generate_palestine_assets.py
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
import numpy as np

# Resolve repository paths relative to this script
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
MODELS_DIR = os.path.join(REPO_ROOT, "UnityProject", "Assets", "Art", "Models")
TEXTURES_DIR = os.path.join(REPO_ROOT, "UnityProject", "Assets", "Art", "Textures")
PREVIEW_DIR = os.path.join(REPO_ROOT, "blender_previews")

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(TEXTURES_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

RENDER_PREVIEWS = os.environ.get("PALESTINE_RENDER_PREVIEWS", "1") == "1"


# ---------------------------------------------------------------------------
# Procedural Texture Generation (numpy -> PNG via Blender image writer)
# ---------------------------------------------------------------------------

def _save_rgba_png(filename: str, rgba: np.ndarray) -> str:
    """Save a (H, W, 4) float32 [0..1] array as a PNG in TEXTURES_DIR."""
    path = os.path.join(TEXTURES_DIR, filename)
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name=filename, width=w, height=h, alpha=True)
    # Blender expects flat bottom-to-top RGBA floats
    flipped = np.flipud(np.clip(rgba, 0.0, 1.0)).astype(np.float32)
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return path


def generate_procedural_textures() -> dict:
    """Create rich Palestinian heritage PBR textures (512x512, compact for ASTC 6x6)."""
    paths = {}
    size = 512
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size

    # 1. Palestinian Keffiyeh (geometric black-and-white weave + border bands)
    k = np.ones((size, size, 4), dtype=np.float32)
    ivory = np.array([0.94, 0.92, 0.87, 1.0], dtype=np.float32)
    ink = np.array([0.09, 0.09, 0.10, 1.0], dtype=np.float32)
    k[:, :] = ivory
    u = xx * 18.0
    v = yy * 18.0
    diag1 = np.abs(np.sin((u + v) * math.pi))
    diag2 = np.abs(np.sin((u - v) * math.pi))
    fishnet = (diag1 < 0.16) | (diag2 < 0.16)
    # Subtle woven thread cross-grain
    weave = 0.93 + 0.07 * np.sin(xx * 256.0 * math.pi) * np.sin(yy * 256.0 * math.pi)
    k[fishnet] = ink
    # Iconic olive-leaf border bands near top/bottom edges
    border = (yy < 0.13) | (yy > 0.87) | ((yy > 0.16) & (yy < 0.19)) | ((yy > 0.81) & (yy < 0.84))
    k[border] = ink
    stripe_dots = ((yy > 0.04) & (yy < 0.09)) | ((yy > 0.91) & (yy < 0.96))
    leaf_pat = np.sin(xx * 32.0 * math.pi) * np.cos(yy * 32.0 * math.pi) > 0.25
    k[stripe_dots & leaf_pat] = ivory
    k[:, :, :3] *= weave[:, :, None]
    paths["keffiyeh"] = _save_rgba_png("tex_keffiyeh.png", k)

    # 2. Palestinian Tatreez cross-stitch embroidery (crimson, gold, cypress green on black)
    t = np.zeros((size, size, 4), dtype=np.float32)
    t[:, :] = np.array([0.07, 0.06, 0.07, 1.0], dtype=np.float32)  # Deep woven black linen
    crimson = np.array([0.76, 0.11, 0.15, 1.0], dtype=np.float32)
    gold = np.array([0.91, 0.72, 0.20, 1.0], dtype=np.float32)
    cypress = np.array([0.14, 0.42, 0.23, 1.0], dtype=np.float32)
    cream = np.array([0.94, 0.88, 0.74, 1.0], dtype=np.float32)
    # Cross-stitch grid (64x64 stitches across texture)
    gx = (xx * 64.0).astype(np.int32)
    gy = (yy * 64.0).astype(np.int32)
    fx = (xx * 64.0) - gx
    fy = (yy * 64.0) - gy
    # X-shaped stitch shading per cell
    stitch_mask = (np.abs(fx - fy) < 0.26) | (np.abs(fx - (1.0 - fy)) < 0.26)
    # Repeating 8-pointed star / diamond ("moon of Ramallah" inspired) motif
    mx = np.abs((gx % 16) - 7.5)
    my = np.abs((gy % 16) - 7.5)
    diamond_outer = (mx + my >= 4.0) & (mx + my <= 6.2)
    diamond_mid = (mx + my >= 2.0) & (mx + my < 3.5)
    diamond_core = (mx <= 1.2) & (my <= 1.2)
    # Vertical embroidered bands (like thobe chest/side panels)
    band_col = (gx % 32 >= 2) & (gx % 32 <= 29)
    side_trim = (gx % 32 == 1) | (gx % 32 == 30)
    cypress_band = (gy % 16 == 0) & (gx % 4 < 2)
    color_grid = np.zeros_like(t)
    color_grid[:] = t
    color_grid[band_col & diamond_outer] = crimson
    color_grid[band_col & diamond_mid] = gold
    color_grid[band_col & diamond_core] = cream
    color_grid[band_col & cypress_band] = cypress
    color_grid[side_trim] = gold
    # Apply stitch texture only on colored motifs; linen weave on black
    colored = np.any(color_grid[:, :, :3] > 0.12, axis=2)
    linen_weave = 0.85 + 0.15 * np.sin(xx * 180.0 * math.pi) * np.sin(yy * 180.0 * math.pi)
    t[:, :, :3] *= linen_weave[:, :, None]
    t[colored & stitch_mask] = color_grid[colored & stitch_mask]
    t[colored & ~stitch_mask] = color_grid[colored & ~stitch_mask] * 0.45
    t[:, :, 3] = 1.0
    paths["tatreez"] = _save_rgba_png("tex_tatreez.png", t)

    # 3. Dome of the Rock Quds Ceramic Tile Mosaic (cobalt, turquoise, gold, ivory)
    q = np.zeros((size, size, 4), dtype=np.float32)
    cobalt = np.array([0.08, 0.22, 0.48, 1.0], dtype=np.float32)
    turquoise = np.array([0.09, 0.56, 0.58, 1.0], dtype=np.float32)
    tile_gold = np.array([0.90, 0.72, 0.24, 1.0], dtype=np.float32)
    marble = np.array([0.92, 0.89, 0.81, 1.0], dtype=np.float32)
    q[:, :] = cobalt
    tx = (xx * 16.0) % 1.0 - 0.5
    ty = (yy * 16.0) % 1.0 - 0.5
    r = np.sqrt(tx * tx + ty * ty)
    ang = np.arctan2(ty, tx)
    star8 = np.abs(np.cos(ang * 4.0)) * 0.24 + 0.18
    q[r < star8] = turquoise
    q[r < 0.16] = tile_gold
    q[r < 0.08] = marble
    # Upper calligraphic gold band & bottom marble dado
    band_top = (yy > 0.08) & (yy < 0.22)
    q[band_top] = np.array([0.05, 0.15, 0.34, 1.0], dtype=np.float32)
    script_wave = band_top & (np.abs(np.sin(xx * 28.0 * math.pi + np.sin(yy * 40.0) * 1.4)) < 0.28) & (yy > 0.11) & (yy < 0.19)
    q[script_wave] = tile_gold
    gold_rule = ((yy > 0.065) & (yy <= 0.08)) | ((yy >= 0.22) & (yy < 0.235)) | ((yy > 0.56) & (yy < 0.58))
    q[gold_rule] = tile_gold
    # Lower veined Jerusalem marble section
    dado = yy >= 0.58
    vein = 0.88 + 0.12 * np.sin((xx * 9.0 + yy * 5.0 + np.sin(xx * 14.0) * 0.4) * math.pi)
    q[dado] = marble
    q[dado, :3] *= vein[dado, None]
    # Grout lines
    grout = (np.abs(tx) > 0.47) | (np.abs(ty) > 0.47)
    q[~dado & grout, :3] *= 0.65
    q[:, :, 3] = 1.0
    paths["aqsa_tile"] = _save_rgba_png("tex_aqsa_tile.png", q)

    # 4. Jerusalem Limestone (warm creamy-gold ashlar blocks)
    st = np.zeros((size, size, 4), dtype=np.float32)
    base_stone = np.array([0.89, 0.82, 0.68, 1.0], dtype=np.float32)
    st[:, :] = base_stone
    row_idx = (yy * 8.0).astype(np.int32)
    col_shift = (row_idx % 2) * 0.5
    bx = (xx * 4.0 + col_shift) % 1.0
    by = (yy * 8.0) % 1.0
    block_var = 0.92 + 0.08 * np.sin(row_idx * 3.7 + ((xx * 4.0 + col_shift).astype(np.int32)) * 7.1)
    grain = 0.96 + 0.04 * np.sin(xx * 95.0) * np.cos(yy * 73.0)
    st[:, :, :3] *= (block_var * grain)[:, :, None]
    mortar = (bx < 0.03) | (by < 0.05)
    st[mortar, :3] = np.array([0.62, 0.56, 0.46], dtype=np.float32)
    st[:, :, 3] = 1.0
    paths["limestone"] = _save_rgba_png("tex_limestone.png", st)

    # 5. Olive bark (warm gray-brown gnarled ridges)
    bk = np.zeros((size, size, 4), dtype=np.float32)
    warp = 0.08 * np.sin(yy * 14.0 * math.pi + np.sin(xx * 8.0 * math.pi))
    ridge = 0.5 + 0.5 * np.sin((xx * 22.0 + warp * 8.0) * math.pi)
    detail = 0.5 + 0.5 * np.sin(yy * 40.0 + xx * 30.0)
    dark_bark = np.array([0.23, 0.18, 0.13, 1.0], dtype=np.float32)
    light_bark = np.array([0.44, 0.37, 0.28, 1.0], dtype=np.float32)
    f = (ridge * 0.72 + detail * 0.28)[:, :, None]
    bk[:, :, :3] = dark_bark[:3] * (1.0 - f) + light_bark[:3] * f
    bk[:, :, 3] = 1.0
    paths["olive_bark"] = _save_rgba_png("tex_olive_bark.png", bk)

    # 6. Historical parchment / scroll map texture
    pm = np.zeros((size, size, 4), dtype=np.float32)
    warm_p = np.array([0.92, 0.84, 0.65, 1.0], dtype=np.float32)
    edge_p = np.array([0.74, 0.61, 0.39, 1.0], dtype=np.float32)
    dist_e = np.maximum(np.abs(xx - 0.5), np.abs(yy - 0.5)) * 2.0
    blend = np.clip((dist_e - 0.55) / 0.45, 0.0, 1.0)[:, :, None]
    pm[:, :, :3] = warm_p[:3] * (1.0 - blend) + edge_p[:3] * blend
    # Ink lines simulating calligraphy / coastal map contours
    line_rows = ((yy * 18.0) % 1.0 < 0.14) & (yy > 0.16) & (yy < 0.84) & (xx > 0.14) & (xx < 0.86)
    line_break = np.sin(xx * 26.0 + yy * 50.0) > -0.35
    pm[line_rows & line_break, :3] = np.array([0.28, 0.19, 0.11], dtype=np.float32)
    # Compass rose ring
    rc = np.sqrt((xx - 0.72) ** 2 + (yy - 0.30) ** 2)
    pm[(rc > 0.08) & (rc < 0.10), :3] = np.array([0.68, 0.18, 0.14], dtype=np.float32)
    pm[:, :, 3] = 1.0
    paths["parchment"] = _save_rgba_png("tex_parchment.png", pm)

    # 7. Sadiri embroidered waistcoat trim (olive/burgundy with gold braid)
    sd = np.zeros((size, size, 4), dtype=np.float32)
    burgundy = np.array([0.46, 0.09, 0.12, 1.0], dtype=np.float32)
    sd[:, :] = burgundy
    trim_g = ((xx < 0.08) | (xx > 0.92) | (yy < 0.08) | (yy > 0.92))
    scroll = np.abs(np.sin(xx * 16.0 * math.pi) * np.cos(yy * 16.0 * math.pi)) > 0.72
    sd[trim_g | scroll] = gold
    sd[:, :, 3] = 1.0
    paths["sadiri"] = _save_rgba_png("tex_sadiri.png", sd)

    # 8. Stylized Palestinian Map Ground Tile (subtle olive-ivory heritage grid)
    mp = np.zeros((size, size, 4), dtype=np.float32)
    mp[:, :] = np.array([0.14, 0.22, 0.16, 1.0], dtype=np.float32)
    gline = ((xx * 8.0) % 1.0 < 0.03) | ((yy * 8.0) % 1.0 < 0.03)
    mp[gline] = np.array([0.78, 0.65, 0.28, 1.0], dtype=np.float32)
    mp[:, :, 3] = 1.0
    paths["heritage_grid"] = _save_rgba_png("tex_heritage_grid.png", mp)

    return paths


# ---------------------------------------------------------------------------
# Material & Geometry Utilities (Blender 4.2 Principled BSDF)
# ---------------------------------------------------------------------------

def make_mat(name, color=(0.8, 0.8, 0.8, 1.0), metallic=0.0, roughness=0.55,
             emission=None, emission_strength=0.0, image_path=None):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if image_path and os.path.exists(image_path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(image_path, check_existing=True)
        img.pack()
        tex.image = img
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth(obj):
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True


def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_box_uv(obj, scale=1.0):
    """Generate clean cubic/box UV projection so embedded textures map cleanly without stretching."""
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co * scale
            if az >= ax and az >= ay:
                loop[uv_layer].uv = (co.x + 0.5, co.y + 0.5)
            elif ax >= ay and ax >= az:
                loop[uv_layer].uv = (co.y + 0.5, co.z + 0.5)
            else:
                loop[uv_layer].uv = (co.x + 0.5, co.z + 0.5)
    bm.to_mesh(mesh)
    bm.free()


def make_cylinder(name, radius_bottom, radius_top, depth, verts=16, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, uv_scale=1.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=verts,
        radius1=radius_bottom, radius2=radius_top, depth=depth
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    set_smooth(obj)
    add_box_uv(obj, uv_scale)
    if mat:
        assign_mat(obj, mat)
    return obj


def make_sphere(name, radius, segs=16, rings=12, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, uv_scale=1.5):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    set_smooth(obj)
    add_box_uv(obj, uv_scale)
    if mat:
        assign_mat(obj, mat)
    return obj


def make_cube(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.0, uv_scale=1.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    set_smooth(obj)
    add_box_uv(obj, uv_scale)
    if mat:
        assign_mat(obj, mat)
    return obj


def make_torus(name, major_r=0.2, minor_r=0.03, major_seg=24, minor_seg=10, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts_ring = []
    for i in range(major_seg):
        theta = (2.0 * math.pi * i) / major_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(minor_seg):
            phi = (2.0 * math.pi * j) / minor_seg
            cp, sp = math.cos(phi), math.sin(phi)
            r = major_r + minor_r * cp
            ring.append(bm.verts.new((r * ct, r * st, minor_r * sp)))
        verts_ring.append(ring)
    for i in range(major_seg):
        ni = (i + 1) % major_seg
        for j in range(minor_seg):
            nj = (j + 1) % minor_seg
            bm.faces.new((verts_ring[i][j], verts_ring[ni][j], verts_ring[ni][nj], verts_ring[i][nj]))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    set_smooth(obj)
    add_box_uv(obj, 2.0)
    if mat:
        assign_mat(obj, mat)
    return obj


def parent_to_bone(mesh_obj, arm_obj, bone_name):
    """Bind a rigid mesh object cleanly to an armature bone via vertex-group skinning.
    Preserves exact authored world coordinates in both Blender and Unity FBX import.
    """
    mesh_obj.parent = arm_obj
    vg = mesh_obj.vertex_groups.get(bone_name)
    if vg is None:
        vg = mesh_obj.vertex_groups.new(name=bone_name)
    indices = [v.index for v in mesh_obj.data.vertices]
    if indices:
        vg.add(indices, 1.0, "REPLACE")
    mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True


def create_humanoid_armature(name: str):
    """Create a clean, lightweight stylized humanoid rig for Idle & Greeting actions."""
    arm_data = bpy.data.armatures.new(name + "_Armature")
    arm_obj = bpy.data.objects.new(name + "_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_b(bname, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
        return b

    add_b("Root", (0, 0, 0), (0, 0, 0.15))
    add_b("Hips", (0, 0, 0.78), (0, 0, 0.96), "Root")
    add_b("Spine", (0, 0, 0.96), (0, 0, 1.32), "Hips")
    add_b("Head", (0, 0, 1.36), (0, 0, 1.66), "Spine")
    add_b("ArmL", (0.24, 0, 1.28), (0.31, -0.06, 0.92), "Spine")
    add_b("ArmR", (-0.24, 0, 1.28), (-0.31, -0.06, 0.92), "Spine")
    add_b("Prop", (0.0, -0.35, 1.15), (0.0, -0.35, 1.30), "Root")

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _kf_bone_rot(arm_obj, bone_name, frame, rx=0.0, ry=0.0, rz=0.0):
    pb = arm_obj.pose.bones[bone_name]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def _kf_bone_loc(arm_obj, bone_name, frame, x=0.0, y=0.0, z=0.0):
    pb = arm_obj.pose.bones[bone_name]
    pb.location = (x, y, z)
    pb.keyframe_insert(data_path="location", frame=frame)


def add_character_actions(arm_obj, prefix: str, greeting_arm_r=True, greeting_arm_l=True):
    """Author Idle_Breathing and Greeting_Celebration looping/celebration actions."""
    arm_obj.animation_data_create()

    # 1. Idle_Breathing (frames 1..61, 30fps = 2.0s smooth loop)
    act_idle = bpy.data.actions.new(name=f"{prefix}_Idle_Breathing")
    act_idle.use_fake_user = True
    arm_obj.animation_data.action = act_idle
    for f, t in [(1, 0.0), (16, 0.25), (31, 0.5), (46, 0.75), (61, 1.0)]:
        s = math.sin(t * 2.0 * math.pi)
        c = math.cos(t * 2.0 * math.pi)
        _kf_bone_loc(arm_obj, "Hips", f, 0.0, 0.0, 0.015 * s)
        _kf_bone_rot(arm_obj, "Spine", f, 2.2 * s, 0.0, 1.5 * c)
        _kf_bone_rot(arm_obj, "Head", f, -1.8 * s, 4.0 * c, 0.0)
        _kf_bone_rot(arm_obj, "ArmL", f, 3.0 * s, 0.0, -2.5 * s)
        _kf_bone_rot(arm_obj, "ArmR", f, -3.0 * s, 0.0, 2.5 * s)
        _kf_bone_loc(arm_obj, "Prop", f, 0.0, 0.0, 0.04 * s)

    # 2. Greeting_Celebration (frames 1..61, warm salute/raise & nod)
    act_greet = bpy.data.actions.new(name=f"{prefix}_Greeting_Celebration")
    act_greet.use_fake_user = True
    arm_obj.animation_data.action = act_greet
    for f, lift, bow, sway in [(1, 0.0, 0.0, 0.0), (15, 0.85, -8.0, 0.04), (30, 1.0, 6.0, 0.07), (45, 0.65, -4.0, 0.03), (61, 0.0, 0.0, 0.0)]:
        _kf_bone_loc(arm_obj, "Hips", f, 0.0, 0.0, sway)
        _kf_bone_rot(arm_obj, "Spine", f, bow * 0.7, 0.0, 0.0)
        _kf_bone_rot(arm_obj, "Head", f, bow, 8.0 * lift, 0.0)
        if greeting_arm_r:
            _kf_bone_rot(arm_obj, "ArmR", f, -42.0 * lift, 0.0, -18.0 * lift)
        if greeting_arm_l:
            _kf_bone_rot(arm_obj, "ArmL", f, -34.0 * lift, 0.0, 14.0 * lift)
        _kf_bone_loc(arm_obj, "Prop", f, 0.0, 0.0, 0.14 * lift)

    # Push both actions onto NLA tracks so Unity FBX importer reliably picks up both clips
    for act in (act_idle, act_greet):
        track = arm_obj.animation_data.nla_tracks.new()
        track.name = act.name
        strip = track.strips.new(act.name, 1, act)
        strip.action_frame_start = 1
        strip.action_frame_end = 61
    arm_obj.animation_data.action = act_idle


def add_float_rotate_action(obj, prefix: str, float_amp=0.14, frames=121):
    """Add continuous graceful Floating & Gentle Rotation animation to a landmark/token."""
    obj.animation_data_create()
    act = bpy.data.actions.new(name=f"{prefix}_Float_Rotate")
    act.use_fake_user = True
    obj.animation_data.action = act
    base_z = obj.location.z
    obj.rotation_mode = "XYZ"
    steps = 9
    for i in range(steps):
        frac = i / (steps - 1)
        f = int(1 + frac * (frames - 1))
        obj.location.z = base_z + float_amp * math.sin(frac * 2.0 * math.pi)
        obj.rotation_euler = (0.0, 0.0, frac * 2.0 * math.pi)
        obj.keyframe_insert(data_path="location", frame=f)
        obj.keyframe_insert(data_path="rotation_euler", frame=f)
    # Make rotation interpolation linear for seamless loop
    if act.fcurves:
        for fc in act.fcurves:
            if fc.data_path == "rotation_euler":
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"


def build_base_humanoid(arm_obj, skin_mat, robe_mat, belt_mat, shoe_mat, beard_mat=None, female=False):
    """Build cohesive stylized Palestinian humanoid proportions attached to armature."""
    # Decorative circular heritage stone pedestal disc under feet (gives clean grounded silhouette)
    ped_mat = make_mat("Mat_PedestalStone", (0.86, 0.79, 0.66, 1.0), roughness=0.72)
    ped_gold = make_mat("Mat_PedestalGold", (0.88, 0.68, 0.22, 1.0), metallic=0.82, roughness=0.28)
    ped = make_cylinder("Pedestal", 0.42, 0.40, 0.06, 20, loc=(0, 0, 0.03), mat=ped_mat)
    rim = make_torus("PedestalRim", 0.41, 0.015, 24, 8, loc=(0, 0, 0.055), mat=ped_gold)
    parent_to_bone(ped, arm_obj, "Root")
    parent_to_bone(rim, arm_obj, "Root")

    # Feet / shoes
    for sx, lbl in [(-0.11, "L"), (0.11, "R")]:
        shoe = make_sphere(f"Shoe_{lbl}", 0.085, scale=(0.95, 1.45, 0.6), loc=(sx, -0.04, 0.09), mat=shoe_mat)
        parent_to_bone(shoe, arm_obj, "Root")

    # Lower robe / thobe skirt (flared heritage silhouette)
    skirt_r_top = 0.20 if not female else 0.19
    skirt_r_bot = 0.30 if not female else 0.36
    skirt = make_cylinder("ThobeSkirt", skirt_r_bot, skirt_r_top, 0.78, 20, loc=(0, 0, 0.47), mat=robe_mat, uv_scale=1.1)
    parent_to_bone(skirt, arm_obj, "Hips")

    # Waist sash / belt
    belt = make_torus("SashBelt", 0.20, 0.035, 20, 10, loc=(0, 0, 0.87), mat=belt_mat)
    parent_to_bone(belt, arm_obj, "Hips")

    # Upper torso
    torso_r_top = 0.21 if not female else 0.18
    torso = make_cylinder("Torso", 0.19, torso_r_top, 0.44, 18, loc=(0, 0, 1.09), mat=robe_mat, uv_scale=1.1)
    parent_to_bone(torso, arm_obj, "Spine")

    # Neck & Head
    neck = make_cylinder("Neck", 0.065, 0.060, 0.12, 12, loc=(0, 0, 1.33), mat=skin_mat)
    head = make_sphere("HeadMesh", 0.145, 20, 16, scale=(0.95, 0.98, 1.08), loc=(0, -0.01, 1.49), mat=skin_mat)
    parent_to_bone(neck, arm_obj, "Head")
    parent_to_bone(head, arm_obj, "Head")

    # Stylized expressive eyes
    eye_mat = make_mat("Mat_EyeDark", (0.08, 0.06, 0.05, 1.0), roughness=0.2)
    for ex, lbl in [(-0.05, "L"), (0.05, "R")]:
        eye = make_sphere(f"Eye_{lbl}", 0.018, 10, 8, loc=(ex, -0.135, 1.505), mat=eye_mat)
        parent_to_bone(eye, arm_obj, "Head")

    if beard_mat is not None:
        beard = make_sphere("Beard", 0.10, 14, 10, scale=(0.95, 0.65, 0.72), loc=(0, -0.08, 1.39), mat=beard_mat)
        must = make_cube("Mustache", (0.11, 0.04, 0.025), loc=(0, -0.145, 1.445), mat=beard_mat, bevel=0.01)
        parent_to_bone(beard, arm_obj, "Head")
        parent_to_bone(must, arm_obj, "Head")

    # Arms & hands
    for sx, bone, lbl in [(0.26, "ArmL", "L"), (-0.26, "ArmR", "R")]:
        sleeve = make_cylinder(f"Sleeve_{lbl}", 0.068, 0.056, 0.36, 14,
                               loc=(sx, -0.03, 1.11), rot=(math.radians(14), 0, math.radians(-10 if sx > 0 else 10)),
                               mat=robe_mat, uv_scale=1.2)
        hand = make_sphere(f"Hand_{lbl}", 0.052, 12, 10, loc=(sx * 1.18, -0.08, 0.93), mat=skin_mat)
        parent_to_bone(sleeve, arm_obj, bone)
        parent_to_bone(hand, arm_obj, bone)


def render_preview(name: str, dist=3.2, height=1.25):
    """Render a quick warm-lit 512x512 verification PNG via Workbench/Cycles CPU."""
    if not RENDER_PREVIEWS:
        return
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 384
    scene.render.resolution_y = 384
    scene.render.image_settings.file_format = "PNG"

    # Set warm golden background
    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.19, 0.16, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    # Add warm key + cool fill lights
    key_data = bpy.data.lights.new("KeyLight", "AREA")
    key_data.energy = 140
    key_data.color = (1.0, 0.92, 0.78)
    key = bpy.data.objects.new("KeyLight", key_data)
    scene.collection.objects.link(key)
    key.location = (2.4, -2.6, 3.0)
    key.rotation_euler = (math.radians(52), 0, math.radians(40))

    fill_data = bpy.data.lights.new("FillLight", "AREA")
    fill_data.energy = 55
    fill_data.color = (0.76, 0.88, 1.0)
    fill = bpy.data.objects.new("FillLight", fill_data)
    scene.collection.objects.link(fill)
    fill.location = (-2.6, -1.8, 1.8)
    fill.rotation_euler = (math.radians(65), 0, math.radians(-50))

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (dist * 0.45, -dist, height)
    direction = Vector((0.0, 0.0, height * 0.72)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    scene.render.filepath = os.path.join(PREVIEW_DIR, f"{name}.png")
    try:
        bpy.ops.render.render(write_still=True)
    except Exception as exc:
        print(f"[WARN] Preview render skipped for {name}: {exc}")


def export_fbx(name: str):
    """Select only mesh/armature objects and export clean FBX per Palestine AR Go spec."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type in ("MESH", "ARMATURE"):
            obj.select_set(True)
    out_path = os.path.join(MODELS_DIR, f"{name}.fbx")
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        axis_forward="-Z",
        axis_up="Y",
        apply_scale_options="FBX_SCALE_ALL",
        bake_space_transform=False,
        bake_anim=True,
        bake_anim_use_all_actions=True,
        bake_anim_use_nla_strips=True,
        bake_anim_force_startend_keying=True,
        bake_anim_simplify_factor=0.5,
        add_leaf_bones=False,
        path_mode="COPY",
        embed_textures=True,
        use_mesh_modifiers=True,
    )
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"[OK] Exported {out_path} ({size_kb:.1f} KB)")


# ---------------------------------------------------------------------------
# 7 Heritage Model Builders
# ---------------------------------------------------------------------------

def build_hakawati(tex):
    clear_scene()
    arm = create_humanoid_armature("Hakawati")
    skin = make_mat("Mat_SkinWarm", (0.76, 0.56, 0.42, 1.0), roughness=0.58)
    robe = make_mat("Mat_ThobeOliveIvory", (0.86, 0.80, 0.67, 1.0), roughness=0.78)
    sadiri = make_mat("Mat_Sadiri", image_path=tex["sadiri"], roughness=0.68)
    belt = make_mat("Mat_GoldSilk", (0.82, 0.58, 0.16, 1.0), metallic=0.25, roughness=0.42)
    shoe = make_mat("Mat_LeatherDark", (0.24, 0.13, 0.08, 1.0), roughness=0.52)
    beard = make_mat("Mat_SilverBeard", (0.72, 0.71, 0.69, 1.0), roughness=0.8)
    tarboosh_mat = make_mat("Mat_TarbooshRed", (0.64, 0.08, 0.11, 1.0), roughness=0.72)
    gold_mat = make_mat("Mat_BookGold", (0.94, 0.74, 0.22, 1.0), metallic=0.85, roughness=0.24)
    wood_mat = make_mat("Mat_StaffWood", (0.36, 0.21, 0.10, 1.0), roughness=0.65)
    page_mat = make_mat("Mat_Parchment", image_path=tex["parchment"], roughness=0.82)

    build_base_humanoid(arm, skin, robe, belt, shoe, beard_mat=beard)

    # Embroidered Sadiri waistcoat over upper torso
    vest = make_cylinder("SadiriVest", 0.205, 0.225, 0.34, 18, loc=(0, -0.01, 1.11), mat=sadiri, uv_scale=1.6)
    parent_to_bone(vest, arm, "Spine")

    # Classic Red Tarboosh (Fez) + dark silk tassel
    fez = make_cylinder("Tarboosh", 0.135, 0.118, 0.16, 18, loc=(0, -0.01, 1.66), mat=tarboosh_mat)
    tassel = make_cylinder("TarbooshTassel", 0.016, 0.008, 0.12, 8, loc=(0.09, -0.02, 1.65), rot=(0, math.radians(-22), 0), mat=shoe)
    parent_to_bone(fez, arm, "Head")
    parent_to_bone(tassel, arm, "Head")

    # Golden Book of Stories in left hand
    book_cover = make_cube("StoryBookCover", (0.24, 0.30, 0.05), loc=(0.30, -0.22, 1.03), rot=(math.radians(-28), math.radians(-12), math.radians(-16)), mat=gold_mat, bevel=0.008)
    book_pages = make_cube("StoryBookPages", (0.21, 0.27, 0.036), loc=(0.30, -0.225, 1.042), rot=(math.radians(-28), math.radians(-12), math.radians(-16)), mat=page_mat)
    parent_to_bone(book_cover, arm, "ArmL")
    parent_to_bone(book_pages, arm, "ArmL")

    # Carved Wooden Walking Staff in right hand with golden knob
    staff = make_cylinder("HakawatiStaff", 0.020, 0.024, 1.48, 12, loc=(-0.34, -0.14, 0.78), rot=(math.radians(8), 0, math.radians(-4)), mat=wood_mat)
    knob = make_sphere("StaffKnob", 0.042, 12, 10, loc=(-0.39, -0.24, 1.50), mat=gold_mat)
    parent_to_bone(staff, arm, "ArmR")
    parent_to_bone(knob, arm, "ArmR")

    add_character_actions(arm, "Hakawati")
    render_preview("Hakawati", dist=2.8, height=1.15)
    export_fbx("Hakawati")


def build_farmer_olive(tex):
    clear_scene()
    arm = create_humanoid_armature("Farmer_Olive")
    skin = make_mat("Mat_SkinOlive", (0.72, 0.52, 0.38, 1.0), roughness=0.58)
    abaya = make_mat("Mat_FarmerAbaya", (0.23, 0.29, 0.20, 1.0), roughness=0.80)
    keff_mat = make_mat("Mat_Keffiyeh", image_path=tex["keffiyeh"], roughness=0.82)
    belt = make_mat("Mat_LeatherBelt", (0.35, 0.21, 0.11, 1.0), roughness=0.55)
    shoe = make_mat("Mat_LeatherDark", (0.24, 0.13, 0.08, 1.0), roughness=0.52)
    beard = make_mat("Mat_BeardBrown", (0.18, 0.13, 0.10, 1.0), roughness=0.8)
    agal_mat = make_mat("Mat_AgalBlack", (0.06, 0.06, 0.07, 1.0), roughness=0.65)
    bark_mat = make_mat("Mat_OliveBark", image_path=tex["olive_bark"], roughness=0.90)
    leaf_mat = make_mat("Mat_OliveLeaf", (0.36, 0.49, 0.34, 1.0), roughness=0.65)
    leaf_silver = make_mat("Mat_OliveLeafSilver", (0.55, 0.65, 0.52, 1.0), roughness=0.55)
    olive_fruit = make_mat("Mat_OliveFruit", (0.18, 0.26, 0.12, 1.0), roughness=0.35)

    build_base_humanoid(arm, skin, abaya, belt, shoe, beard_mat=beard)

    # Palestinian Keffiyeh drape on head + shoulders + black Agal cord
    keff_cap = make_sphere("KeffiyehHead", 0.165, 18, 14, scale=(1.05, 1.08, 1.0), loc=(0, 0.02, 1.54), mat=keff_mat, uv_scale=1.8)
    keff_drape = make_cylinder("KeffiyehDrape", 0.25, 0.16, 0.34, 16, loc=(0, 0.06, 1.38), rot=(math.radians(-10), 0, 0), mat=keff_mat, uv_scale=1.8)
    agal = make_torus("AgalRing", 0.145, 0.024, 22, 10, loc=(0, -0.01, 1.62), rot=(math.radians(8), 0, 0), mat=agal_mat)
    sc_l = make_cube("KeffiyehShawlL", (0.11, 0.06, 0.42), loc=(0.14, -0.17, 1.15), rot=(math.radians(10), 0, math.radians(-10)), mat=keff_mat, bevel=0.015, uv_scale=2.2)
    sc_r = make_cube("KeffiyehShawlR", (0.11, 0.06, 0.42), loc=(-0.14, -0.17, 1.15), rot=(math.radians(10), 0, math.radians(10)), mat=keff_mat, bevel=0.015, uv_scale=2.2)
    for o in (keff_cap, keff_drape, agal):
        parent_to_bone(o, arm, "Head")
    parent_to_bone(sc_l, arm, "Spine")
    parent_to_bone(sc_r, arm, "Spine")

    # Ancient Gnarled Olive Tree beside the farmer (attached to Root for grounded scale)
    trunk1 = make_cylinder("OliveTrunkBase", 0.17, 0.11, 0.65, 12, loc=(0.68, 0.10, 0.32), rot=(math.radians(6), math.radians(12), 0), mat=bark_mat, uv_scale=1.6)
    trunk2 = make_cylinder("OliveTrunkUpper", 0.11, 0.075, 0.60, 10, loc=(0.75, 0.08, 0.85), rot=(math.radians(-8), math.radians(-10), 0), mat=bark_mat, uv_scale=1.6)
    branch1 = make_cylinder("OliveBranch1", 0.065, 0.035, 0.55, 8, loc=(0.56, 0.05, 1.18), rot=(math.radians(10), math.radians(-38), 0), mat=bark_mat)
    branch2 = make_cylinder("OliveBranch2", 0.06, 0.03, 0.52, 8, loc=(0.94, 0.12, 1.22), rot=(math.radians(-12), math.radians(36), 0), mat=bark_mat)
    for r_i, ang in enumerate([0, 72, 144, 216, 288]):
        rad = math.radians(ang)
        rt = make_cylinder(f"Root_{r_i}", 0.05, 0.025, 0.30, 8,
                           loc=(0.68 + math.cos(rad) * 0.16, 0.10 + math.sin(rad) * 0.16, 0.06),
                           rot=(math.sin(rad) * 1.15, -math.cos(rad) * 1.15, 0), mat=bark_mat)
        parent_to_bone(rt, arm, "Root")

    # Silver-green olive foliage clusters + small olives
    clusters = [
        (0.75, 0.08, 1.56, 0.34, leaf_mat),
        (0.48, 0.04, 1.38, 0.25, leaf_silver),
        (1.02, 0.14, 1.42, 0.27, leaf_silver),
        (0.72, 0.26, 1.46, 0.24, leaf_mat),
        (0.78, -0.10, 1.44, 0.23, leaf_mat),
    ]
    for idx, (cx, cy, cz, cr, lmat) in enumerate(clusters):
        fol = make_sphere(f"OliveCanopy_{idx}", cr, 14, 10, scale=(1.18, 1.0, 0.72), loc=(cx, cy, cz), mat=lmat)
        parent_to_bone(fol, arm, "Root")
        # Couple olives hanging beneath canopy
        for oi in range(2):
            ol = make_sphere(f"Olive_{idx}_{oi}", 0.028, 8, 6, scale=(0.85, 0.85, 1.25),
                             loc=(cx + (oi * 0.14 - 0.07), cy - 0.12, cz - cr * 0.55), mat=olive_fruit)
            parent_to_bone(ol, arm, "Root")

    for o in (trunk1, trunk2, branch1, branch2):
        parent_to_bone(o, arm, "Root")

    # Ground patch extending under farmer & tree
    soil = make_cylinder("GroundPatch", 0.92, 0.86, 0.05, 24, loc=(0.35, 0.05, 0.025), mat=make_mat("Mat_Soil", (0.58, 0.49, 0.36, 1.0), roughness=0.92))
    parent_to_bone(soil, arm, "Root")

    add_character_actions(arm, "Farmer_Olive")
    render_preview("Farmer_Olive", dist=3.4, height=1.2)
    export_fbx("Farmer_Olive")


def build_poet_adib(tex):
    clear_scene()
    arm = create_humanoid_armature("Poet_Adib")
    skin = make_mat("Mat_SkinWarm", (0.78, 0.58, 0.44, 1.0), roughness=0.55)
    coat = make_mat("Mat_PoetCoat", (0.14, 0.18, 0.28, 1.0), roughness=0.68)
    scarf = make_mat("Mat_PoetScarf", (0.91, 0.87, 0.79, 1.0), roughness=0.72)
    shoe = make_mat("Mat_ShoeBlack", (0.09, 0.09, 0.10, 1.0), roughness=0.40)
    hair = make_mat("Mat_HairDark", (0.11, 0.09, 0.08, 1.0), roughness=0.72)
    gold = make_mat("Mat_QuillGold", (0.92, 0.76, 0.28, 1.0), metallic=0.82, roughness=0.25)
    page_mat = make_mat("Mat_PoemPage", image_path=tex["parchment"], roughness=0.80)
    cover = make_mat("Mat_BookCrimson", (0.52, 0.10, 0.13, 1.0), roughness=0.55)

    build_base_humanoid(arm, skin, coat, scarf, shoe, beard_mat=None)

    # Classic styled hair & refined scarf wrap
    hair_cap = make_sphere("PoetHair", 0.156, 18, 12, scale=(1.02, 1.06, 0.82), loc=(0, 0.02, 1.56), mat=hair)
    scarf_wrap = make_torus("NeckScarf", 0.125, 0.045, 20, 10, loc=(0, -0.02, 1.32), mat=scarf)
    scarf_tail = make_cube("ScarfTail", (0.08, 0.03, 0.36), loc=(0.08, -0.17, 1.15), rot=(math.radians(8), 0, math.radians(-8)), mat=scarf, bevel=0.01)
    parent_to_bone(hair_cap, arm, "Head")
    parent_to_bone(scarf_wrap, arm, "Spine")
    parent_to_bone(scarf_tail, arm, "Spine")

    # Open notebook of poems in left hand
    l_page = make_cube("DiwanLeft", (0.14, 0.22, 0.02), loc=(0.24, -0.24, 1.03), rot=(math.radians(-30), math.radians(-18), math.radians(-12)), mat=page_mat)
    r_page = make_cube("DiwanRight", (0.14, 0.22, 0.02), loc=(0.36, -0.22, 1.05), rot=(math.radians(-30), math.radians(18), math.radians(-12)), mat=page_mat)
    spine_bk = make_cube("DiwanCover", (0.29, 0.24, 0.018), loc=(0.30, -0.23, 1.02), rot=(math.radians(-30), 0, math.radians(-12)), mat=cover)
    for o in (l_page, r_page, spine_bk):
        parent_to_bone(o, arm, "ArmL")

    # Feather quill pen in right hand
    quill_shaft = make_cylinder("QuillShaft", 0.008, 0.005, 0.28, 8, loc=(-0.31, -0.19, 1.08), rot=(math.radians(-42), math.radians(16), math.radians(18)), mat=gold)
    quill_plume = make_sphere("QuillPlume", 0.045, 10, 8, scale=(0.35, 1.65, 0.72), loc=(-0.34, -0.28, 1.19), rot=(math.radians(-42), 0, math.radians(18)), mat=scarf)
    parent_to_bone(quill_shaft, arm, "ArmR")
    parent_to_bone(quill_plume, arm, "ArmR")

    # Symbolic floating poem sheets orbiting softly (animated via Prop bone!)
    sheet_specs = [
        (0.45, -0.15, 1.38, 16, 28, 22),
        (-0.42, -0.12, 1.48, -22, 14, -30),
        (0.18, -0.35, 1.62, 28, -18, 12),
        (-0.15, 0.28, 1.56, -15, -26, 40),
    ]
    for i, (px, py, pz, rx, ry, rz) in enumerate(sheet_specs):
        sh = make_cube(f"FloatingPoem_{i}", (0.14, 0.19, 0.006), loc=(px, py, pz),
                       rot=(math.radians(rx), math.radians(ry), math.radians(rz)), mat=page_mat)
        parent_to_bone(sh, arm, "Prop")

    add_character_actions(arm, "Poet_Adib")
    render_preview("Poet_Adib", dist=2.8, height=1.2)
    export_fbx("Poet_Adib")


def build_artist_tatreez(tex):
    clear_scene()
    arm = create_humanoid_armature("Artist_Tatreez")
    skin = make_mat("Mat_SkinWarm", (0.79, 0.59, 0.46, 1.0), roughness=0.56)
    thobe = make_mat("Mat_PalestinianThobe", image_path=tex["tatreez"], roughness=0.78)
    belt = make_mat("Mat_CrimsonBelt", (0.74, 0.12, 0.16, 1.0), roughness=0.65)
    shawl = make_mat("Mat_ShashWhite", (0.95, 0.92, 0.86, 1.0), roughness=0.76)
    shoe = make_mat("Mat_LeatherBrown", (0.30, 0.16, 0.10, 1.0), roughness=0.52)
    wood_hoop = make_mat("Mat_HoopWood", (0.62, 0.41, 0.22, 1.0), roughness=0.52)
    hoop_fabric = make_mat("Mat_HoopTatreez", image_path=tex["tatreez"], roughness=0.80)
    gold = make_mat("Mat_GoldCoin", (0.93, 0.74, 0.24, 1.0), metallic=0.86, roughness=0.22)

    build_base_humanoid(arm, skin, thobe, belt, shoe, beard_mat=None, female=True)

    # Flowing embroidered headscarf (Shash / Mandil) with gold forehead coins (Saffa)
    shash_cap = make_sphere("HeadShawl", 0.162, 18, 14, scale=(1.04, 1.06, 1.02), loc=(0, 0.025, 1.53), mat=shawl)
    shash_back = make_cylinder("ShawlFlow", 0.26, 0.15, 0.56, 16, loc=(0, 0.13, 1.28), rot=(math.radians(-16), 0, 0), mat=shawl)
    for ci, ang in enumerate([-26, -13, 0, 13, 26]):
        rad = math.radians(ang)
        coin = make_cylinder(f"GoldCoin_{ci}", 0.020, 0.020, 0.008, 10,
                             loc=(math.sin(rad) * 0.13, -math.cos(rad) * 0.138, 1.58),
                             rot=(math.radians(82), 0, rad), mat=gold)
        parent_to_bone(coin, arm, "Head")
    parent_to_bone(shash_cap, arm, "Head")
    parent_to_bone(shash_back, arm, "Head")

    # Round wooden embroidery hoop (Tara) held gracefully in front-right
    hoop = make_torus("EmbroideryHoop", 0.18, 0.018, 28, 10, loc=(-0.18, -0.29, 1.08), rot=(math.radians(72), 0, math.radians(18)), mat=wood_hoop)
    canvas = make_cylinder("HoopCanvas", 0.175, 0.175, 0.010, 24, loc=(-0.18, -0.29, 1.08), rot=(math.radians(72), 0, math.radians(18)), mat=hoop_fabric, uv_scale=2.5)
    screw = make_cylinder("HoopClasp", 0.015, 0.015, 0.05, 8, loc=(-0.18, -0.24, 1.26), rot=(0, math.radians(90), 0), mat=gold)
    for o in (hoop, canvas, screw):
        parent_to_bone(o, arm, "ArmR")

    add_character_actions(arm, "Artist_Tatreez")
    render_preview("Artist_Tatreez", dist=2.8, height=1.18)
    export_fbx("Artist_Tatreez")


def build_historian_quds(tex):
    clear_scene()
    arm = create_humanoid_armature("Historian_Quds")
    skin = make_mat("Mat_SkinWarm", (0.75, 0.54, 0.40, 1.0), roughness=0.58)
    robe = make_mat("Mat_ScholarNavy", (0.12, 0.24, 0.34, 1.0), roughness=0.72)
    belt = make_mat("Mat_CrimsonTrim", (0.58, 0.12, 0.14, 1.0), roughness=0.60)
    turban_mat = make_mat("Mat_TurbanCream", (0.93, 0.89, 0.80, 1.0), roughness=0.78)
    shoe = make_mat("Mat_LeatherDark", (0.24, 0.14, 0.08, 1.0), roughness=0.52)
    beard = make_mat("Mat_BeardChestnut", (0.30, 0.22, 0.16, 1.0), roughness=0.80)
    brass = make_mat("Mat_HammeredBrass", (0.85, 0.64, 0.24, 1.0), metallic=0.88, roughness=0.28)
    lantern_glow = make_mat("Mat_LanternGlow", (1.0, 0.82, 0.38, 1.0), roughness=0.15,
                            emission=(1.0, 0.72, 0.24, 1.0), emission_strength=4.5)
    map_mat = make_mat("Mat_ScrollMap", image_path=tex["parchment"], roughness=0.82)

    build_base_humanoid(arm, skin, robe, belt, shoe, beard_mat=beard)

    # Scholarly turban wrap
    turban = make_torus("TurbanWrap", 0.125, 0.062, 22, 12, loc=(0, 0.0, 1.61), mat=turban_mat)
    cap_top = make_sphere("TurbanCap", 0.125, 16, 10, scale=(1.0, 1.0, 0.72), loc=(0, 0.0, 1.64), mat=belt)
    parent_to_bone(turban, arm, "Head")
    parent_to_bone(cap_top, arm, "Head")

    # Glowing Brass Jerusalem Lantern in right hand
    l_handle = make_torus("LanternHandle", 0.04, 0.008, 14, 6, loc=(-0.33, -0.18, 1.08), rot=(math.radians(90), 0, 0), mat=brass)
    l_roof = make_cylinder("LanternRoof", 0.10, 0.018, 0.08, 6, loc=(-0.33, -0.18, 1.02), mat=brass)
    l_core = make_cylinder("LanternGlass", 0.068, 0.068, 0.15, 6, loc=(-0.33, -0.18, 0.91), mat=lantern_glow)
    l_base = make_cylinder("LanternBase", 0.092, 0.075, 0.04, 6, loc=(-0.33, -0.18, 0.82), mat=brass)
    for o in (l_handle, l_roof, l_core, l_base):
        parent_to_bone(o, arm, "ArmR")

    # Rolled Historical Map + Antique Brass Spyglass in left hand
    scroll = make_cylinder("RolledMap", 0.042, 0.042, 0.42, 14, loc=(0.30, -0.19, 1.02), rot=(math.radians(24), math.radians(60), math.radians(-18)), mat=map_mat, uv_scale=2.2)
    ribbon = make_cylinder("MapRibbon", 0.046, 0.046, 0.045, 14, loc=(0.30, -0.19, 1.02), rot=(math.radians(24), math.radians(60), math.radians(-18)), mat=belt)
    spy = make_cylinder("BrassSpyglass", 0.032, 0.020, 0.28, 12, loc=(0.24, -0.24, 0.94), rot=(math.radians(-68), math.radians(-12), math.radians(20)), mat=brass)
    for o in (scroll, ribbon, spy):
        parent_to_bone(o, arm, "ArmL")

    add_character_actions(arm, "Historian_Quds")
    render_preview("Historian_Quds", dist=2.8, height=1.18)
    export_fbx("Historian_Quds")


def build_landmark_aqsa_dome(tex):
    """Build octagonal Dome of the Rock (Qubbat al-Sakhra) architectural beacon."""
    clear_scene()
    root = bpy.data.objects.new("AqsaDome_Beacon", None)
    bpy.context.collection.objects.link(root)
    root.location = (0, 0, 0.16)

    limestone = make_mat("Mat_JerusalemStone", image_path=tex["limestone"], roughness=0.72)
    aqsa_tile = make_mat("Mat_AqsaMosaic", image_path=tex["aqsa_tile"], roughness=0.35)
    gold_dome = make_mat("Mat_AqsaGoldDome", (0.96, 0.76, 0.20, 1.0), metallic=0.90, roughness=0.20)
    arch_dark = make_mat("Mat_ArchShadow", (0.07, 0.12, 0.20, 1.0), roughness=0.80)
    glow_ring = make_mat("Mat_BeaconAura", (0.95, 0.78, 0.25, 1.0),
                         emission=(1.0, 0.78, 0.24, 1.0), emission_strength=3.0)

    def att(o):
        o.parent = root
        return o

    # Stepped octagonal plinth (Jerusalem stone)
    att(make_cylinder("PlinthStep1", 1.18, 1.16, 0.12, 8, loc=(0, 0, 0.06), mat=limestone, uv_scale=0.8))
    att(make_cylinder("PlinthStep2", 1.04, 1.02, 0.12, 8, loc=(0, 0, 0.18), mat=limestone, uv_scale=0.9))

    # Main octagonal sanctuary walls with Quds turquoise/cobalt/gold tilework
    att(make_cylinder("OctagonWalls", 0.90, 0.90, 0.76, 8, loc=(0, 0, 0.62), mat=aqsa_tile, uv_scale=0.58))
    # Cornice gold lip
    att(make_cylinder("RoofCornice", 0.95, 0.93, 0.07, 8, loc=(0, 0, 1.02), mat=gold_dome))
    # Shallow sloped lead roof
    att(make_cylinder("SlopedRoof", 0.91, 0.50, 0.16, 8, loc=(0, 0, 1.13), mat=make_mat("Mat_LeadRoof", (0.58, 0.60, 0.62, 1.0), metallic=0.45, roughness=0.55)))

    # 8 architectural arched doorway/window recesses around octagonal sides
    for i in range(8):
        ang = (i * math.pi / 4.0) + (math.pi / 8.0)
        rx = math.cos(ang) * 0.84
        ry = math.sin(ang) * 0.84
        arch = make_cube(f"Arch_{i}", (0.24, 0.08, 0.42), loc=(rx, ry, 0.48), rot=(0, 0, ang + math.pi / 2.0), mat=arch_dark, bevel=0.02)
        att(arch)

    # Cylindrical drum supporting the dome
    att(make_cylinder("Drum", 0.50, 0.50, 0.46, 20, loc=(0, 0, 1.38), mat=aqsa_tile, uv_scale=0.72))
    att(make_torus("DrumGoldBand", 0.515, 0.025, 24, 8, loc=(0, 0, 1.56), mat=gold_dome))

    # Iconic shiny golden dome (Metallic 0.9, Roughness 0.2)
    att(make_sphere("GoldenDome", 0.52, 28, 18, scale=(1.0, 1.0, 1.10), loc=(0, 0, 1.62), mat=gold_dome))
    # Spire & Crescent finial
    att(make_cylinder("FinialSpire", 0.022, 0.012, 0.42, 10, loc=(0, 0, 2.34), mat=gold_dome))
    att(make_sphere("FinialOrb1", 0.055, 12, 10, loc=(0, 0, 2.24), mat=gold_dome))
    att(make_sphere("FinialOrb2", 0.036, 12, 10, loc=(0, 0, 2.36), mat=gold_dome))
    # True upward-opening crescent moon finial
    bm_c = bmesh.new()
    segs = 20
    prev_ring = None
    for i in range(segs + 1):
        t = i / segs
        ang = math.radians(135.0 + t * 270.0)
        thickness = 0.004 + 0.022 * math.sin(t * math.pi)
        cx, cz = math.cos(ang) * 0.095, math.sin(ang) * 0.095
        ring = []
        for j in range(8):
            phi = (2.0 * math.pi * j) / 8
            nx = cx + math.cos(ang) * math.cos(phi) * thickness
            ny = math.sin(phi) * thickness
            nz = cz + math.sin(ang) * math.cos(phi) * thickness
            ring.append(bm_c.verts.new((nx, ny, nz)))
        if prev_ring is not None:
            for j in range(8):
                nj = (j + 1) % 8
                bm_c.faces.new((prev_ring[j], ring[j], ring[nj], prev_ring[nj]))
        prev_ring = ring
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    c_mesh = bpy.data.meshes.new("CrescentFinial")
    bm_c.to_mesh(c_mesh)
    bm_c.free()
    crescent = bpy.data.objects.new("CrescentFinial", c_mesh)
    bpy.context.collection.objects.link(crescent)
    crescent.location = (0, 0, 2.58)
    set_smooth(crescent)
    assign_mat(crescent, gold_dome)
    att(crescent)

    # Subtle glowing heritage ring hovering below plinth
    att(make_torus("BeaconRing", 1.28, 0.03, 32, 8, loc=(0, 0, 0.02), mat=glow_ring))

    add_float_rotate_action(root, "Landmark_AqsaDome", float_amp=0.14, frames=121)
    render_preview("Landmark_AqsaDome", dist=4.6, height=1.7)
    # Export root empty + children
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type in ("MESH", "EMPTY"):
            obj.select_set(True)
    out_path = os.path.join(MODELS_DIR, "Landmark_AqsaDome.fbx")
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        axis_forward="-Z",
        axis_up="Y",
        apply_scale_options="FBX_SCALE_ALL",
        bake_anim=True,
        bake_anim_use_all_actions=True,
        bake_anim_force_startend_keying=True,
        add_leaf_bones=False,
        path_mode="COPY",
        embed_textures=True,
    )
    print(f"[OK] Exported {out_path} ({os.path.getsize(out_path)/1024.0:.1f} KB)")


def build_olive_token():
    """Build glowing golden Olive Branch discovery token (cultural catch artifact)."""
    clear_scene()
    root = bpy.data.objects.new("OliveToken_Root", None)
    bpy.context.collection.objects.link(root)

    gold_stem = make_mat("Mat_TokenGold", (0.94, 0.72, 0.16, 1.0), metallic=0.90, roughness=0.20)
    leaf_glow = make_mat("Mat_TokenLeafGlow", (0.28, 0.56, 0.24, 1.0), metallic=0.25, roughness=0.32,
                         emission=(0.35, 0.70, 0.26, 1.0), emission_strength=0.45)
    olive_gold = make_mat("Mat_TokenOliveGem", (0.94, 0.70, 0.12, 1.0), metallic=0.72, roughness=0.18,
                          emission=(0.98, 0.72, 0.14, 1.0), emission_strength=0.65)
    halo_mat = make_mat("Mat_TokenHalo", (1.0, 0.80, 0.24, 1.0),
                        emission=(1.0, 0.78, 0.22, 1.0), emission_strength=1.5)

    def att(o):
        o.parent = root
        return o

    # Graceful curved golden branch spine constructed from segmented cylinders
    pts = []
    for i in range(9):
        t = (i / 8.0) - 0.5
        x = math.sin(t * 2.1) * 0.24
        y = 0.0
        z = t * 0.62
        pts.append(Vector((x, y, z)))
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        mid = (a + b) * 0.5
        diff = b - a
        rot = diff.to_track_quat("Z", "Y").to_euler()
        att(make_cylinder(f"BranchSeg_{i}", 0.020, 0.017, diff.length * 1.12, 10, loc=mid, rot=rot, mat=gold_stem))

    # 10 luminous sculpted olive leaves alternating along branch
    for i in range(1, 8):
        p = pts[i]
        side = 1.0 if i % 2 == 0 else -1.0
        leaf = make_sphere(f"OliveLeaf_{i}", 0.09, 12, 8, scale=(1.55, 0.22, 0.52),
                           loc=(p.x + side * 0.14, 0.0, p.z + 0.03),
                           rot=(0.0, side * math.radians(-28), side * math.radians(15)), mat=leaf_glow)
        att(leaf)

    # 3 glowing golden olives tucked at core
    for idx, (ox, oy, oz) in enumerate([(-0.07, -0.05, -0.04), (0.08, 0.05, 0.10), (-0.06, 0.04, 0.20)]):
        att(make_sphere(f"GoldenOlive_{idx}", 0.052, 12, 10, scale=(0.82, 0.82, 1.25), loc=(ox, oy, oz), mat=olive_gold))

    # Outer radiant sanctuary halo ring
    att(make_torus("TokenHalo", 0.36, 0.018, 28, 8, loc=(0, 0, 0.04), rot=(math.radians(90), 0, 0), mat=halo_mat))
    att(make_torus("TokenHaloInner", 0.28, 0.010, 24, 6, loc=(0, 0, 0.04), rot=(math.radians(40), math.radians(30), 0), mat=gold_stem))

    add_float_rotate_action(root, "OliveToken", float_amp=0.10, frames=91)
    render_preview("OliveToken", dist=1.8, height=0.2)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type in ("MESH", "EMPTY"):
            obj.select_set(True)
    out_path = os.path.join(MODELS_DIR, "OliveToken.fbx")
    bpy.ops.export_scene.fbx(
        filepath=out_path,
        use_selection=True,
        axis_forward="-Z",
        axis_up="Y",
        apply_scale_options="FBX_SCALE_ALL",
        bake_anim=True,
        bake_anim_use_all_actions=True,
        bake_anim_force_startend_keying=True,
        add_leaf_bones=False,
        path_mode="COPY",
        embed_textures=True,
    )
    print(f"[OK] Exported {out_path} ({os.path.getsize(out_path)/1024.0:.1f} KB)")


def main():
    print("=== Palestine AR Go — Blender 4.2 Asset Pipeline ===")
    tex = generate_procedural_textures()
    print(f"[OK] Generated {len(tex)} procedural PBR textures in {TEXTURES_DIR}")
    build_hakawati(tex)
    build_farmer_olive(tex)
    build_poet_adib(tex)
    build_artist_tatreez(tex)
    build_historian_quds(tex)
    build_landmark_aqsa_dome(tex)
    build_olive_token()
    print("=== ALL 7 MODELS EXPORTED SUCCESSFULLY ===")


if __name__ == "__main__":
    main()
