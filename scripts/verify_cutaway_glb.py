"""Round-trip import check for the portable cutaway GLB.

Run with Blender in background mode:
    blender -b --factory-startup --python scripts/verify_cutaway_glb.py
This is a structural verification, not the hero render.
"""
from pathlib import Path
import json

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
GLB = ROOT / "baisha_jiaxu_cutaway.glb"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(GLB))

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
corners = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
result = {
    "file": str(GLB),
    "mesh_objects": len(meshes),
    "materials": len(bpy.data.materials),
    "images": len(bpy.data.images),
    "cameras_in_file": len(bpy.data.cameras),
    "lights_in_file": len(bpy.data.lights),
    "bounds_min": [round(min(v[i] for v in corners), 3) for i in range(3)],
    "bounds_max": [round(max(v[i] for v in corners), 3) for i in range(3)],
}
print("CUTAWAY_GLB_IMPORT_CHECK", json.dumps(result, ensure_ascii=False))
