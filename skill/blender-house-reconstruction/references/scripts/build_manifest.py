# -*- coding: utf-8 -*-
"""Write analysis/render_manifest.json from the final rendered files."""
import json
import os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RENDERS = os.path.join(ROOT, "renders")
OUTFILE = os.path.join(ROOT, "analysis", "render_manifest.json")

shots = [
    ("CAM_01_living", "01_hero_living", (1600, 900), 64, (1.08, 3.45, 1.55), (3.50, 2.64, 1.00), 19.0, 0.25, None),
    ("CAM_02_kitchen_dining", "02_kitchen_dining", (1600, 900), 56, (1.08, 4.55, 1.55), (2.72, 7.60, 1.08), 20.0, 0.25, None),
    ("CAM_03_dining_detail", "03_dining_detail", (1500, 900), 48, (3.62, 4.62, 1.38), (2.40, 6.77, 1.00), 33.0, 0.25, None),
    ("CAM_04_master_bedroom", "04_master_bedroom", (1600, 900), 56, (10.33, 0.93, 1.58), (9.38, 2.72, 0.97), 18.0, 0.25, None),
    ("CAM_05_secondary_bedroom", "05_secondary_bedroom", (1600, 900), 48, (7.18, 5.96, 1.58), (7.74, 7.42, 1.04), 18.0, 0.25, None),
    ("CAM_06_study_nook", "06_study_nook", (1600, 900), 56, (4.80, 4.05, 1.55), (7.10, 1.70, 1.08), 20.0, 0.25, None),
    ("CAM_07_bathroom", "07_bathroom", (1500, 900), 48, (5.55, 5.92, 1.55), (5.35, 8.45, 1.15), 19.0, 0.25, None),
    ("CAM_08_cutaway_plan", "08_cutaway_plan", (1400, 1400), 48, (5.56, 5.37, 18.0), (5.56, 5.37, 0.0), 30.0, 0.32, 12.65),
    ("CAM_09_CUTAWAY_ISO", "09_cutaway_iso", (1600, 1200), 64, (18.84, -10.84, 19.61), (5.55, 5.02, 0.75), None, 0.0, 18.0),
]

manifest = {
    "project": "白沙珈序 102–103㎡ 样板间 · 三维视觉重建",
    "color_management": "AgX / Medium High Contrast",
    "engine": "Cycles",
    "note": "Concept reconstruction from a floor-plan image and reference-video frames; not survey-grade data.",
    "shots": [],
}

for cam, slug, (w, h), samples, pos, target, lens, exposure, ortho in shots:
    png = os.path.join(RENDERS, slug + ".png")
    jpg = os.path.join(RENDERS, slug + ".jpg")
    if not (os.path.exists(png) and os.path.exists(jpg)):
        raise RuntimeError("Missing render pair: " + slug)
    with Image.open(png) as im:
        actual_size = list(im.size)
    if actual_size != [w, h]:
        raise RuntimeError("Unexpected size for %s: %s instead of %s" % (slug, actual_size, [w, h]))
    entry = {
        "camera": cam,
        "file_png": os.path.basename(png),
        "file_jpg": os.path.basename(jpg),
        "width": w,
        "height": h,
        "samples": samples,
        "camera_location": list(pos),
        "look_at": list(target),
        "lens_mm": lens,
        "exposure": exposure,
        "projection": "orthographic" if ortho is not None else "perspective",
    }
    if ortho is not None:
        entry["ortho_scale_m"] = ortho
        if cam == "CAM_08_cutaway_plan":
            entry["render_note"] = "Ceilings and Lighting collections hidden for the cutaway plan."
        else:
            entry["camera_type"] = "studio preview camera, added by s09_cutaway_preview.py"
            entry["render_note"] = "Orthographic studio preview of the cutaway derivative; 64 samples, no denoiser. Intermediate standing-height walls were cut to the 1.35 m section plane; studio floor, plinth and lights exist only for this preview."
    manifest["shots"].append(entry)

manifest["contact_sheet"] = "00_contact_sheet.jpg"
manifest["report"] = "index.html"
manifest["cutaway_model"] = {
    "glb": "baisha_jiaxu_cutaway.glb",
    "blend": "baisha_jiaxu_cutaway.blend",
    "preview_png": "renders/09_cutaway_iso.png",
    "cut_height_m": 1.35,
    "mesh_objects": 1255,
    "materials": 66,
    "textures": 4,
    "note": "Roof-free derivative of the original interior model; roofs, light fittings, doors, curtains, chandelier, artwork and wall mirrors above the section are removed. Tall built-ins and furniture remain to preserve room identity.",
}
with open(OUTFILE, "w", encoding="utf-8", newline="\n") as fh:
    json.dump(manifest, fh, ensure_ascii=False, indent=2)
    fh.write("\n")
print("WROTE", OUTFILE, len(manifest["shots"]), "shots")
