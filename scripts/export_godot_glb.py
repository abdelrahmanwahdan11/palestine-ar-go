#!/usr/bin/env python3
"""
Reuse the existing Palestine AR Go Blender 4.2 generator to export all 7 animated
heritage models natively as glTF 2.0 binary (.glb) files into GodotProject/assets/models/.
Leaves UnityProject/ completely untouched.

Usage:
    blender --background --python-exit-code 1 --python scripts/export_godot_glb.py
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
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=False,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_animations=True,
        export_animation_mode="ACTIONS",
        export_nla_strips=True,
        export_skins=True,
        export_yup=True,
    )
    print(f"[OK] Exported GLB: {out_path} ({os.path.getsize(out_path)/1024.0:.1f} KB)")


def _patched_export_fbx(name: str):
    export_scene_as_glb(name)


def main():
    print("=== Palestine AR Go — Godot 4 glTF 2.0 (.glb) Export Pipeline ===")
    tex = gpa.generate_procedural_textures()
    print(f"[OK] Generated {len(tex)} textures in {GODOT_TEX_DIR}")

    # Monkey-patch export_fbx for the 5 humanoid characters
    gpa.export_fbx = _patched_export_fbx
    gpa.build_hakawati(tex)
    gpa.build_farmer_olive(tex)
    gpa.build_poet_adib(tex)
    gpa.build_artist_tatreez(tex)
    gpa.build_historian_quds(tex)

    # Landmark_AqsaDome and OliveToken call bpy.ops.export_scene.fbx directly, so redirect FBX to temp dir and export GLB
    orig_dir = gpa.MODELS_DIR
    tmp_fbx_dir = os.path.join(REPO_ROOT, "blender_previews", "_tmp_fbx")
    os.makedirs(tmp_fbx_dir, exist_ok=True)
    gpa.MODELS_DIR = tmp_fbx_dir

    gpa.build_landmark_aqsa_dome(tex)
    export_scene_as_glb("Landmark_AqsaDome")

    gpa.build_olive_token()
    export_scene_as_glb("OliveToken")

    gpa.MODELS_DIR = orig_dir
    print("=== ALL 7 GODOT GLB MODELS EXPORTED SUCCESSFULLY ===")


if __name__ == "__main__":
    main()
