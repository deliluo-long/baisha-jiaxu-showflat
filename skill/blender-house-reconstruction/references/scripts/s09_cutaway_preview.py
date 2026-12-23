"""Studio-style preview of the cutaway model (run with the cutaway .blend)."""
from __future__ import annotations

import math
import os
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("CUTAWAY_PREVIEW_OUT", str(ROOT / "analysis" / "cutaway_preview.png")))
SAMPLES = int(os.environ.get("CUTAWAY_SAMPLES", "64"))
RES = int(os.environ.get("CUTAWAY_RES", "1600"))

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = os.environ.get("CUTAWAY_DENOISE", "0") == "1"
scene.render.resolution_x = RES
scene.render.resolution_y = int(round(RES * 0.75))
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0


def material(name, rgb, roughness=0.8):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    n = mat.node_tree.nodes.get("Principled BSDF")
    n.inputs["Base Color"].default_value = (*rgb, 1)
    n.inputs["Roughness"].default_value = roughness
    return mat


# Clean studio floor + a soft-edged limestone plinth so the roofless model reads
# as a designed architectural object, not a clipped scan.
ground = material("Preview_ground", (0.56, 0.54, 0.50), 0.92)
bpy.ops.mesh.primitive_plane_add(size=120, location=(5.6, 5.0, -0.42))
bpy.context.object.data.materials.append(ground)

plinth_mat = material("Preview_plinth", (0.48, 0.45, 0.40), 0.72)
bpy.ops.mesh.primitive_cube_add(size=1, location=(5.65, 5.15, -0.33), scale=(12.7, 11.65, 0.20))
plinth = bpy.context.object
plinth.name = "Preview_plinth"
plinth.data.materials.append(plinth_mat)
bev = plinth.modifiers.new("Rounded plinth edge", "BEVEL")
bev.width = 0.08
bev.segments = 4
plinth.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")

# Warm, soft architectural-model lighting; daylight comes from the open south side.
world = bpy.data.worlds.new("Preview_world")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.72, 0.70, 0.67, 1)
bg.inputs["Strength"].default_value = 0.55
scene.world = world


def area(name, location, target, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


area("Preview_key", (0.5, -2.5, 13.5), (5.3, 5.0, 0.6), 2100, 7.5, (1.0, 0.91, 0.80))
area("Preview_fill", (13.5, 0.5, 10.5), (5.6, 5.0, 0.6), 1000, 6.5, (0.82, 0.90, 1.0))
area("Preview_rim", (6.5, 14.5, 10.5), (5.5, 5.2, 0.8), 900, 6.0, (1.0, 0.87, 0.72))

# Key camera: 3/4 orthographic, camera on the south-east side.
cam_data = bpy.data.cameras.new("Preview_camera")
cam = bpy.data.objects.new("Preview_camera", cam_data)
scene.collection.objects.link(cam)
target = Vector((5.55, 5.02, 0.75))
view_dir = Vector((0.62, -0.74, 0.88)).normalized()
cam.location = target + view_dir * 28
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_data.type = "ORTHO"
cam_data.ortho_scale = 18.0
scene.camera = cam

OUT.parent.mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(OUT)
bpy.ops.render.render(write_still=True)
print("CUTAWAY_PREVIEW_OUTPUT", OUT)
