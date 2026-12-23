"""Daylight, warm interior fill, practical accents and recessed ceiling downlights."""
import math
import bpy
from mathutils import Vector
import bs_common as bc
import bs_render as br

# Ceilings always participate in final beauty renders.
for c in bpy.data.collections:
    c.hide_render = False

# Remove preview cameras / lights if this stage is re-run on a live scene.
for ob in list(bpy.context.scene.objects):
    if ob.name.startswith(("TempPreviewCam", "TempTopCam", "TEMP_", "PREVIEW_")):
        bpy.data.objects.remove(ob, do_unlink=True)

# Cool daylight from the sky + a low winter-afternoon sun raking through the south sliders.
br.set_world_sky(strength=0.75, color=(0.80, 0.89, 1.0))
sun_data = bpy.data.lights.new("DAY_Sun_winter_afternoon", "SUN")
sun_data.energy = 2.6
sun_data.color = (1.0, 0.88, 0.76)
sun_data.angle = math.radians(4.5)
sun_obj = bpy.data.objects.new("DAY_Sun_winter_afternoon", sun_data)
bpy.context.scene.collection.objects.link(sun_obj)
sun_obj.rotation_euler = Vector((0.42, 0.58, -0.70)).to_track_quat("-Z", "Y").to_euler()
sun_obj.location = (-4.0, -5.0, 8.0)

# Soft ceiling fill: warm 2700-3000 K diffusion. Low wattage intentionally.
areas = [
    ("LIGHT_living_soft", (3.50, 2.75, 2.53), (3.50, 2.75, 0), 22, (1.0, 0.82, 0.66), 3.20),
    ("LIGHT_dining_soft", (2.45, 6.72, 2.51), (2.45, 6.72, 0), 17, (1.0, 0.80, 0.64), 2.35),
    ("LIGHT_kitchen_soft", (2.35, 8.05, 2.49), (2.35, 8.05, 0), 13, (1.0, 0.86, 0.74), 2.00),
    ("LIGHT_study_soft", (6.40, 2.30, 2.53), (6.40, 2.30, 0), 18, (1.0, 0.85, 0.72), 2.35),
    ("LIGHT_entry_soft", (1.05, 9.25, 2.50), (1.05, 9.25, 0), 9, (1.0, 0.84, 0.70), 1.40),
    ("LIGHT_bed2_soft", (7.65, 7.15, 2.49), (7.65, 7.15, 0), 13, (1.0, 0.83, 0.69), 2.00),
    ("LIGHT_publicbath_soft", (5.38, 7.20, 2.45), (5.38, 7.20, 0), 7, (1.0, 0.89, 0.80), 1.0),
    ("LIGHT_master_soft", (9.42, 2.60, 2.50), (9.42, 2.60, 0), 14, (1.0, 0.83, 0.69), 2.30),
    ("LIGHT_masterbath_soft", (10.20, 7.18, 2.45), (10.20, 7.18, 0), 6.5, (1.0, 0.89, 0.80), 0.95),
    ("LIGHT_balcony_fill", (3.90, 9.55, 2.40), (3.90, 9.55, 0), 5, (0.88, 0.94, 1.0), 1.75),
]
for nm, loc, target, energy, color, size in areas:
    bc.add_area(nm, loc, target, energy, color, size)

# Practical bedside / pendant glow accents (small, the emissive meshes do the visible work).
for nm, loc, energy, col in [
    ("LIGHT_pendant_dining", (2.37, 6.77, 2.27), 5.5, (1.0, 0.72, 0.46)),
    ("LIGHT_bed2_lamp", (8.60, 8.45, 1.02), 2.8, (1.0, 0.65, 0.39)),
    ("LIGHT_master_lamp_l", (8.29, 3.54, 1.02), 3.0, (1.0, 0.65, 0.39)),
    ("LIGHT_master_lamp_r", (10.57, 3.54, 1.02), 3.0, (1.0, 0.65, 0.39)),
    ("LIGHT_study_lamp", (7.04, 1.34, 1.05), 2.4, (1.0, 0.72, 0.47)),
    ("LIGHT_reading_lamp", (0.77, 1.28, 1.01), 2.2, (1.0, 0.68, 0.43)),
]:
    bc.add_point(nm, loc, energy, col, radius=0.16)

# Slim recessed downlights, flush with the ceiling (visible as bright pinpoints).
coll = bc.collection("Lighting")
downlights = [
    (1.15, 2.2), (1.15, 4.25), (2.45, 1.55), (2.45, 3.95),
    (4.10, 1.55), (4.10, 3.95), (5.35, 3.95), (6.65, 1.65),
    (6.65, 3.70), (1.35, 5.90), (3.65, 5.90), (2.45, 7.65),
    (4.00, 8.25), (5.40, 6.55), (5.40, 8.05), (7.20, 6.60),
    (8.35, 7.95), (9.15, 1.25), (9.55, 4.70), (10.55, 1.25),
    (10.15, 6.35), (10.15, 8.20), (3.55, 9.62), (1.80, 10.45),
]
for i, (xx, yy) in enumerate(downlights):
    bc.cyl("DOWN_%02d" % i, (xx, yy, 2.574), .052, .012, "downlight", verts=24, bevel=.008, coll=coll)

# tiny green flourish near the study shelf (no new meshes: existing decor only)
br.setup_cycles(samples=32, res=(1600, 900))
bc.save_blend()
print("LIGHTING DONE", len([o for o in bpy.context.scene.objects if o.type == "LIGHT"]), "lights")
