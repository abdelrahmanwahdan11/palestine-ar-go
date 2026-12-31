#!/usr/bin/env python3
"""
Palestine AR Go — Modular & Wave-Upgradeable Blender 4.2+ Asset Pipeline
========================================================================
Refactored for the Spatial AR Walk-In Heritage Pavilion experience.

Architecture Highlights:
  - DETAIL_QUALITY_TIER ("DRAFT" | "STANDARD" | "HIGH") controls mesh
    tessellation, bevel smoothness, texture resolution, and micro-detail
    across ALL characters, booths, and pavilion modules in one variable.
  - MaterialLibrary: unified Principled BSDF PBR materials + procedural
    albedo/roughness/normal maps (auto-packed for FBX & GLB).
  - BaseCharacterBuilder: unified humanoid proportions, Master Rig,
    shared Idle_Breathing & Greeting_Celebration actions, and reusable
    accessories. Upgrading BaseCharacterBuilder upgrades every existing
    and future character automatically.
  - BaseBoothBuilder: unified 2.40m × 1.65m × 2.95m heritage exhibition
    bay (marble plinth, Jerusalem limestone back wall, mosaic dado,
    tatreez frieze, flanking columns, plaque header, corner bollards).
    Every booth inherits the exact same quality & alignment contract.
  - Modular Pavilion Kit: Pavilion_Portal, Pavilion_ArchBay, Pavilion_Dome,
    Pavilion_Lantern — assembled dynamically in Godot from booths_config.json.

Preserves all 7 original assets (5 animated characters, Landmark_AqsaDome,
OliveToken) and adds 5 luxury Heritage Booths + 4 Modular Pavilion modules.

Usage:
    PALESTINE_QUALITY_TIER=STANDARD blender --background --python-exit-code 1 \
        --python scripts/generate_palestine_assets.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix
import numpy as np

# ---------------------------------------------------------------------------
# Paths & Global Quality Tier Configuration
# ---------------------------------------------------------------------------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
MODELS_DIR = os.path.join(REPO_ROOT, "UnityProject", "Assets", "Art", "Models")
TEXTURES_DIR = os.path.join(REPO_ROOT, "UnityProject", "Assets", "Art", "Textures")
PREVIEW_DIR = os.path.join(REPO_ROOT, "blender_previews")

os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(TEXTURES_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

RENDER_PREVIEWS = os.environ.get("PALESTINE_RENDER_PREVIEWS", "0") == "1"

DETAIL_QUALITY_TIER = os.environ.get("PALESTINE_QUALITY_TIER", "STANDARD").upper()

QUALITY_PRESETS = {
    "DRAFT": {
        "tex_size": 256,
        "cyl_verts": 12,
        "sphere_segs": 12,
        "sphere_rings": 8,
        "torus_major": 18,
        "torus_minor": 8,
        "bevel_segs": 1,
        "face_detail": 0,
        "normal_strength": 0.4,
    },
    "STANDARD": {
        "tex_size": 512,
        "cyl_verts": 20,
        "sphere_segs": 20,
        "sphere_rings": 14,
        "torus_major": 26,
        "torus_minor": 10,
        "bevel_segs": 2,
        "face_detail": 1,
        "normal_strength": 0.65,
    },
    "HIGH": {
        "tex_size": 1024,
        "cyl_verts": 32,
        "sphere_segs": 32,
        "sphere_rings": 22,
        "torus_major": 36,
        "torus_minor": 14,
        "bevel_segs": 3,
        "face_detail": 2,
        "normal_strength": 0.85,
    },
}

if DETAIL_QUALITY_TIER not in QUALITY_PRESETS:
    DETAIL_QUALITY_TIER = "STANDARD"


def quality_cfg() -> dict:
    return QUALITY_PRESETS[DETAIL_QUALITY_TIER]


# Shared architectural dimensions (meters, Blender Z-up, front = -Y -> Godot +Z)
BOOTH_WIDTH = 2.40
BOOTH_DEPTH = 1.65
BOOTH_FLOOR_H = 0.08
BOOTH_COL_TOP = 2.66
BOOTH_CORNICE_TOP = 2.98
BOOTH_BACK_Y = 0.68
PAVILION_BAY_WIDTH = 3.00
PAVILION_WALL_HEIGHT = 3.50


# ---------------------------------------------------------------------------
# Procedural Texture & Normal-Map Generation (numpy -> PNG via Blender)
# ---------------------------------------------------------------------------

def _save_rgba_png(filename: str, rgba: np.ndarray) -> str:
    """Save a (H, W, 4) float32 [0..1] array as a PNG in TEXTURES_DIR."""
    path = os.path.join(TEXTURES_DIR, filename)
    h, w, _ = rgba.shape
    img = bpy.data.images.new(name=filename, width=w, height=h, alpha=True)
    flipped = np.flipud(np.clip(rgba, 0.0, 1.0)).astype(np.float32)
    img.pixels.foreach_set(flipped.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return path


def _height_to_normal_rgba(height: np.ndarray, strength: float = 2.0) -> np.ndarray:
    """Convert a (H, W) float heightfield [0..1] into a tangent-space normal map."""
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    nx = -dx * strength
    ny = dy * strength
    nz = np.ones_like(height)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    rgba = np.ones((height.shape[0], height.shape[1], 4), dtype=np.float32)
    rgba[:, :, 0] = (nx / norm) * 0.5 + 0.5
    rgba[:, :, 1] = (ny / norm) * 0.5 + 0.5
    rgba[:, :, 2] = (nz / norm) * 0.5 + 0.5
    return rgba


def generate_procedural_textures() -> dict:
    """Create Palestinian heritage PBR textures (albedo + bump normals) scaled by DETAIL_QUALITY_TIER."""
    paths = {}
    size = quality_cfg()["tex_size"]
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size

    # 1. Palestinian Keffiyeh (fishnet weave + olive-leaf border bands)
    k = np.ones((size, size, 4), dtype=np.float32)
    ivory = np.array([0.94, 0.92, 0.87, 1.0], dtype=np.float32)
    ink = np.array([0.08, 0.08, 0.09, 1.0], dtype=np.float32)
    k[:, :] = ivory
    u = xx * 18.0
    v = yy * 18.0
    fishnet = (np.abs(np.sin((u + v) * math.pi)) < 0.16) | (np.abs(np.sin((u - v) * math.pi)) < 0.16)
    weave = 0.93 + 0.07 * np.sin(xx * 256.0 * math.pi) * np.sin(yy * 256.0 * math.pi)
    k[fishnet] = ink
    border = (yy < 0.13) | (yy > 0.87) | ((yy > 0.16) & (yy < 0.19)) | ((yy > 0.81) & (yy < 0.84))
    k[border] = ink
    stripe_dots = ((yy > 0.04) & (yy < 0.09)) | ((yy > 0.91) & (yy < 0.96))
    leaf_pat = np.sin(xx * 32.0 * math.pi) * np.cos(yy * 32.0 * math.pi) > 0.25
    k[stripe_dots & leaf_pat] = ivory
    k[:, :, :3] *= weave[:, :, None]
    paths["keffiyeh"] = _save_rgba_png("tex_keffiyeh.png", k)

    # 2. Palestinian Tatreez cross-stitch embroidery
    t = np.zeros((size, size, 4), dtype=np.float32)
    t[:, :] = np.array([0.07, 0.055, 0.065, 1.0], dtype=np.float32)
    crimson = np.array([0.78, 0.11, 0.15, 1.0], dtype=np.float32)
    gold = np.array([0.92, 0.74, 0.22, 1.0], dtype=np.float32)
    cypress = np.array([0.14, 0.44, 0.24, 1.0], dtype=np.float32)
    cream = np.array([0.95, 0.89, 0.75, 1.0], dtype=np.float32)
    gx = (xx * 64.0).astype(np.int32)
    gy = (yy * 64.0).astype(np.int32)
    fx = (xx * 64.0) - gx
    fy = (yy * 64.0) - gy
    stitch_mask = (np.abs(fx - fy) < 0.27) | (np.abs(fx - (1.0 - fy)) < 0.27)
    mx = np.abs((gx % 16) - 7.5)
    my = np.abs((gy % 16) - 7.5)
    diamond_outer = (mx + my >= 4.0) & (mx + my <= 6.2)
    diamond_mid = (mx + my >= 2.0) & (mx + my < 3.5)
    diamond_core = (mx <= 1.2) & (my <= 1.2)
    band_col = (gx % 32 >= 2) & (gx % 32 <= 29)
    side_trim = (gx % 32 == 1) | (gx % 32 == 30)
    cypress_band = (gy % 16 == 0) & (gx % 4 < 2)
    color_grid = t.copy()
    color_grid[band_col & diamond_outer] = crimson
    color_grid[band_col & diamond_mid] = gold
    color_grid[band_col & diamond_core] = cream
    color_grid[band_col & cypress_band] = cypress
    color_grid[side_trim] = gold
    colored = np.any(color_grid[:, :, :3] > 0.12, axis=2)
    linen_weave = 0.86 + 0.14 * np.sin(xx * 180.0 * math.pi) * np.sin(yy * 180.0 * math.pi)
    t[:, :, :3] *= linen_weave[:, :, None]
    t[colored & stitch_mask] = color_grid[colored & stitch_mask]
    t[colored & ~stitch_mask] = color_grid[colored & ~stitch_mask] * 0.45
    t[:, :, 3] = 1.0
    paths["tatreez"] = _save_rgba_png("tex_tatreez.png", t)

    # 3. Dome of the Rock Quds ceramic tile mosaic
    q = np.zeros((size, size, 4), dtype=np.float32)
    cobalt = np.array([0.07, 0.21, 0.48, 1.0], dtype=np.float32)
    turquoise = np.array([0.08, 0.56, 0.59, 1.0], dtype=np.float32)
    tile_gold = np.array([0.92, 0.74, 0.24, 1.0], dtype=np.float32)
    marble = np.array([0.93, 0.90, 0.82, 1.0], dtype=np.float32)
    q[:, :] = cobalt
    tx = (xx * 16.0) % 1.0 - 0.5
    ty = (yy * 16.0) % 1.0 - 0.5
    r = np.sqrt(tx * tx + ty * ty)
    ang = np.arctan2(ty, tx)
    star8 = np.abs(np.cos(ang * 4.0)) * 0.24 + 0.18
    q[r < star8] = turquoise
    q[r < 0.16] = tile_gold
    q[r < 0.08] = marble
    band_top = (yy > 0.08) & (yy < 0.22)
    q[band_top] = np.array([0.05, 0.15, 0.34, 1.0], dtype=np.float32)
    script_wave = band_top & (np.abs(np.sin(xx * 28.0 * math.pi + np.sin(yy * 40.0) * 1.4)) < 0.28) & (yy > 0.11) & (yy < 0.19)
    q[script_wave] = tile_gold
    gold_rule = ((yy > 0.065) & (yy <= 0.08)) | ((yy >= 0.22) & (yy < 0.235)) | ((yy > 0.56) & (yy < 0.58))
    q[gold_rule] = tile_gold
    dado = yy >= 0.58
    vein = 0.88 + 0.12 * np.sin((xx * 9.0 + yy * 5.0 + np.sin(xx * 14.0) * 0.4) * math.pi)
    q[dado] = marble
    q[dado, :3] *= vein[dado, None]
    grout = (np.abs(tx) > 0.47) | (np.abs(ty) > 0.47)
    q[~dado & grout, :3] *= 0.65
    q[:, :, 3] = 1.0
    paths["aqsa_tile"] = _save_rgba_png("tex_aqsa_tile.png", q)

    # 4. Jerusalem Limestone (warm creamy-gold ashlar blocks + normal map!)
    st = np.zeros((size, size, 4), dtype=np.float32)
    base_stone = np.array([0.90, 0.83, 0.69, 1.0], dtype=np.float32)
    st[:, :] = base_stone
    row_idx = (yy * 8.0).astype(np.int32)
    col_shift = (row_idx % 2) * 0.5
    bx = (xx * 4.0 + col_shift) % 1.0
    by = (yy * 8.0) % 1.0
    block_var = 0.90 + 0.10 * np.sin(row_idx * 3.7 + ((xx * 4.0 + col_shift).astype(np.int32)) * 7.1)
    grain = 0.95 + 0.05 * np.sin(xx * 95.0) * np.cos(yy * 73.0)
    st[:, :, :3] *= (block_var * grain)[:, :, None]
    mortar = (bx < 0.032) | (by < 0.052)
    st[mortar, :3] = np.array([0.60, 0.54, 0.43], dtype=np.float32)
    st[:, :, 3] = 1.0
    paths["limestone"] = _save_rgba_png("tex_limestone.png", st)
    stone_h = np.where(mortar, 0.15, 0.80 + 0.14 * grain)
    paths["limestone_nrm"] = _save_rgba_png("tex_limestone_nrm.png", _height_to_normal_rgba(stone_h, 2.2))

    # 5. Olive bark
    bk = np.zeros((size, size, 4), dtype=np.float32)
    warp = 0.08 * np.sin(yy * 14.0 * math.pi + np.sin(xx * 8.0 * math.pi))
    ridge = 0.5 + 0.5 * np.sin((xx * 22.0 + warp * 8.0) * math.pi)
    detail = 0.5 + 0.5 * np.sin(yy * 40.0 + xx * 30.0)
    dark_bark = np.array([0.23, 0.18, 0.13, 1.0], dtype=np.float32)
    light_bark = np.array([0.45, 0.37, 0.28, 1.0], dtype=np.float32)
    f = (ridge * 0.72 + detail * 0.28)[:, :, None]
    bk[:, :, :3] = dark_bark[:3] * (1.0 - f) + light_bark[:3] * f
    bk[:, :, 3] = 1.0
    paths["olive_bark"] = _save_rgba_png("tex_olive_bark.png", bk)

    # 6. Historical parchment / scroll map texture
    pm = np.zeros((size, size, 4), dtype=np.float32)
    warm_p = np.array([0.92, 0.84, 0.65, 1.0], dtype=np.float32)
    edge_p = np.array([0.74, 0.60, 0.38, 1.0], dtype=np.float32)
    dist_e = np.maximum(np.abs(xx - 0.5), np.abs(yy - 0.5)) * 2.0
    blend = np.clip((dist_e - 0.55) / 0.45, 0.0, 1.0)[:, :, None]
    pm[:, :, :3] = warm_p[:3] * (1.0 - blend) + edge_p[:3] * blend
    # Map border & coastline
    map_border = ((xx > 0.07) & (xx < 0.09)) | ((xx > 0.91) & (xx < 0.93)) | ((yy > 0.07) & (yy < 0.09)) | ((yy > 0.91) & (yy < 0.93))
    pm[map_border, :3] = np.array([0.38, 0.21, 0.11], dtype=np.float32)
    line_rows = ((yy * 18.0) % 1.0 < 0.14) & (yy > 0.16) & (yy < 0.84) & (xx > 0.14) & (xx < 0.86)
    line_break = np.sin(xx * 26.0 + yy * 50.0) > -0.35
    pm[line_rows & line_break, :3] = np.array([0.28, 0.19, 0.11], dtype=np.float32)
    rc = np.sqrt((xx - 0.72) ** 2 + (yy - 0.30) ** 2)
    pm[(rc > 0.08) & (rc < 0.105), :3] = np.array([0.68, 0.18, 0.14], dtype=np.float32)
    pm[:, :, 3] = 1.0
    paths["parchment"] = _save_rgba_png("tex_parchment.png", pm)

    # 7. Sadiri embroidered waistcoat
    sd = np.zeros((size, size, 4), dtype=np.float32)
    burgundy = np.array([0.46, 0.09, 0.12, 1.0], dtype=np.float32)
    sd[:, :] = burgundy
    trim_g = (xx < 0.08) | (xx > 0.92) | (yy < 0.08) | (yy > 0.92)
    scroll = np.abs(np.sin(xx * 16.0 * math.pi) * np.cos(yy * 16.0 * math.pi)) > 0.72
    sd[trim_g | scroll] = gold
    sd[:, :, 3] = 1.0
    paths["sadiri"] = _save_rgba_png("tex_sadiri.png", sd)

    # 8. Rich Palestinian Oriental Carpet (deep crimson, gold medallions, cypress borders)
    rg = np.zeros((size, size, 4), dtype=np.float32)
    rug_red = np.array([0.48, 0.075, 0.095, 1.0], dtype=np.float32)
    rug_navy = np.array([0.08, 0.15, 0.24, 1.0], dtype=np.float32)
    rug_gold = np.array([0.89, 0.69, 0.22, 1.0], dtype=np.float32)
    rug_olive = np.array([0.14, 0.29, 0.18, 1.0], dtype=np.float32)
    rg[:, :] = rug_red
    edge = np.maximum(np.abs(xx - 0.5), np.abs(yy - 0.5)) * 2.0
    rg[(edge > 0.80) & (edge < 0.95)] = rug_navy
    rg[(edge > 0.74) & (edge <= 0.80)] = rug_gold
    rg[(edge > 0.95)] = rug_gold
    motif_border = (edge > 0.83) & (edge < 0.92) & (np.abs(np.sin(xx * 24.0 * math.pi) * np.sin(yy * 24.0 * math.pi)) > 0.35)
    rg[motif_border] = rug_gold
    # Central geometric 8-point medallion
    md = np.abs(xx - 0.5) + np.abs(yy - 0.5)
    rg[md < 0.26] = rug_navy
    rg[(md >= 0.26) & (md < 0.30)] = rug_gold
    rg[md < 0.16] = rug_olive
    rg[md < 0.08] = rug_gold
    pile = 0.90 + 0.10 * np.sin(xx * 210.0 * math.pi) * np.cos(yy * 210.0 * math.pi)
    rg[:, :, :3] *= pile[:, :, None]
    rg[:, :, 3] = 1.0
    paths["carpet"] = _save_rgba_png("tex_carpet.png", rg)

    # 9. Warm Carved Walnut Wood Grain
    wd = np.zeros((size, size, 4), dtype=np.float32)
    w_dark = np.array([0.22, 0.12, 0.06, 1.0], dtype=np.float32)
    w_light = np.array([0.42, 0.25, 0.13, 1.0], dtype=np.float32)
    w_wave = 0.5 + 0.5 * np.sin((yy * 26.0 + np.sin(xx * 6.0 * math.pi) * 0.45) * math.pi)
    w_fine = 0.92 + 0.08 * np.sin(yy * 140.0)
    wd[:, :, :3] = (w_dark[:3] * (1.0 - w_wave[:, :, None]) + w_light[:3] * w_wave[:, :, None]) * w_fine[:, :, None]
    wd[:, :, 3] = 1.0
    paths["walnut_wood"] = _save_rgba_png("tex_walnut_wood.png", wd)

    return paths


# ---------------------------------------------------------------------------
# MaterialLibrary — Unified PBR Material Pipeline
# ---------------------------------------------------------------------------

class MaterialLibrary:
    """Central Principled BSDF factory respecting DETAIL_QUALITY_TIER."""

    def __init__(self, tex_paths: dict):
        self.tex = tex_paths

    def make(self, name, color=(0.8, 0.8, 0.8, 1.0), metallic=0.0, roughness=0.55,
             emission=None, emission_strength=0.0, image_key=None, normal_key=None,
             double_sided=False):
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.use_backface_culling = not double_sided
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission is not None and emission_strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = emission
            bsdf.inputs["Emission Strength"].default_value = emission_strength

        if image_key and image_key in self.tex and os.path.exists(self.tex[image_key]):
            tex = nt.nodes.new("ShaderNodeTexImage")
            img = bpy.data.images.load(self.tex[image_key], check_existing=True)
            img.pack()
            tex.image = img
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

        if normal_key and normal_key in self.tex and os.path.exists(self.tex[normal_key]):
            n_tex = nt.nodes.new("ShaderNodeTexImage")
            n_img = bpy.data.images.load(self.tex[normal_key], check_existing=True)
            n_img.colorspace_settings.name = "Non-Color"
            n_img.pack()
            n_tex.image = n_img
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = quality_cfg()["normal_strength"]
            nt.links.new(n_tex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    # Common shared architectural / booth presets
    def limestone(self):
        return self.make("Mat_JerusalemStone", image_key="limestone", normal_key="limestone_nrm", roughness=0.72)

    def ablaq_dark(self):
        return self.make("Mat_AblaqStone", (0.56, 0.36, 0.28, 1.0), roughness=0.74)

    def marble_cream(self):
        return self.make("Mat_MarbleCream", (0.92, 0.89, 0.82, 1.0), roughness=0.28)

    def aqsa_tile(self):
        return self.make("Mat_AqsaMosaic", image_key="aqsa_tile", roughness=0.34)

    def tatreez(self):
        return self.make("Mat_Tatreez", image_key="tatreez", roughness=0.78)

    def carpet(self):
        return self.make("Mat_OrientalCarpet", image_key="carpet", roughness=0.86)

    def walnut(self):
        return self.make("Mat_WalnutWood", image_key="walnut_wood", roughness=0.46)

    def gold(self):
        return self.make("Mat_HeritageGold", (0.95, 0.76, 0.22, 1.0), metallic=0.90, roughness=0.22)

    def brass(self):
        return self.make("Mat_HammeredBrass", (0.85, 0.64, 0.23, 1.0), metallic=0.88, roughness=0.29)

    def lantern_glow(self):
        return self.make("Mat_LanternGlow", (1.0, 0.84, 0.44, 1.0), roughness=0.14,
                         emission=(1.0, 0.74, 0.26, 1.0), emission_strength=4.2)

    def emerald_plaque(self):
        return self.make("Mat_EmeraldPlaque", (0.045, 0.14, 0.10, 1.0), roughness=0.36)

    def crimson_velvet(self):
        return self.make("Mat_CrimsonVelvet", (0.56, 0.08, 0.11, 1.0), roughness=0.82)

    def terracotta(self):
        return self.make("Mat_Terracotta", (0.68, 0.34, 0.20, 1.0), roughness=0.76)

    def parchment(self):
        return self.make("Mat_Parchment", image_key="parchment", roughness=0.82)

    def skin_warm(self):
        return self.make("Mat_SkinWarm", (0.76, 0.56, 0.42, 1.0), roughness=0.56)

    def dark_iron(self):
        return self.make("Mat_DarkIron", (0.14, 0.14, 0.16, 1.0), metallic=0.75, roughness=0.42)


# ---------------------------------------------------------------------------
# Geometry Utilities
# ---------------------------------------------------------------------------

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


def add_planar_uv(obj):
    """Map object's local X/Y (or X/Z) directly to [0..1] for posters, rugs, panels."""
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    rx, ry, rz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    minx, miny, minz = min(xs), min(ys), min(zs)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            if rz <= rx and rz <= ry:
                u = (co.x - minx) / max(rx, 1e-5)
                v = (co.y - miny) / max(ry, 1e-5)
            else:
                u = (co.x - minx) / max(rx, 1e-5)
                v = (co.z - minz) / max(rz, 1e-5)
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


def make_cylinder(name, radius_bottom, radius_top, depth, verts=None, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, uv_scale=1.0):
    if verts is None:
        verts = quality_cfg()["cyl_verts"]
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


def make_sphere(name, radius, segs=None, rings=None, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, uv_scale=1.5):
    q = quality_cfg()
    segs = segs or q["sphere_segs"]
    rings = rings or q["sphere_rings"]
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


def make_cube(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.0, uv_scale=1.0, planar_uv=False):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((size[0], size[1], size[2], 1.0)))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=quality_cfg()["bevel_segs"], affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    set_smooth(obj)
    if planar_uv:
        add_planar_uv(obj)
    else:
        add_box_uv(obj, uv_scale)
    if mat:
        assign_mat(obj, mat)
    return obj


def make_torus(name, major_r=0.2, minor_r=0.03, major_seg=None, minor_seg=None, loc=(0, 0, 0), rot=(0, 0, 0), mat=None):
    q = quality_cfg()
    major_seg = major_seg or q["torus_major"]
    minor_seg = minor_seg or q["torus_minor"]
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


def make_pointed_arch_voussoirs(prefix, span_w, spring_z, peak_h, depth, num_stones,
                                mat_light, mat_dark, parent_obj=None, loc_y=0.0):
    """Build authentic Levantine ablaq alternating light/dark pointed arch stones."""
    half = span_w * 0.5
    created = []
    for i in range(num_stones):
        t = (i + 0.5) / num_stones
        # Pointed ogee-like Levantine arch curve
        if t <= 0.5:
            s = t * 2.0
            ang = s * math.pi * 0.5
            px = -half * math.cos(ang)
            pz = spring_z + peak_h * (math.sin(ang) ** 0.85)
            rot_y = -(math.pi * 0.5 - ang)
        else:
            s = (t - 0.5) * 2.0
            ang = (1.0 - s) * math.pi * 0.5
            px = half * math.cos(ang)
            pz = spring_z + peak_h * (math.sin(ang) ** 0.85)
            rot_y = (math.pi * 0.5 - ang)
        mat = mat_light if i % 2 == 0 else mat_dark
        stone = make_cube(f"{prefix}_Voussoir_{i}", (0.28, depth, 0.28),
                          loc=(px, loc_y, pz), rot=(0, rot_y, 0),
                          mat=mat, bevel=0.015, uv_scale=0.8)
        if parent_obj:
            stone.parent = parent_obj
        created.append(stone)
    return created


def make_lantern_geometry(prefix, parent_obj, mat_lib: MaterialLibrary, loc=(0, 0, 0), scale=1.0, chain_len=0.35):
    """Create a hanging hammered brass Levantine lantern with glowing amber glass core."""
    parts = []
    x, y, z = loc
    if chain_len > 0.01:
        parts.append(make_cylinder(f"{prefix}_Chain", 0.010 * scale, 0.010 * scale, chain_len, 8,
                                   loc=(x, y, z + (0.24 * scale) + chain_len * 0.5), mat=mat_lib.brass()))
    parts.append(make_torus(f"{prefix}_Ring", 0.045 * scale, 0.009 * scale, 14, 6,
                            loc=(x, y, z + 0.24 * scale), rot=(math.radians(90), 0, 0), mat=mat_lib.brass()))
    parts.append(make_cylinder(f"{prefix}_Cap", 0.14 * scale, 0.03 * scale, 0.12 * scale, 6,
                               loc=(x, y, z + 0.16 * scale), mat=mat_lib.brass()))
    parts.append(make_cylinder(f"{prefix}_Glass", 0.092 * scale, 0.092 * scale, 0.22 * scale, 6,
                               loc=(x, y, z), mat=mat_lib.lantern_glow()))
    parts.append(make_cylinder(f"{prefix}_Base", 0.13 * scale, 0.098 * scale, 0.06 * scale, 6,
                               loc=(x, y, z - 0.14 * scale), mat=mat_lib.brass()))
    parts.append(make_cylinder(f"{prefix}_Finial", 0.032 * scale, 0.006 * scale, 0.09 * scale, 6,
                               loc=(x, y, z - 0.21 * scale), mat=mat_lib.gold()))
    for p in parts:
        p.parent = parent_obj
    return parts


def make_crescent_finial(name, radius, loc, mat):
    bm = bmesh.new()
    segs = quality_cfg()["torus_major"]
    prev_ring = None
    for i in range(segs + 1):
        t = i / segs
        ang = math.radians(135.0 + t * 270.0)
        thickness = (0.005 + 0.024 * math.sin(t * math.pi)) * (radius / 0.095)
        cx, cz = math.cos(ang) * radius, math.sin(ang) * radius
        ring = []
        for j in range(8):
            phi = (2.0 * math.pi * j) / 8
            ring.append(bm.verts.new((
                cx + math.cos(ang) * math.cos(phi) * thickness,
                math.sin(phi) * thickness,
                cz + math.sin(ang) * math.cos(phi) * thickness,
            )))
        if prev_ring is not None:
            for j in range(8):
                nj = (j + 1) % 8
                bm.faces.new((prev_ring[j], ring[j], ring[nj], prev_ring[nj]))
        prev_ring = ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    set_smooth(obj)
    assign_mat(obj, mat)
    return obj


def build_dome_of_rock_assembly(prefix, parent_obj, mat_lib: MaterialLibrary, loc=(0, 0, 0), scale=1.0, hollow_base=False):
    """Reusable Dome of the Rock builder used by Landmark_AqsaDome, Booth_Quds miniature, and Pavilion_Dome."""
    root = bpy.data.objects.new(f"{prefix}_Assembly", None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    root.scale = (scale, scale, scale)
    if parent_obj:
        root.parent = parent_obj

    limestone = mat_lib.limestone()
    aqsa_tile = mat_lib.aqsa_tile()
    gold_dome = mat_lib.gold()
    arch_dark = mat_lib.make("Mat_ArchShadow", (0.07, 0.12, 0.20, 1.0), roughness=0.80)
    lead_roof = mat_lib.make("Mat_LeadRoof", (0.58, 0.60, 0.62, 1.0), metallic=0.45, roughness=0.55)

    def att(o):
        o.parent = root
        return o

    if not hollow_base:
        att(make_cylinder(f"{prefix}_Plinth1", 1.18, 1.16, 0.12, 8, loc=(0, 0, 0.06), mat=limestone, uv_scale=0.8))
        att(make_cylinder(f"{prefix}_Plinth2", 1.04, 1.02, 0.12, 8, loc=(0, 0, 0.18), mat=limestone, uv_scale=0.9))
        att(make_cylinder(f"{prefix}_Walls", 0.90, 0.90, 0.76, 8, loc=(0, 0, 0.62), mat=aqsa_tile, uv_scale=0.58))
        att(make_cylinder(f"{prefix}_Cornice", 0.95, 0.93, 0.07, 8, loc=(0, 0, 1.02), mat=gold_dome))
        att(make_cylinder(f"{prefix}_SlopedRoof", 0.91, 0.50, 0.16, 8, loc=(0, 0, 1.13), mat=lead_roof))
        for i in range(8):
            ang = (i * math.pi / 4.0) + (math.pi / 8.0)
            rx, ry = math.cos(ang) * 0.84, math.sin(ang) * 0.84
            att(make_cube(f"{prefix}_Arch_{i}", (0.24, 0.08, 0.42), loc=(rx, ry, 0.48), rot=(0, 0, ang + math.pi / 2.0), mat=arch_dark, bevel=0.02))

    # Drum + iconic golden dome + crescent finial
    att(make_cylinder(f"{prefix}_Drum", 0.50, 0.50, 0.46, 24, loc=(0, 0, 1.38), mat=aqsa_tile, uv_scale=0.72))
    att(make_torus(f"{prefix}_DrumBand", 0.515, 0.025, loc=(0, 0, 1.56), mat=gold_dome))
    att(make_sphere(f"{prefix}_Dome", 0.52, scale=(1.0, 1.0, 1.10), loc=(0, 0, 1.62), mat=gold_dome))
    att(make_cylinder(f"{prefix}_Spire", 0.022, 0.012, 0.42, 10, loc=(0, 0, 2.34), mat=gold_dome))
    att(make_sphere(f"{prefix}_Orb1", 0.055, loc=(0, 0, 2.24), mat=gold_dome))
    att(make_sphere(f"{prefix}_Orb2", 0.036, loc=(0, 0, 2.36), mat=gold_dome))
    att(make_crescent_finial(f"{prefix}_Crescent", 0.095, (0, 0, 2.58), gold_dome))
    return root


# ---------------------------------------------------------------------------
# Export Helpers (FBX for Unity + GLB hook for Godot)
# ---------------------------------------------------------------------------

def export_fbx(name: str):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type in ("MESH", "ARMATURE", "EMPTY"):
            obj.select_set(True)
    out_path = os.path.join(MODELS_DIR, f"{name}.fbx")
    has_arm = any(o.type == "ARMATURE" for o in bpy.context.scene.objects)
    kwargs = dict(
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
        use_mesh_modifiers=True,
    )
    if has_arm:
        kwargs["object_types"] = {"ARMATURE", "MESH"}
        kwargs["bake_anim_use_nla_strips"] = True
        kwargs["bake_anim_simplify_factor"] = 0.5
        kwargs["bake_space_transform"] = False
    bpy.ops.export_scene.fbx(**kwargs)
    print(f"[OK] Exported FBX [{DETAIL_QUALITY_TIER}]: {out_path} ({os.path.getsize(out_path)/1024.0:.1f} KB)")


def render_preview(name: str, dist=3.2, height=1.25):
    if not RENDER_PREVIEWS:
        return
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 420
    scene.render.resolution_y = 420
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("PreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.19, 0.16, 1.0)
        bg.inputs["Strength"].default_value = 0.9
    key_data = bpy.data.lights.new("KeyLight", "AREA")
    key_data.energy = 150
    key_data.color = (1.0, 0.92, 0.78)
    key = bpy.data.objects.new("KeyLight", key_data)
    scene.collection.objects.link(key)
    key.location = (2.4, -2.6, 3.0)
    key.rotation_euler = (math.radians(52), 0, math.radians(40))
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (dist * 0.45, -dist, height)
    cam.rotation_euler = (Vector((0.0, 0.0, height * 0.72)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = os.path.join(PREVIEW_DIR, f"{name}.png")
    try:
        bpy.ops.render.render(write_still=True)
    except Exception as exc:
        print(f"[WARN] Preview render skipped for {name}: {exc}")


# ---------------------------------------------------------------------------
# Master Character Pipeline (BaseCharacterBuilder)
# ---------------------------------------------------------------------------

class BaseCharacterBuilder:
    """
    Unified character rig, body anatomy, PBR styling, and animations.
    Future quality waves upgrade this class once, and every character
    (existing and newly added) inherits the upgrade automatically.
    """

    def __init__(self, char_name: str, mat_lib: MaterialLibrary):
        self.name = char_name
        self.mats = mat_lib
        self.arm = self._create_armature()

    def _create_armature(self):
        arm_data = bpy.data.armatures.new(self.name + "_Armature")
        arm_obj = bpy.data.objects.new(self.name + "_Rig", arm_data)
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

    def attach(self, mesh_obj, bone_name: str):
        mesh_obj.parent = self.arm
        vg = mesh_obj.vertex_groups.get(bone_name) or mesh_obj.vertex_groups.new(name=bone_name)
        indices = [v.index for v in mesh_obj.data.vertices]
        if indices:
            vg.add(indices, 1.0, "REPLACE")
        mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
        mod.object = self.arm
        mod.use_vertex_groups = True
        return mesh_obj

    def build_body(self, skin_mat, robe_mat, belt_mat, shoe_mat, beard_mat=None, female=False):
        q = quality_cfg()
        # Grounded heritage pedestal disc under feet (fits neatly inside booths)
        ped = make_cylinder("Pedestal", 0.40, 0.38, 0.055, loc=(0, 0, 0.0275), mat=self.mats.marble_cream())
        rim = make_torus("PedestalRim", 0.39, 0.015, loc=(0, 0, 0.05), mat=self.mats.gold())
        self.attach(ped, "Root")
        self.attach(rim, "Root")

        for sx, lbl in [(-0.11, "L"), (0.11, "R")]:
            shoe = make_sphere(f"Shoe_{lbl}", 0.085, scale=(0.95, 1.45, 0.6), loc=(sx, -0.04, 0.088), mat=shoe_mat)
            self.attach(shoe, "Root")

        skirt_r_top = 0.20 if not female else 0.19
        skirt_r_bot = 0.30 if not female else 0.35
        skirt = make_cylinder("ThobeSkirt", skirt_r_bot, skirt_r_top, 0.78, loc=(0, 0, 0.47), mat=robe_mat, uv_scale=1.1)
        self.attach(skirt, "Hips")

        # Gold hem trim on higher tiers
        if q["face_detail"] >= 1:
            hem = make_torus("HemTrim", skirt_r_bot - 0.008, 0.014, loc=(0, 0, 0.095), mat=self.mats.gold())
            self.attach(hem, "Hips")

        belt = make_torus("SashBelt", 0.20, 0.035, loc=(0, 0, 0.87), mat=belt_mat)
        self.attach(belt, "Hips")

        torso_r_top = 0.21 if not female else 0.18
        torso = make_cylinder("Torso", 0.19, torso_r_top, 0.44, loc=(0, 0, 1.09), mat=robe_mat, uv_scale=1.1)
        self.attach(torso, "Spine")

        neck = make_cylinder("Neck", 0.065, 0.060, 0.12, loc=(0, 0, 1.33), mat=skin_mat)
        head = make_sphere("HeadMesh", 0.145, scale=(0.95, 0.98, 1.08), loc=(0, -0.01, 1.49), mat=skin_mat)
        self.attach(neck, "Head")
        self.attach(head, "Head")

        # Eyes + upgraded facial features driven by DETAIL_QUALITY_TIER
        eye_mat = self.mats.make("Mat_EyeDark", (0.08, 0.06, 0.05, 1.0), roughness=0.18)
        sclera_mat = self.mats.make("Mat_EyeWhite", (0.96, 0.95, 0.92, 1.0), roughness=0.22)
        for ex, lbl in [(-0.048, "L"), (0.048, "R")]:
            if q["face_detail"] >= 1:
                sclera = make_sphere(f"Sclera_{lbl}", 0.022, 10, 8, scale=(1.0, 0.65, 0.88), loc=(ex, -0.130, 1.505), mat=sclera_mat)
                self.attach(sclera, "Head")
            eye = make_sphere(f"Eye_{lbl}", 0.015, 10, 8, loc=(ex, -0.140, 1.505), mat=eye_mat)
            self.attach(eye, "Head")
            if q["face_detail"] >= 1:
                brow_mat = beard_mat if beard_mat is not None else self.mats.make("Mat_BrowDark", (0.14, 0.10, 0.08, 1.0), roughness=0.8)
                brow = make_cube(f"Brow_{lbl}", (0.044, 0.018, 0.011), loc=(ex, -0.138, 1.538), rot=(0, math.radians(-6 if ex > 0 else 6), 0), mat=brow_mat, bevel=0.003)
                self.attach(brow, "Head")

        if q["face_detail"] >= 1:
            nose = make_sphere("Nose", 0.022, 10, 8, scale=(0.82, 1.15, 1.18), loc=(0, -0.150, 1.472), mat=skin_mat)
            smile = make_torus("SmileHint", 0.028, 0.006, 12, 6, loc=(0, -0.138, 1.440), rot=(math.radians(78), 0, 0), mat=self.mats.make("Mat_LipWarm", (0.64, 0.34, 0.28, 1.0), roughness=0.55))
            self.attach(nose, "Head")
            self.attach(smile, "Head")

        if beard_mat is not None:
            beard = make_sphere("Beard", 0.10, scale=(0.95, 0.65, 0.72), loc=(0, -0.08, 1.39), mat=beard_mat)
            must = make_cube("Mustache", (0.11, 0.04, 0.025), loc=(0, -0.145, 1.445), mat=beard_mat, bevel=0.01)
            self.attach(beard, "Head")
            self.attach(must, "Head")

        for sx, bone, lbl in [(0.26, "ArmL", "L"), (-0.26, "ArmR", "R")]:
            sleeve = make_cylinder(f"Sleeve_{lbl}", 0.068, 0.056, 0.36,
                                   loc=(sx, -0.03, 1.11), rot=(math.radians(14), 0, math.radians(-10 if sx > 0 else 10)),
                                   mat=robe_mat, uv_scale=1.2)
            hand = make_sphere(f"Hand_{lbl}", 0.052, loc=(sx * 1.18, -0.08, 0.93), mat=skin_mat)
            self.attach(sleeve, bone)
            self.attach(hand, bone)

    def _kf_rot(self, bone, frame, rx=0.0, ry=0.0, rz=0.0):
        pb = self.arm.pose.bones[bone]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    def _kf_loc(self, bone, frame, x=0.0, y=0.0, z=0.0):
        pb = self.arm.pose.bones[bone]
        pb.location = (x, y, z)
        pb.keyframe_insert(data_path="location", frame=frame)

    def bake_actions(self, greeting_arm_r=True, greeting_arm_l=True):
        """Author Idle_Breathing and Greeting_Celebration NLA clips on Master Rig."""
        self.arm.animation_data_create()
        act_idle = bpy.data.actions.new(name=f"{self.name}_Idle_Breathing")
        act_idle.use_fake_user = True
        self.arm.animation_data.action = act_idle
        for f, t in [(1, 0.0), (16, 0.25), (31, 0.5), (46, 0.75), (61, 1.0)]:
            s = math.sin(t * 2.0 * math.pi)
            c = math.cos(t * 2.0 * math.pi)
            self._kf_loc("Hips", f, 0.0, 0.0, 0.015 * s)
            self._kf_rot("Spine", f, 2.2 * s, 0.0, 1.5 * c)
            self._kf_rot("Head", f, -1.8 * s, 4.0 * c, 0.0)
            self._kf_rot("ArmL", f, 3.0 * s, 0.0, -2.5 * s)
            self._kf_rot("ArmR", f, -3.0 * s, 0.0, 2.5 * s)
            self._kf_loc("Prop", f, 0.0, 0.0, 0.04 * s)

        act_greet = bpy.data.actions.new(name=f"{self.name}_Greeting_Celebration")
        act_greet.use_fake_user = True
        self.arm.animation_data.action = act_greet
        for f, lift, bow, sway in [(1, 0.0, 0.0, 0.0), (15, 0.85, -8.0, 0.04), (30, 1.0, 6.0, 0.07), (45, 0.65, -4.0, 0.03), (61, 0.0, 0.0, 0.0)]:
            self._kf_loc("Hips", f, 0.0, 0.0, sway)
            self._kf_rot("Spine", f, bow * 0.7, 0.0, 0.0)
            self._kf_rot("Head", f, bow, 8.0 * lift, 0.0)
            if greeting_arm_r:
                self._kf_rot("ArmR", f, -42.0 * lift, 0.0, -18.0 * lift)
            if greeting_arm_l:
                self._kf_rot("ArmL", f, -34.0 * lift, 0.0, 14.0 * lift)
            self._kf_loc("Prop", f, 0.0, 0.0, 0.14 * lift)

        for act in (act_idle, act_greet):
            track = self.arm.animation_data.nla_tracks.new()
            track.name = act.name
            strip = track.strips.new(act.name, 1, act)
            strip.action_frame_start = 1
            strip.action_frame_end = 61
        self.arm.animation_data.action = act_idle

    def finish(self, dist=2.8, height=1.18):
        self.bake_actions()
        render_preview(self.name, dist=dist, height=height)
        export_fbx(self.name)


# ---------------------------------------------------------------------------
# Master Heritage Booth Pipeline (BaseBoothBuilder)
# ---------------------------------------------------------------------------

class BaseBoothBuilder:
    """
    Standardized exhibition booth enclosure (2.40m × 1.65m × 2.98m).
    Center front zone x ∈ [-0.42, +0.42], y ∈ [-0.30, +0.30] is kept clear
    for the animated Palestinian character standing on top of the 0.08m plinth.
    Back wall inner surface sits at y = +0.68; open face points toward -Y (Godot +Z).
    """

    def __init__(self, booth_name: str, mat_lib: MaterialLibrary):
        self.name = booth_name
        self.mats = mat_lib
        self.root = bpy.data.objects.new(f"{booth_name}_Root", None)
        bpy.context.collection.objects.link(self.root)
        self._build_shell()

    def att(self, obj):
        obj.parent = self.root
        return obj

    def _build_shell(self):
        hw = BOOTH_WIDTH * 0.5
        limestone = self.mats.limestone()
        marble = self.mats.marble_cream()
        tile = self.mats.aqsa_tile()
        tatreez = self.mats.tatreez()
        gold = self.mats.gold()
        brass = self.mats.brass()
        emerald = self.mats.emerald_plaque()

        # 1. Raised marble exhibition plinth floor + brass trim lip
        self.att(make_cube(f"{self.name}_Floor", (BOOTH_WIDTH, BOOTH_DEPTH, BOOTH_FLOOR_H),
                           loc=(0, 0, BOOTH_FLOOR_H * 0.5), mat=marble, bevel=0.012, uv_scale=0.6))
        self.att(make_cube(f"{self.name}_FrontLip", (BOOTH_WIDTH + 0.02, 0.05, 0.03),
                           loc=(0, -BOOTH_DEPTH * 0.5 + 0.02, BOOTH_FLOOR_H + 0.004), mat=gold))

        # 2. Back limestone wall + lower Quds ceramic tile dado + Tatreez upper frieze
        self.att(make_cube(f"{self.name}_BackWall", (BOOTH_WIDTH, 0.14, BOOTH_CORNICE_TOP),
                           loc=(0, BOOTH_BACK_Y + 0.07, BOOTH_CORNICE_TOP * 0.5), mat=limestone, uv_scale=0.45))
        self.att(make_cube(f"{self.name}_TileDado", (BOOTH_WIDTH - 0.16, 0.03, 0.72),
                           loc=(0, BOOTH_BACK_Y - 0.01, BOOTH_FLOOR_H + 0.36), mat=tile, planar_uv=True))
        self.att(make_cube(f"{self.name}_DadoTrim", (BOOTH_WIDTH - 0.12, 0.045, 0.045),
                           loc=(0, BOOTH_BACK_Y - 0.018, BOOTH_FLOOR_H + 0.73), mat=gold))
        self.att(make_cube(f"{self.name}_TatreezFrieze", (BOOTH_WIDTH - 0.12, 0.03, 0.24),
                           loc=(0, BOOTH_BACK_Y - 0.012, BOOTH_COL_TOP - 0.14), mat=tatreez, planar_uv=True))

        # 3. Low partial side wing walls framing the alcove without claustrophobia
        for sx, lbl in [(-1, "L"), (1, "R")]:
            wx = sx * (hw - 0.06)
            self.att(make_cube(f"{self.name}_SideWing_{lbl}", (0.12, 0.96, BOOTH_COL_TOP),
                               loc=(wx, BOOTH_BACK_Y - 0.42, BOOTH_COL_TOP * 0.5), mat=limestone, uv_scale=0.5))
            # Front carved columns with plinth & gilded capital
            cx = sx * (hw - 0.11)
            cy = -BOOTH_DEPTH * 0.5 + 0.11
            self.att(make_cube(f"{self.name}_ColBase_{lbl}", (0.26, 0.26, 0.22),
                               loc=(cx, cy, BOOTH_FLOOR_H + 0.11), mat=limestone, bevel=0.015))
            self.att(make_cylinder(f"{self.name}_ColShaft_{lbl}", 0.092, 0.084, BOOTH_COL_TOP - 0.52,
                                   loc=(cx, cy, BOOTH_FLOOR_H + 0.22 + (BOOTH_COL_TOP - 0.52) * 0.5), mat=marble))
            self.att(make_cube(f"{self.name}_ColCap_{lbl}", (0.26, 0.26, 0.18),
                               loc=(cx, cy, BOOTH_COL_TOP - 0.09), mat=gold, bevel=0.02))
            # Low brass corner bollard accent
            self.att(make_cylinder(f"{self.name}_Bollard_{lbl}", 0.04, 0.028, 0.46,
                                   loc=(sx * (hw - 0.34), -BOOTH_DEPTH * 0.5 + 0.12, BOOTH_FLOOR_H + 0.23), mat=brass))
            self.att(make_sphere(f"{self.name}_BollardOrb_{lbl}", 0.045,
                                 loc=(sx * (hw - 0.34), -BOOTH_DEPTH * 0.5 + 0.12, BOOTH_FLOOR_H + 0.48), mat=gold))

        # 4. Top header beam, canopy roof, and Arabic signboard frame (Label3D mounts in front!)
        self.att(make_cube(f"{self.name}_Canopy", (BOOTH_WIDTH + 0.08, BOOTH_DEPTH + 0.08, 0.18),
                           loc=(0, 0, BOOTH_COL_TOP + 0.09), mat=limestone, bevel=0.02, uv_scale=0.5))
        self.att(make_cube(f"{self.name}_HeaderPlaque", (BOOTH_WIDTH - 0.22, 0.09, 0.44),
                           loc=(0, -BOOTH_DEPTH * 0.5 + 0.04, BOOTH_COL_TOP + 0.24), mat=emerald, bevel=0.015))
        self.att(make_cube(f"{self.name}_HeaderTrimTop", (BOOTH_WIDTH - 0.16, 0.11, 0.04),
                           loc=(0, -BOOTH_DEPTH * 0.5 + 0.04, BOOTH_COL_TOP + 0.47), mat=gold))
        self.att(make_cube(f"{self.name}_HeaderTrimBot", (BOOTH_WIDTH - 0.16, 0.11, 0.04),
                           loc=(0, -BOOTH_DEPTH * 0.5 + 0.04, BOOTH_COL_TOP + 0.01), mat=gold))

        # Overhead recessed spotlight hood
        self.att(make_cylinder(f"{self.name}_SpotHood", 0.09, 0.055, 0.12, 14,
                               loc=(0, -0.35, BOOTH_COL_TOP - 0.08), rot=(math.radians(-22), 0, 0), mat=brass))
        self.att(make_sphere(f"{self.name}_SpotBulb", 0.045, loc=(0, -0.33, BOOTH_COL_TOP - 0.13), mat=self.mats.lantern_glow()))

    def finish(self, dist=3.8, height=1.55):
        render_preview(self.name, dist=dist, height=height)
        export_fbx(self.name)


# ---------------------------------------------------------------------------
# 7 Original Heritage Models (Preserved & Upgraded via BaseCharacterBuilder)
# ---------------------------------------------------------------------------

def build_hakawati(tex):
    clear_scene()
    mats = MaterialLibrary(tex)
    ch = BaseCharacterBuilder("Hakawati", mats)
    skin = mats.skin_warm()
    robe = mats.make("Mat_ThobeOliveIvory", (0.86, 0.80, 0.67, 1.0), roughness=0.78)
    sadiri = mats.make("Mat_Sadiri", image_key="sadiri", roughness=0.68)
    belt = mats.make("Mat_GoldSilk", (0.82, 0.58, 0.16, 1.0), metallic=0.25, roughness=0.42)
    shoe = mats.make("Mat_LeatherDark", (0.24, 0.13, 0.08, 1.0), roughness=0.52)
    beard = mats.make("Mat_SilverBeard", (0.72, 0.71, 0.69, 1.0), roughness=0.80)
    tarboosh = mats.make("Mat_TarbooshRed", (0.64, 0.08, 0.11, 1.0), roughness=0.72)
    gold = mats.gold()
    wood = mats.walnut()
    page = mats.parchment()

    ch.build_body(skin, robe, belt, shoe, beard_mat=beard)
    ch.attach(make_cylinder("SadiriVest", 0.205, 0.225, 0.34, loc=(0, -0.01, 1.11), mat=sadiri, uv_scale=1.6), "Spine")
    ch.attach(make_cylinder("Tarboosh", 0.135, 0.118, 0.16, loc=(0, -0.01, 1.66), mat=tarboosh), "Head")
    ch.attach(make_cylinder("TarbooshTassel", 0.016, 0.008, 0.12, 8, loc=(0.09, -0.02, 1.65), rot=(0, math.radians(-22), 0), mat=shoe), "Head")
    ch.attach(make_cube("StoryBookCover", (0.24, 0.30, 0.05), loc=(0.30, -0.22, 1.03), rot=(math.radians(-28), math.radians(-12), math.radians(-16)), mat=gold, bevel=0.008), "ArmL")
    ch.attach(make_cube("StoryBookPages", (0.21, 0.27, 0.036), loc=(0.30, -0.225, 1.042), rot=(math.radians(-28), math.radians(-12), math.radians(-16)), mat=page), "ArmL")
    ch.attach(make_cylinder("HakawatiStaff", 0.020, 0.024, 1.48, 12, loc=(-0.34, -0.14, 0.78), rot=(math.radians(8), 0, math.radians(-4)), mat=wood), "ArmR")
    ch.attach(make_sphere("StaffKnob", 0.042, loc=(-0.39, -0.24, 1.50), mat=gold), "ArmR")
    ch.finish(dist=2.8, height=1.15)


def build_farmer_olive(tex, include_attached_tree=False):
    clear_scene()
    mats = MaterialLibrary(tex)
    ch = BaseCharacterBuilder("Farmer_Olive", mats)
    skin = mats.make("Mat_SkinOlive", (0.72, 0.52, 0.38, 1.0), roughness=0.58)
    abaya = mats.make("Mat_FarmerAbaya", (0.23, 0.29, 0.20, 1.0), roughness=0.80)
    keff = mats.make("Mat_Keffiyeh", image_key="keffiyeh", roughness=0.82)
    belt = mats.make("Mat_LeatherBelt", (0.35, 0.21, 0.11, 1.0), roughness=0.55)
    shoe = mats.make("Mat_LeatherDark", (0.24, 0.13, 0.08, 1.0), roughness=0.52)
    beard = mats.make("Mat_BeardBrown", (0.18, 0.13, 0.10, 1.0), roughness=0.80)
    agal = mats.make("Mat_AgalBlack", (0.06, 0.06, 0.07, 1.0), roughness=0.65)
    leaf = mats.make("Mat_OliveLeaf", (0.36, 0.49, 0.34, 1.0), roughness=0.65)
    olive_fruit = mats.make("Mat_OliveFruit", (0.18, 0.26, 0.12, 1.0), roughness=0.35)
    wicker = mats.make("Mat_WickerBasket", (0.64, 0.47, 0.25, 1.0), roughness=0.85)

    ch.build_body(skin, abaya, belt, shoe, beard_mat=beard)
    ch.attach(make_sphere("KeffiyehHead", 0.165, scale=(1.05, 1.08, 1.0), loc=(0, 0.02, 1.54), mat=keff, uv_scale=1.8), "Head")
    ch.attach(make_cylinder("KeffiyehDrape", 0.25, 0.16, 0.34, loc=(0, 0.06, 1.38), rot=(math.radians(-10), 0, 0), mat=keff, uv_scale=1.8), "Head")
    ch.attach(make_torus("AgalRing", 0.145, 0.024, loc=(0, -0.01, 1.62), rot=(math.radians(8), 0, 0), mat=agal), "Head")
    ch.attach(make_cube("KeffiyehShawlL", (0.11, 0.06, 0.42), loc=(0.14, -0.17, 1.15), rot=(math.radians(10), 0, math.radians(-10)), mat=keff, bevel=0.015, uv_scale=2.2), "Spine")
    ch.attach(make_cube("KeffiyehShawlR", (0.11, 0.06, 0.42), loc=(-0.14, -0.17, 1.15), rot=(math.radians(10), 0, math.radians(10)), mat=keff, bevel=0.015, uv_scale=2.2), "Spine")

    # Compact olive harvest basket + fresh olive sprig held cleanly in hand (fits inside Booth_Olive with zero wall clipping!)
    ch.attach(make_cylinder("HarvestBasket", 0.10, 0.14, 0.14, 14, loc=(0.31, -0.18, 0.96), mat=wicker), "ArmL")
    for oi, (ox, oy, oz) in enumerate([(0.27, -0.18, 1.04), (0.34, -0.16, 1.04), (0.31, -0.22, 1.04), (0.30, -0.14, 1.05)]):
        ch.attach(make_sphere(f"BasketOlive_{oi}", 0.026, 8, 6, scale=(0.9, 0.9, 1.25), loc=(ox, oy, oz), mat=olive_fruit), "ArmL")
    ch.attach(make_cylinder("OliveSprigStem", 0.010, 0.008, 0.36, 8, loc=(-0.31, -0.17, 1.05), rot=(math.radians(-28), math.radians(14), 0), mat=mats.walnut()), "ArmR")
    for li, lz in enumerate([1.08, 1.15, 1.20]):
        ch.attach(make_sphere(f"SprigLeaf_{li}", 0.045, 8, 6, scale=(1.4, 0.25, 0.55), loc=(-0.31 + (0.04 if li % 2 == 0 else -0.04), -0.22, lz), mat=leaf), "ArmR")

    if include_attached_tree:
        bark = mats.make("Mat_OliveBark", image_key="olive_bark", roughness=0.90)
        ch.attach(make_cylinder("OliveTrunkBase", 0.17, 0.11, 0.65, 12, loc=(0.68, 0.10, 0.32), mat=bark), "Root")
        ch.attach(make_sphere("OliveCanopy_0", 0.34, scale=(1.18, 1.0, 0.72), loc=(0.75, 0.08, 1.56), mat=leaf), "Root")

    ch.finish(dist=2.8, height=1.18)


def build_poet_adib(tex):
    clear_scene()
    mats = MaterialLibrary(tex)
    ch = BaseCharacterBuilder("Poet_Adib", mats)
    skin = mats.make("Mat_SkinWarm", (0.78, 0.58, 0.44, 1.0), roughness=0.55)
    coat = mats.make("Mat_PoetCoat", (0.14, 0.18, 0.28, 1.0), roughness=0.68)
    scarf = mats.make("Mat_PoetScarf", (0.91, 0.87, 0.79, 1.0), roughness=0.72)
    shoe = mats.make("Mat_ShoeBlack", (0.09, 0.09, 0.10, 1.0), roughness=0.40)
    hair = mats.make("Mat_HairDark", (0.11, 0.09, 0.08, 1.0), roughness=0.72)
    gold = mats.gold()
    page = mats.parchment()
    cover = mats.make("Mat_BookCrimson", (0.52, 0.10, 0.13, 1.0), roughness=0.55)

    ch.build_body(skin, coat, scarf, shoe, beard_mat=None)
    ch.attach(make_sphere("PoetHair", 0.156, scale=(1.02, 1.06, 0.82), loc=(0, 0.02, 1.56), mat=hair), "Head")
    ch.attach(make_torus("NeckScarf", 0.125, 0.045, loc=(0, -0.02, 1.32), mat=scarf), "Spine")
    ch.attach(make_cube("ScarfTail", (0.08, 0.03, 0.36), loc=(0.08, -0.17, 1.15), rot=(math.radians(8), 0, math.radians(-8)), mat=scarf, bevel=0.01), "Spine")
    ch.attach(make_cube("DiwanLeft", (0.14, 0.22, 0.02), loc=(0.24, -0.24, 1.03), rot=(math.radians(-30), math.radians(-18), math.radians(-12)), mat=page), "ArmL")
    ch.attach(make_cube("DiwanRight", (0.14, 0.22, 0.02), loc=(0.36, -0.22, 1.05), rot=(math.radians(-30), math.radians(18), math.radians(-12)), mat=page), "ArmL")
    ch.attach(make_cube("DiwanCover", (0.29, 0.24, 0.018), loc=(0.30, -0.23, 1.02), rot=(math.radians(-30), 0, math.radians(-12)), mat=cover), "ArmL")
    ch.attach(make_cylinder("QuillShaft", 0.008, 0.005, 0.28, 8, loc=(-0.31, -0.19, 1.08), rot=(math.radians(-42), math.radians(16), math.radians(18)), mat=gold), "ArmR")
    ch.attach(make_sphere("QuillPlume", 0.045, 10, 8, scale=(0.35, 1.65, 0.72), loc=(-0.34, -0.28, 1.19), rot=(math.radians(-42), 0, math.radians(18)), mat=scarf), "ArmR")
    for i, (px, py, pz, rx, ry, rz) in enumerate([
        (0.42, -0.12, 1.42, 16, 28, 22),
        (-0.40, -0.10, 1.50, -22, 14, -30),
        (0.16, -0.32, 1.68, 28, -18, 12),
    ]):
        ch.attach(make_cube(f"FloatingPoem_{i}", (0.13, 0.18, 0.006), loc=(px, py, pz),
                            rot=(math.radians(rx), math.radians(ry), math.radians(rz)), mat=page), "Prop")
    ch.finish(dist=2.8, height=1.2)


def build_artist_tatreez(tex):
    clear_scene()
    mats = MaterialLibrary(tex)
    ch = BaseCharacterBuilder("Artist_Tatreez", mats)
    skin = mats.make("Mat_SkinWarm", (0.79, 0.59, 0.46, 1.0), roughness=0.56)
    thobe = mats.tatreez()
    belt = mats.make("Mat_CrimsonBelt", (0.74, 0.12, 0.16, 1.0), roughness=0.65)
    shawl = mats.make("Mat_ShashWhite", (0.95, 0.92, 0.86, 1.0), roughness=0.76)
    shoe = mats.make("Mat_LeatherBrown", (0.30, 0.16, 0.10, 1.0), roughness=0.52)
    wood_hoop = mats.make("Mat_HoopWood", (0.62, 0.41, 0.22, 1.0), roughness=0.52)
    gold = mats.gold()

    ch.build_body(skin, thobe, belt, shoe, beard_mat=None, female=True)
    ch.attach(make_sphere("HeadShawl", 0.162, scale=(1.04, 1.06, 1.02), loc=(0, 0.025, 1.53), mat=shawl), "Head")
    ch.attach(make_cylinder("ShawlFlow", 0.26, 0.15, 0.56, loc=(0, 0.13, 1.28), rot=(math.radians(-16), 0, 0), mat=shawl), "Head")
    for ci, ang in enumerate([-26, -13, 0, 13, 26]):
        rad = math.radians(ang)
        ch.attach(make_cylinder(f"GoldCoin_{ci}", 0.020, 0.020, 0.008, 10,
                                loc=(math.sin(rad) * 0.13, -math.cos(rad) * 0.138, 1.58),
                                rot=(math.radians(82), 0, rad), mat=gold), "Head")
    ch.attach(make_torus("EmbroideryHoop", 0.18, 0.018, loc=(-0.18, -0.29, 1.08), rot=(math.radians(72), 0, math.radians(18)), mat=wood_hoop), "ArmR")
    ch.attach(make_cylinder("HoopCanvas", 0.175, 0.175, 0.010, loc=(-0.18, -0.29, 1.08), rot=(math.radians(72), 0, math.radians(18)), mat=thobe, uv_scale=2.5), "ArmR")
    ch.attach(make_cylinder("HoopClasp", 0.015, 0.015, 0.05, 8, loc=(-0.18, -0.24, 1.26), rot=(0, math.radians(90), 0), mat=gold), "ArmR")
    ch.finish(dist=2.8, height=1.18)


def build_historian_quds(tex):
    clear_scene()
    mats = MaterialLibrary(tex)
    ch = BaseCharacterBuilder("Historian_Quds", mats)
    skin = mats.make("Mat_SkinWarm", (0.75, 0.54, 0.40, 1.0), roughness=0.58)
    robe = mats.make("Mat_ScholarNavy", (0.12, 0.24, 0.34, 1.0), roughness=0.72)
    belt = mats.make("Mat_CrimsonTrim", (0.58, 0.12, 0.14, 1.0), roughness=0.60)
    turban = mats.make("Mat_TurbanCream", (0.93, 0.89, 0.80, 1.0), roughness=0.78)
    shoe = mats.make("Mat_LeatherDark", (0.24, 0.14, 0.08, 1.0), roughness=0.52)
    beard = mats.make("Mat_BeardChestnut", (0.30, 0.22, 0.16, 1.0), roughness=0.80)
    brass = mats.brass()
    lantern_glow = mats.lantern_glow()
    map_mat = mats.parchment()

    ch.build_body(skin, robe, belt, shoe, beard_mat=beard)
    ch.attach(make_torus("TurbanWrap", 0.125, 0.062, loc=(0, 0.0, 1.61), mat=turban), "Head")
    ch.attach(make_sphere("TurbanCap", 0.125, scale=(1.0, 1.0, 0.72), loc=(0, 0.0, 1.64), mat=belt), "Head")
    ch.attach(make_torus("LanternHandle", 0.04, 0.008, 14, 6, loc=(-0.33, -0.18, 1.08), rot=(math.radians(90), 0, 0), mat=brass), "ArmR")
    ch.attach(make_cylinder("LanternRoof", 0.10, 0.018, 0.08, 6, loc=(-0.33, -0.18, 1.02), mat=brass), "ArmR")
    ch.attach(make_cylinder("LanternGlass", 0.068, 0.068, 0.15, 6, loc=(-0.33, -0.18, 0.91), mat=lantern_glow), "ArmR")
    ch.attach(make_cylinder("LanternBase", 0.092, 0.075, 0.04, 6, loc=(-0.33, -0.18, 0.82), mat=brass), "ArmR")
    ch.attach(make_cylinder("RolledMap", 0.042, 0.042, 0.42, 14, loc=(0.30, -0.19, 1.02), rot=(math.radians(24), math.radians(60), math.radians(-18)), mat=map_mat, uv_scale=2.2), "ArmL")
    ch.attach(make_cylinder("MapRibbon", 0.046, 0.046, 0.045, 14, loc=(0.30, -0.19, 1.02), rot=(math.radians(24), math.radians(60), math.radians(-18)), mat=belt), "ArmL")
    ch.attach(make_cylinder("BrassSpyglass", 0.032, 0.020, 0.28, 12, loc=(0.24, -0.24, 0.94), rot=(math.radians(-68), math.radians(-12), math.radians(20)), mat=brass), "ArmL")
    ch.finish(dist=2.8, height=1.18)


def _add_float_rotate(obj, prefix: str, float_amp=0.14, frames=121):
    obj.animation_data_create()
    act = bpy.data.actions.new(name=f"{prefix}_Float_Rotate")
    act.use_fake_user = True
    obj.animation_data.action = act
    base_z = obj.location.z
    obj.rotation_mode = "XYZ"
    for i in range(9):
        frac = i / 8.0
        f = int(1 + frac * (frames - 1))
        obj.location.z = base_z + float_amp * math.sin(frac * 2.0 * math.pi)
        obj.rotation_euler = (0.0, 0.0, frac * 2.0 * math.pi)
        obj.keyframe_insert(data_path="location", frame=f)
        obj.keyframe_insert(data_path="rotation_euler", frame=f)
    if act.fcurves:
        for fc in act.fcurves:
            if fc.data_path == "rotation_euler":
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"


def build_landmark_aqsa_dome(tex):
    clear_scene()
    mats = MaterialLibrary(tex)
    root = build_dome_of_rock_assembly("AqsaDome_Beacon", None, mats, loc=(0, 0, 0.16), scale=1.0)
    glow_ring = mats.make("Mat_BeaconAura", (0.95, 0.78, 0.25, 1.0), emission=(1.0, 0.78, 0.24, 1.0), emission_strength=3.0)
    ring = make_torus("BeaconRing", 1.28, 0.03, loc=(0, 0, 0.02), mat=glow_ring)
    ring.parent = root
    _add_float_rotate(root, "Landmark_AqsaDome", 0.14, 121)
    render_preview("Landmark_AqsaDome", dist=4.6, height=1.7)
    export_fbx("Landmark_AqsaDome")


def build_olive_token():
    clear_scene()
    mats = MaterialLibrary({})
    root = bpy.data.objects.new("OliveToken_Root", None)
    bpy.context.collection.objects.link(root)
    gold_stem = mats.gold()
    leaf_glow = mats.make("Mat_TokenLeafGlow", (0.28, 0.56, 0.24, 1.0), metallic=0.25, roughness=0.32, emission=(0.35, 0.70, 0.26, 1.0), emission_strength=0.45)
    olive_gold = mats.make("Mat_TokenOliveGem", (0.94, 0.70, 0.12, 1.0), metallic=0.72, roughness=0.18, emission=(0.98, 0.72, 0.14, 1.0), emission_strength=0.65)
    halo_mat = mats.make("Mat_TokenHalo", (1.0, 0.80, 0.24, 1.0), emission=(1.0, 0.78, 0.22, 1.0), emission_strength=1.5)
    pts = [Vector((math.sin(((i / 8.0) - 0.5) * 2.1) * 0.24, 0.0, ((i / 8.0) - 0.5) * 0.62)) for i in range(9)]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        d = b - a
        seg = make_cylinder(f"BranchSeg_{i}", 0.020, 0.017, d.length * 1.12, 10, loc=(a + b) * 0.5, rot=d.to_track_quat("Z", "Y").to_euler(), mat=gold_stem)
        seg.parent = root
    for i in range(1, 8):
        p = pts[i]
        side = 1.0 if i % 2 == 0 else -1.0
        lf = make_sphere(f"OliveLeaf_{i}", 0.09, 12, 8, scale=(1.55, 0.22, 0.52), loc=(p.x + side * 0.14, 0.0, p.z + 0.03), rot=(0.0, side * math.radians(-28), side * math.radians(15)), mat=leaf_glow)
        lf.parent = root
    for idx, (ox, oy, oz) in enumerate([(-0.07, -0.05, -0.04), (0.08, 0.05, 0.10), (-0.06, 0.04, 0.20)]):
        ol = make_sphere(f"GoldenOlive_{idx}", 0.052, 12, 10, scale=(0.82, 0.82, 1.25), loc=(ox, oy, oz), mat=olive_gold)
        ol.parent = root
    for r, t, rot, m in [(0.36, 0.018, (math.radians(90), 0, 0), halo_mat), (0.28, 0.010, (math.radians(40), math.radians(30), 0), gold_stem)]:
        h = make_torus("TokenHalo", r, t, rot=rot, mat=m)
        h.parent = root
    _add_float_rotate(root, "OliveToken", 0.10, 91)
    render_preview("OliveToken", dist=1.8, height=0.2)
    export_fbx("OliveToken")


# ---------------------------------------------------------------------------
# 5 Luxury Heritage Booth Builders (Using BaseBoothBuilder)
# ---------------------------------------------------------------------------

def build_booth_hakawati(tex):
    """Booth 1: Storytelling pavilion — Oriental rug, wooden bench, tea table, books, curtains, brass lanterns."""
    clear_scene()
    mats = MaterialLibrary(tex)
    b = BaseBoothBuilder("Booth_Hakawati", mats)
    wood = mats.walnut()
    brass = mats.brass()
    gold = mats.gold()
    velvet = mats.crimson_velvet()
    parch = mats.parchment()

    # Oriental rug covering the booth floor
    b.att(make_cube("Rug", (2.05, 1.38, 0.018), loc=(0, -0.06, BOOTH_FLOOR_H + 0.009), mat=mats.carpet(), planar_uv=True))

    # Carved wooden storytelling bench (left rear side — leaves center open for Hakawati)
    b.att(make_cube("BenchSeat", (0.76, 0.44, 0.07), loc=(-0.74, 0.28, BOOTH_FLOOR_H + 0.42), mat=wood, bevel=0.012))
    b.att(make_cube("BenchBack", (0.76, 0.06, 0.46), loc=(-0.74, 0.48, BOOTH_FLOOR_H + 0.68), mat=wood, bevel=0.01))
    b.att(make_cube("BenchCushion", (0.70, 0.38, 0.09), loc=(-0.74, 0.27, BOOTH_FLOOR_H + 0.49), mat=velvet, bevel=0.025))
    for lx in (-1.04, -0.44):
        for ly in (0.10, 0.46):
            b.att(make_cylinder(f"BenchLeg_{lx:.2f}_{ly:.2f}", 0.032, 0.026, 0.42, 10, loc=(lx, ly, BOOTH_FLOOR_H + 0.21), mat=wood))

    # Low wooden storytelling table on right side with brass dallah & stacked story books
    b.att(make_cylinder("TeaTableTop", 0.28, 0.28, 0.045, 8, loc=(0.76, 0.22, BOOTH_FLOOR_H + 0.50), mat=wood))
    b.att(make_cylinder("TeaTableStem", 0.055, 0.045, 0.48, 12, loc=(0.76, 0.22, BOOTH_FLOOR_H + 0.24), mat=wood))
    b.att(make_cylinder("TeaTableBase", 0.20, 0.16, 0.05, 12, loc=(0.76, 0.22, BOOTH_FLOOR_H + 0.025), mat=wood))
    # Brass dallah (coffee pot)
    b.att(make_cylinder("DallahBody", 0.055, 0.034, 0.18, 14, loc=(0.70, 0.22, BOOTH_FLOOR_H + 0.61), mat=brass))
    b.att(make_cylinder("DallahLid", 0.038, 0.010, 0.08, 12, loc=(0.70, 0.22, BOOTH_FLOOR_H + 0.73), mat=gold))
    # Stacked storybooks
    b.att(make_cube("StoryBookStack1", (0.20, 0.26, 0.05), loc=(0.82, 0.18, BOOTH_FLOOR_H + 0.545), rot=(0, 0, math.radians(18)), mat=velvet, bevel=0.005))
    b.att(make_cube("StoryBookStack2", (0.17, 0.22, 0.042), loc=(0.82, 0.18, BOOTH_FLOOR_H + 0.59), rot=(0, 0, math.radians(-14)), mat=parch, bevel=0.005))

    # Flanking velvet corner drapes & warm hanging brass lanterns
    for sx, lbl in [(-1, "L"), (1, "R")]:
        b.att(make_cylinder(f"Curtain_{lbl}", 0.14, 0.09, 2.28, 14, loc=(sx * 0.96, -0.52, BOOTH_FLOOR_H + 1.14), mat=velvet))
        make_lantern_geometry(f"Lantern_{lbl}", b.root, mats, loc=(sx * 0.78, -0.44, 2.02), scale=0.88, chain_len=0.40)

    # Decorative tatreez medallion tapestry centered on back wall behind storyteller
    b.att(make_cube("BackTapestryFrame", (0.86, 0.04, 1.06), loc=(0, BOOTH_BACK_Y - 0.02, 1.66), mat=gold, bevel=0.01))
    b.att(make_cube("BackTapestry", (0.76, 0.045, 0.96), loc=(0, BOOTH_BACK_Y - 0.028, 1.66), mat=mats.carpet(), planar_uv=True))

    b.finish()


def build_booth_olive(tex):
    """Booth 2: Land & Olive pavilion — Jerusalem stone planter, ancient gnarled olive tree, terracotta amphora jars."""
    clear_scene()
    mats = MaterialLibrary(tex)
    b = BaseBoothBuilder("Booth_Olive", mats)
    limestone = mats.limestone()
    bark = mats.make("Mat_OliveBark", image_key="olive_bark", roughness=0.90)
    leaf = mats.make("Mat_OliveLeaf", (0.34, 0.48, 0.31, 1.0), roughness=0.66)
    leaf_silver = mats.make("Mat_OliveLeafSilver", (0.55, 0.65, 0.50, 1.0), roughness=0.56)
    olive_fruit = mats.make("Mat_OliveFruit", (0.18, 0.28, 0.12, 1.0), roughness=0.35)
    soil = mats.make("Mat_Soil", (0.42, 0.33, 0.22, 1.0), roughness=0.94)
    terra = mats.terracotta()

    # Raised stone terrace planter on left side
    b.att(make_cylinder("PlanterWall", 0.52, 0.54, 0.42, 8, loc=(-0.64, 0.18, BOOTH_FLOOR_H + 0.21), mat=limestone, uv_scale=0.9))
    b.att(make_cylinder("PlanterSoil", 0.46, 0.46, 0.08, 8, loc=(-0.64, 0.18, BOOTH_FLOOR_H + 0.41), mat=soil))

    # Ancient gnarled Palestinian olive tree rooted in planter
    tx, ty = -0.64, 0.18
    tz0 = BOOTH_FLOOR_H + 0.42
    b.att(make_cylinder("TreeTrunk1", 0.13, 0.09, 0.62, 12, loc=(tx, ty, tz0 + 0.30), rot=(math.radians(6), math.radians(10), 0), mat=bark))
    b.att(make_cylinder("TreeTrunk2", 0.09, 0.06, 0.58, 10, loc=(tx + 0.05, ty - 0.02, tz0 + 0.80), rot=(math.radians(-8), math.radians(-8), 0), mat=bark))
    b.att(make_cylinder("TreeBranch1", 0.055, 0.028, 0.52, 8, loc=(tx - 0.14, ty - 0.05, tz0 + 1.08), rot=(math.radians(8), math.radians(-38), 0), mat=bark))
    b.att(make_cylinder("TreeBranch2", 0.052, 0.026, 0.50, 8, loc=(tx + 0.24, ty + 0.06, tz0 + 1.12), rot=(math.radians(-10), math.radians(36), 0), mat=bark))
    for ci, (ox, oy, oz, rad, lm) in enumerate([
        (0.02, 0.0, 1.48, 0.34, leaf),
        (-0.26, -0.05, 1.32, 0.26, leaf_silver),
        (0.30, 0.05, 1.34, 0.28, leaf_silver),
        (-0.04, 0.18, 1.38, 0.25, leaf),
        (0.06, -0.18, 1.36, 0.23, leaf),
    ]):
        b.att(make_sphere(f"Canopy_{ci}", rad, scale=(1.18, 0.96, 0.72), loc=(tx + ox, ty + oy, tz0 + oz), mat=lm))
        for oi in (-0.07, 0.07):
            b.att(make_sphere(f"OliveFruit_{ci}_{oi:+.2f}", 0.025, 8, 6, scale=(0.85, 0.85, 1.25), loc=(tx + ox + oi, ty + oy - 0.11, tz0 + oz - rad * 0.55), mat=olive_fruit))

    # Three sculpted terracotta olive-oil amphora jars on right side
    jar_specs = [
        (0.74, 0.24, 0.20, 0.62),
        (0.92, -0.10, 0.15, 0.44),
        (0.56, 0.40, 0.14, 0.36),
    ]
    for ji, (jx, jy, jr, jh) in enumerate(jar_specs):
        b.att(make_sphere(f"JarBody_{ji}", jr, scale=(1.0, 1.0, 1.32), loc=(jx, jy, BOOTH_FLOOR_H + jr * 1.15), mat=terra))
        b.att(make_cylinder(f"JarNeck_{ji}", jr * 0.42, jr * 0.34, jh * 0.35, 14, loc=(jx, jy, BOOTH_FLOOR_H + jh * 0.76), mat=terra))
        b.att(make_torus(f"JarRim_{ji}", jr * 0.38, jr * 0.10, 16, 8, loc=(jx, jy, BOOTH_FLOOR_H + jh * 0.93), mat=terra))

    # Small woven olive harvest mat on floor
    b.att(make_cube("HarvestMat", (1.20, 0.72, 0.015), loc=(0.24, -0.16, BOOTH_FLOOR_H + 0.008), mat=mats.make("Mat_StrawMat", (0.76, 0.64, 0.38, 1.0), roughness=0.92)))

    # Hanging lantern right side
    make_lantern_geometry("OliveLantern", b.root, mats, loc=(0.76, -0.42, 2.12), scale=0.80, chain_len=0.35)
    b.finish()


def build_booth_poetry(tex):
    """Booth 3: Literature & Poetry pavilion — classic walnut desk, manuscripts, stacked books, golden candelabra."""
    clear_scene()
    mats = MaterialLibrary(tex)
    b = BaseBoothBuilder("Booth_Poetry", mats)
    wood = mats.walnut()
    gold = mats.gold()
    brass = mats.brass()
    parch = mats.parchment()
    crimson = mats.crimson_velvet()
    emerald = mats.emerald_plaque()

    # Refined runner rug
    b.att(make_cube("PoetryRug", (1.90, 1.25, 0.016), loc=(0, -0.04, BOOTH_FLOOR_H + 0.008), mat=mats.carpet(), planar_uv=True))

    # Classic walnut writer's desk positioned on right side (Poet stands cleanly left-center!)
    dx, dy = 0.68, 0.16
    b.att(make_cube("DeskTop", (0.82, 0.56, 0.055), loc=(dx, dy, BOOTH_FLOOR_H + 0.78), mat=wood, bevel=0.01))
    b.att(make_cube("DeskDrawer", (0.74, 0.48, 0.14), loc=(dx, dy, BOOTH_FLOOR_H + 0.69), mat=wood, bevel=0.008))
    b.att(make_sphere("DrawerPull", 0.020, loc=(dx, dy - 0.25, BOOTH_FLOOR_H + 0.69), mat=gold))
    for lx in (dx - 0.34, dx + 0.34):
        for ly in (dy - 0.21, dy + 0.21):
            b.att(make_cylinder(f"DeskLeg_{lx:.2f}_{ly:.2f}", 0.028, 0.036, 0.76, 10, loc=(lx, ly, BOOTH_FLOOR_H + 0.38), mat=wood))

    # Open manuscript, rolled parchment scrolls, brass inkwell & quill on desk
    b.att(make_cube("OpenManuscript", (0.34, 0.24, 0.018), loc=(dx - 0.08, dy - 0.06, BOOTH_FLOOR_H + 0.82), rot=(0, 0, math.radians(-10)), mat=parch))
    b.att(make_cylinder("Scroll1", 0.028, 0.028, 0.32, 12, loc=(dx + 0.22, dy + 0.06, BOOTH_FLOOR_H + 0.84), rot=(math.radians(90), 0, math.radians(24)), mat=parch))
    b.att(make_cylinder("Scroll2", 0.026, 0.026, 0.28, 12, loc=(dx + 0.18, dy + 0.12, BOOTH_FLOOR_H + 0.87), rot=(math.radians(90), 0, math.radians(12)), mat=parch))
    b.att(make_cylinder("Inkwell", 0.036, 0.026, 0.065, 10, loc=(dx - 0.26, dy + 0.12, BOOTH_FLOOR_H + 0.84), mat=brass))
    b.att(make_cylinder("DeskQuill", 0.007, 0.003, 0.24, 8, loc=(dx - 0.24, dy + 0.12, BOOTH_FLOOR_H + 0.94), rot=(math.radians(18), math.radians(-18), 0), mat=gold))

    # Tall classic book pedestal + 3-branch golden candelabra on left side
    px, py = -0.80, 0.24
    b.att(make_cylinder("BookPedestal", 0.22, 0.19, 0.72, 12, loc=(px, py, BOOTH_FLOOR_H + 0.36), mat=wood))
    b.att(make_cube("PedBook1", (0.28, 0.22, 0.055), loc=(px, py, BOOTH_FLOOR_H + 0.75), rot=(0, 0, math.radians(10)), mat=crimson, bevel=0.005))
    b.att(make_cube("PedBook2", (0.24, 0.20, 0.048), loc=(px, py, BOOTH_FLOOR_H + 0.80), rot=(0, 0, math.radians(-14)), mat=emerald, bevel=0.005))
    # Candelabra
    cz = BOOTH_FLOOR_H + 0.83
    b.att(make_cylinder("CandleBase", 0.095, 0.035, 0.06, 12, loc=(px, py, cz + 0.03), mat=brass))
    b.att(make_cylinder("CandleStem", 0.018, 0.014, 0.44, 10, loc=(px, py, cz + 0.26), mat=gold))
    b.att(make_cube("CandleCrossbar", (0.28, 0.022, 0.022), loc=(px, py, cz + 0.38), mat=gold, bevel=0.005))
    flame_mat = mats.make("Mat_CandleFlame", (1.0, 0.86, 0.42, 1.0), emission=(1.0, 0.72, 0.18, 1.0), emission_strength=6.0)
    wax_mat = mats.make("Mat_CandleWax", (0.96, 0.92, 0.80, 1.0), roughness=0.45)
    for cx_off in (-0.12, 0.0, 0.12):
        h = 0.18 if cx_off == 0.0 else 0.14
        b.att(make_cylinder(f"Wax_{cx_off:+.2f}", 0.016, 0.016, h, 10, loc=(px + cx_off, py, cz + 0.39 + h * 0.5), mat=wax_mat))
        b.att(make_sphere(f"Flame_{cx_off:+.2f}", 0.020, 8, 6, scale=(0.65, 0.65, 1.7), loc=(px + cx_off, py, cz + 0.41 + h), mat=flame_mat))

    # Framed poetic calligraphy parchment panel on back wall
    b.att(make_cube("PoemFrame", (0.92, 0.04, 0.70), loc=(0.0, BOOTH_BACK_Y - 0.02, 1.74), mat=gold, bevel=0.01))
    b.att(make_cube("PoemScrollArt", (0.82, 0.045, 0.60), loc=(0.0, BOOTH_BACK_Y - 0.028, 1.74), mat=parch, planar_uv=True))

    make_lantern_geometry("PoetryLantern", b.root, mats, loc=(0.0, -0.44, 2.22), scale=0.76, chain_len=0.30)
    b.finish()


def build_booth_tatreez(tex):
    """Booth 4: Palestinian Embroidery pavilion — 3 framed tatreez art panels, hanging thobe rack, standing hoop easel, silk basket."""
    clear_scene()
    mats = MaterialLibrary(tex)
    b = BaseBoothBuilder("Booth_Tatreez", mats)
    tat = mats.tatreez()
    gold = mats.gold()
    wood = mats.walnut()
    crimson = mats.crimson_velvet()
    cypress = mats.make("Mat_ThreadCypress", (0.14, 0.45, 0.24, 1.0), roughness=0.7)
    ivory_thread = mats.make("Mat_ThreadIvory", (0.94, 0.89, 0.76, 1.0), roughness=0.7)

    # Embroidered woven floor rug
    b.att(make_cube("TatreezFloorMat", (2.00, 1.32, 0.016), loc=(0, -0.05, BOOTH_FLOOR_H + 0.008), mat=mats.carpet(), planar_uv=True))

    # Three ornate framed Palestinian Tatreez panels across back wall
    for pi, (px, pw, ph) in enumerate([(-0.68, 0.50, 0.80), (0.0, 0.62, 0.94), (0.68, 0.50, 0.80)]):
        b.att(make_cube(f"TatFrame_{pi}", (pw + 0.08, 0.04, ph + 0.08), loc=(px, BOOTH_BACK_Y - 0.02, 1.66), mat=gold, bevel=0.01))
        b.att(make_cube(f"TatCanvas_{pi}", (pw, 0.045, ph), loc=(px, BOOTH_BACK_Y - 0.028, 1.66), mat=tat, planar_uv=True))

    # Wooden embroidery hoop easel standing on left side
    ex, ey = -0.78, 0.16
    b.att(make_cylinder("EaselLegL", 0.020, 0.018, 1.48, 8, loc=(ex - 0.14, ey + 0.08, BOOTH_FLOOR_H + 0.72), rot=(math.radians(-10), math.radians(10), 0), mat=wood))
    b.att(make_cylinder("EaselLegR", 0.020, 0.018, 1.48, 8, loc=(ex + 0.14, ey + 0.08, BOOTH_FLOOR_H + 0.72), rot=(math.radians(-10), math.radians(-10), 0), mat=wood))
    b.att(make_cylinder("EaselLegBack", 0.018, 0.016, 1.46, 8, loc=(ex, ey + 0.34, BOOTH_FLOOR_H + 0.70), rot=(math.radians(20), 0, 0), mat=wood))
    b.att(make_torus("DisplayHoop", 0.25, 0.022, loc=(ex, ey - 0.04, BOOTH_FLOOR_H + 1.06), rot=(math.radians(78), 0, math.radians(16)), mat=wood))
    b.att(make_cylinder("DisplayHoopFabric", 0.245, 0.245, 0.012, loc=(ex, ey - 0.04, BOOTH_FLOOR_H + 1.06), rot=(math.radians(78), 0, math.radians(16)), mat=tat, uv_scale=2.2))

    # Hanging traditional embroidered Thobe display rack on right side
    rx, ry = 0.78, 0.18
    b.att(make_cylinder("RackPost", 0.026, 0.022, 1.82, 10, loc=(rx, ry, BOOTH_FLOOR_H + 0.91), mat=wood))
    b.att(make_cylinder("RackBase", 0.22, 0.18, 0.06, 12, loc=(rx, ry, BOOTH_FLOOR_H + 0.03), mat=wood))
    b.att(make_cube("RackCrossbar", (0.64, 0.036, 0.036), loc=(rx, ry, BOOTH_FLOOR_H + 1.72), rot=(0, 0, math.radians(-16)), mat=gold, bevel=0.006))
    # Stylized hanging embroidered thobe garment
    b.att(make_cylinder("HangingThobeSkirt", 0.26, 0.17, 0.96, 16, loc=(rx, ry - 0.02, BOOTH_FLOOR_H + 1.08), mat=tat, uv_scale=1.2))
    b.att(make_cube("HangingThobeSleeves", (0.58, 0.08, 0.22), loc=(rx, ry - 0.02, BOOTH_FLOOR_H + 1.50), rot=(0, 0, math.radians(-16)), mat=crimson, bevel=0.02))

    # Basket of silk embroidery thread spools
    b.att(make_cylinder("ThreadBasket", 0.14, 0.18, 0.20, 14, loc=(-0.62, -0.22, BOOTH_FLOOR_H + 0.10), mat=mats.make("Mat_Wicker", (0.66, 0.48, 0.26, 1.0), roughness=0.86)))
    for si, (ox, oy, m) in enumerate([(-0.05, 0.02, crimson), (0.05, -0.02, gold), (0.0, 0.05, cypress), (0.02, -0.06, ivory_thread)]):
        b.att(make_cylinder(f"Spool_{si}", 0.032, 0.032, 0.14, 10, loc=(-0.62 + ox, -0.22 + oy, BOOTH_FLOOR_H + 0.23), mat=m))

    make_lantern_geometry("TatreezLantern", b.root, mats, loc=(0.0, -0.46, 2.24), scale=0.76, chain_len=0.28)
    b.finish()


def build_booth_quds(tex):
    """Booth 5: Jerusalem & History pavilion — Marble pedestal with miniature Dome of the Rock, antique maps, scroll amphora."""
    clear_scene()
    mats = MaterialLibrary(tex)
    b = BaseBoothBuilder("Booth_Quds", mats)
    marble = mats.marble_cream()
    gold = mats.gold()
    brass = mats.brass()
    parch = mats.parchment()
    aqsa_tile = mats.aqsa_tile()

    b.att(make_cube("QudsRug", (2.06, 1.38, 0.018), loc=(0, -0.06, BOOTH_FLOOR_H + 0.009), mat=mats.carpet(), planar_uv=True))

    # Octagonal Marble Pedestal holding the gleaming miniature Dome of the Rock (right side, Historian stands left-center!)
    mx, my = 0.56, 0.16
    b.att(make_cylinder("MiniPedBase", 0.46, 0.44, 0.16, 8, loc=(mx, my, BOOTH_FLOOR_H + 0.08), mat=marble))
    b.att(make_cylinder("MiniPedCol", 0.36, 0.36, 0.62, 8, loc=(mx, my, BOOTH_FLOOR_H + 0.47), mat=aqsa_tile, uv_scale=0.8))
    b.att(make_cylinder("MiniPedCap", 0.48, 0.46, 0.09, 8, loc=(mx, my, BOOTH_FLOOR_H + 0.82), mat=marble))
    b.att(make_torus("MiniPedGoldRing", 0.46, 0.018, 16, 8, loc=(mx, my, BOOTH_FLOOR_H + 0.86), mat=gold))
    # Miniature Dome of the Rock mounted cleanly atop marble pedestal!
    build_dome_of_rock_assembly("MiniAqsa", b.root, mats, loc=(mx, my, BOOTH_FLOOR_H + 0.86), scale=0.39, hollow_base=False)

    # Large antique historical map frames on back wall
    b.att(make_cube("MapFrameMain", (1.16, 0.04, 0.78), loc=(-0.18, BOOTH_BACK_Y - 0.02, 1.72), mat=gold, bevel=0.01))
    b.att(make_cube("MapCanvasMain", (1.06, 0.045, 0.68), loc=(-0.18, BOOTH_BACK_Y - 0.028, 1.72), mat=parch, planar_uv=True))
    b.att(make_cube("MapFrameSide", (0.52, 0.04, 0.66), loc=(0.74, BOOTH_BACK_Y - 0.02, 1.72), mat=gold, bevel=0.01))
    b.att(make_cube("MapCanvasSide", (0.44, 0.045, 0.56), loc=(0.74, BOOTH_BACK_Y - 0.028, 1.72), mat=aqsa_tile, planar_uv=True))

    # Brass urn holding rolled historical parchment maps (left rear corner)
    ux, uy = -0.88, 0.30
    b.att(make_cylinder("ScrollUrn", 0.16, 0.13, 0.48, 14, loc=(ux, uy, BOOTH_FLOOR_H + 0.24), mat=brass))
    b.att(make_torus("ScrollUrnRim", 0.14, 0.02, 16, 8, loc=(ux, uy, BOOTH_FLOOR_H + 0.48), mat=gold))
    for si, (rx, ry, oz) in enumerate([(14, -10, 0.54), (-12, 14, 0.58), (6, 8, 0.52)]):
        b.att(make_cylinder(f"MapScroll_{si}", 0.032, 0.032, 0.54, 10, loc=(ux + (si - 1) * 0.045, uy, BOOTH_FLOOR_H + oz), rot=(math.radians(rx), math.radians(ry), 0), mat=parch))

    # Two warm Jerusalem brass lanterns flanking the focal apse
    make_lantern_geometry("QudsLanternL", b.root, mats, loc=(-0.82, -0.44, 2.08), scale=0.88, chain_len=0.38)
    make_lantern_geometry("QudsLanternR", b.root, mats, loc=(0.82, -0.44, 2.08), scale=0.88, chain_len=0.38)
    b.finish()


# ---------------------------------------------------------------------------
# 4 Modular Pavilion Architectural Kit Modules (for Dynamic Hall Generation)
# ---------------------------------------------------------------------------

def build_pavilion_arch_bay(tex):
    """Reusable 3.00m wide × 3.50m tall Jerusalem stone arch bay module."""
    clear_scene()
    mats = MaterialLibrary(tex)
    root = bpy.data.objects.new("Pavilion_ArchBay_Root", None)
    bpy.context.collection.objects.link(root)

    limestone = mats.limestone()
    ablaq = mats.ablaq_dark()
    gold = mats.gold()
    tatreez = mats.tatreez()
    marble = mats.marble_cream()
    hw = PAVILION_BAY_WIDTH * 0.5

    def att(o):
        o.parent = root
        return o

    # Left & right stone piers
    for sx, lbl in [(-1, "L"), (1, "R")]:
        px = sx * (hw - 0.16)
        att(make_cube(f"PierBase_{lbl}", (0.38, 0.48, 0.34), loc=(px, 0, 0.17), mat=marble, bevel=0.015))
        att(make_cube(f"Pier_{lbl}", (0.32, 0.40, PAVILION_WALL_HEIGHT - 0.34), loc=(px, 0, 0.34 + (PAVILION_WALL_HEIGHT - 0.34) * 0.5), mat=limestone, uv_scale=0.5))
        att(make_cube(f"PierCap_{lbl}", (0.40, 0.48, 0.14), loc=(px, 0, 2.15), mat=gold, bevel=0.015))

    # Pointed ablaq stone arch spanning inner opening
    make_pointed_arch_voussoirs("BayArch", 2.52, 2.20, 0.90, 0.38, 13, limestone, ablaq, parent_obj=root)

    # Top spandrel cornice + tatreez border frieze at 3.50m
    att(make_cube("TopCornice", (PAVILION_BAY_WIDTH + 0.04, 0.48, 0.32), loc=(0, 0, PAVILION_WALL_HEIGHT - 0.16), mat=limestone, bevel=0.02, uv_scale=0.5))
    att(make_cube("TatreezBandF", (PAVILION_BAY_WIDTH, 0.04, 0.16), loc=(0, -0.24, PAVILION_WALL_HEIGHT - 0.20), mat=tatreez, planar_uv=True))
    att(make_cube("TatreezBandB", (PAVILION_BAY_WIDTH, 0.04, 0.16), loc=(0, 0.24, PAVILION_WALL_HEIGHT - 0.20), mat=tatreez, planar_uv=True))
    att(make_cube("GoldLip", (PAVILION_BAY_WIDTH + 0.06, 0.52, 0.05), loc=(0, 0, PAVILION_WALL_HEIGHT), mat=gold))

    render_preview("Pavilion_ArchBay", dist=4.8, height=1.8)
    export_fbx("Pavilion_ArchBay")


def build_pavilion_portal(tex):
    """Grand Walk-In Entrance Portal (6.60m wide × 3.50m side eaves, 4.15m central arch peak)."""
    clear_scene()
    mats = MaterialLibrary(tex)
    root = bpy.data.objects.new("Pavilion_Portal_Root", None)
    bpy.context.collection.objects.link(root)

    limestone = mats.limestone()
    ablaq = mats.ablaq_dark()
    marble = mats.marble_cream()
    gold = mats.gold()
    tile = mats.aqsa_tile()
    tatreez = mats.tatreez()
    brass = mats.brass()

    def att(o):
        o.parent = root
        return o

    # Grand flanking wing walls (open central gateway span = 3.20m wide × 3.15m tall!)
    for sx, lbl in [(-1, "L"), (1, "R")]:
        att(make_cube(f"WingWall_{lbl}", (1.65, 0.46, PAVILION_WALL_HEIGHT), loc=(sx * 2.45, 0, PAVILION_WALL_HEIGHT * 0.5), mat=limestone, uv_scale=0.45))
        att(make_cube(f"WingDado_{lbl}", (1.42, 0.50, 0.90), loc=(sx * 2.45, 0, 0.45), mat=tile, planar_uv=True))
        att(make_cube(f"WingTatreez_{lbl}", (1.44, 0.50, 0.26), loc=(sx * 2.45, 0, PAVILION_WALL_HEIGHT - 0.36), mat=tatreez, planar_uv=True))
        # Hanging Palestinian embroidered entrance banner
        att(make_cube(f"BannerRod_{lbl}", (0.78, 0.05, 0.05), loc=(sx * 2.42, -0.30, 2.75), mat=gold))
        att(make_cube(f"Banner_{lbl}", (0.64, 0.03, 1.56), loc=(sx * 2.42, -0.30, 1.94), mat=tatreez, planar_uv=True))

        # Inner twin gateway marble columns framing the entrance walk-through
        att(make_cube(f"GateColBase_{lbl}", (0.48, 0.58, 0.38), loc=(sx * 1.62, 0, 0.19), mat=marble, bevel=0.02))
        att(make_cylinder(f"GateColShaft_{lbl}", 0.18, 0.16, 1.92, loc=(sx * 1.62, -0.10, 1.34), mat=marble))
        att(make_cube(f"GateColCap_{lbl}", (0.50, 0.58, 0.22), loc=(sx * 1.62, 0, 2.40), mat=gold, bevel=0.02))

        # Standing warm brass pedestal lanterns welcoming players at threshold
        att(make_cylinder(f"PedStand_{lbl}", 0.18, 0.12, 0.88, 8, loc=(sx * 1.92, -0.66, 0.44), mat=brass))
        make_lantern_geometry(f"GateLantern_{lbl}", root, mats, loc=(sx * 1.92, -0.66, 1.06), scale=1.05, chain_len=0.0)

    # Central soaring pointed ablaq arch over the walk-through portal
    make_pointed_arch_voussoirs("PortalArch", 3.16, 2.38, 1.12, 0.52, 15, limestone, ablaq, parent_obj=root)

    # Central raised crowning frieze & golden dome emblem above doorway
    att(make_cube("PortalCrown", (3.85, 0.56, 0.54), loc=(0, 0, PAVILION_WALL_HEIGHT + 0.16), mat=limestone, bevel=0.025, uv_scale=0.45))
    att(make_cube("PortalSignBacking", (2.86, 0.10, 0.42), loc=(0, -0.29, PAVILION_WALL_HEIGHT + 0.16), mat=mats.emerald_plaque(), bevel=0.015))
    att(make_cube("PortalGoldTrim", (6.72, 0.58, 0.08), loc=(0, 0, PAVILION_WALL_HEIGHT + 0.46), mat=gold))
    att(make_cube("WingCorniceL", (1.72, 0.54, 0.18), loc=(-2.45, 0, PAVILION_WALL_HEIGHT + 0.04), mat=gold))
    att(make_cube("WingCorniceR", (1.72, 0.54, 0.18), loc=(2.45, 0, PAVILION_WALL_HEIGHT + 0.04), mat=gold))
    att(make_sphere("CrestOrb", 0.13, loc=(0, 0, PAVILION_WALL_HEIGHT + 0.62), mat=gold))
    att(make_crescent_finial("PortalCrescent", 0.16, (0, 0, PAVILION_WALL_HEIGHT + 0.88), gold))

    render_preview("Pavilion_Portal", dist=7.5, height=2.2)
    export_fbx("Pavilion_Portal")


def build_pavilion_dome(tex):
    """Open-air golden central dome sitting atop the pavilion courtyard drum (hollow underside!)."""
    clear_scene()
    mats = MaterialLibrary(tex)
    root = bpy.data.objects.new("Pavilion_Dome_Root", None)
    bpy.context.collection.objects.link(root)

    gold = mats.gold()
    tile = mats.aqsa_tile()
    limestone = mats.limestone()

    def att(o):
        o.parent = root
        return o

    # Hollow octagonal collar/drum (8 wall panels around radius 2.25m so looking UP shows sky & gleaming ring!)
    r_drum = 2.25
    drum_h = 0.82
    for i in range(8):
        ang = i * math.pi / 4.0
        px, py = math.cos(ang) * r_drum, math.sin(ang) * r_drum
        att(make_cube(f"DrumPanel_{i}", (1.92, 0.22, drum_h), loc=(px, py, drum_h * 0.5),
                      rot=(0, 0, ang + math.pi / 2.0), mat=tile, planar_uv=True))
        # Inner warm stone trim pier at octagon vertices
        vang = ang + math.pi / 8.0
        att(make_cube(f"DrumPier_{i}", (0.28, 0.28, drum_h + 0.12),
                      loc=(math.cos(vang) * r_drum, math.sin(vang) * r_drum, drum_h * 0.5),
                      rot=(0, 0, vang), mat=limestone))

    att(make_torus("DrumBaseRing", r_drum, 0.10, 32, 10, loc=(0, 0, 0.06), mat=gold))
    att(make_torus("DrumTopRing", r_drum, 0.12, 32, 10, loc=(0, 0, drum_h + 0.04), mat=gold))

    # Ribbed golden dome hemisphere (open underside — bottom half clipped cleanly at z = drum_h!)
    mesh = bpy.data.meshes.new("PavilionGoldenDome")
    bm = bmesh.new()
    segs = max(24, quality_cfg()["sphere_segs"] + 8)
    rings = max(12, quality_cfg()["sphere_rings"])
    dome_r = 2.28
    dome_h = 1.95
    ring_verts = []
    for ri in range(rings + 1):
        phi = (math.pi * 0.5) * (ri / rings)  # 0 at base -> pi/2 at apex
        rad = math.cos(phi) * dome_r
        zz = drum_h + math.sin(phi) * dome_h
        row = []
        for si in range(segs):
            theta = (2.0 * math.pi * si) / segs
            # Subtle traditional golden ribbing
            rib = 1.0 + 0.015 * abs(math.cos(theta * 8.0))
            row.append(bm.verts.new((math.cos(theta) * rad * rib, math.sin(theta) * rad * rib, zz)))
        ring_verts.append(row)
    for ri in range(rings):
        for si in range(segs):
            nsi = (si + 1) % segs
            bm.faces.new((ring_verts[ri][si], ring_verts[ri][nsi], ring_verts[ri + 1][nsi], ring_verts[ri + 1][si]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    dome_obj = bpy.data.objects.new("PavilionGoldenDome", mesh)
    bpy.context.collection.objects.link(dome_obj)
    set_smooth(dome_obj)
    add_box_uv(dome_obj, 0.4)
    # Double-sided material so it shines gleaming gold from OUTSIDE and warm golden cupola INSIDE!
    dome_mat = mats.make("Mat_PavilionDomeGold", (0.96, 0.77, 0.22, 1.0), metallic=0.90, roughness=0.20, double_sided=True)
    assign_mat(dome_obj, dome_mat)
    att(dome_obj)

    # Spire + crescent finial
    apex = drum_h + dome_h
    att(make_cylinder("DomeSpire", 0.055, 0.025, 0.85, 12, loc=(0, 0, apex + 0.38), mat=gold))
    att(make_sphere("DomeOrb1", 0.13, loc=(0, 0, apex + 0.16), mat=gold))
    att(make_sphere("DomeOrb2", 0.085, loc=(0, 0, apex + 0.46), mat=gold))
    att(make_crescent_finial("DomeCrescent", 0.24, (0, 0, apex + 0.96), gold))

    render_preview("Pavilion_Dome", dist=7.5, height=2.5)
    export_fbx("Pavilion_Dome")


def build_pavilion_lantern(tex):
    """Standalone hanging pierced brass lantern module."""
    clear_scene()
    mats = MaterialLibrary(tex)
    root = bpy.data.objects.new("Pavilion_Lantern_Root", None)
    bpy.context.collection.objects.link(root)
    make_lantern_geometry("HallLantern", root, mats, loc=(0, 0, 0), scale=1.0, chain_len=0.55)
    render_preview("Pavilion_Lantern", dist=1.8, height=0.2)
    export_fbx("Pavilion_Lantern")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------

def main():
    print(f"=== Palestine AR Go — Modular Blender 4.2 Pipeline (Tier: {DETAIL_QUALITY_TIER}) ===")
    tex = generate_procedural_textures()
    print(f"[OK] Generated {len(tex)} procedural PBR/normal textures in {TEXTURES_DIR}")

    # 7 preserved heritage models
    build_hakawati(tex)
    build_farmer_olive(tex, include_attached_tree=False)
    build_poet_adib(tex)
    build_artist_tatreez(tex)
    build_historian_quds(tex)
    build_landmark_aqsa_dome(tex)
    build_olive_token()

    # 5 heritage booths via BaseBoothBuilder
    build_booth_hakawati(tex)
    build_booth_olive(tex)
    build_booth_poetry(tex)
    build_booth_tatreez(tex)
    build_booth_quds(tex)

    # 4 modular pavilion architecture kit pieces
    build_pavilion_arch_bay(tex)
    build_pavilion_portal(tex)
    build_pavilion_dome(tex)
    build_pavilion_lantern(tex)

    print("=== ALL 16 MODULAR PALESTINE AR GO ASSETS EXPORTED SUCCESSFULLY ===")


if __name__ == "__main__":
    main()
