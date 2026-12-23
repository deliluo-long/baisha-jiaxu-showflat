"""Persist named presentation cameras and render the hero image set at 16:9."""
import bpy, os, json, time
import bs_render as br

ROOT = r"E:\github_star_project\ai_model_demo\baisha_jiaxu_sample"
OUT = os.path.join(ROOT, "renders")
os.makedirs(OUT, exist_ok=True)

# remove repeated preview cameras; named CAM_* objects are reused shot-by-shot
for ob in list(bpy.context.scene.objects):
    if ob.type == "CAMERA" and (ob.name.startswith("TempPreviewCam") or ob.name.startswith("TempTopCam")):
        bpy.data.objects.remove(ob, do_unlink=True)

br.setup_cycles(samples=48, res=(1600, 900))
bpy.context.scene.view_settings.exposure = 0.25

shots = [
    ("CAM_01_living", "01_hero_living", (1.08, 3.45, 1.55), (3.50, 2.64, 1.00), 19.0, 64, (1600, 900)),
    ("CAM_02_kitchen_dining", "02_kitchen_dining", (1.08, 4.55, 1.55), (2.72, 7.60, 1.08), 20.0, 56, (1600, 900)),
    ("CAM_03_dining_detail", "03_dining_detail", (3.62, 4.62, 1.38), (2.40, 6.77, 1.00), 33.0, 48, (1500, 900)),
    ("CAM_04_master_bedroom", "04_master_bedroom", (10.33, .93, 1.58), (9.38, 2.72, .97), 18.0, 56, (1600, 900)),
    ("CAM_05_secondary_bedroom", "05_secondary_bedroom", (7.18, 5.96, 1.58), (7.74, 7.42, 1.04), 18.0, 48, (1600, 900)),
    ("CAM_06_study_nook", "06_study_nook", (4.80, 4.05, 1.55), (7.10, 1.70, 1.08), 20.0, 56, (1600, 900)),
    ("CAM_07_bathroom", "07_bathroom", (5.55, 5.92, 1.55), (5.35, 8.45, 1.15), 19.0, 48, (1500, 900)),
]

cams = {}
manifest = []
select = globals().get("BS_SHOT_SELECT", None)
for shot_index, (camname, slug, pos, target, lens, samples, res) in enumerate(shots):
    if select is not None and shot_index not in select:
        continue
    old = bpy.data.objects.get(camname)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    cm = br.camera_at(pos, target, lens, name=camname)
    cams[camname] = cm
    bpy.context.scene.camera = cm
    path = os.path.join(OUT, slug + ".png")
    t0 = time.time()
    br.render_to(path, samples=samples, res=res, exposure=0.25)
    manifest.append({"camera": camname, "file": slug + ".png", "width": res[0], "height": res[1],
                     "samples": samples, "camera_location": pos, "look_at": target, "lens_mm": lens})
    print("RENDERED", slug, round(time.time() - t0, 1), "s")

# Orthographic cutaway plan: hide only ceiling shell so the interiors and furniture read clearly.
if select is None or "top" in select:
    old = bpy.data.objects.get("CAM_08_cutaway_plan")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    top = br.camera_at((5.56, 5.37, 18.0), (5.56, 5.37, 0.0), 30.0, name="CAM_08_cutaway_plan")
    top.data.type = "ORTHO"
    top.data.ortho_scale = 12.65
    cams[top.name] = top
    bpy.context.scene.camera = top
    state = {}
    br.temp_hide_collections(["Ceilings", "Lighting"], state)
    br.render_to(os.path.join(OUT, "08_cutaway_plan.png"), samples=48, res=(1400, 1400), exposure=0.32)
    br.restore_collections(state)
    manifest.append({"camera": top.name, "file": "08_cutaway_plan.png", "width": 1400, "height": 1400,
                     "samples": 48, "camera_location": [5.56, 5.37, 18.0], "look_at": [5.56, 5.37, 0.0],
                     "projection": "orthographic", "ortho_scale_m": 12.65})

# leave the scene ready for artists: hero camera active, 16:9 still, warm daylight look.
bpy.context.scene.camera = cams.get("CAM_01_living") or bpy.data.objects.get("CAM_01_living") or bpy.context.scene.camera
br.setup_cycles(samples=64, res=(1600, 900))
bpy.context.scene.view_settings.exposure = 0.25
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "baisha_jiaxu_model.blend"))

if select is None:
    with open(os.path.join(ROOT, "analysis", "render_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump({"project": "Baisha Jiaxu 102-103 sqm show-flat", "color_management": "AgX / Medium High Contrast",
                   "exposure": 0.25, "shots": manifest}, fh, ensure_ascii=False, indent=2)
print("FINAL RENDERS DONE", len(manifest), "images")
