"""Small rendering helpers for the Baisha Jiaxu scene."""
import bpy, math, os
from mathutils import Vector


def setup_cycles(samples=32, res=(1000, 563)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use = (d.type == "OPTIX")
    except Exception as exc:
        print("Cycles device note:", exc)
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPTIX"
    except Exception:
        pass
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 5
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.04
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    sc.view_settings.exposure = 1.1
    sc.view_settings.gamma = 1.0
    sc.render.image_settings.color_depth = "8"
    return sc


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def camera_at(pos, target, lens=24.0, name="ShotCamera"):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    d.sensor_width = 36.0
    d.clip_start = 0.04
    d.clip_end = 300
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    look_at(o, target)
    bpy.context.scene.camera = o
    return o


def set_world_sky(strength=0.7, color=(0.78, 0.89, 1.0)):
    sc = bpy.context.scene
    w = bpy.data.worlds.get("Daylight_World")
    if w is None:
        w = bpy.data.worlds.new("Daylight_World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (300, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (60, 0)
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return w


def render_to(path, samples=32, res=(1000, 563), exposure=None):
    sc = setup_cycles(samples, res)
    if exposure is not None:
        sc.view_settings.exposure = exposure
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def temp_hide_collections(names, state):
    for n in names:
        c = bpy.data.collections.get(n)
        if c:
            state[n] = c.hide_render
            c.hide_render = True


def restore_collections(state):
    for n, v in state.items():
        c = bpy.data.collections.get(n)
        if c:
            c.hide_render = v
