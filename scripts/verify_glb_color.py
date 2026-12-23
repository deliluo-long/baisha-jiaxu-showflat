"""Render the exported GLB in a clean Blender scene as a colour-retention check.

Run with Blender in background mode:
    blender -b --factory-startup --python scripts/verify_glb_color.py
The output is analysis/glb_color_verify.png (inspection only, not a hero render).
"""
from pathlib import Path
import json

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
GLB = ROOT / "baisha_jiaxu_model.glb"
OUT = ROOT / "analysis" / "glb_color_verify.png"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(GLB))
meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
print("GLB_IMPORT_CHECK", json.dumps({
    "meshes": len(meshes),
    "materials": len(bpy.data.materials),
    "images": len(bpy.data.images),
    "cameras_in_file": len(bpy.data.cameras),
    "lights_in_file": len(bpy.data.lights),
}, ensure_ascii=False))

manifest = json.loads((ROOT / "analysis" / "render_manifest.json").read_text(encoding="utf-8"))
shot = manifest["shots"][0]

cam_data = bpy.data.cameras.new("GLB_verify_camera")
cam = bpy.data.objects.new("GLB_verify_camera", cam_data)
bpy.context.scene.collection.objects.link(cam)
cam.location = Vector(shot["camera_location"])
target = Vector(shot["look_at"])
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_data.lens = shot["lens_mm"]
bpy.context.scene.camera = cam

# A modest neutral studio fill: the check is whether geometry materials retain
# their visible colours after import, not whether it matches the final Cycles glow.
world = bpy.data.worlds.new("GLB_verify_world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.72, 0.78, 0.85, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
bpy.context.scene.world = world

for name, location, energy, size in [
    ("GLB_verify_fill_a", (0.7, 4.5, 2.5), 260, 3.5),
    ("GLB_verify_fill_b", (7.8, 3.0, 2.6), 180, 3.0),
]:
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector((4.3, 4.2, 1.3)) - obj.location).to_track_quat("-Z", "Y").to_euler()

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 20
scene.cycles.use_denoising = True
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.2
scene.render.filepath = str(OUT)
OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.render.render(write_still=True)
print("GLB_COLOUR_VERIFY_OUTPUT", OUT)
