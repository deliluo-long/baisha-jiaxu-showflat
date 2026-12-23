"""Build the cutaway display model from the finished interior and export a colour GLB.

Run from the project root:
    blender -b --factory-startup baisha_jiaxu_model.blend --python scripts/s08_cutaway_export.py

The source .blend is never overwritten. Walls and glazing are shortened to a
horizontal cut plane; ceilings, light fittings, doors, art and hanging items are
removed; tall built-in joinery and furniture remain full height for recognisable
room silhouettes. The cutaway GLB uses the same base-colour fallback as the
original colour-enabled export.
"""
from __future__ import annotations

import json
import os
import struct
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
CUT = float(os.environ.get("CUT_HEIGHT", "1.35"))
OUT_GLB = ROOT / "baisha_jiaxu_cutaway.glb"
OUT_BLEND = ROOT / "baisha_jiaxu_cutaway.blend"
STATS = ROOT / "analysis" / "cutaway_stats.json"


def z_bounds(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return min(c.z for c in corners), max(c.z for c in corners)


def in_collection(obj, name):
    c = bpy.data.collections.get(name)
    return c is not None and c in obj.users_collection


def remove_object(obj, reason, ledger):
    ledger.append({"object": obj.name, "reason": reason})
    bpy.data.objects.remove(obj, do_unlink=True)


removed = []
cut = []

# Room-shell + openings are cut to the horizontal section plane. Ceilings and
# wall-mounted items above the cut would otherwise float.
REMOVE_COLLECTIONS = {"Ceilings", "Lighting", "Artworks", "Doors"}
CUT_COLLECTIONS = {"Architecture", "Glazing"}

# Keep the apartment display compact: drop the shared lift lobby context.
# Drop curtains (half-cut fabric reads poorly), chandelier and wall mirrors.
REMOVE_NAME_TOKENS = ("sheer", "drape", "curtain", "chandelier")

for obj in list(bpy.context.scene.objects):
    nm = obj.name.lower()
    coll_names = {c.name for c in obj.users_collection}

    if obj.type in {"LIGHT", "CAMERA"}:
        remove_object(obj, "studio_rig", removed)
        continue
    if obj.type != "MESH":
        continue
    if coll_names & REMOVE_COLLECTIONS:
        remove_object(obj, "ceiling_or_opening_fit_out", removed)
        continue
    if nm.startswith("lobby_") or nm.startswith("lift_") or nm in {"west_wall_lobby", "floor_lobby"}:
        remove_object(obj, "outside_apartment_scope", removed)
        continue
    if any(tok in nm for tok in REMOVE_NAME_TOKENS):
        remove_object(obj, "cutaway_curtains_or_chandelier", removed)
        continue
    if in_collection(obj, "Decor") and "mirror" in nm:
        remove_object(obj, "wall_mirror_above_section", removed)
        continue

    # No non-Architecture/Glazing geometry is shortened: full-height wardrobes,
    # bookcases, kitchen cabinets and loose furniture give the model its
    # recognisable residential silhouette.
    if not (coll_names & CUT_COLLECTIONS):
        continue

    z0, z1 = z_bounds(obj)
    if z0 >= CUT - 0.0005:
        remove_object(obj, "entirely_above_cut", removed)
        continue
    if z1 > CUT + 0.0005:
        old_height = z1 - z0
        ratio = (CUT - z0) / old_height
        obj.scale.z *= ratio
        bpy.context.view_layer.update()
        nz0, _nz1 = z_bounds(obj)
        obj.location.z += z0 - nz0
        cut.append({"object": obj.name, "old_top": round(z1, 4), "new_top": round(z_bounds(obj)[1], 4)})

print("CUTAWAY", CUT, "m: removed", len(removed), "cut", len(cut), "remaining", len(bpy.context.scene.objects))
bpy.context.view_layer.update()

# Presentation state for the companion editable file.
for mat in bpy.data.materials:
    tree = getattr(mat, "node_tree", None)
    if tree:
        nodes = [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]
        for n in nodes:
            for link in n.outputs[0].links:
                if link.to_node.type == "OUTPUT_MATERIAL":
                    c = n.inputs["Base Color"].default_value
                    mat.diffuse_color = (c[0], c[1], c[2], 1.0)
                    break
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            light = area.spaces.active.shading
            light.type = "MATERIAL"
            light.use_scene_world = True
            light.use_scene_lights = True
            area.spaces.active.overlay.show_overlays = False
            if area.spaces.active.region_3d:
                area.spaces.active.region_3d.view_perspective = "PERSP"
bpy.context.scene.camera = None
bpy.context.scene["cutaway_cut_height_m"] = CUT
bpy.context.scene["cutaway_source"] = "baisha_jiaxu_model.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
print("SAVED", OUT_BLEND)


# ---------------------------------------------------------------------------
# GLB material fallback, same strategy as s07_export.py: keep image textures
# and bake a usable flat Principled Base Color for procedural materials.
# ---------------------------------------------------------------------------
def surface_node(mat):
    tree = getattr(mat, "node_tree", None)
    if not tree:
        return None
    nodes = [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]
    for n in nodes:
        for link in n.outputs[0].links:
            if link.to_node.type == "OUTPUT_MATERIAL":
                return n
    return nodes[0] if nodes else None


meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for mat in list(bpy.data.materials):
    if mat.name.endswith("__gltf_export"):
        bpy.data.materials.remove(mat)
swaps = {}
cut_links = []
for mat in list(bpy.data.materials):
    safe = mat.copy()
    safe.name = mat.name + "__gltf_export"
    if safe.node_tree:
        for n in safe.node_tree.nodes:
            if n.type != "BSDF_PRINCIPLED":
                continue
            bc = n.inputs["Base Color"]
            if bc.is_linked and bc.links[0].from_node.type != "TEX_IMAGE":
                cut_links.append(mat.name)
                for link in list(bc.links):
                    safe.node_tree.links.remove(link)
            normal = n.inputs.get("Normal")
            if normal and normal.is_linked:
                for link in list(normal.links):
                    safe.node_tree.links.remove(link)
    swaps[mat] = safe

restore = []
for obj in meshes:
    for idx, slot in enumerate(obj.material_slots):
        old = slot.material
        if old in swaps:
            restore.append((obj, idx, old))
            slot.material = swaps[old]

bpy.ops.object.select_all(action="DESELECT")
for obj in meshes:
    obj.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
try:
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_extras=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )
finally:
    for obj, idx, old in restore:
        obj.material_slots[idx].material = old
    for safe in swaps.values():
        bpy.data.materials.remove(safe)
    bpy.ops.object.select_all(action="DESELECT")

with OUT_GLB.open("rb") as fh:
    fh.seek(12)
    chunk_len, _ = struct.unpack("<II", fh.read(8))
    doc = json.loads(fh.read(chunk_len).decode("utf-8"))
no_colour = []
for m in doc.get("materials", []):
    pbr = m.get("pbrMetallicRoughness", {})
    if "baseColorFactor" not in pbr and "baseColorTexture" not in pbr:
        no_colour.append(m.get("name", "<unnamed>"))

stats = {
    "project": "白沙珈序 102–103㎡ 样板间 · 剖切展示模型",
    "cut_height_m": CUT,
    "source": "baisha_jiaxu_model.blend",
    "glb_export": OUT_GLB.name,
    "blend_export": OUT_BLEND.name,
    "glb_bytes": OUT_GLB.stat().st_size,
    "mesh_objects": len(meshes),
    "materials": len(doc.get("materials", [])),
    "textures": len(doc.get("textures", [])),
    "glb_materials_without_colour": no_colour,
    "glb_export_material_mode": "PBR colour fallback + image textures; no Blender procedural node shaders",
    "glb_fallback_materials": len(cut_links),
    "removed_objects": len(removed),
    "removed_by_reason": {
        r: sum(1 for x in removed if x["reason"] == r) for r in sorted({x["reason"] for x in removed})
    },
    "trimmed_objects": len(cut),
    "trim_examples": cut[:10],
    "notes": "Walls and glazing cut at %.2f m; ceilings, light fittings, doors, art, curtains, chandelier and wall mirrors removed; joinery and furniture retained." % CUT,
}
STATS.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("CUTAWAY_GLB_POST_CHECK", json.dumps({
    "bytes": stats["glb_bytes"], "meshes": stats["mesh_objects"], "materials": stats["materials"],
    "textures": stats["textures"], "missing_colour": no_colour,
}, ensure_ascii=False))
