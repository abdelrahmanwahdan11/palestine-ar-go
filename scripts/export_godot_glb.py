#!/usr/bin/env python3
"""
Reuse the modular Palestine AR Go Blender 4.2 generator to export all 16
heritage assets (5 animated characters, Landmark_AqsaDome, OliveToken,
5 Heritage Booths, and 4 Modular Pavilion architectural kit pieces) natively
as glTF 2.0 binary (.glb) files into GodotProject/assets/models/.

Usage:
    PALESTINE_QUALITY_TIER=STANDARD blender --background --python-exit-code 1 \
        --python scripts/export_godot_glb.py
"""

import os
import sys
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
GODOT_MODELS_DIR = os.path.join(REPO_ROOT, "GodotProject", "assets", "models")
GODOT_TEX_DIR = os.path.join(REPO_ROOT, "GodotProject", "assets", "textures")

os.makedirs(GODOT_MODELS_DIR, exist_ok=True)
os.makedirs(GODOT_TEX_DIR, exist_ok=True)

sys.path.insert(0, SCRIPT_DIR)
import generate_palestine_assets as gpa  # noqa: E402

# Redirect texture output and disable Cycles preview rendering
gpa.TEXTURES_DIR = GODOT_TEX_DIR
gpa.RENDER_PREVIEWS = False


def export_scene_as_glb(name: str):
    """Export current Blender scene (armature/empty/meshes + embedded PBR textures + NLA actions) to .glb."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type in ("MESH", "ARMATURE", "EMPTY"):
            obj.select_set(True)
    out_path = os.path.join(GODOT_MODELS_DIR, f"{name}.glb")
    has_arm = any(o.type == "ARMATURE" for o in bpy.context.scene.objects)
    has_anim = has_arm or any(o.animation_data and o.animation_data.action for o in bpy.context.scene.objects)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_animations=has_anim,
        export_animation_mode="ACTIONS",
        export_nla_strips=has_arm,
        export_skins=has_arm,
        export_yup=True,
    )
    print(f"[OK] Exported GLB [{gpa.DETAIL_QUALITY_TIER}]: {out_path} ({os.path.getsize(out_path)/1024.0:.1f} KB)")


def main():
    print(f"=== Palestine AR Go — Godot 4 GLB Export Pipeline (Tier: {gpa.DETAIL_QUALITY_TIER}) ===")
    tex = gpa.generate_procedural_textures()
    print(f"[OK] Generated {len(tex)} procedural textures in {GODOT_TEX_DIR}")

    # Patch export_fbx so every builder exports cleanly to GLB directly into GodotProject/assets/models/
    gpa.export_fbx = export_scene_as_glb

    # 7 preserved heritage models
    gpa.build_hakawati(tex)
    gpa.build_farmer_olive(tex, include_attached_tree=False)
    gpa.build_poet_adib(tex)
    gpa.build_artist_tatreez(tex)
    gpa.build_historian_quds(tex)
    gpa.build_landmark_aqsa_dome(tex)
    gpa.build_olive_token()

    # 5 heritage booths via BaseBoothBuilder
    gpa.build_booth_hakawati(tex)
    gpa.build_booth_olive(tex)
    gpa.build_booth_poetry(tex)
    gpa.build_booth_tatreez(tex)
    gpa.build_booth_quds(tex)

    # 4 modular pavilion architecture kit modules
    gpa.build_pavilion_arch_bay(tex)
    gpa.build_pavilion_portal(tex)
    gpa.build_pavilion_dome(tex)
    gpa.build_pavilion_lantern(tex)

    print("=== ALL 16 GODOT GLB MODELS EXPORTED SUCCESSFULLY ===")


if __name__ == "__main__":
    main()
